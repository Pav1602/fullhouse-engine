"""Analysis helpers for the real-code bench (records from rc.py). Cluster = seed (its six rotations). BB/100 = chips / 400 hands (nominal,
unplayed hands after a bust count 0). Intervals: 95% percentile bootstrap over seeds (bench.scorecard.boot, seed 12345)."""
import json, statistics
from collections import Counter, defaultdict
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
import sys; sys.path.insert(0, str(S2))
from bench.scorecard import boot            # noqa
H = 400

def load(name, scn):
    """records of run rc_<name>_<scn> plus its retry run rc_<name>_retry_<scn> (failed matches re-run from the frozen bundle);
    one record per (seed, rot): an ok record wins over a failed one"""
    best = {}
    for nm in (name, name + "_retry", name + "_ext"):
        p = S2 / "results/runs" / ("rc_%s_%s" % (nm, scn)) / "matches.jsonl"
        if not p.exists():
            continue
        for l in p.read_text().splitlines():
            r = json.loads(l)
            if r["status"] == "ok":
                assert sum(r["chip_delta"].values()) == 0 and "hero" in r["chip_delta"], r["spec"]["match_id"]   # six seats sum to zero; hero = key 'hero'
            t = r["spec"]["tag"]; k = (t["seed"], t["rot"])
            if k not in best or (r["status"] == "ok" and best[k]["status"] != "ok"):
                best[k] = r
    return list(best.values())

def by_seed(recs, seeds=None):
    d = defaultdict(dict)
    for r in recs:
        if r["status"] == "ok":
            t = r["spec"]["tag"]
            if seeds is None or t["seed"] in seeds:
                d[t["seed"]][t["rot"]] = r
    return {s: v for s, v in d.items() if len(v) == 6}

def hero_chips(r):
    return r["chip_delta"]["hero"]

def bb(recs, seeds=None):
    d = by_seed(recs, seeds)
    return boot([statistics.fmean(hero_chips(r) for r in v.values()) / H for s, v in sorted(d.items())]), len(d)

def diff(a_recs, b_recs, seeds=None):
    da, db = by_seed(a_recs, seeds), by_seed(b_recs, seeds)
    common = sorted(set(da) & set(db))
    vals = [statistics.fmean(hero_chips(da[s][k]) - hero_chips(db[s][k]) for k in range(6)) / H for s in common]
    return boot(vals), len(common), common

def bust(recs, seeds=None):
    d = by_seed(recs, seeds)
    ms = [r for v in d.values() for r in v.values()]
    return sum(1 for r in ms if r["final_stacks"].get("hero", 0) == 0) / len(ms) if ms else float("nan")

def hero_hands(r):
    s, n = 10000, 0
    for x in r["per_hand_net"]["hero"]:
        n += 1; s += x
        if s <= 0: break
    return n

def integrity(recs):
    o = {"matches": len(recs), "failed": 0, "with_error": 0, "errors": Counter(), "timeouts": Counter(), "hero_max_s": 0.0, "hero_dec_n": 0}
    for r in recs:
        if r["status"] != "ok":
            o["failed"] += 1; continue
        e = r.get("bot_errors", {})
        if any(v for v in e.values()): o["with_error"] += 1
        for b, v in e.items():
            o["errors"][b] += len(v); o["timeouts"][b] += sum(1 for x in v if x == "timeout")
        hd = (r.get("host_decision") or {}).get("hero")
        if hd: o["hero_max_s"] = max(o["hero_max_s"], hd["max_s"]); o["hero_dec_n"] += hd["n"]
    o["tp_timeout_matches"] = sum(1 for r in recs if r["status"] == "ok" and any(sum(1 for x in v if x == "timeout") for b, v in r.get("bot_errors", {}).items() if b != "hero"))
    return o

def opp_means(recs, seeds=None):
    d = by_seed(recs, seeds); acc = defaultdict(list)
    for v in d.values():
        for r in v.values():
            for b, c in r["chip_delta"].items():
                if b != "hero": acc[b].append(c / H)
    return {b: statistics.fmean(x) for b, x in acc.items()}

def counts(recs, prefix=None, seeds=None):
    """summed debug counters of the hero and hero hands (matches with a dbg record)"""
    d = by_seed(recs, seeds); c, hh, miss = Counter(), 0, 0
    for v in d.values():
        for r in v.values():
            x = (r.get("dbg") or {}).get("hero")
            if not x or not x.get("dbg_replies"): miss += 1; continue
            hh += hero_hands(r)
            for k, n in x["counts"].items():
                if prefix is None or k.startswith(prefix): c[k] += n
    return c, hh, miss

def fmt(t, nd=1):
    return "%+.*f [%+.*f, %+.*f]" % (nd, t[0], nd, t[1], nd, t[2])
