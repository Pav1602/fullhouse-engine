"""Phase decomposition of hero results by number of players still in the match.

Read-only on results/runs/*/matches.jsonl. Writes results/experiments/phases/{phases.json,phases.md}.
Run:  .venv/bin/python tools/bench_analysis/phases.py
Only develop_* tables and reference_bots are read (table index -> name by the tables.json used by the runs).
"""
import itertools
import json
import os
import sys

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RUNS = os.path.join(ROOT, "results", "runs")
OUT = os.path.join(ROOT, "results", "experiments", "phases")
DEV = ["develop_one_neutral", "develop_one_tight", "develop_one_loose",
       "develop_one_aggressive", "develop_mixed"]
NAMES6 = DEV + ["reference_bots"]      # atlas runs: index 5 = reference_bots
NAMES5 = DEV                            # develop-only runs
NAMES_REF = ["reference_bots"]          # reference-only runs
START = 10000
PH = [6, 5, 4, 3, 2]
WIN = [(0, 100), (100, 200), (200, 400)]
# arm -> (list of (run, names)) for the arm A records, and same for its base (arm B) records
ARMS = {
    "P1": dict(a=[("probe_P1", NAMES5, "A"), ("probe_R1", NAMES_REF, "A")],
               b=[("probe_P1", NAMES5, "B"), ("probe_R1", NAMES_REF, "B")]),
    "steal": dict(a=[("atlas_steal", NAMES6, "A")], b=[("atlas_base", NAMES6, "B")]),
    "atlas_all": dict(a=[("atlas_all", NAMES6, "A")], b=[("atlas_base", NAMES6, "B")]),
    "ev11": dict(a=[("ev11_T1", NAMES5, "A"), ("ev11_T2", NAMES_REF, "A")],
                 b=[("ev11_T1", NAMES5, "B"), ("ev11_T2", NAMES_REF, "B")]),
}
BASE_RUNS = [("probe_P1", NAMES5, "B"), ("probe_R1", NAMES_REF, "B"), ("atlas_base", NAMES6, "B"),
             ("ev11_T1", NAMES5, "B"), ("ev11_T2", NAMES_REF, "B")]


def load(run, names, arm):
    out = {}
    with open(os.path.join(RUNS, run, "matches.jsonl")) as f:
        for line in f:
            d = json.loads(line)
            t = d["spec"]["tag"]
            if t["arm"] != arm or d["status"] != "ok" or d["spec"]["hands"] != 400:
                continue
            name = names[t["table"]]
            if not (name.startswith("develop_") or name == "reference_bots"):
                continue
            ids = d["spec"]["ids"]
            hero = t["hero"]
            lineup = tuple("HERO" if i == hero else i for i in ids)
            key = (name, t["seed"], t["rot"])
            out[key] = dict(rec=d, hero=hero, lineup=lineup)
    return out


def stats(m):
    """Per-match sufficient statistics from the hero's view; vector layout in VEC."""
    d, hero = m["rec"], m["hero"]
    ids = d["spec"]["ids"]
    nets = np.array([d["per_hand_net"][i] for i in ids], dtype=np.int64)
    n = nets.shape[1]
    stack = START + np.concatenate([np.zeros((len(ids), 1), np.int64), np.cumsum(nets, 1)[:, :-1]], 1)
    alive = stack > 0
    nal = alive.sum(0)
    h = ids.index(hero)
    ha = alive[h]
    hn = nets[h]
    v = {}
    v["N"] = 1.0
    for k in PH:
        sel = ha & (nal == k)
        v[f"occ{k}"] = 1.0 if (nal == k).any() else 0.0
        if sel.any():
            first = int(np.argmax(sel))
            v[f"arr{k}"] = 1.0
            v[f"stk{k}"] = float(stack[h, first])
        else:
            v[f"arr{k}"] = 0.0
            v[f"stk{k}"] = 0.0
        v[f"hands{k}"] = float(sel.sum())
        v[f"net{k}"] = float(hn[sel].sum())
    for k in PH:
        v[f"fire{k}"] = 0.0
    for r in d.get("probe") or []:
        hn_ = r.get("hand_num")
        if hn_ is not None and 0 <= hn_ < n and ha[hn_]:
            v[f"fire{int(nal[hn_])}"] += 1.0
    idx = np.arange(n)
    for j, (lo, hi) in enumerate(WIN):
        sel = ha & (idx >= lo) & (idx < hi)
        v[f"whands{j}"] = float(sel.sum())
        v[f"wnet{j}"] = float(hn[sel].sum())
    opp = [i for i in range(len(ids)) if i != h]
    for cut in (100, 200):
        # opponents with zero stack at start of hand index `cut`; if match ended earlier use final state
        if n > cut:
            v[f"ko{cut}"] = float((~alive[opp, cut]).sum())
        else:
            v[f"ko{cut}"] = float(sum(d["final_stacks"][ids[i]] == 0 for i in opp))
    fin = d["final_stacks"][hero]
    v["huall"] = 1.0 if (v["arr2"] and fin == 6 * START) else 0.0
    v["all"] = 1.0 if fin == 6 * START else 0.0
    v["total"] = float(hn.sum())
    return v


