"""Build ghost profiles from the real season-1 logs (FIT matches only; TEST matches are never read for fitting).

  .venv/bin/python -m tools.ghostfield.build_profiles [--exclude-matches FILE] [--out-dir DIR] [--tag NAME]

Outputs (default): pool/virtual/ghosts/profiles/{field.json, <bot_id>.json, index.json}, pool/virtual/ghosts/bots/<g_xxxxxxxx>/bot.py,
results/experiments/ghostfield/profile_fit.json (grid log-likelihoods, selection, counts).

Per bot (qualifies with >= 300 logged hands over all 110 matches; our own two bots are excluded):
  freq[key]  natural-outcome frequencies, (count + 5 * field) / (n + 5) with the field = pooled FIT counts of all other bots
  crash      fold rate when nothing is owed, same shrinkage
  sizes      histogram of bet/raise sizes per family (open, rr_pre, bet_flop, bet_late, rr_post), 'J' = jam
  beta, tau  bluff share and card dependence: grid maximum likelihood over the bot's FIT showdown decisions (hole cards known)
             when it has >= 30 FIT showdown hands, else the field value.  Prior: 20 pseudo-decisions at the field likelihood.
"""
import argparse, json, math, os, sys, time
from collections import defaultdict, Counter
import numpy as np
S2 = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, S2)
from tools.ghostfield.common import (load_tapes, bot_names, OUR_IDS, OUT, GHOSTS, PROFILES, SZ_FAMS)   # noqa: E402
sys.path.insert(0, os.path.join(GHOSTS))
import ghost_bot as GB                                                                               # noqa: E402
from s9 import ghost as G                                                                            # noqa: E402

PRIOR_W = 5.0
MIN_HANDS = 300
MIN_SHOWDOWN = 30
PRIOR_DEC = 20.0
BETAS = [0.0, 0.05, 0.10, 0.15, 0.20, 0.30, 0.45]
TAUS = [0.03, 0.08, 0.15, 0.25, 0.40, 0.70]
GRID = [(b, t) for b in BETAS for t in TAUS]
NB = (0, 3, 4, 5)


def short(bot_id):
    return "g_" + bot_id.replace("-", "")[:8]


# ------------------------------------------------------------------------------------------------ counts
def count_all(matches, tapes, split, exclude):
    """-> dict with per-bot counts over matches of `split` ('fit'), skipping match ids in `exclude`."""
    freq = defaultdict(lambda: defaultdict(lambda: np.zeros(3)))        # bot -> key -> counts
    crash = defaultdict(lambda: np.zeros(2))                            # bot -> [folds with nothing owed, opportunities]
    sizes = defaultdict(lambda: defaultdict(Counter))                   # bot -> fam -> value -> count
    hands = Counter()
    sd = Counter()                                                      # revealed hands
    for m, tp in zip(matches, tapes):
        if m["split"] != split or m["match_id"] in exclude:
            continue
        for h, t in zip(m["hands"], tp):
            for b in h["rec"]["players"]:
                hands[b] += 1
            for b in h["hole"]:
                sd[b] += 1
            for e in t["tape"]:
                b = e["bot"]
                if e["key"] is not None:
                    freq[b][e["key"]][e["o"]] += 1
                if e["owed0"]:
                    crash[b][1] += 1
                    crash[b][0] += 1 if e["fold"] else 0
                if e["size"]:
                    sizes[b][e["size"][0]][e["size"][1]] += 1
    return freq, crash, sizes, hands, sd


def all_hands(matches, exclude=()):
    c = Counter()
    for m in matches:
        if m["match_id"] in exclude:
            continue
        for h in m["hands"]:
            for b in h["rec"]["players"]:
                c[b] += 1
    return c


# ------------------------------------------------------------------------------------------------ replay fit
_W = {}


def _policy(key, nat_counts_freq, o):
    """-> (kind, policy freq vector, policy outcome) for a decision with natural outcome o."""
    kind, nat = GB.key_kind(key)
    f = np.asarray(nat_counts_freq, dtype=float)
    if kind == "cb" and nat == 3:
        f = f[1:3]
        o = o - 1
    f = f / f.sum()
    return kind, f, o


