"""Analysis of the builds-on-ghost-tables arms. From season2-handoff/:  .venv/bin/python -m tools.ghostfield.builds_analyze
Reads results/experiments/ghostfield/builds/<arm>/matches.jsonl.gz (base = B arm over seeds 1-20), writes builds/summary.json and prints a markdown summary.
Difference = paired per (scenario, seed, rotation) chip difference of the hero, A minus base, /400 hands (= BB/100 since BB = 100 chips); a cluster is (scenario, seed)
(mean over the 6 rotations).  Pooled interval: bootstrap over SEEDS (each seed = mean over the four scenarios); per scenario: bootstrap over seeds.  10,000 resamples."""
import gzip, importlib.util, json, random, statistics, sys
from collections import defaultdict
from pathlib import Path
S2 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(S2))
B = S2 / "results/experiments/ghostfield/builds"
SCN = ["field", "loose", "tight", "aggressive"]
HANDS = 400
spec = importlib.util.spec_from_file_location("atlas_an", S2 / "results/experiments/atlas/analyze.py")
AN = importlib.util.module_from_spec(spec); spec.loader.exec_module(AN)
PROBES = [("reraise", "probe_reraise"), ("steal", "steal"), ("steal_all", "steal_all"), ("float", "float"), ("cbet_small", "cbet_small"), ("cbet_big", "cbet_big"),
          ("stab", "stab"), ("barrel", "barrel"), ("raise_bet", "raise_bet"), ("squeeze", "squeeze"), ("value_big", "value_big")]
BUILDS = ["ev2", "ev2_steal", "ev2_r12", "ev2_sp"]


def load(name):
    p = B / name / "matches.jsonl.gz"
    return [json.loads(l) for l in gzip.open(p, "rt")] if p.exists() else None


def boot(vals, n=10000, seed=7):
    vals = list(vals); k = len(vals)
    if k < 2:
        return [statistics.fmean(vals) if vals else float("nan"), float("nan"), float("nan")]
    r = random.Random(seed)
    m = sorted(statistics.fmean(vals[r.randrange(k)] for _ in range(k)) for _ in range(n))
    return [statistics.fmean(vals), m[int(.025 * n)], m[int(.975 * n) - 1]]


def pair(A, base):
    bb = {}
    for r in base:
        t = r["spec"]["tag"]
        if r["status"] == "ok":
            bb[(t["table"], t["seed"], t["rot"])] = r
    d = defaultdict(list); n_miss = 0
    for r in A:
        t = r["spec"]["tag"]
        k = (t["table"], t["seed"], t["rot"])
        if r["status"] != "ok" or k not in bb:
            n_miss += 1; continue
        d[(t["table"], t["seed"])].append(r["chip_delta"][t["hero"]] - bb[k]["chip_delta"][bb[k]["spec"]["tag"]["hero"]])
    cl = {k: sum(v) / (len(v) * HANDS) for k, v in d.items() if len(v) == 6}
    return cl, n_miss


def diff_rows(cl):
    seeds = sorted({s for _, s in cl})
    pooled = [statistics.fmean([cl[(t, s)] for t in range(4) if (t, s) in cl]) for s in seeds if any((t, s) in cl for t in range(4))]
    out = {"pooled": boot(pooled), "seeds": len(seeds)}
    for t, nm in enumerate(SCN):
        out[nm] = boot([cl[(t, s)] for s in seeds if (t, s) in cl])
    return out


def bust(recs, arm, seeds=None):
    R = [r for r in recs if r["status"] == "ok" and r["spec"]["tag"]["arm"] == arm and (seeds is None or r["spec"]["tag"]["seed"] in seeds)]
    return sum(r["final_stacks"].get(r["spec"]["tag"]["hero"], 0) == 0 for r in R) / len(R) if R else None