VEC = (["N"] + [f"{p}{k}" for k in PH for p in ("occ", "arr", "stk", "hands", "net")]
       + [f"w{p}{j}" for j in range(3) for p in ("hands", "net")]
       + [f"fire{k}" for k in PH] + ["ko100", "ko200", "huall", "all", "total"])
VI = {k: i for i, k in enumerate(VEC)}


def vec(s):
    return np.array([s[k] for k in VEC])


def build(keys, recs):
    """per-seed arrays: dict seed -> summed vector, grouped by table group."""
    g = {"develop": {}, "reference": {}}
    for k in keys:
        grp = "reference" if k[0] == "reference_bots" else "develop"
        g[grp].setdefault(k[1], np.zeros(len(VEC)))
        g[grp][k[1]] += vec(stats(recs[k]))
    return {grp: (sorted(dd), np.array([dd[s] for s in sorted(dd)])) for grp, dd in g.items() if dd}


def boot(S, fn, B=2000, seed=0):
    rng = np.random.default_rng(seed)
    n = len(S)
    pt = fn(S.sum(0))
    ix = rng.integers(0, n, size=(B, n))
    bs = np.array([fn(S[i].sum(0)) for i in ix])
    with np.errstate(all='ignore'):
        lo, hi = np.nanpercentile(bs, [2.5, 97.5], axis=0)
    return pt, lo, hi


def rate(v, k):  # BB per 100 hero hands in phase k
    h = v[VI[f"hands{k}"]]
    return v[VI[f"net{k}"]] / h if h else float("nan")


def shapley(fa, fb):
    """Exact Shapley split of prod(fa)-prod(fb) over factors; returns per-factor contribution."""
    n = len(fa)
    contrib = np.zeros(n)
    perms = list(itertools.permutations(range(n)))
    for p in perms:
        cur = list(fb)
        prev = np.prod(cur)
        for j in p:
            cur[j] = fa[j]
            now = np.prod(cur)
            contrib[j] += now - prev
            prev = now
    return contrib / len(perms)


def factors(v, k):
    N = v[VI["N"]]
    arr = v[VI[f"arr{k}"]]
    hands = v[VI[f"hands{k}"]]
    net = v[VI[f"net{k}"]]
    stk = v[VI[f"stk{k}"]]
    if arr == 0 or hands == 0:
        return [arr / N, 0.0, 0.0, 0.0]
    s = stk / arr
    return [arr / N, hands / arr, s, (net / hands) / s]  # p, h, s, rho  (product = net/N)


