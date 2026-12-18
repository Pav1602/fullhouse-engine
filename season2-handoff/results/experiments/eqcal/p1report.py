"""P1 for ev9e (pressure table: hero, x03, t01, t05, t06, t09; seeds 1401-1420 x 6 rotations), from results/experiments/eqcal/press/.

  .venv/bin/python results/experiments/eqcal/p1report.py     -> p1.json and a printed table

(a) realised result of ev9e's added calls whose bettor (last bet or raise before the call) is x03: BB per call and BB per 100 hero hands,
    bootstrap over seeds (six rotations each); first added call of each hand (its net carries the hand). Bar: positive at the point.
(b) chips won by x03's four postflop lines (cbet, probe, turn, river) from the hero seat, per 100 hero hands; the method of
    mirror_x01/x03_pressure/item1.py (a fired hand counts against the hero seat when the hero took a non-fold action; chips = minus
    the hero's hand result). ev8b: adaptive from the operator's item1.txt (+7.40), lines-only from press/records_ev8b_dbg_lines (our
    re-play with the instrumented lines-only copy). Bar: ev9e at most half of ev8b, in each arm.
(c) damage D = hero BB/100 against base-only x03 minus against the arm, paired by seed (information; ev8b 19.6 adaptive, 9.7 lines).
"""
import collections, gzip, json, math, random, statistics, sys
from pathlib import Path

S2 = Path(__file__).resolve().parents[3]
P = S2 / "results/experiments/eqcal/press"
sys.path.insert(0, str(S2 / "results/experiments/eqcal"))
from twobet import bettor_at

LINES = ("cbet", "probe", "turn", "river")
EV8B_ADAPTIVE_LINES = 7.40          # x03_pressure/item1.txt: 2.92 + 2.41 + 1.07 + 1.00


def load(hero, arm):
    f = P / ("records_%s_%s.jsonl" % (hero, arm))
    out = []
    for l in f.read_text().splitlines():
        r = json.loads(l)
        if "error" in r or any(r["errors"].values()):
            continue
        tag = "%s_%s_s%d_r%d" % (hero, arm, r["seed"], r["rot"])
        r["hands_full"] = json.load(gzip.open(P / (tag + ".hands.json.gz"), "rt"))["hands"]
        r["err"] = P / (tag + ".x03.err")
        out.append(r)
    return out


def hero_hands(r):
    return sum(1 for h in r["hands_full"] if "hero" in h["final_stacks"] and (h["hand_num"] == 0 or True))


def lines_from_hero(recs):
    tot, hh = 0.0, 0
    for r in recs:
        hands = {h["hand_num"]: h for h in r["hands_full"]}
        hh += sum(1 for h in hands.values() if "hero" in h["final_stacks"])

        def delta(n):
            cur = hands.get(n, {}).get("final_stacks", {}).get("hero")
            prev = hands[n - 1]["final_stacks"].get("hero") if n > 0 and (n - 1) in hands else (10000 if n == 0 else None)
            return None if cur is None or prev is None else cur - prev
        for l in open(r["err"]):
            try:
                e = json.loads(l)
            except Exception:
                continue
            if "fire" not in e:
                continue
            n = e["fire"]
            h = hands.get(n)
            if h is None:
                continue
            vol = {x["bot_id"] for x in h["events"] if x["type"] == "action" and x["action"] != "fold"}
            for ln, _ in e["lines"]:
                if ln in LINES and "hero" in vol:
                    d = delta(n)
                    if d is not None:
                        tot += -d
    return tot / 100.0 / max(1, hh) * 100, hh


def score_by_seed(recs):
    d = collections.defaultdict(list)
    for r in recs:
        d[r["seed"]].append((r["fs"][-1].get("hero", 0) if r["fs"] else 10000) - 10000)
    return {s: sum(v) / len(v) / 400 for s, v in d.items() if len(v) == 6}


def ci(x):
    n = len(x); m = sum(x) / n
    return m, (2.093 if n == 20 else 1.96) * statistics.stdev(x) / math.sqrt(n)


def calls_vs_x03(recs, nb=5000):
    rows = []
    for r in recs:
        hands = {h["hand_id"]: h for h in r["hands_full"]}
        seen = set()
        for a in r["added"]:
            if a["hand_id"] in seen or a.get("net") is None:
                continue
            seen.add(a["hand_id"])
            b, folded = bettor_at(hands[a["hand_id"]], a.get("k"))
            rows.append({"seed": r["seed"], "x03": b == "x03", "net": a["net"] / 100.0, "street": a["street"], "folded_later": folded})
    HH = collections.Counter()
    for r in recs:
        HH[r["seed"]] += sum(1 for h in r["hands_full"] if "hero" in h["final_stacks"])
    out = {}
    for name, sel in (("x03", lambda x: x["x03"]), ("others", lambda x: not x["x03"])):
        rs = [x for x in rows if sel(x)]
        by = collections.defaultdict(list)
        for x in rs:
            by[x["seed"]].append(x["net"])
        seeds = sorted(HH)
        rng = random.Random(7)
        bs_c, bs_h = [], []
        for _ in range(nb):
            s = [rng.choice(seeds) for _ in seeds]
            v = [y for k in s for y in by.get(k, [])]
            bs_c.append(sum(v) / max(1, len(v)))
            bs_h.append(sum(v) / max(1, sum(HH[k] for k in s)) * 100)
        bs_c.sort(); bs_h.sort()
        H = sum(HH.values())
        out[name] = {"n": len(rs), "per100": round(len(rs) / H * 100, 2), "bb_per_call": round(sum(x["net"] for x in rs) / max(1, len(rs)), 2),
                     "ci_call": [round(bs_c[int(.025 * nb)], 2), round(bs_c[int(.975 * nb) - 1], 2)],
                     "bb100": round(sum(x["net"] for x in rs) / H * 100, 2), "ci_bb100": [round(bs_h[int(.025 * nb)], 2), round(bs_h[int(.975 * nb) - 1], 2)],
                     "folded_later": round(sum(x["folded_later"] for x in rs) / max(1, len(rs)), 3)}
    return out


def main():
    res = {}
    e8l = load("ev8b_dbg", "lines")
    ev8b_lines = lines_from_hero(e8l)[0]
    base = score_by_seed(load("ev9e", "base"))
    res["ev9e_base_hero_bb100"] = round(sum(base.values()) / len(base), 2)
    for arm, ref in (("adaptive", EV8B_ADAPTIVE_LINES), ("lines", ev8b_lines)):
        recs = load("ev9e", arm)
        ln, hh = lines_from_hero(recs)
        sc = score_by_seed(recs)
        ss = sorted(set(sc) & set(base))
        D = ci([base[s] - sc[s] for s in ss])
        res[arm] = {"matches": len(recs), "hero_hands": hh, "calls": calls_vs_x03(recs), "lines_from_hero": round(ln, 2), "ev8b_lines_from_hero": round(ref, 2),
                    "bar_b_pass": ln <= ref / 2.0, "D": [round(D[0], 1), round(D[1], 1)], "hero_bb100": round(sum(sc.values()) / len(sc), 2),
                    "hero_busts": sum(1 for r in recs if (r["fs"][-1].get("hero", 0) if r["fs"] else 0) <= 0)}
        res[arm]["bar_a_pass"] = res[arm]["calls"]["x03"]["bb100"] > 0
    json.dump(res, open(S2 / "results/experiments/eqcal/p1.json", "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
