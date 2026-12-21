#!/usr/bin/env python3
"""Decision value of the predictors in big blinds (fold equity only; a called bluff loses the whole bet).
Same FIT/TEST split and replay as evaluate.py; nothing refitted; one process.
Situations (every real TEST opportunity where the opponent really faced the spot):
  steal   a first-in raise from late position (<=3 behind, no limpers). Opponents = players behind; P(all fold) =
          product of their predicted fold probabilities in key pf_vs_raise_{bl|nb}_late|regime. Win 1.5bb, risk 2.5bb.
          Real outcome: nobody behind called or raised. (The real open size is not 2.5bb in every hand.)
  rr      the opener (one raise) faces one re-raise (real obs, key pf_own_vs_rr1). Our bluff: re-raise to 3S;
          win S+1.5bb, risk 3S, S = the opener's real raise-to.
  flop    heads-up pot, the last preflop raiser bets the flop with a bet of 0.4-0.8 pot (real bet; key fb_flop_p1|hu);
          opponent = the caller. Win the pot, risk 0.6 pot (our standard bet).
Rule: bluff iff predicted fold prob > break-even (+shift). ORACLE uses the opponent's fold frequency over the whole
TEST match in that key (includes the instance itself: a ceiling); population mean if never observed.
Usage: decision_value.py [--kappa 1.0]   writes results/oppmodel/decision_value.json
"""
import argparse, json, math, os, sys
from collections import defaultdict
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *   # noqa
from s9.obs import regime
from evaluate import make_models

SITS = ("steal", "rr", "flop")
PREDS = ["B0", "B1", "B2", "M", "MT", "ORACLE"]
BB = 100.0


def is_raise(a):
    return a["action"] == "raise" or (a["action"] == "all_in" and a["put_in"] > a["to_call"])


def scan(h):
    """-> list of opportunity dicts for one abstract hand record."""
    out = []
    n = len(h["players"])
    reg = regime(n)
    order = h["preflop_order"]
    pos = {b: i for i, b in enumerate(order)}
    blinds_in = dict(h["blinds"])
    sb, bb = h["sb"], h["bb"]
    acts = h["actions"]
    pre = [a for a in acts if a["street"] == 0]
    folded = set()
    street_in = dict(blinds_in)
    n_raises = n_limps = 0
    opener, open_to, opener_raises, rr_done = None, 0, 0, False
    last_raiser = None
    for i, a in enumerate(pre):
        b = a["bot_id"]
        if a["action"] == "check" and a["to_call"] > 0:
            continue
        if is_raise(a):
            rt = street_in.get(b, 0) + a["put_in"]
            if n_raises == 0 and n_limps == 0 and a["to_call"] > 0:
                behind = len(order) - 1 - pos[b]
                if 1 <= behind <= 3:
                    later = order[pos[b] + 1:]
                    allfold = all(x["action"] == "fold" for x in pre[i + 1:])
                    acted = []
                    for x in pre[i + 1:]:
                        acted.append((x["bot_id"], x["action"] == "fold"))
                        if x["action"] != "fold":
                            break
                    out.append({"sit": "steal", "bots": later, "keys": ["pf_vs_raise_%s_late|%s" % ("bl" if p in (sb, bb) else "nb", reg) for p in later],
                                "fold": allfold, "acted": acted, "hero": b, "win": 1.5, "lose": 2.5, "be": 2.5 / 4.0})
            if n_raises == 0:
                opener, open_to = b, rt
            if b == opener:
                opener_raises += 1
            n_raises += 1
            last_raiser = b
            street_in[b] = rt
        else:
            if a["action"] == "call" and n_raises == 0 and a["to_call"] > 0:
                n_limps += 1
            street_in[b] = street_in.get(b, 0) + a["put_in"]
            if a["action"] == "fold":
                folded.add(b)
        if b == opener and n_raises == 2 and opener_raises == 1 and not is_raise(a) and not rr_done and i > 0 and pre[i]["bot_id"] == opener:
            pass
    # re-raise opportunity: the opener's first action after exactly one re-raise
    n_r, opener, op_r, seen_rr = 0, None, 0, False
    for a in pre:
        b = a["bot_id"]
        if a["action"] == "check" and a["to_call"] > 0:
            continue
        if b == opener and n_r == 2 and op_r == 1 and not seen_rr:
            seen_rr = True
            S = open_to / BB
            out.append({"sit": "rr", "bots": [b], "keys": ["pf_own_vs_rr1|" + reg], "fold": a["action"] == "fold", "acted": [(b, a["action"] == "fold")], "hero": last_raiser,
                        "win": S + 1.5, "lose": 3 * S, "be": 3 * S / (4 * S + 1.5)})
        if is_raise(a):
            if n_r == 0:
                opener = b
            if b == opener:
                op_r += 1
            n_r += 1
    # flop: heads-up pot, preflop aggressor bets 0.4-0.8 pot
    fl = [a for a in acts if a["street"] == 1]
    if last_raiser is not None and fl:
        alive = [p for p in h["players"] if not any(x["bot_id"] == p and x["action"] == "fold" for x in pre)]
        if len(alive) == 2:
            for j, a in enumerate(fl):
                if is_raise(a):
                    if a["bot_id"] == last_raiser and j + 1 < len(fl):
                        c = fl[j + 1]
                        if c["bot_id"] != a["bot_id"] and c["to_call"] > 0 and not (c["action"] == "check"):
                            pot0 = c["pot_before"] - c["to_call"]
                            r = c["to_call"] / float(pot0) if pot0 > 0 else 9.9
                            if 0.4 <= r < 0.8:
                                out.append({"sit": "flop", "bots": [c["bot_id"]], "keys": ["fb_flop_p1|hu"], "fold": c["action"] == "fold", "acted": [(c["bot_id"], c["action"] == "fold")], "hero": a["bot_id"],
                                            "win": pot0 / BB, "lose": 0.6 * pot0 / BB, "be": 0.6 / 1.6})
                    break
    return out