def decomp(vA, vB):
    """Parts in chips per match. a = rho effect at 6 players; b = rho effects at 5..2; c = p,h,s effects, all phases."""
    a = b = c = 0.0
    rf = {6: 0.0, 2: 0.0}   # rho effect with other factors held at base (first) / at arm (last)
    rl = {6: 0.0, 2: 0.0}
    per = {}
    for k in PH:
        ct = shapley(factors(vA, k), factors(vB, k))
        per[k] = dict(p=ct[0], h=ct[1], s=ct[2], rho=ct[3])
        fa, fb = factors(vA, k), factors(vB, k)
        key = 6 if k == 6 else 2
        rf[key] += np.prod(fb[:3]) * (fa[3] - fb[3])
        rl[key] += np.prod(fa[:3]) * (fa[3] - fb[3])
        if k == 6:
            a += ct[3]
        else:
            b += ct[3]
        c += ct[0] + ct[1] + ct[2]
    tot = (vA[VI["total"]] - vB[VI["total"]]) / vA[VI["N"]]
    return dict(a=a / 100, b=b / 100, c=c / 100, total=tot / 100, per=per,
                a_range=[rf[6] / 100, rl[6] / 100], b_range=[rf[2] / 100, rl[2] / 100])  # BB per match


def decomp_vec(vA, vB):
    r = decomp(vA, vB)
    return np.array([r["a"], r["b"], r["c"], r["total"]])


