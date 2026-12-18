"""Pressure table, ev9e against ev8b, pooled over seeds 1401-1440 (records already held; no new matches).

  .venv/bin/python results/experiments/eqcal/pool40.py      -> pool40.json and a printed table

1. Paired match-level difference ev9e - ev8b by seat group (hero; x03; t01+t05+t06+t09 summed), BB/100 (chips / 400 per match, mean of
   six rotations per seed), 95% interval over seeds (t, 39 df).
2. Hero result in hands where ev9e did NOT add a call, split by whether x03 took a non-fold action in the hand, BB per 100 hero hands,
   against ev8b's hands with the same hand numbers left out (same deals while the seats alive agree), same split; paired by seed.
Sources: ev9e: press/records_ev9e_<arm> (+ hands). ev8b: adaptive 1401-1420 = operator's x03_pressure/records.jsonl (ev8b_dbg,
adaptive; per-hand final stacks and non-fold actors), adaptive 1421-1440 and lines-only 1401-1440 = press/records_ev8b_dbg_<arm>.
"""
import collections, gzip, json, math, statistics
from pathlib import Path

S2 = Path(__file__).resolve().parents[3]
P = S2 / "results/experiments/eqcal/press"
OP = S2 / "results/experiments/mirror_x01/x03_pressure/records.jsonl"
RIV = ("t01", "t05", "t06", "t09")


def ours(hero, arm):
    """-> {(seed, rot): {"fs": [final stacks per hand], "vol": [non-fold actors per hand], "added_hands": set of hand numbers}}"""
    out = {}
    for l in (P / ("records_%s_%s.jsonl" % (hero, arm))).read_text().splitlines():
        r = json.loads(l)
        if "error" in r or any(r["errors"].values()):
            continue
        tag = "%s_%s_s%d_r%d" % (hero, arm, r["seed"], r["rot"])
        hands = json.load(gzip.open(P / (tag + ".hands.json.gz"), "rt"))["hands"]
        out[(r["seed"], r["rot"])] = {"fs": [h["final_stacks"] for h in hands],
                                      "vol": [{e["bot_id"] for e in h["events"] if e["type"] == "action" and e["action"] != "fold"} for h in hands],
                                      "added_hands": {a["hand"] for a in r["added"]}}
    return out


def operator(hero, arm):
    out = {}
    for l in OP.read_text().splitlines():
        r = json.loads(l)
        if r["hero"] == hero and r["arm"] == arm:
            out[(r["seed"], r["rot"])] = {"fs": [h["fs"] for h in r["hands"]], "vol": [set(h["vol"]) for h in r["hands"]], "added_hands": set()}
    return out


def seat_bb100(m, who):
    fin = m["fs"][-1] if m["fs"] else {}
    return sum(fin.get(w, 0) - 10000 for w in who) / 400.0


def hand_split(m, skip=None):
    """hero chips per class over hands (no added call): {"x03": chips, "nox03": chips, "hands": hero hands}. skip = hand numbers to leave
    out (default: this match's own added calls). For ev8b the paired ev9e match's added-call hand numbers are left out: decks are seeded
    by hand number, so these are the same deals (ev8b folded there; counting them would charge ev8b's fold losses to the comparison)."""
    prev = 10000
    acc = collections.Counter()
    for i, (fs, vol) in enumerate(zip(m["fs"], m["vol"])):
        if prev <= 0:
            break
        cur = fs.get("hero", 0)
        acc["hands"] += 1
        if i not in (m["added_hands"] if skip is None else skip):
            acc["x03" if "x03" in vol else "nox03"] += cur - prev
        prev = cur
    return acc


def ci(x):
    n = len(x)
    m = sum(x) / n
    return [round(m, 2), round(2.023 * statistics.stdev(x) / math.sqrt(n), 2), n]


def main():
    res = {}
    for arm in ("adaptive", "lines"):
        e9 = ours("ev9e", arm)
        e8 = ours("ev8b_dbg", arm)
        if arm == "adaptive":
            op = operator("ev8b_dbg", "adaptive")
            for k, v in op.items():
                e8.setdefault(k, v)
        seeds = sorted({s for s, _ in e9} & {s for s, _ in e8})
        seeds = [s for s in seeds if all((s, r) in e9 and (s, r) in e8 for r in range(6))]
        o = {"seeds": len(seeds)}
        for name, who in (("hero", ("hero",)), ("x03", ("x03",)), ("rivals", RIV)):
            d = [sum(seat_bb100(e9[(s, r)], who) - seat_bb100(e8[(s, r)], who) for r in range(6)) / 6 for s in seeds]
            o["diff_" + name] = ci(d)
        for cls in ("x03", "nox03"):
            d = []
            for s in seeds:
                a9 = collections.Counter(); a8 = collections.Counter()
                for r in range(6):
                    a9.update(hand_split(e9[(s, r)])); a8.update(hand_split(e8[(s, r)], skip=e9[(s, r)]["added_hands"]))
                d.append(a9[cls] / 100 / a9["hands"] * 100 - a8[cls] / 100 / a8["hands"] * 100)
            o["no_added_call_" + cls] = ci(d)
        res[arm] = o
    json.dump(res, open(S2 / "results/experiments/eqcal/pool40.json", "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
