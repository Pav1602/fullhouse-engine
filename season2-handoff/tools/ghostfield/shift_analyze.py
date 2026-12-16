"""Analysis of the shift runs.  From season2-handoff/:  .venv/bin/python -m tools.ghostfield.shift_analyze -> results/experiments/shift/summary.json (+ table on stdout)
Difference = per (scenario, seed, rotation) paired hero chip difference (arm minus control at the same s, same decks), /400 hands = BB/100; interval = bootstrap over
seeds (each seed = mean over the four scenarios and six rotations), 10,000 resamples.  Level = arm's mean hero BB/100 over its own matches.  Bust = share of matches
in which the hero ends with 0 chips.  Rung stats from the ev collector rows: windows are hero hands (0-based hand number) 1-100, 101-200, 201-400 while the hero is alive."""
import gzip, json, random, statistics, sys
from collections import defaultdict
from pathlib import Path
S2 = Path(__file__).resolve().parents[2]
OUT = S2 / "results/experiments/shift"
ARMS = ["control", "ev2g", "steal", "r12"]
WIN = [(0, 100), (100, 200), (200, 400)]
H = 400


def load(arm, s):
    p = OUT / ("%s_s%d" % (arm, s)) / "matches.jsonl.gz"
    return [json.loads(l) for l in gzip.open(p, "rt")] if p.exists() else None


def boot(vals, n=10000, seed=11):
    vals = list(vals); k = len(vals)
    if k < 2:
        return [statistics.fmean(vals) if vals else float("nan")] * 3
    r = random.Random(seed)
    m = sorted(statistics.fmean(vals[r.randrange(k)] for _ in range(k)) for _ in range(n))
    return [statistics.fmean(vals), m[int(.025 * n)], m[int(.975 * n) - 1]]


def hero_hands(r):
    h = r["spec"]["tag"]["hero"]; ph = r["per_hand_net"][h]
    if r["final_stacks"].get(h, 0) > 0:
        return len(ph)
    return max((i for i, x in enumerate(ph) if x != 0), default=-1) + 1


def keyed(R):
    return {(r["spec"]["tag"]["table"], r["spec"]["tag"]["seed"], r["spec"]["tag"]["rot"]): r for r in R if r["status"] == "ok"}


def diff(A, C):
    a, c = keyed(A), keyed(C)
    cl = defaultdict(list)
    for k, r in a.items():
        if k in c:
            cl[(k[0], k[1])].append(r["chip_delta"][r["spec"]["tag"]["hero"]] - c[k]["chip_delta"][c[k]["spec"]["tag"]["hero"]])
    cl = {k: sum(v) / (len(v) * H) for k, v in cl.items() if len(v) == 6}
    seeds = sorted({s for _, s in cl})
    return boot([statistics.fmean(cl[(t, s)] for t in range(4) if (t, s) in cl) for s in seeds]), len(seeds)


def level(R):
    ok = [r for r in R if r["status"] == "ok"]
    v = [r["chip_delta"][r["spec"]["tag"]["hero"]] / H for r in ok]
    return statistics.fmean(v), sum(r["final_stacks"].get(r["spec"]["tag"]["hero"], 0) == 0 for r in ok) / len(ok)


def rungs(R):
    ok = [r for r in R if r["status"] == "ok" and "probe" in r]
    out = {}
    for rung in ("reraise", "steal"):
        rows = []
        for r in ok:
            for x in r["probe"]:
                st = x.get("kind") == "steal"
                if (rung == "steal") == st:
                    rows.append(x)
        fired = [x for x in rows if x.get("fired") and (rung == "steal" or x.get("our") not in ("fold", "call", "check"))]
        o = {"fired": len(fired), "per100_windows": [], "net_per_firing": statistics.fmean(x["net"] for x in fired) if fired else None}
        for lo, hi in WIN:
            hh = sum(max(0, min(hero_hands(r), hi) - lo) for r in ok)
            n = sum(1 for x in fired if lo <= x.get("hand_num", -1) < hi)
            o["per100_windows"].append(100.0 * n / hh if hh else None)
        if rung == "reraise":
            k = [x.get("opener_resp") for x in fired if x.get("opener_resp") is not None]
            o["ghost_fold"] = sum(1 for a in k if a == "fold") / len(k) if k else None
            o["responses"] = len(k)
        else:
            rs = [a for x in fired for _, a in x.get("resp", [])]
            af = [x["all_fold"] for x in fired if x.get("all_fold") is not None]
            o["ghost_fold"] = sum(1 for a in rs if a == "fold") / len(rs) if rs else None
            o["all_fold"] = sum(af) / len(af) if af else None
            o["responses"] = len(rs)
        out[rung] = o
    return out


def main():
    summ = {}
    for s in range(4):
        C = load("control", s)
        if C is None:
            continue
        row = {"control": {"level": level(C)[0], "bust": level(C)[1], "failed": sum(r["status"] != "ok" for r in C)}}
        for arm in ARMS[1:]:
            A = load(arm, s)
            if A is None:
                continue
            d, ns = diff(A, C)
            lv, bu = level(A)
            e = {"diff": d, "seeds": ns, "level": lv, "bust": bu, "failed": sum(r["status"] != "ok" for r in A),
                 "missing_counters": sum(1 for r in A if r["status"] == "ok" and "probe" not in r), "rungs": rungs(A)}
            row[arm] = e
        summ[s] = row
    (OUT / "summary.json").write_text(json.dumps(summ, indent=1))
    f = lambda v: "%+.1f [%+.1f, %+.1f]" % tuple(v)
    for s, row in summ.items():
        print("s=%d control level %.1f bust %.1f%%" % (s, row["control"]["level"], 100 * row["control"]["bust"]))
        for arm in ARMS[1:]:
            if arm in row:
                e = row[arm]
                print("  %-5s %s level %.1f bust %.1f%% failed %d" % (arm, f(e["diff"]), e["level"], 100 * e["bust"], e["failed"]))
                for rg, o in e["rungs"].items():
                    if o["fired"]:
                        print("      %s fired %d windows %s ghost_fold %s net %.0f" % (rg, o["fired"], [round(x, 2) if x is not None else None for x in o["per100_windows"]],
                                                                                 None if o["ghost_fold"] is None else round(o["ghost_fold"], 3), o["net_per_firing"]))


if __name__ == "__main__":
    main()