def main():
    os.makedirs(OUT, exist_ok=True)
    res = {"notes": {}, "arms": {}}
    cache = {}

    def get(spec):
        out = {}
        for run, names, arm in spec:
            if (run, arm) not in cache:
                cache[(run, arm)] = load(run, names, arm)
            for k, m in cache[(run, arm)].items():
                if k in out:
                    raise SystemExit(f"duplicate key {k} within {spec}")
                out[k] = m
        return out

    # --- base consistency across runs
    allb = {}
    mism = 0
    ndup = 0
    lineup_bad = 0
    for run, names, arm in BASE_RUNS:
        for k, m in load(run, names, arm).items():
            if k in allb:
                ndup += 1
                x, y = allb[k]["rec"], m["rec"]
                if (x["per_hand_net"][allb[k]["hero"]] != y["per_hand_net"][m["hero"]]
                        or allb[k]["lineup"] != m["lineup"]):
                    mism += 1
            else:
                allb[k] = m
    res["notes"]["base_overlaps"] = ndup
    res["notes"]["base_overlap_mismatch"] = mism

    for arm, sp in ARMS.items():
        A, B = get(sp["a"]), get(sp["b"])
        keys = sorted(set(A) & set(B))
        bad = [k for k in keys if A[k]["lineup"] != B[k]["lineup"]]
        keys = [k for k in keys if k not in set(bad)]
        info = dict(a_matches=len(A), b_matches=len(B), paired=len(keys), dropped_a=len(A) - len(keys),
                    dropped_b=len(B) - len(keys), lineup_mismatch=len(bad))
        ga, gb = build(keys, A), build(keys, B)
        out = dict(info=info, groups={})
        for grp in ga:
            sa, Sa = ga[grp]
            sb, Sb = gb[grp]
            assert sa == sb
            g = dict(seeds=len(sa), matches=int(Sa[:, 0].sum()), phase={}, windows={}, decomp={})
            for lab, S in (("arm", Sa), ("base", Sb)):
                ph = {}
                tot_h = lambda v: sum(v[VI[f"hands{k}"]] for k in PH)
                for k in PH:
                    f = lambda v, k=k: np.array([
                        v[VI[f"hands{k}"]] / tot_h(v), rate(v, k) / 1.0,
                        v[VI[f"stk{k}"]] / v[VI[f"arr{k}"]] if v[VI[f"arr{k}"]] else np.nan,
                        v[VI[f"arr{k}"]] / v[VI["N"]], v[VI[f"occ{k}"]] / v[VI["N"]]])
                    pt, lo, hi = boot(S, f)
                    ph[k] = dict(share=pt[0], bb100=pt[1], bb100_lo=lo[1], bb100_hi=hi[1], entry_stack=pt[2],
                                 still_in=pt[3], occurs=pt[4], hands_per_match=S.sum(0)[VI[f"hands{k}"]] / S[:, 0].sum())
                    # still_in as share of matches reaching the phase: need matches reaching phase
                g["phase_" + lab] = ph
                w = {}
                for j in range(3):
                    f = lambda v, j=j: np.array([v[VI[f"wnet{j}"]] / v[VI[f"whands{j}"]],
                                                 v[VI[f"wnet{j}"]] / v[VI["N"]] / 100, v[VI["ko100"]] / v[VI["N"]],
                                                 v[VI["ko200"]] / v[VI["N"]]])
                    pt, lo, hi = boot(S, f)
                    w[j] = dict(bb100=pt[0], lo=lo[0], hi=hi[0], bb_per_match=pt[1])
                w["ko100"], w["ko200"] = pt[2], pt[3]
                g["windows_" + lab] = w
            # decomposition (paired, bootstrap over seeds)
            pt, lo, hi = boot(np.hstack([Sa, Sb]), lambda v: decomp_vec(v[:len(VEC)], v[len(VEC):]))
            g["decomp"] = dict(a=[pt[0], lo[0], hi[0]], b=[pt[1], lo[1], hi[1]], c=[pt[2], lo[2], hi[2]],
                               total=[pt[3], lo[3], hi[3]])
            dd = decomp(Sa.sum(0), Sb.sum(0))
            dd0 = dd
            g["decomp_ranges"] = dict(a=dd0["a_range"], b=dd0["b_range"])
            g["decomp_per_phase"] = {k: {kk: float(vv) / 100 for kk, vv in x.items()} for k, x in dd["per"].items()}
            # arrival among matches reaching phase
            for lab, S in (("arm", Sa), ("base", Sb)):
                pass
            out["groups"][grp] = g
        res["arms"][arm] = out

    # --- base only (all unique base matches, develop pooled / reference)
    keys = sorted(allb)
    gb = build(keys, allb)
    res["base_all"] = {}
    for grp, (ss, S) in gb.items():
        f2 = lambda v: np.array([rate(v, 2), v[VI["hands2"]] / v[VI["N"]], v[VI["arr2"]] / v[VI["N"]],
                                 v[VI["huall"]] / v[VI["arr2"]] if v[VI["arr2"]] else np.nan,
                                 v[VI["all"]] / v[VI["N"]], v[VI["hands2"]] / v[VI["arr2"]] if v[VI["arr2"]] else np.nan])
        pt, lo, hi = boot(S, f2)
        res["base_all"][grp] = dict(seeds=len(ss), matches=int(S[:, 0].sum()), hu_bb100=[pt[0], lo[0], hi[0]],
                                    hu_hands_per_match=[pt[1], lo[1], hi[1]], hu_arrive=[pt[2], lo[2], hi[2]],
                                    hu_win_all_given_hu=[pt[3], lo[3], hi[3]], win_all_any=[pt[4], lo[4], hi[4]],
                                    hu_hands_given_hu=[pt[5], lo[5], hi[5]],
                                    hu_net_bb_per_match=S.sum(0)[VI["net2"]] / S[:, 0].sum() / 100)
    # --- "arrive" among matches reaching phase, base all
    res["base_all_phase"] = {}
    for grp, (ss, S) in gb.items():
        res["base_all_phase"][grp] = {k: dict(hands=S.sum(0)[VI[f"hands{k}"]], arr=S.sum(0)[VI[f"arr{k}"]])
                                       for k in PH}
    json.dump(res, open(os.path.join(OUT, "phases.json"), "w"), indent=1, default=float)
    render(json.loads(json.dumps(res, default=float)))
    print(json.dumps(res["notes"]), flush=True)


def f1(x):
    return "n/a" if x is None or x != x else f"{x:.0f}"


def cell(v):
    if v["hands_per_match"] * 0 != 0 or v["hands_per_match"] == 0:
        return "-"
    ci = "" if v["bb100_lo"] != v["bb100_lo"] else f" [{v['bb100_lo']:.0f},{v['bb100_hi']:.0f}]"
    inn = v["still_in"] / v["occurs"] if v["occurs"] else float("nan")
    return (f"{100*v['share']:.0f}% / {v['bb100']:.0f}{ci} / {v['entry_stack']/1000:.1f}k / "
            f"{100*inn:.0f}% of {100*v['occurs']:.0f}%")


