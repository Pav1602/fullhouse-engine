"""Rate vs occupancy decomposition of ev8b - ev3g in standard play (rival develop field, seeds 501-620, stored arms results/runs/ev8_rival_{ev3g,ev8b}; clean records; none naming t02/t04/t07/t10).
Cells = players dealt in x hero stack band (phase_split.py) plus 'out' (the rest of the 400 hand slots: hero busted or table over; rate 0).
Per build: H_c = hero hands in cell per 400-hand match, r_c = BB per hand in the cell (pooled over the arm).
rate = sum_c H_c(ev3g) * (r_c(ev8b) - r_c(ev3g));  occupancy = sum_c (H_c(ev8b) - H_c(ev3g)) * r_c(ev8b);  rate + occupancy = level difference exactly.
(If ev8b never visits a cell ev3g does, r_c(ev8b) is taken as r_c(ev3g).) Unit: BB/100 of a 400-hand match = BB per match / 4. Bootstrap over seeds (10,000), seed = mean of its six rotations.
.venv/bin/python results/experiments/statebench/decompose.py > results/experiments/statebench/decompose.txt"""
import json, random, statistics
from collections import defaultdict
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
FORB = ("t02", "t04", "t07", "t10")
STK = [("<50", 0, 50), ("50-80", 50, 80), ("80-120", 80, 120), ("120-200", 120, 200), (">200", 200, 1e9)]
def bad(r): return r["status"] != "ok" or any(v for v in (r.get("bot_errors") or {}).values())
def band(s): return next(l for l, lo, hi in STK if lo <= s < hi)
def load(b):
    per = defaultdict(lambda: defaultdict(lambda: [0, 0.0]))       # seed -> cell -> [hands, chips] summed over its matches
    nm = defaultdict(int)
    for l in open(S2 / ("results/runs/ev8_rival_%s/matches.jsonl" % b)):
        r = json.loads(l)
        if bad(r) or any(f in json.dumps([r["spec"]["bots"], r["spec"]["ids"]]) for f in FORB): continue
        s = r["spec"]["tag"]["seed"]; nm[s] += 1
        ids = list(r["per_hand_net"]); st = {x: 10000 for x in ids}; dealt = 0
        for h in range(len(r["per_hand_net"]["hero"])):
            n = sum(1 for x in ids if st[x] > 0)
            if st["hero"] > 0 and n >= 2:
                c = (n, band(st["hero"] / 100)); per[s][c][0] += 1; per[s][c][1] += r["per_hand_net"]["hero"][h] / 100; dealt += 1
            for x in ids: st[x] += r["per_hand_net"][x][h]
        per[s]["out"][0] += len(r["per_hand_net"]["hero"]) - dealt
    return per, nm
def decomp(pg, pb, ng, nb, seeds):
    cells = set()
    for s in seeds: cells |= set(pg[s]) | set(pb[s])
    out = {}
    tot = {}
    for nm, P, N in (("g", pg, ng), ("b", pb, nb)):
        Hs = defaultdict(float); Cs = defaultdict(float); M = sum(N[s] for s in seeds)
        for s in seeds:
            for c, (h, ch) in P[s].items(): Hs[c] += h; Cs[c] += ch
        tot[nm] = (Hs, Cs, M)
    (Hg, Cg, Mg), (Hb, Cb, Mb) = tot["g"], tot["b"]
    for c in cells:
        hg, hb = Hg[c] / Mg, Hb[c] / Mb
        rg = Cg[c] / Hg[c] if Hg[c] else 0.0
        rb = Cb[c] / Hb[c] if Hb[c] else rg
        out[c] = ((hg * (rb - rg)) / 4, ((hb - hg) * rb) / 4)          # BB/100 of a 400-hand match
    return out
def main():
    pg, ng = load("ev3g"); pb, nb = load("ev8b")
    seeds = sorted(set(pg) & set(pb)); print("seeds", len(seeds), "matches ev3g/ev8b", sum(ng[s] for s in seeds), sum(nb[s] for s in seeds))
    base = decomp(pg, pb, ng, nb, seeds)
    R, O = sum(v[0] for v in base.values()), sum(v[1] for v in base.values())
    rnd = random.Random(3); bs = []
    for _ in range(10000):
        sm = [seeds[rnd.randrange(len(seeds))] for _ in seeds]
        # resample with repetition: relabel via lists
        d = decomp_list(pg, pb, ng, nb, sm); bs.append((sum(v[0] for v in d.values()), sum(v[1] for v in d.values())))
    def ci(k): v = sorted(x[k] for x in bs); return v[250], v[9749]
    print("level difference (rate + occupancy): %+.1f" % (R + O))
    print("RATE effect      %+.1f [%+.1f, %+.1f] BB/100" % ((R,) + ci(0)))
    print("OCCUPANCY effect %+.1f [%+.1f, %+.1f] BB/100" % ((O,) + ci(1)))
    print("OCCUPANCY includes the 'out' cell: %+.1f" % base["out"][1])
    for k, nm in ((0, "rate"), (1, "occupancy")):
        print("\nfive largest cells by |%s| contribution (BB/100):" % nm)
        for c, v in sorted(base.items(), key=lambda kv: -abs(kv[1][k]))[:5]: print("  %-18s %+.2f" % (str(c), v[k]))
def decomp_list(pg, pb, ng, nb, sm):
    # seeds repeated: weight by multiplicity
    cnt = defaultdict(int)
    for s in sm: cnt[s] += 1
    def agg(P, N):
        H = defaultdict(float); C = defaultdict(float); M = 0
        for s, k in cnt.items():
            M += k * N[s]
            for c, (h, ch) in P[s].items(): H[c] += k * h; C[c] += k * ch
        return H, C, M
    Hg, Cg, Mg = agg(pg, ng); Hb, Cb, Mb = agg(pb, nb); out = {}
    for c in set(Hg) | set(Hb):
        hg, hb = Hg[c] / Mg, Hb[c] / Mb; rg = Cg[c] / Hg[c] if Hg[c] else 0.0; rb = Cb[c] / Hb[c] if Hb[c] else rg
        out[c] = ((hg * (rb - rg)) / 4, ((hb - hg) * rb) / 4)
    return out
main()
