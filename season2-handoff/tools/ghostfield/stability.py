"""Scouting rehearsal, Part 0 and Part 1: do habits carry over from an earlier to a later part of the season-1 logs?
  .venv/bin/python -m tools.ghostfield.stability      -> results/experiments/scouting/stability.json (+ stdout)   (1 process, analysis only)
Data: the 110 real matches the ghosts were fitted on (tools.ghostfield.common.load_tapes, FIT and TEST both: the fit here is of habits, not of a ghost).
Fitting tool: tools.ghostfield.build_profiles.count_all (counts per bot and key) and .shrink (prior weight 5 to the field), unchanged; the field frequencies are
built exactly as in build_profiles.build, from all 110 matches except our two bots.  A side's profile = shrink(counts of the side's hands).
Sides: stages overlap on only a handful of bots (Part 0), so the main split is TIME WITHIN EACH BOT: its matches in order of completed_at (ties: match id), cut where the
cumulative hands are nearest half, both sides >= 300 hands.  A second table uses the stage split (Q1 internal tournaments | Day 1 + Qualifier II).
Measures (from the decision keys of s9.obs, aggregated over the key's regimes with fixed weights = field decision counts per key):
  open        raise share of pf_first_b*          (first in, share of hands opened)
  fold_rr     fold share of pf_own_vs_rr1         (own raise re-raised)
  rr_vs_open  raise share of pf_vs_raise_*        (facing one open)
  fold_multi  fold share of pf_vs_multi_notown    (facing a raise and re-raise, not own; there is no separate 're-raise-back' key: pf_own_vs_rr2 is merged into rr1, s9/obs.py:81)
  fold_steal  fold share of pf_vs_raise_bl_late   (blind facing a late-position open)
Noise floor: per bot, from its larger side draw two DISJOINT random subsets of hands with the sizes (n_early, n_late) x t, t = min(1, N_side/(n_early+n_late)); 100 draws.
Rule for 'changed' (fixed before computing): d = Euclidean distance between the bot's early and late 5-measure vectors, each measure divided by its across-bot sd;
the bot is flagged if d exceeds the 95th percentile of the d values of its own 100 noise draws."""
import json, glob, os, sys
from collections import defaultdict
import numpy as np
S2 = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, S2)
from tools.ghostfield.common import load_tapes, match_files, OUR_IDS, OUT                 # noqa: E402
from tools.ghostfield.build_profiles import count_all, shrink, GB                          # noqa: E402

R = 100
MIN_SIDE = 300
MEAS = [("open", "pf_first_b", 2), ("fold_rr", "pf_own_vs_rr1", 0), ("rr_vs_open", "pf_vs_raise_", 2), ("fold_multi", "pf_vs_multi_notown", 0), ("fold_steal", "pf_vs_raise_bl_late", 0)]
rng = np.random.default_rng(20261216)


def stage(t):
    return "Q1" if t.startswith("INTERNAL") else ("Day1" if "Day 1" in t else "Q2")