def render(res):
    L = []
    rows = {"develop": [("base-20 (seeds 1-20, = atlas_base = ev11 B)", "steal", "base"), ("steal", "steal", "arm"),
                        ("atlas_all", "atlas_all", "arm"), ("ev11", "ev11", "arm"),
                        ("base-40 (P1's B)", "P1", "base"), ("P1", "P1", "arm")],
            "reference": [("base-R (= probe_R1 = ev11_T2 B)", "P1", "base"), ("P1", "P1", "arm"), ("ev11", "ev11", "arm"),
                          ("base-A (atlas_base)", "steal", "base"), ("steal", "steal", "arm"),
                          ("atlas_all", "atlas_all", "arm")]}
    L.append("## Table 1: per phase, cell = share of hero hands / BB per 100 hero hands [95% CI over seeds] / mean entry stack / hero in at phase start (of matches in which the phase occurs; of all matches)")
    for grp in ("develop", "reference"):
        L.append(f"\n### {grp}\n\n| arm | 6 players | 5 | 4 | 3 | 2 |\n|---|---|---|---|---|---|")
        for lab, arm, w in rows[grp]:
            g = res["arms"][arm]["groups"][grp]["phase_" + w]
            L.append(f"| {lab} | " + " | ".join(cell(g[str(k)]) for k in PH) + " |")
    L.append("\n## Table 3: windows, BB per 100 hero hands [CI], and opponents knocked out (mean per match)")
    for grp in ("develop", "reference"):
        L.append(f"\n### {grp}\n\n| arm | hands 1-100 | 101-200 | 201-400 | out by 100 | out by 200 |\n|---|---|---|---|---|---|")
        for lab, arm, w in rows[grp]:
            g = res["arms"][arm]["groups"][grp]["windows_" + w]
            L.append(f"| {lab} | " + " | ".join(f"{g[str(j)]['bb100']:.0f} [{g[str(j)]['lo']:.0f},{g[str(j)]['hi']:.0f}]" for j in range(3))
                     + f" | {g['ko100']:.2f} | {g['ko200']:.2f} |")
    L.append("\n## Table 2: gain per match in BB (A minus paired base), Shapley split; 95% CI over seeds; brackets after a and b: range when the rate effect is taken with exposure at base / at arm")
    L.append("\n| arm | group | paired matches | a: rate at 6 | b: rate at 5..2 | c: arrival, duration, stack | total |\n|---|---|---|---|---|---|---|")
    for arm in ARMS:
        for grp in ("develop", "reference"):
            g = res["arms"][arm]["groups"][grp]
            d, r = g["decomp"], g["decomp_ranges"]
            t = lambda x: f"{x[0]:.0f} [{x[1]:.0f},{x[2]:.0f}]"
            L.append(f"| {arm} | {grp} | {g['matches']*1} | {t(d['a'])} ({r['a'][0]:.0f}..{r['a'][1]:.0f}) | {t(d['b'])} ({r['b'][0]:.0f}..{r['b'][1]:.0f}) | {t(d['c'])} | {t(d['total'])} |")
    L.append("\n## Item 4: base arm, two players left, hero one of them (all unique base matches)")
    L.append("\n| group | matches | seeds | hero in heads-up | HU BB/100 [CI] | HU hands per match | HU hands per HU match | holds all chips at end (of HU matches / of all) |\n|---|---|---|---|---|---|---|---|")
    for grp, b in res["base_all"].items():
        c = lambda x, fmt: "n/a" if x[0] != x[0] else fmt.format(*x)
        L.append(f"| {grp} | {b['matches']} | {b['seeds']} | {100*b['hu_arrive'][0]:.1f}% | {c(b['hu_bb100'], '{:.1f} [{:.1f},{:.1f}]')} | {b['hu_hands_per_match'][0]:.1f} | {c(b['hu_hands_given_hu'], '{:.0f}')} | {c(b['hu_win_all_given_hu'], '{:.2f}')} / {b['win_all_any'][0]:.3f} |")
    L.append("\nBase share of hero hands with 3 or fewer players (all unique base matches): " + "; ".join(
        f"{grp} {100*(sum(v['hands'] for k, v in ph.items() if int(k) <= 3)/sum(v['hands'] for v in ph.values())):.1f}%"
        for grp, ph in res["base_all_phase"].items()))
    open(os.path.join(OUT, "phases.md"), "w").write("\n".join(L) + "\n")