def ev_stats(A):
    A = [r for r in A if r["status"] == "ok"]
    hh = sum(AN.hero_hands(r) for r in A)
    cnt = defaultdict(int)
    for r in A:
        for k, v in r["dbg"].get(r["spec"]["tag"]["hero"], {}).get("counts", {}).items():
            cnt[k] += v
    rows = [x for r in A for x in r.get("probe", [])]
    rr = [x for x in rows if x.get("kind") != "steal"]
    st = [x for x in rows if x.get("kind") == "steal"]
    out = {"matches": len(A), "hero_hands": hh,
           "rung1_fired_per100": 100.0 * cnt["ev.fired"] / hh if hh else None, "rung1_opps_per100": 100.0 * cnt["ev.opp"] / hh if hh else None,
           "steal_fired_per100": 100.0 * cnt["evs.fired"] / hh if hh else None, "steal_opps_per100": 100.0 * cnt["evs.opp"] / hh if hh else None}
    f1 = [x for x in rr if x.get("fired") and x.get("our") not in ("fold", "call", "check")]
    resp = defaultdict(list)
    for x in f1:
        a = x.get("opener_resp")
        c = "fold" if a == "fold" else "call" if a in ("call", "check") else "raise" if a in ("raise", "all_in") else "none"
        resp[c].append(x["net"])
    n1 = len(f1)
    known = sum(len(v) for k, v in resp.items() if k != "none")
    out["rung1"] = {"attempts": n1, "split": {k: [len(v), len(v) / known if known and k != "none" else None, statistics.fmean(v) if v else None] for k, v in sorted(resp.items())},
                    "fold_rate": len(resp["fold"]) / known if known else None, "net_all": statistics.fmean(x["net"] for x in f1) if f1 else None}
    after = defaultdict(int)
    for r in A:
        h = r["spec"]["tag"]["hero"]
        after[r["key"]] += 0
    per_match = defaultdict(int)
    for r in A:
        for x in r.get("probe", []):
            if x.get("kind") != "steal" and x.get("fired") and x.get("our") not in ("fold", "call", "check") and x.get("hand_num", 0) > 100:
                per_match[r["key"]] += 1
    out["rung1"]["reraises_after_h100_per_match"] = sum(per_match.values()) / len(A) if A else None
    fs = [x for x in st if x.get("fired")]
    r_all = [x for x in fs if x.get("all_fold") is not None]
    resp_n = [a for x in fs for _, a in x.get("resp", [])]
    out["steal"] = {"fired": len(fs), "all_fold_rate": sum(1 for x in r_all if x["all_fold"]) / len(r_all) if r_all else None,
                    "responder_fold_rate": sum(1 for a in resp_n if a == "fold") / len(resp_n) if resp_n else None,
                    "net_all": statistics.fmean(x["net"] for x in fs) if fs else None}
    return out


def main():
    base = load("base")
    summ = {"base_matches": len(base), "base_failed": sum(1 for r in base if r["status"] != "ok"), "base_bust": bust(base, "B"), "builds": {}, "probes": {}}
    for nm in BUILDS:
        A = load(nm)
        if A is None:
            continue
        cl, miss = pair(A, base)
        e = ev_stats(A)
        e.update({"diff": diff_rows(cl), "missing_pairs": miss, "failed": sum(1 for r in A if r["status"] != "ok"), "bust_A": bust(A, "A"), "bust_B": bust(base, "B"),
                  "missing_counters": sum(1 for r in A if r["status"] == "ok" and ("probe" not in r or not r.get("dbg")))})
        summ["builds"][nm] = e
    for nm, feat in PROBES:
        A = load("atlas_" + nm)
        if A is None:
            summ["probes"][nm] = None; continue
        seeds = {r["spec"]["tag"]["seed"] for r in A}
        cl, miss = pair(A, base)
        ps = AN.probe_stats(A, feat, set(range(4)))
        summ["probes"][nm] = {"diff": diff_rows(cl), "per100": ps["per100"], "fires": ps["fires"], "fold": ps["fold"], "call": ps["call"], "raise": ps["raise"],
                              "all_fold_rate": ps["all_fold_rate"], "net_all": ps["net_all"], "n_records": ps["n_records"], "rejected": ps["rejected"],
                              "bust_A": bust(A, "A"), "bust_B": bust(base, "B", seeds), "missing_pairs": miss,
                              "failed": sum(1 for r in A if r["status"] != "ok"), "missing_counters": sum(1 for r in A if r["status"] == "ok" and not r.get("dbg"))}
    (B / "summary.json").write_text(json.dumps(summ, indent=1))
    f = lambda x: "nan" if x is None else "%.1f" % x
    iv = lambda v: "%s [%s, %s]" % (f(v[0]), f(v[1]), f(v[2]))
    print("base matches %d failed %d bust %s" % (summ["base_matches"], summ["base_failed"], f(100 * summ["base_bust"]) if summ["base_bust"] is not None else None))
    print("| arm | pooled | " + " | ".join(SCN) + " | bust A/B | rung1/100 | steal/100 | failed |")
    for nm, e in summ["builds"].items():
        d = e["diff"]
        print("| %s | %s | %s | %s/%s | %s | %s | %d |" % (nm, iv(d["pooled"]), " | ".join(iv(d[s]) for s in SCN), f(100 * e["bust_A"]), f(100 * e["bust_B"]),
                                                        f(e["rung1_fired_per100"]), f(e["steal_fired_per100"]), e["failed"]))
    print(json.dumps({k: v for k, v in summ["builds"].items() if k == "ev2"}, indent=1)[:3000])
    print("| probe | diff | per100 | fold | bust A/B |")
    for nm, p in summ["probes"].items():
        if p:
            print("| %s | %s | %s | %s | %s/%s |" % (nm, iv(p["diff"]["pooled"]), f(p["per100"]), f(None if p["fold"] is None else 100 * p["fold"]), f(100 * p["bust_A"]), f(100 * p["bust_B"])))


if __name__ == "__main__":
    main()