def main():
    matches, tapes = load_tapes()
    files = match_files()
    meta = {}
    for mid, p in files.items():
        d = json.load(open(p))
        meta[mid] = (d["tournament"], d.get("completed_at") or "")
    # ---------------- Part 0: inventory
    inv = {}
    hb = defaultdict(lambda: defaultdict(int))
    for m in matches:
        s = stage(meta[m["match_id"]][0])
        x = inv.setdefault(s, {"matches": 0, "hands": 0, "fit": 0, "test": 0, "tournaments": set(), "first": "9", "last": ""})
        x["matches"] += 1; x[m["split"]] += 1; x["tournaments"].add(meta[m["match_id"]][0])
        x["first"] = min(x["first"], meta[m["match_id"]][1]); x["last"] = max(x["last"], meta[m["match_id"]][1])
        for h in m["hands"]:
            x["hands"] += 1
            for b in h["rec"]["players"]:
                hb[s][b] += 1
    for s, x in inv.items():
        x["bots"] = len(hb[s]); x["bots_ge300"] = sum(1 for b, c in hb[s].items() if c >= 300 and b not in OUR_IDS)
        x["tournaments"] = len(x["tournaments"])
    ge = {s: {b for b, c in hb[s].items() if c >= 300 and b not in OUR_IDS} for s in hb}
    overlap = {"%s&%s" % (a, b): len(ge[a] & ge[b]) for a in ge for b in ge if a < b}
    overlap["Q1&(Q2|Day1)"] = len(ge["Q1"] & (ge["Q2"] | ge["Day1"]))
    # ---------------- field and per-hand count rows
    allfit = [dict(m, split="fit") for m in matches]
    freq, crash, sizes, hands_all, sd = count_all(allfit, tapes, "fit", set())
    fkey = defaultdict(lambda: np.zeros(3))
    for b in freq:
        if b in OUR_IDS:
            continue
        for k, c in freq[b].items():
            fkey[k] += c
    keys = sorted(fkey)
    kidx = {k: i for i, k in enumerate(keys)}
    nat = {k: GB.key_kind(k)[1] for k in keys}
    ffreq = {}
    for k in keys:
        kind, n = GB.key_kind(k)
        c = fkey[k][:n] + (np.array([0.0, 0.5, 0.5]) if (kind == "cb" and n == 3) else 0.5)
        ffreq[k] = c / c.sum()
    wk = np.array([fkey[k].sum() for k in keys])
    K = len(keys)
    rows = defaultdict(list)       # bot -> list of (match order index, array K*3)
    for mi, (m, tp) in enumerate(zip(matches, tapes)):
        for h, t in zip(m["hands"], tp):
            per = {b: np.zeros((K, 3), np.float32) for b in h["rec"]["players"]}
            for e in t["tape"]:
                if e["key"] is not None and e["bot"] in per:
                    per[e["bot"]][kidx[e["key"]], e["o"]] += 1
            for b, a in per.items():
                rows[b].append((mi, a))
    bots = [b for b in rows if b not in OUR_IDS]
    # validation against the unchanged tool: all-hands counts
    for b in bots[:20]:
        tot = sum(a for _, a in rows[b])
        ref = np.array([freq[b][k] if (b in freq and k in freq[b]) else np.zeros(3) for k in keys])
        assert np.allclose(tot, ref), b
    msel = {k: [i for i, k_ in enumerate(keys) if k_.split("|")[0].startswith(p) and (p != "pf_first_b" or k_.startswith("pf_first_b"))] for _, p, _ in MEAS for k in [p]}

    def profile(cnt):
        return np.array([shrink(cnt[i], ffreq[k], nat[k]) + [0.0] * (3 - nat[k]) for i, k in enumerate(keys)])

    def measures(cnt):
        P = profile(cnt)
        out = []
        for _, p, j in MEAS:
            ix = msel[p]
            out.append(float((wk[ix] * P[ix, j]).sum() / wk[ix].sum()))
        return np.array(out), P

    def l1(P, Q):
        return float((wk * np.abs(P - Q).sum(1)).sum() / wk.sum())

    # ---------------- sides
    def sides_time(b):
        r = rows[b]
        order = sorted(range(len(r)), key=lambda i: (meta[matches[r[i][0]]["match_id"]][1], matches[r[i][0]]["match_id"], i))
        mids = []
        for i in order:
            if not mids or mids[-1] != r[i][0]:
                mids.append(r[i][0])
        per_m = defaultdict(list)
        for i, (mi, a) in enumerate(r):
            per_m[mi].append(i)
        N = len(r); best = None; cum = 0
        for mi in mids[:-1]:
            cum += len(per_m[mi])
            if cum >= MIN_SIDE and N - cum >= MIN_SIDE and (best is None or abs(cum - N / 2) < abs(best[0] - N / 2)):
                best = (cum, set(mids[:mids.index(mi) + 1]))
        if best is None:
            return None
        e = [i for mi in best[1] for i in per_m[mi]]
        l = [i for i in range(N) if r[i][0] not in best[1]]
        return e, l

    def sides_stage(b):
        r = rows[b]
        e = [i for i, (mi, a) in enumerate(r) if stage(meta[matches[mi]["match_id"]][0]) == "Q1"]
        l = [i for i, (mi, a) in enumerate(r) if stage(meta[matches[mi]["match_id"]][0]) != "Q1"]
        return (e, l) if len(e) >= MIN_SIDE and len(l) >= MIN_SIDE else None

    def analyse(side_fn, label):
        S = {}
        for b in bots:
            s = side_fn(b)
            if s:
                S[b] = s
        ids = sorted(S)
        n = len(ids)
        if n < 3:
            return {"label": label, "n_bots": n}
        arr = {b: np.array([a for _, a in rows[b]]) for b in ids}
        E, L, PE, PL = {}, {}, {}, {}
        for b in ids:
            E[b], PE[b] = measures(arr[b][S[b][0]].sum(0))
            L[b], PL[b] = measures(arr[b][S[b][1]].sum(0))
        Em = np.array([E[b] for b in ids]); Lm = np.array([L[b] for b in ids])
        sdv = np.concatenate([Em, Lm]).std(0)
        sdv[sdv == 0] = 1.0
        cor = [float(np.corrcoef(Em[:, j], Lm[:, j])[0, 1]) for j in range(len(MEAS))]
        mad = [float(np.abs(Em[:, j] - Lm[:, j]).mean()) for j in range(len(MEAS))]
        d_real = np.sqrt((((Em - Lm) / sdv) ** 2).sum(1))
        # noise draws
        nz_cor = np.zeros((R, len(MEAS))); nz_mad = np.zeros((R, len(MEAS))); nz_d = np.zeros((R, n))
        nzE = np.zeros((R, n, len(MEAS))); nzL = np.zeros((R, n, len(MEAS)))
        nzPE = np.zeros((R, n, K, 3)); nzPL = np.zeros((R, n, K, 3))
        tfull = 0
        for r in range(R):
            for bi, b in enumerate(ids):
                e, l = S[b]
                big = e if len(e) >= len(l) else l
                t = min(1.0, len(big) / float(len(e) + len(l)))
                a_n, b_n = int(len(e) * t), int(len(l) * t)
                perm = rng.permutation(len(big))
                ia = [big[i] for i in perm[:a_n]]; ib = [big[i] for i in perm[a_n:a_n + b_n]]
                nzE[r, bi], nzPE[r, bi] = measures(arr[b][ia].sum(0)); nzL[r, bi], nzPL[r, bi] = measures(arr[b][ib].sum(0))
                if r == 0:
                    tfull += t >= 1.0
        for r in range(R):
            for j in range(len(MEAS)):
                nz_cor[r, j] = np.corrcoef(nzE[r, :, j], nzL[r, :, j])[0, 1]
                nz_mad[r, j] = np.abs(nzE[r, :, j] - nzL[r, :, j]).mean()
            nz_d[r] = np.sqrt((((nzE[r] - nzL[r]) / sdv) ** 2).sum(1))
        # identification (5-measure standardised distance and full-profile L1)
        def ident(Ev, Lv):
            D = np.sqrt((((Lv[:, None, :] - Ev[None, :, :]) / sdv) ** 2).sum(2))        # [late i, early j]
            rank = (D < D.diagonal()[:, None]).sum(1)                                  # 0 = own early profile is the nearest
            popm = Ev.mean(0)
            dm = np.sqrt((((Lv - popm) / sdv) ** 2).sum(1))
            return float((rank == 0).mean()), float((rank < 5).mean()), float((D.diagonal() < dm).mean())
        idr = ident(Em, Lm)
        idn = np.mean([ident(nzE[r], nzL[r]) for r in range(R)], axis=0)
        PEm = [PE[b] for b in ids]; PLm = [PL[b] for b in ids]
        DL = np.array([[l1(PLm[i], PEm[j]) for j in range(n)] for i in range(n)])
        rkL = (DL < DL.diagonal()[:, None]).sum(1)
        meanE = sum(PEm) / n
        full = {"first": float((rkL == 0).mean()), "top5": float((rkL < 5).mean()),
                "closer_than_pop_mean": float(np.mean([DL[i, i] < l1(PLm[i], meanE) for i in range(n)]))}
        wn = wk / wk.sum()
        def full_rank(PEs, PLs):
            D = (np.abs(PLs[:, None] - PEs[None, :]).sum(3) * wn).sum(2)             # [late i, early j]
            return (D < D.diagonal()[:, None]).sum(1)
        fn = [full_rank(nzPE[r], nzPL[r]) for r in range(R)]
        full["noise_first"] = float(np.mean([(x == 0).mean() for x in fn])); full["noise_top5"] = float(np.mean([(x < 5).mean() for x in fn]))
        thr = np.percentile(nz_d, 95, axis=0)
        flag = d_real > thr
        thr99 = np.percentile(nz_d, 99, axis=0)
        out = {"label": label, "n_bots": n, "hands_early_mean": float(np.mean([len(S[b][0]) for b in ids])), "hands_late_mean": float(np.mean([len(S[b][1]) for b in ids])),
               "noise_full_hand_share": tfull / n,
               "measures": {MEAS[j][0]: {"corr": cor[j], "mad": mad[j], "noise_corr": float(nz_cor[:, j].mean()), "noise_corr_5_95": [float(np.percentile(nz_cor[:, j], 5)), float(np.percentile(nz_cor[:, j], 95))],
                                         "noise_mad": float(nz_mad[:, j].mean()), "early_mean": float(Em[:, j].mean()), "late_mean": float(Lm[:, j].mean()), "sd_across_bots": float(sdv[j])}
                            for j in range(len(MEAS))},
               "ident_5measure": {"first": idr[0], "top5": idr[1], "closer_than_pop_mean": idr[2], "noise_first": float(idn[0]), "noise_top5": float(idn[1]), "noise_closer": float(idn[2])},
               "ident_fullprofile": full,
               "changed_95": int(flag.sum()), "changed_99": int((d_real > thr99).sum()), "expected_by_chance_95": 0.05 * n,
               "d_real_median": float(np.median(d_real)), "noise_d_median": float(np.median(nz_d)),
               "changed_bots": [ids[i] for i in np.where(flag)[0]]}
        return out

    res = {"inventory": inv, "overlap_ge300_both": overlap}
    res["time_split"] = analyse(sides_time, "time split within each bot")
    res["stage_split"] = analyse(sides_stage, "Q1 internal vs Day 1 + Qualifier II")
    json.dump(res, open(os.path.join(OUT, "..", "scouting", "stability.json"), "w"), indent=1, default=lambda o: sorted(o) if isinstance(o, set) else str(o))
    print(json.dumps({k: v for k, v in res.items() if k != "time_split" and k != "stage_split"}, indent=1, default=str))
    for k in ("time_split", "stage_split"):
        r = res[k]
        print(k, r["n_bots"])
        if r["n_bots"] >= 3:
            for m, v in r["measures"].items():
                print("  %-11s corr %.2f (noise %.2f [%.2f,%.2f])  mad %.3f (noise %.3f)  mean %.3f->%.3f" % (m, v["corr"], v["noise_corr"], *v["noise_corr_5_95"], v["mad"], v["noise_mad"], v["early_mean"], v["late_mean"]))
            print("  ident 5m", r["ident_5measure"]); print("  ident full", r["ident_fullprofile"])
            print("  changed 95%%: %d / %d (chance %.1f); 99%%: %d; median d %.2f vs noise %.2f" % (r["changed_95"], r["n_bots"], r["expected_by_chance_95"], r["changed_99"], r["d_real_median"], r["noise_d_median"]))


if __name__ == "__main__":
    main()