PROBES = ["steal", "steal_all", "stab", "squeeze", "cbet_small", "cbet_big", "float", "barrel", "raise_bet",
          "fourbet", "isolate"]
NO_FIRING_HANDS = {"isolate"}   # records hold counters only (probe list empty)


def probes_section():
    base = load("atlas_base", NAMES6, "B")
    out = {"probes": {}}
    for pr in PROBES:
        A = load(f"atlas_{pr}", NAMES6, "A")
        keys = [k for k in sorted(set(A) & set(base)) if k[0].startswith("develop_")
                and A[k]["lineup"] == base[k]["lineup"]]
        info = dict(a=len(A), paired=len([k for k in sorted(set(A) & set(base)) if k[0].startswith("develop_")]),
                    lineup_ok=len(keys))
        ga, gb = build(keys, A)["develop"], build(keys, base)["develop"]
        assert ga[0] == gb[0]
        Sa, Sb = ga[1], gb[1]
        W = len(VEC)
        def f(v):
            va, vb = v[:W], v[W:]
            r = [rate(va, k) - rate(vb, k) for k in PH]
            return np.array(r)
        pt, lo, hi = boot(np.hstack([Sa, Sb]), f)
        lev = {k: (rate(Sa.sum(0), k), rate(Sb.sum(0), k)) for k in PH}
        fire = {k: 100 * Sa.sum(0)[VI[f"fire{k}"]] / Sa.sum(0)[VI[f"hands{k}"]] for k in PH}
        dd = decomp(Sa.sum(0), Sb.sum(0))
        pt2, lo2, hi2 = boot(np.hstack([Sa, Sb]), lambda v: decomp_vec(v[:W], v[W:]))
        out["probes"][pr] = dict(info=info, seeds=len(ga[0]), matches=int(Sa[:, 0].sum()),
                                 diff={k: [pt[i], lo[i], hi[i]] for i, k in enumerate(PH)},
                                 level={k: lev[k] for k in PH}, fire=fire,
                                 fire_total=Sa.sum(0)[[VI[f"fire{k}"] for k in PH]].sum(),
                                 decomp={n: [pt2[i], lo2[i], hi2[i]] for i, n in enumerate(["a", "b", "c", "total"])})
    # base-only heads-up by entry stack and last opponent family
    allb = {}
    for run, names, arm in BASE_RUNS:
        for k, m in load(run, names, arm).items():
            if k[0].startswith("develop_") and k not in allb:
                allb[k] = m
    cells = {}
    for k, m in allb.items():
        d, hero = m["rec"], m["hero"]
        ids = d["spec"]["ids"]
        nets = np.array([d["per_hand_net"][i] for i in ids], dtype=np.int64)
        stack = START + np.concatenate([np.zeros((len(ids), 1), np.int64), np.cumsum(nets, 1)[:, :-1]], 1)
        alive = stack > 0
        nal = alive.sum(0)
        h = ids.index(hero)
        sel = alive[h] & (nal == 2)
        if not sel.any():
            continue
        first = int(np.argmax(sel))
        e = stack[h, first]
        bb = e / 100.0
        bucket = "<150" if bb < 150 else ("150-300" if bb <= 300 else ">300")
        opp = [i for i in range(len(ids)) if i != h and alive[i, first]][0]
        fam = ids[opp].split("-")[1]
        c = cells.setdefault((bucket, fam), dict(m=0, hands=0, net=0.0, nets=[], hands_l=[], wall=0))
        c["m"] += 1
        c["hands"] += int(sel.sum())
        c["net"] += float(nets[h][sel].sum())
        c["nets"].append(float(nets[h][sel].sum()))
        c["hands_l"].append(int(sel.sum()))
        c["wall"] += 1 if d["final_stacks"][hero] == 6 * START else 0
    rng = np.random.default_rng(1)
    res = {}
    for key, c in cells.items():
        nn, hh = np.array(c["nets"]), np.array(c["hands_l"])
        r = nn.sum() / hh.sum()
        if c["m"] >= 10:
            ix = rng.integers(0, c["m"], size=(2000, c["m"]))
            bs = nn[ix].sum(1) / hh[ix].sum(1)
            lo, hi = np.percentile(bs, [2.5, 97.5])
        else:
            lo = hi = float("nan")
        res[f"{key[0]}|{key[1]}"] = dict(matches=c["m"], hands=c["hands"], bb100=r, lo=lo, hi=hi, hold_all=c["wall"])
    out["base_hu"] = res
    json.dump(out, open(os.path.join(OUT, "probes.json"), "w"), indent=1, default=float)
    return out