def _replay_match(i):
    m, tp, prof_freq = _W["m"][i], _W["t"][i], _W["pf"]
    res = defaultdict(lambda: [np.zeros(len(GRID)), 0, 0])            # bot -> [LL grid, decisions, aggressive decisions]
    for h, t in zip(m["hands"], tp):
        if not h["hole"]:
            continue
        board_all = h["board"]
        for b, hole in h["hole"].items():
            if b in OUR_IDS or b not in prof_freq:
                continue
            k = G.combo_index(hole[0], hole[1])
            if k is None:
                continue
            decs = [e for e in t["tape"] if e["bot"] == b and e["key"] is not None]
            if not decs:
                continue
            prms = [G.Params(beta=be, tau=ta, floor=0.005, preflop="eq3", samples=24) for be, ta in GRID]
            ranges = [G.Range(params=p) for p in prms]
            ll = res[b][0]
            for e in decs:
                nb = NB[e["st"]]
                board = list(board_all[:nb])
                if len(board) < nb:
                    break
                fr = prof_freq[b].get(e["key"])
                if fr is None:
                    continue
                kind, f, o = _policy(e["key"], fr, e["o"])
                bids = G._cards_ids(board)
                GB.install_ctx(bids, prms[0])
                ctx = G.strength_ctx(bids, prms[0])
                g_ = int(ctx.grp[k])
                for gi, (rg, p) in enumerate(zip(ranges, prms)):
                    rg.add_known(board)
                    ug, tot = G._percentiles(ctx, rg.w)
                    if ug is None:
                        continue
                    pr = G.action_probs_groups(ug[g_:g_ + 1], f, kind, p.beta, p.tau, 0.005)[:, 0]
                    ll[gi] += math.log(max(pr[o], 1e-9))
                    rg.update(o, f, kind, board, e["st"], p)
                res[b][1] += 1
                res[b][2] += 1 if ((o == 2) if kind == "fcr" else (o == 1)) else 0
    return {b: (v[0].tolist(), v[1], v[2]) for b, v in res.items()}


def replay_fit(matches, tapes, prof_freq, exclude, workers):
    from multiprocessing import Pool
    idx = [i for i, m in enumerate(matches) if m["split"] == "fit" and m["match_id"] not in exclude]
    _W["m"], _W["t"], _W["pf"] = matches, tapes, prof_freq
    with Pool(workers) as pool:
        parts = pool.map(_replay_match, idx, chunksize=1)
    tot = {}
    for part in parts:
        for b, (ll, n, na) in part.items():
            if b not in tot:
                tot[b] = [np.zeros(len(GRID)), 0, 0]
            tot[b][0] += np.asarray(ll)
            tot[b][1] += n
            tot[b][2] += na
    return tot


# ------------------------------------------------------------------------------------------------ build
def shrink(counts, field_freq, k):
    c = np.asarray(counts, float)[:k]
    return ((c + PRIOR_W * field_freq) / (c.sum() + PRIOR_W)).tolist()


