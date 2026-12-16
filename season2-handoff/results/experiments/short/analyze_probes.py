"""Stage 2: gated probes vs base on the short starts. Run from S2: .venv/bin/python results/experiments/short/analyze_probes.py
Pairs each probe record (run short_sh_<name>, arm A) with the base record (short_base_hu / short_base_3h, arm B) on
(scenario, seed, rotation); the match ids, seeds, stacks and opponents are identical by construction (checked here).
Unit: BB per 100 hands = (hero chips A - hero chips B) / nominal hands (200), i.e. unplayed hands after a bust count 0.
Cluster = (scenario, seed): mean over the hero's seat rotations. Pooled = the four house families (equal weight per cluster);
reference = the `reference` scenarios. 95% bootstrap over clusters, 10,000 resamples.
Firings per 100 hero hands = counter in the debug build / hands the hero played in the A arm. Opponent actions after a firing are the
actions of the opponents in the same betting round until the hero acts again (bench/atlascollect.py)."""
import collections, json, random, statistics, sys
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
E = S2 / "results/experiments/short"
PROBES = [("steal_all", "steal_all"), ("reraise", "probe_reraise"), ("cbet_small", "cbet_small"), ("cbet_big", "cbet_big"), ("stab", "stab"),
          ("barrel", "barrel"), ("float", "float"), ("fourbet", "fourbet"), ("bb_defend", "bb_defend"), ("value_big", "value_big")]
FOLD_APPLIES = {"steal_all", "reraise", "cbet_small", "cbet_big", "stab", "barrel", "fourbet", "value_big"}
FAM = lambda n: n.split("_")[3]
MODE = lambda n: n.split("_")[2]

def load(rid):
    out = {}
    p = S2 / "results/runs" / rid / "matches.jsonl"
    if not p.exists():
        return out
    for l in open(p):
        r = json.loads(l)
        if r["status"] == "ok":
            t = r["spec"]["tag"]
            out[(t["scenario"], t["seed"], t["rot"])] = r
    return out

def boot(vals, n=10000, seed=7):
    rng = random.Random(seed); m = len(vals)
    ms = sorted(statistics.fmean(vals[rng.randrange(m)] for _ in range(m)) for _ in range(n))
    return statistics.fmean(vals), ms[int(.025 * n)], ms[int(.975 * n) - 1]

def fmt(t): return "%+.1f [%+.1f, %+.1f]" % t

