"""Careful rungs from a short start: ev2_r12 (re-raise rung), ev2_steal (steal rung), ev2 (both), NOT gated, vs base and vs the matching gated crude probe.
Run from S2: .venv/bin/python results/experiments/short/analyze_ev.py   -> ev_summary.json / ev_summary.md
Same pairing/units/clusters as analyze_probes.py (BB per 100 nominal hands; cluster = (scenario, seed); 95% bootstrap, 10,000 resamples).
Bar fixed in advance: a rung more than 10 BB/100 behind its crude probe, heads-up or three-handed, on house tables, with the interval clear of zero
(point < -10 and upper end < 0) => "tables need a player-count dimension"."""
import collections, json, random, statistics
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]; E = S2 / "results/experiments/short"
FAM = lambda n: n.split("_")[3]; MODE = lambda n: n.split("_")[2]
ARMS = [("ev2_r12", "short_ev_ev2_r12", "short_sh_reraise", "reraise"), ("ev2_steal", "short_ev_ev2_steal", "short_sh_steal_all", "steal_all"), ("ev2", "short_ev_ev2", None, None)]

def load(rid):
    out = {}
    p = S2 / "results/runs" / rid / "matches.jsonl"
    if p.exists():
        for l in open(p):
            r = json.loads(l)
            if r["status"] == "ok":
                t = r["spec"]["tag"]; out[(t["scenario"], t["seed"], t["rot"])] = r
    return out
def boot(v, n=10000, seed=7):
    rng = random.Random(seed); m = len(v)
    ms = sorted(statistics.fmean(v[rng.randrange(m)] for _ in range(m)) for _ in range(n))
    return (statistics.fmean(v), ms[int(.025 * n)], ms[int(.975 * n) - 1])
fmt = lambda t: "%+.1f [%+.1f, %+.1f]" % t if t else "-"
base = {**load("short_base_hu"), **load("short_base_3h")}
def paired(A, B, scale_by="A"):
    cl = collections.defaultdict(list)
    for k, a in A.items():
        b = B.get(k)
        if b is None: continue
        assert a["spec"]["match_id"] == b["spec"]["match_id"] and a["spec"]["start_stacks"] == b["spec"]["start_stacks"]
        ta, tb = a["spec"]["tag"], b["spec"]["tag"]
        cl[(k[0], k[1])].append((a["chip_delta"][ta["hero"]] - b["chip_delta"][tb["hero"]]) / a["spec"]["hands"])
    return {k: statistics.fmean(v) for k, v in cl.items()}
def cells(full):
    out = {}
    for mode in ("hu", "3h"):
        for g, test in (("house", lambda s: FAM(s) != "reference"), ("ref", lambda s: FAM(s) == "reference")):
            v = [d for (s, _), d in full.items() if MODE(s) == mode and test(s)]
            out[mode + "_" + g] = boot(v) if v else None
    return out
res = {}
for name, rid, crude_rid, crude in ARMS:
    A = load(rid)
    if not A: continue
    row = {"matches": len(A), "vs_base": cells(paired(A, base))}
    if crude_rid:
        row["vs_crude"] = cells(paired(A, load(crude_rid)))
    hands = collections.Counter(); fired = collections.defaultdict(collections.Counter); fold = collections.defaultdict(lambda: [0, 0]); counters = collections.defaultdict(collections.Counter)
    for k, a in A.items():
        t = a["spec"]["tag"]; g = (MODE(k[0]), "ref" if FAM(k[0]) == "reference" else "house")
        hands[g] += a["n_hands_played"]
        for kk, v in a.get("dbg", {}).get(t["hero"], {}).get("counts", {}).items():
            if kk in ("ev_reraise", "ev_steal"): counters[g][kk] += v
        for r in a.get("probe", []):
            if not r.get("fired"): continue
            kind = "steal" if r.get("kind") == "steal" else "reraise"
            fired[g][(kind, r.get("base"))] += 1
            if kind == "steal" and r.get("all_fold") is not None: fold[(g, "steal")][0] += int(r["all_fold"]); fold[(g, "steal")][1] += 1
            if kind == "reraise" and r.get("opener_resp") is not None: fold[(g, "reraise")][0] += int(r["opener_resp"] == "fold"); fold[(g, "reraise")][1] += 1
    row["fires100"] = {"%s_%s" % g: {"%s.base_%s" % kb: round(100.0 * c / hands[g], 2) for kb, c in sorted(fired[g].items(), key=str)} for g in sorted(hands)}
    row["counter_fires100"] = {"%s_%s" % g: {k: round(100.0 * v / hands[g], 2) for k, v in counters[g].items()} for g in sorted(hands)}
    row["fold_when_fired"] = {"%s_%s_%s" % (g[0], g[1], kind): {"n": n, "fold%": round(100.0 * f / n, 1)} for (g, kind), (f, n) in sorted(fold.items(), key=str) if n}
    res[name] = row
stop = []
for name, row in res.items():
    for m in ("hu", "3h"):
        c = (row.get("vs_crude") or {}).get(m + "_house")
        if c and c[0] < -10 and c[2] < 0: stop.append("%s %s" % (name, m))
res["_bar"] = {"tables need a player-count dimension": stop or False}
(E / "ev_summary.json").write_text(json.dumps(res, indent=1))
L = ["| rung | scope | vs base HU house | HU ref | 3h house | 3h ref | vs gated crude HU house | HU ref | 3h house | 3h ref |", "|---|---|---|---|---|---|---|---|---|---|"]
for name, row in res.items():
    if name.startswith("_"): continue
    vb, vc = row["vs_base"], row.get("vs_crude") or {}
    L.append("| %s | %d matches | %s | %s | %s | %s | %s | %s | %s | %s |" % (name, row["matches"], *(fmt(vb[k]) for k in ("hu_house", "hu_ref", "3h_house", "3h_ref")), *(fmt(vc.get(k)) for k in ("hu_house", "hu_ref", "3h_house", "3h_ref"))))
L += ["", "Firings per 100 hero hands by base action; opponents' fold rate when fired:"]
for name, row in res.items():
    if name.startswith("_"): continue
    L.append("- %s fires/100h: %s" % (name, json.dumps(row["fires100"])))
    L.append("  fold when fired: %s" % json.dumps(row["fold_when_fired"]))
L.append("Bar (more than 10 BB/100 behind the crude probe, house, HU or 3h, interval below zero): %s" % (", ".join(stop) if stop else "not met"))
(E / "ev_summary.md").write_text("\n".join(L) + "\n"); print("\n".join(L))