def build(args):
    t0 = time.time()
    matches, tapes = load_tapes()
    exclude = set(json.load(open(args.exclude_matches))) if args.exclude_matches else set()
    names = bot_names()
    hall = all_hands(matches, exclude)
    freq, crash, sizes, hfit, sdfit = count_all(matches, tapes, "fit", exclude)
    # ---- field (all FIT bots except ours)
    fkey = defaultdict(lambda: np.zeros(3))
    fcrash = np.zeros(2)
    fsizes = defaultdict(Counter)
    for b in freq:
        if b in OUR_IDS:
            continue
        for k, c in freq[b].items():
            fkey[k] += c
        fcrash += crash[b]
    for b in sizes:
        if b in OUR_IDS:
            continue
        for fam, cn in sizes[b].items():
            fsizes[fam].update(cn)
    keys = sorted(fkey)
    ffreq = {}
    for k in keys:
        kind, nat = GB.key_kind(k)
        c = fkey[k][:nat] + 0.5 * (1 if not (kind == "cb" and nat == 3) else 0)
        if kind == "cb" and nat == 3:
            c = fkey[k][:nat] + np.array([0.0, 0.5, 0.5])
        ffreq[k] = (c / c.sum())
    fcrash_p = (fcrash[0] + 0.5) / (fcrash[1] + 1.0)
    # ---- who qualifies
    qual = sorted(b for b, c in hall.items() if c >= MIN_HANDS and b not in OUR_IDS)
    prof_freq = {}
    for b in qual:
        prof_freq[b] = {}
        for k in keys:
            kind, nat = GB.key_kind(k)
            cnt = freq[b][k] if b in freq and k in freq[b] else np.zeros(3)
            prof_freq[b][k] = shrink(cnt, ffreq[k], nat)
    # ---- replay fit of beta, tau
    fit = replay_fit(matches, tapes, prof_freq, exclude, args.workers)
    fld_ll = sum((fit[b][0] for b in fit if b in prof_freq), np.zeros(len(GRID)))
    fld_n = sum(fit[b][1] for b in fit if b in prof_freq)
    fi = int(np.argmax(fld_ll))
    field_beta, field_tau = GRID[fi]
    per_dec = fld_ll / max(fld_n, 1)
    # ---- profiles
    def size_block(cn_by_fam):
        out = {}
        for fam in SZ_FAMS:
            cn = cn_by_fam.get(fam, Counter())
            out[fam] = {"n": int(sum(cn.values())), "vals": {k: int(v) for k, v in sorted(cn.items())}}
        return out
    field = {"bot_id": "field", "version": 1, "tag": args.tag, "freq": {k: ffreq[k].tolist() for k in keys},
             "beta": field_beta, "tau": field_tau, "crash": [fcrash_p, int(fcrash[1])], "sizes": size_block(fsizes),
             "fit_matches": sum(1 for m in matches if m["split"] == "fit" and m["match_id"] not in exclude),
             "fit_hands": int(sum(hfit[b] for b in hfit if b not in OUR_IDS) / 5.0)}
    os.makedirs(args.out_dir, exist_ok=True)
    assert os.path.dirname(os.path.abspath(args.out_dir)) == GHOSTS, "out-dir must be a direct child of pool/virtual/ghosts"
    bots_dir = os.path.join(GHOSTS, "bots" if args.tag == "main" else "bots_" + args.tag)
    prof_name = os.path.basename(os.path.abspath(args.out_dir))
    os.makedirs(bots_dir, exist_ok=True)
    json.dump(field, open(os.path.join(args.out_dir, "field.json"), "w"))
    index = []
    sel_rows = []
    for b in qual:
        ll, n, na = fit.get(b, (np.zeros(len(GRID)), 0, 0))
        n_sd = int(sdfit.get(b, 0))
        if n_sd >= MIN_SHOWDOWN:
            score = np.asarray(ll) + PRIOR_DEC * per_dec
            gi = int(np.argmax(score))
            beta, tau = GRID[gi]
            src = "own"
        else:
            gi, beta, tau, src = fi, field_beta, field_tau, "field"
        crash_n = int(crash[b][1]) if b in crash else 0
        crash_f = ((crash[b][0] if b in crash else 0) + PRIOR_W * fcrash_p) / (crash_n + PRIOR_W)
        d = {"bot_id": b, "names": names.get(b, []), "version": 1, "tag": args.tag,
             "hands_all": int(hall[b]), "hands_fit": int(hfit.get(b, 0)), "showdowns_fit": n_sd,
             "freq": prof_freq[b], "n": {k: int(freq[b][k].sum()) if b in freq and k in freq[b] else 0 for k in keys},
             "crash": [crash_f, crash_n], "sizes": size_block(sizes.get(b, {})),
             "beta": beta, "beta_src": src, "tau": tau, "tau_src": src, "beta_tau_decisions": int(n),
             "group": "fit" if hfit.get(b, 0) >= MIN_HANDS else "test"}
        json.dump(d, open(os.path.join(args.out_dir, b + ".json"), "w"))
        sd = os.path.join(bots_dir, short(b))
        os.makedirs(sd, exist_ok=True)
        open(os.path.join(sd, "bot.py"), "w").write(STUB % {"pid": b, "prof": prof_name})
        index.append({"bot_id": b, "dir": os.path.relpath(sd, S2), "names": names.get(b, []), "hands_all": int(hall[b]),
                      "hands_fit": int(hfit.get(b, 0)), "showdowns_fit": n_sd, "beta": beta, "tau": tau, "beta_src": src,
                      "group": d["group"]})
        sel_rows.append({"bot_id": b, "ll": list(map(float, ll)), "n_dec": int(n), "n_aggr": int(na), "n_showdown_hands": n_sd})
    fd = os.path.join(bots_dir, "field_avg")
    os.makedirs(fd, exist_ok=True)
    open(os.path.join(fd, "bot.py"), "w").write(STUB.replace("%(pid)s.json", "field.json") % {"pid": "field-average", "prof": prof_name})
    json.dump(index, open(os.path.join(args.out_dir, "index.json"), "w"), indent=1)
    seats_all = sum(1 for m in matches for b in m["ids"])
    seats_cov = sum(1 for m in matches for b in m["ids"] if b in set(qual))  # (all 110 matches, whatever was excluded from the fit)
    fitq = [r for r in index if r["group"] == "fit"]
    summary = {"tag": args.tag, "n_qualify": len(qual), "n_fit_ghosts": len(fitq), "n_test_ghosts": len(qual) - len(fitq),
               "seats_all": seats_all, "seats_covered": seats_cov, "field_beta": field_beta, "field_tau": field_tau,
               "own_fit": sum(1 for r in index if r["beta_src"] == "own"), "grid": GRID, "field_ll": list(map(float, fld_ll)),
               "field_decisions": int(fld_n), "fit_matches": field["fit_matches"], "excluded_matches": len(exclude),
               "per_bot": sel_rows, "seconds": round(time.time() - t0, 1)}
    json.dump(summary, open(os.path.join(OUT, "profile_fit%s.json" % ("_" + args.tag if args.tag != "main" else "")), "w"))
    print({k: v for k, v in summary.items() if k not in ("per_bot", "grid", "field_ll")})


STUB = '''"""Ghost of real bot %(pid)s (profile in ../../%(prof)s). Generated by tools/ghostfield/build_profiles.py."""
import os, sys
_G = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
if _G not in sys.path:
    sys.path.insert(0, _G)
from ghost_bot import make_decide
_decide = make_decide(os.path.join(_G, "%(prof)s", "%(pid)s.json"))


def decide(game_state):
    return _decide(game_state)
'''


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--exclude-matches", default=None, help="JSON list of match ids left out of the fit (sensitivity run)")
    ap.add_argument("--out-dir", default=PROFILES)
    ap.add_argument("--tag", default="main")
    ap.add_argument("--workers", type=int, default=24)
    build(ap.parse_args())
