"""Paired result of seated_count (on) minus flags-off ev6. Unit: BB/100 = chips per hand (100-chip big blind) with H = 400 hands per match as in analyze_ev6.py; per seed = mean over the six rotations of the paired chip
difference; interval = bootstrap of seeds (10,000 resamples, fixed seed). Bands: players dealt in at the hand (a bot is out from the hand after its cumulative net reaches -10,000); the band parts add up to the total."""
import collections, gzip, json, random, sys
from pathlib import Path
R = Path(__file__).resolve().parent / "runs"; H = 400
def load(arm, which):
    f = R / ("seated_%s_%s.jsonl.gz" % (arm, which))
    return [json.loads(l) for l in gzip.open(f, "rt")] if f.exists() else None
def band(n): return "6-5" if n >= 5 else ("4-3" if n >= 3 else "2")
def parts(r):
    ph = r["per_hand_net"]; cum = {b: 0 for b in ph}; out = collections.Counter(); hands = collections.Counter()
    for h in range(len(ph["hero"])):
        n = sum(1 for b in ph if 10000 + cum[b] > 0); k = band(n)
        out[k] += ph["hero"][h]; hands[k] += 1
        for b in ph: cum[b] += ph[b][h]
    return out, hands
def key(r): t = r["spec"]["tag"]; return (t["table"], t["seed"], t["rot"])
def boot(v, B=10000):
    rng = random.Random(7); v = list(v); n = len(v); m = sorted(sum(rng.choice(v) for _ in range(n)) / n for _ in range(B)); return sum(v) / n, m[int(.025 * B)], m[int(.975 * B)]
def ci(t): return "%+.1f [%+.1f, %+.1f]" % t
def run(which):
    A, B = load("base", which), load("on", which)
    if A is None or B is None: return None
    a = {key(r): r for r in A}; b = {key(r): r for r in B}; ks = sorted(set(a) & set(b))
    per = collections.defaultdict(lambda: collections.defaultdict(list)); busts = collections.Counter(); tot = collections.defaultdict(list)
    for k in ks:
        pa, ha = parts(a[k]); pb, hb = parts(b[k]); d = b[k]["chip_delta"]["hero"] - a[k]["chip_delta"]["hero"]
        per["total"][k[1]].append(d / H)
        for bd in ("6-5", "4-3", "2"): per[bd][k[1]].append((pb[bd] - pa[bd]) / H); busts["hands_" + bd + "_base"] += ha[bd]; busts["hands_" + bd + "_on"] += hb[bd]
        for arm, r in (("base", a[k]), ("on", b[k])):
            busts[arm + "_hero_bust"] += r["final_stacks"]["hero"] == 0; busts[arm + "_matches"] += 1
            busts[arm + "_opp_bust"] += sum(1 for x, v in r["final_stacks"].items() if x != "hero" and v == 0); busts[arm + "_opp_n"] += 5
    out = {"matches_paired": len(ks)}
    for name, d in per.items(): out[name] = ci(boot([sum(v) / len(v) for v in d.values()]))
    out["bust"] = {arm: {"hero_bust_rate": round(busts[arm + "_hero_bust"] / busts[arm + "_matches"], 4), "opp_bust_rate": round(busts[arm + "_opp_bust"] / busts[arm + "_opp_n"], 4)} for arm in ("base", "on")}
    out["hands_by_band_base"] = {bd: busts["hands_%s_base" % bd] for bd in ("6-5", "4-3", "2")}; out["hands_by_band_on"] = {bd: busts["hands_%s_on" % bd] for bd in ("6-5", "4-3", "2")}
    return out
res = {w: run(w) for w in ("forecast", "ghost4")}
exc = Path(R.parent / "seated_excluded.jsonl"); res["excluded_matches"] = sum(1 for _ in open(exc)) if exc.exists() else 0
print(json.dumps(res, indent=1))
