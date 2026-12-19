"""Phase split of the stored standard-mode arms. .venv/bin/python results/experiments/reset/phase_split.py > results/experiments/reset/phase_split.txt
Records: results/runs/ev8_rival_{ev3g,ev8b} (seeds 501-620) and ev8_ghost4_{ev3g,ev8b} (seeds 501-520); clean records only (status ok, no bot_errors).
Any record whose bots/ids mention t02, t04, t07 or t10 is dropped (count printed). Nothing from gate2 or g2_* is read.
Per hand (rebuilt from per_hand_net, start 10,000 each): players dealt in = stacks > 0 before the hand, hero stack in BB (1 BB = 100 chips); hero must be alive and >= 2 alive.
BB/100 = sum of hero chips / hands / 1 (chips per hand = BB/100). Interval: bootstrap over matches (10,000 resamples, ratio of sums); share = cell chips / hero total chips."""
import json, random, statistics
from collections import defaultdict
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
FORB = ("t02", "t04", "t07", "t10")
STK = [("<50", 0, 50), ("50-80", 50, 80), ("80-120", 80, 120), ("120-200", 120, 200), (">200", 200, 1e9)]
HND = [("1-50", 0, 50), ("51-150", 50, 150), ("151-400", 150, 400)]
def bad(r): return r["status"] != "ok" or any(v for v in (r.get("bot_errors") or {}).values())
def load(field, build):
    out, dropped = [], 0
    for l in open(S2 / ("results/runs/ev8_%s_%s/matches.jsonl" % (field, build))):
        r = json.loads(l)
        if bad(r): continue
        if any(f in json.dumps([r["spec"]["bots"], r["spec"]["ids"]]) for f in FORB): dropped += 1; continue
        out.append(r)
    return out, dropped
def cells(r):
    """yield (n_in, stack_bb, hand_num, chips) for each hero hand"""
    ids = list(r["per_hand_net"]); st = {b: 10000 for b in ids}
    for h in range(len(r["per_hand_net"]["hero"])):
        n = sum(1 for b in ids if st[b] > 0)
        if st["hero"] > 0 and n >= 2: yield n, st["hero"] / 100, h, r["per_hand_net"]["hero"][h]
        for b in ids: st[b] += r["per_hand_net"][b][h]
def boot(per_match, nres=3000):
    """per_match: list of (chips, hands). ratio of sums, bootstrap over matches"""
    rnd = random.Random(11); k = len(per_match); vals = []
    for _ in range(nres):
        s = [per_match[rnd.randrange(k)] for _ in range(k)]; H = sum(x[1] for x in s)
        if H: vals.append(sum(x[0] for x in s) / H)
    vals.sort(); return vals[int(.025 * len(vals))], vals[int(.975 * len(vals)) - 1]
def table(recs, key, labels, title):
    tot = sum(x[3] for r in recs for x in cells(r)); N = len(recs)
    acc = defaultdict(lambda: [[0, 0] for _ in range(N)])
    for i, r in enumerate(recs):
        for n, s, h, c in cells(r):
            k = key(n, s, h)
            acc[k][i][0] += c; acc[k][i][1] += 1
    print("  " + title)
    rows = []
    for k in labels:
        pm = acc[k]; H = sum(x[1] for x in pm); C = sum(x[0] for x in pm)
        if H < 1: continue
        lo, hi = boot([x for x in pm if x[1]]) if sum(1 for x in pm if x[1]) > 2 else (float("nan"),) * 2
        rows.append((k, H, C / H, lo, hi, C / tot if tot else float("nan"), C))
        print("    %-14s hands %7d  %+7.1f [%+7.1f, %+7.1f] BB/100   share of total %+6.1f%%" % (str(k), H, C / H, lo, hi, 100 * C / tot))
    return rows
def main():
    big = {}
    for field, label in (("rival", "RIVAL develop field, seeds 501-620"), ("ghost4", "GHOST unit, seeds 501-520")):
        for b in ("ev3g", "ev8b"):
            recs, dr = load(field, b)
            tot = sum(x[3] for r in recs for x in cells(r)); hh = sum(1 for r in recs for x in cells(r))
            print("\n== %s, %s: %d clean matches (dropped for forbidden bots: %d), hero hands %d, total %+.1f BB/100" % (label, b, len(recs), dr, hh, tot / hh))
            sk = lambda n, s, h: (n, next(l for l, lo, hi in STK if lo <= s < hi))
            rows = table(recs, sk, [(n, l) for n in (6, 5, 4, 3, 2) for l, _, _ in STK], "players dealt in x hero stack (BB)")
            big[(field, b)] = rows
            table(recs, lambda n, s, h: next(l for l, lo, hi in HND if lo <= h < hi), [l for l, _, _ in HND], "hand number")
            table(recs, lambda n, s, h: n, [6, 5, 4, 3, 2], "players dealt in")
    print("\n== four largest cells by |share of total| per field and build")
    for (f, b), rows in big.items():
        top = sorted(rows, key=lambda x: -abs(x[6]))[:4]
        print("  %s %s: " % (f, b) + "; ".join("%s %d hands %+.1f BB/100 share %+.0f%%" % (k, H, m, 100 * sh) for k, H, m, lo, hi, sh, C in top))
main()