base = {**load("short_base_hu"), **load("short_base_3h")}
res = {}
for name, counter in PROBES:
    A = load("short_sh_" + name)
    if not A:
        continue
    cl = collections.defaultdict(list); fires = collections.defaultdict(lambda: [0, 0]); resp = collections.defaultdict(collections.Counter)
    bad = 0
    for k, a in A.items():
        b = base.get(k)
        if b is None:
            bad += 1; continue
        ta, tb = a["spec"]["tag"], b["spec"]["tag"]
        assert a["spec"]["match_id"] == b["spec"]["match_id"] and a["spec"]["start_stacks"] == b["spec"]["start_stacks"] and a["spec"]["seed"] == b["spec"]["seed"]
        assert [x for i, x in zip(a["spec"]["ids"], a["spec"]["bots"]) if i != ta["hero"]] == [x for i, x in zip(b["spec"]["ids"], b["spec"]["bots"]) if i != tb["hero"]]
        assert not any(a["bot_errors"].values()) and not any(b["bot_errors"].values()), (k, a["bot_errors"])
        d = (a["chip_delta"][ta["hero"]] - b["chip_delta"][tb["hero"]]) / a["spec"]["hands"]
        cl[(k[0], k[1])].append(d)
        grp = (MODE(k[0]), "ref" if FAM(k[0]) == "reference" else "house")
        c = a.get("dbg", {}).get(ta["hero"], {}).get("counts", {})
        fires[grp][0] += c.get(counter, 0); fires[grp][1] += a["n_hands_played"]
        fires[(MODE(k[0]), FAM(k[0]))][0] += c.get(counter, 0); fires[(MODE(k[0]), FAM(k[0]))][1] += a["n_hands_played"]
        for f in a.get("probe", []):
            if counter in f.get("feats", []):
                for _, act in f.get("resp", []):
                    resp[grp][act if act in ("fold", "call", "check") else "raise"] += 1
                resp[grp]["firings"] += 1
    full = {k: statistics.fmean(v) for k, v in cl.items()}
    row = {"matches": len(A), "unpaired": bad}
    for mode in ("hu", "3h"):
        for grp, test in (("house", lambda s: FAM(s) != "reference"), ("ref", lambda s: FAM(s) == "reference")):
            v = [d for (s, _), d in full.items() if MODE(s) == mode and test(s)]
            if v:
                row["%s_%s" % (mode, grp)] = {"diff": boot(v), "clusters": len(v)}
        fams = {}
        for fam in ("neutral", "tight", "loose", "aggressive"):
            v = [d for (s, _), d in full.items() if MODE(s) == mode and FAM(s) == fam]
            if v:
                fams[fam] = boot(v)
        row["%s_families" % mode] = fams
        row["%s_worst_family" % mode] = min(fams.items(), key=lambda kv: kv[1][0]) if fams else None
        for grp in ("house", "ref"):
            f = fires.get((mode, grp))
            if f and f[1]:
                row["%s_%s_fires100" % (mode, grp)] = 100.0 * f[0] / f[1]
            r = resp.get((mode, grp))
            if r and r["firings"]:
                tot = sum(v for k, v in r.items() if k != "firings")
                row["%s_%s_opp" % (mode, grp)] = {"firings": r["firings"], "fold%": 100.0 * r["fold"] / tot if tot else None, "call%": 100.0 * (r["call"] + r["check"]) / tot if tot else None, "raise%": 100.0 * r["raise"] / tot if tot else None}
    res[name] = row
(E / "probes_summary.json").write_text(json.dumps(res, indent=1))

def cell(r, key):
    return fmt(r[key]["diff"]) if key in r else "-"
L = ["# Gated probes (sh_gate=3) vs base, short starts. BB/100 nominal hands, paired, 95% bootstrap over (scenario, seed) clusters", "",
     "| probe | HU house | HU reference | 3h house | 3h reference | worst family HU / 3h | fires/100h HU house (ref) | fires/100h 3h house (ref) | opp fold% HU house (ref) | opp fold% 3h house (ref) |", "|---|---|---|---|---|---|---|---|---|---|"]
def fz(r, k): return "%.1f" % r[k] if k in r else "-"
def of(r, k):
    o = r.get(k)
    return "-" if not o or o["fold%"] is None else "%.0f" % o["fold%"]
for name, row in res.items():
    wh, w3 = row.get("hu_worst_family"), row.get("3h_worst_family")
    wtxt = "%s %+.1f / %s %+.1f" % (*((wh[0], wh[1][0]) if wh else ("-", 0)), *((w3[0], w3[1][0]) if w3 else ("-", 0)))
    fold_ok = name in FOLD_APPLIES
    L.append("| %s | %s | %s | %s | %s | %s | %s (%s) | %s (%s) | %s | %s |" % (
        name, cell(row, "hu_house"), cell(row, "hu_ref"), cell(row, "3h_house"), cell(row, "3h_ref"), wtxt,
        fz(row, "hu_house_fires100"), fz(row, "hu_ref_fires100"), fz(row, "3h_house_fires100"), fz(row, "3h_ref_fires100"),
        ("%s (%s)" % (of(row, "hu_house_opp"), of(row, "hu_ref_opp"))) if fold_ok else "n/a", ("%s (%s)" % (of(row, "3h_house_opp"), of(row, "3h_ref_opp"))) if fold_ok else "n/a"))
(E / "probes_summary.md").write_text("\n".join(L) + "\n")
print("\n".join(L))