def render_probes(o):
    L = ["### Probes: within-phase difference (probe minus base), BB per 100 hero hands [95% CI over seeds], pooled develop tables"]
    L.append("\n| probe | matches | 6 | 5 | 4 | 3 | 2 |\n|---|---|---|---|---|---|---|")
    for pr, x in o["probes"].items():
        c = lambda t: "n/a" if t[0] != t[0] else (f"{t[0]:.0f} [{t[1]:.0f},{t[2]:.0f}]" if t[1] == t[1] else f"{t[0]:.0f}")
        L.append(f"| {pr} | {x['matches']} | " + " | ".join(c(x["diff"][str(k)]) for k in PH) + " |")
    L.append("\nLevels, probe / base BB per 100 hero hands:\n\n| probe | 6 | 5 | 4 | 3 | 2 |\n|---|---|---|---|---|---|")
    for pr, x in o["probes"].items():
        L.append(f"| {pr} | " + " | ".join(f"{x['level'][str(k)][0]:.0f} / {x['level'][str(k)][1]:.0f}" for k in PH) + " |")
    L.append("\nFirings per 100 hero hands in the phase (from per-firing `hand_num` in the arm records):\n\n| probe | 6 | 5 | 4 | 3 | 2 |\n|---|---|---|---|---|---|")
    for pr, x in o["probes"].items():
        if pr in NO_FIRING_HANDS:
            L.append(f"| {pr} | not recorded (only a total counter; the per-firing list is empty) | | | | |")
        else:
            L.append(f"| {pr} | " + " | ".join(f"{x['fire'][str(k)]:.1f}" for k in PH) + " |")
    L.append("\nSplit of gain per match (BB, probe minus base, [95% CI]):\n\n| probe | a: rate at 6 | b: rate at 5..2 | c: arrival | total |\n|---|---|---|---|---|")
    for pr, x in o["probes"].items():
        t = lambda y: f"{y[0]:.0f} [{y[1]:.0f},{y[2]:.0f}]"
        d = x["decomp"]
        L.append(f"| {pr} | {t(d['a'])} | {t(d['b'])} | {t(d['c'])} | {t(d['total'])} |")
    L.append("\n### Base only: result with 2 players left, by entry stack and last opponent family (all unique base develop matches; CI over matches where n >= 10)")
    L.append("\n| entry stack (BB) | last opponent | HU matches | HU hands | BB/100 [CI] | holds all at end |\n|---|---|---|---|---|---|")
    order = {"<150": 0, "150-300": 1, ">300": 2}
    for key in sorted(o["base_hu"], key=lambda s: (order[s.split("|")[0]], s.split("|")[1])):
        c = o["base_hu"][key]
        b, fam = key.split("|")
        ci = "" if c["lo"] != c["lo"] else f" [{c['lo']:.0f},{c['hi']:.0f}]"
        L.append(f"| {b} | {fam} | {c['matches']} | {c['hands']} | {c['bb100']:.0f}{ci} | {c['hold_all']} |")
    open(os.path.join(OUT, "probes.md"), "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    if "--probes" in sys.argv:
        render_probes(json.loads(json.dumps(probes_section(), default=float)))
    else:
        main()
