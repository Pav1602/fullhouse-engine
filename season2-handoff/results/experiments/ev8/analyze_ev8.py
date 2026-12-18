"""Paired analysis. .venv/bin/python results/experiments/ev8/analyze_ev8.py FIELD REF BUILD [BUILD...] [--seeds a-b]
Records results/runs/ev8_<FIELD>_<build>{,_retry1,_retry2}/matches.jsonl; per (table,seed,rot) a clean record (ok, no bot_errors at any seat) is preferred.
Cluster = (table, seed) mean over six rotations; interval = bootstrap over clusters (10000, 95%). BB/100 = chips/400 for 400 hands (1 BB = 100 chips); first 100 hands = chips/100."""
import json, random, statistics, sys
from collections import defaultdict
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
def boot(v, n=10000, seed=7):
    v = list(v); k = len(v); r = random.Random(seed)
    m = sorted(statistics.fmean(v[r.randrange(k)] for _ in range(k)) for _ in range(n))
    return statistics.fmean(v), m[int(.025 * n)], m[int(.975 * n) - 1]
def f(t): return "%+.1f [%+.1f, %+.1f]" % t
def bad(r): return r["status"] != "ok" or any(v for v in (r.get("bot_errors") or {}).values())
def load(field, build):
    best = {}
    for suf in ("", "_retry1", "_retry2"):
        p = S2 / "results/runs" / ("ev8_%s_%s%s" % (field, build, suf)) / "matches.jsonl"
        if not p.exists(): continue
        for l in p.read_text().splitlines():
            r = json.loads(l); t = r["spec"]["tag"]; k = (t["table"], t["seed"], t["rot"])
            if k not in best or (bad(best[k]) and not bad(r)) or suf: best[k] = r if (not bad(r) or bad(best.get(k, r))) else best[k]
    return best
import os
SEEDS = tuple(int(x) for x in os.environ.get('SEEDS', '0-99999').split('-'))
def clusters(D):
    c = defaultdict(dict)
    for (tb, s, rot), r in D.items():
        if not bad(r) and SEEDS[0] <= s <= SEEDS[1]: c[(tb, s)][rot] = r
    return {k: v for k, v in c.items() if len(v) == 6}
def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--") and ":" not in x]; field, ref, others = a[0], a[1], a[2:]
    D = {b: load(field, b) for b in [ref] + others}; C = {b: clusters(D[b]) for b in D}
    print("field %s; build: clean clusters (table,seed) / bad records after retries" % field)
    for b in D: print("  %-18s %d clusters, %d unresolved-bad" % (b, len(C[b]), sum(1 for r in D[b].values() if bad(r))))
    def stat(b, keys, fn): return [statistics.fmean(fn(C[b][k][rot]) for rot in range(6)) for k in keys]
    full = lambda r: r["chip_delta"]["hero"] / 400
    h100 = lambda r: sum(r["per_hand_net"]["hero"][:100]) / 100
    bust = lambda r: 1.0 if r["final_stacks"].get("hero", 0) == 0 else 0.0
    for b in [ref] + others:
        ks = sorted(set(C[ref]) & set(C[b]))
        print("%-18s n=%d level %s  hands1-100 %s  bust %.3f" % (b, len(ks), f(boot(stat(b, ks, full))), f(boot(stat(b, ks, h100))), statistics.fmean(stat(b, ks, bust))))
    for b in others:
        ks = sorted(set(C[ref]) & set(C[b]))
        d = lambda fn: boot([x - y for x, y in zip(stat(b, ks, fn), stat(ref, ks, fn))])
        print("%s - %s: n=%d seeds-clusters  full %s   hands1-100 %s   bust diff %+.3f" % (b, ref, len(ks), f(d(full)), f(d(h100)), statistics.fmean(x - y for x, y in zip(stat(b, ks, bust), stat(ref, ks, bust)))))
    # contribution to BB/100 (chips/400) of the hands dealt to 6-5, 4-3 and 2 players (alive = stack > 0 before the hand)
    def split(r):
        ids = list(r["per_hand_net"]); st = {b: 10000 for b in ids}; out = [0.0, 0.0, 0.0]
        for h in range(len(r["per_hand_net"]["hero"])):
            n = sum(1 for b in ids if st[b] > 0)
            if st["hero"] > 0 and n >= 2: out[0 if n >= 5 else 1 if n >= 3 else 2] += r["per_hand_net"]["hero"][h] / 400
            for b in ids: st[b] += r["per_hand_net"][b][h]
        return out
    for pair in ([(b, ref) for b in others] + [(x.split(":")[0], x.split(":")[1]) for x in sys.argv if ":" in x and not x.startswith("--")]):
        A_, B_ = pair
        if A_ not in C or B_ not in C: continue
        ks = sorted(set(C[A_]) & set(C[B_]))
        print("%s - %s: n=%d  full %s   hands1-100 %s   bust diff %+.3f" % (A_, B_, len(ks), f(boot([x - y for x, y in zip(stat(A_, ks, full), stat(B_, ks, full))])), f(boot([x - y for x, y in zip(stat(A_, ks, h100), stat(B_, ks, h100))])), statistics.fmean(x - y for x, y in zip(stat(A_, ks, bust), stat(B_, ks, bust)))))
        for i, nm in enumerate(("6-5 players", "4-3 players", "2 players")):
            print("  split %s - %s, hands dealt to %s: %s" % (A_, B_, nm, f(boot([statistics.fmean(split(C[A_][k][rot])[i] for rot in range(6)) - statistics.fmean(split(C[B_][k][rot])[i] for rot in range(6)) for k in ks]))))
    for b in D:
        first = sum(1 for (tb, s_, rot), r in D[b].items() if False)
        main_p = S2 / "results/runs" / ("ev8_%s_%s" % (field, b) ) / "matches.jsonl"
        nb = sum(1 for l in main_p.read_text().splitlines() if bad(json.loads(l))) if main_p.exists() else 0
        print("  %s: records in first pass with status!=ok or a bot error at any seat (excluded and re-run): %d" % (b, nb))
main()