def match_freq(m, kset):
    c = defaultdict(lambda: [0, 0])
    from s9.obs import observe_hand
    for h in m["hands"]:
        for b, k, o in observe_hand(h):
            if k in kset:
                c[(b, k)][0] += int(o == 0)
                c[(b, k)][1] += 1
    return c


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kappa", type=float, default=1.0)
    a = ap.parse_args()
    spec = json.load(open(os.path.join(S2, "s9data", "types_v0.json")))
    real = load_real()
    fit, test = split_real(real)
    fit_bots = {b for m in fit for h in m["hands"] for b in h["players"]}
    kidx = set(spec["keys"])
    kfold = {"pf_vs_raise", "pf_own_vs_rr1", "fb_flop_p1"}
    keys_used = {k for k in spec["keys"] if k.split("|")[0].startswith(("pf_vs_raise", "pf_own_vs_rr1")) or k == "fb_flop_p1|hu"}
    rows = []
    skipped = 0
    nhands = np.zeros(len(test))
    for mi, m in enumerate(test):
        freq = match_freq(m, keys_used)
        models = make_models(spec, a.kappa, 1.0)
        seen = defaultdict(int)
        nhands[mi] = len(m["hands"])
        for h in m["hands"]:
            for md in models.values():
                md.set_table(h["players"])
            for o in scan(h):
                if any(k not in kidx for k in o["keys"]):
                    skipped += 1
                    continue
                r = {"match": mi, "sit": o["sit"], "fold": o["fold"], "win": o["win"], "lose": o["lose"], "be": o["be"],
                     "seen": min(seen[b] for b in o["bots"]), "never": any(b not in fit_bots for b in o["bots"])}
                for name, md in models.items():
                    p = 1.0
                    for b, k in zip(o["bots"], o["keys"]):
                        p *= float(md.predict(b, k)[0])
                    r[name] = p
                po = 1.0
                for b, k in zip(o["bots"], o["keys"]):
                    f, n_ = freq.get((b, k), (0, 0))
                    po *= (f / n_) if n_ else spec["pop"][k]["mean"][0]
                r["ORACLE"] = po
                rows.append(r)
            for md in models.values():
                from s9.obs import observe_hand
                for bot, key, oc in observe_hand(h):
                    md.observe(bot, key, oc)
                md.end_hand(h["players"])
            for b in h["players"]:
                seen[b] += 1
    print("opportunities", len(rows), "skipped (key missing)", skipped, "TEST hands", int(nhands.sum()))
    nm = len(test)
    sit = np.array([r["sit"] for r in rows]); mt = np.array([r["match"] for r in rows])
    fold = np.array([r["fold"] for r in rows]); win = np.array([r["win"] for r in rows]); lose = np.array([r["lose"] for r in rows])
    be = np.array([r["be"] for r in rows]); seen = np.array([r["seen"] for r in rows]); never = np.array([r["never"] for r in rows])
    pv = {p: np.array([r[p] for r in rows]) for p in PREDS}
    val_if = np.where(fold, win, -lose)

    def values(shift=0.0):
        v = {"ALWAYS": val_if.copy(), "NEVER": np.zeros(len(rows))}
        bl = {}
        for p in PREDS:
            bl[p] = pv[p] > (be + shift)
            v[p] = np.where(bl[p], val_if, 0.0)
        return v, bl
    V, BL = values(0.0)
    rnd = np.random.RandomState(7)
    idx = rnd.randint(0, nm, (2000, nm))
    H = nhands[idx].sum(1)

    def agg(mask, vec, per="hand"):
        s = np.bincount(mt[mask], weights=vec[mask], minlength=nm)
        c = np.bincount(mt[mask], minlength=nm).astype(float)
        if per == "hand":
            pt = s.sum() / nhands.sum() * 100
            bs = s[idx].sum(1) / H * 100
        else:
            pt = s.sum() / max(c.sum(), 1)
            bs = s[idx].sum(1) / np.maximum(c[idx].sum(1), 1)
        return pt, bs

    def ci(x):
        return "%.2f [%.2f, %.2f]" % (x[0], np.percentile(x[1], 2.5), np.percentile(x[1], 97.5))
    res = {"n_opps": {s: int((sit == s).sum()) for s in SITS}, "skipped": skipped, "test_hands": int(nhands.sum()), "tables": {}}
    names = ["ALWAYS", "NEVER", "B0", "B1", "B2", "M", "MT", "ORACLE"]

    def table(mask, label):
        t = {}
        for n_ in names:
            t[n_] = {"per100": ci(agg(mask, V[n_])), "per_opp": ci(agg(mask, V[n_], "opp"))}
        for lab, (x, y) in {"M-B2": ("M", "B2"), "B2-B0": ("B2", "B0"), "ORACLE-M": ("ORACLE", "M"), "MT-B2": ("MT", "B2")}.items():
            d = agg(mask, V[x] - V[y]); do = agg(mask, V[x] - V[y], "opp")
            t[lab] = {"per100": ci(d), "per_opp": ci(do)}
        t["n"] = int(mask.sum())
        t["capture"] = {p: float((agg(mask, V[p])[0] - agg(mask, V["ALWAYS"])[0]) / max(agg(mask, V["ORACLE"])[0] - agg(mask, V["ALWAYS"])[0], 1e-9)) for p in ("B0", "B1", "B2", "M", "MT")}
        t["bluff_rate"] = {p: float(BL[p][mask].mean()) if mask.sum() else 0 for p in PREDS}
        t["fold_when_bluff"] = {p: float(fold[mask & BL[p]].mean()) if (mask & BL[p]).sum() else None for p in PREDS}
        t["fold_rate_all"] = float(fold[mask].mean()) if mask.sum() else None
        res["tables"][label] = t
        return t
    allm = np.ones(len(rows), bool)
    for s in SITS:
        table(sit == s, s)
    table(allm, "overall")
    for s in SITS + ("overall",):
        mk = allm if s == "overall" else sit == s
        table(mk & (seen < 25), s + "|seen0-25"); table(mk & (seen >= 25) & (seen < 100), s + "|seen25-100"); table(mk & (seen >= 100), s + "|seen>100")
        table(mk & never, s + "|never_in_FIT")
    sens = {}
    for sh in (-0.05, 0.0, 0.05):
        Vs, _ = values(sh)
        sens[str(sh)] = {n_: ci(agg(allm, Vs[n_])) for n_ in ["ALWAYS", "B0", "B2", "M", "MT", "ORACLE"]}
    res["sensitivity_overall_per100"] = sens
    json.dump(res, open(os.path.join(RES, "decision_value.json"), "w"), indent=1)
    for lab in list(SITS) + ["overall"]:
        t = res["tables"][lab]
        print("\n==", lab, "n=", t["n"])
        for n_ in names + ["M-B2", "B2-B0", "ORACLE-M", "MT-B2"]:
            print("  %-9s per100 %-24s per_opp %s" % (n_, t[n_]["per100"], t[n_]["per_opp"]))
        print("  capture", {k: round(v, 2) for k, v in t["capture"].items()})
        print("  bluff rate", {k: round(v, 2) for k, v in t["bluff_rate"].items()}, "fold|bluff", {k: (None if v is None else round(v, 2)) for k, v in t["fold_when_bluff"].items()}, "fold all", round(t["fold_rate_all"], 3))
    print("\nsensitivity", json.dumps(sens, indent=1))


if __name__ == "__main__":
    main()
