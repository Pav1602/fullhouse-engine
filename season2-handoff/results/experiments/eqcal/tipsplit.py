"""Split ev9b's added calls (c1real.py re-capture, results/runs/ev8_<field>_ev9bd_x) into tipped (e_v < price <= e: the bettor's frequency
changed the answer) and static (e_v >= price: the static value alone would call). e_v recomputed with s9/eq_cal3.py from the captured
cards, board, owed, pot and live opponents (the tables ev9b bundles). Net per call = hero's stack after the hand - stack at the call
(the first added call of a hand carries the hand; a later added call in the same hand is counted inside it, under the first's class).
Also checks that the re-capture reproduces the first run's per-hand nets.

  .venv/bin/python results/experiments/eqcal/tipsplit.py      -> tipsplit.json and a printed table
"""
import collections, json, random, sys
from pathlib import Path

S2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S2))
from s9 import eq_cal3 as E3
from s9.eq_cal import EQC_STREETS

HERE = Path(__file__).resolve().parent


def e_v_of(a):
    raw = E3.eqc3_raw(a["cards"], a["board"])
    owed, pot = a["owed"], a["pot"]
    ratio = owed / float(max(1, pot - owed))
    return E3._EQC3_EV[E3.eqc3_ev_index(E3.eqc3_raw_band(raw), EQC_STREETS.index(a["street"]), E3.eqc3_size_band(ratio), a["n_live"] > 1)] / 1000.0, raw


def band(fv):
    if fv is None:
        return "unmixed"
    return "<=1" if fv <= 1000 else ("1-1.5" if fv <= 1500 else ("1.5-2" if fv <= 2000 else ">2"))


def hero_hands(r):
    stack, n = 10000, 0
    for x in r["per_hand_net"]["hero"]:
        if stack <= 0:
            break
        n += 1
        stack += x
    return n


def boot(cl, key, n=10000, seed=7):
    ks = sorted(cl)
    num = [cl[k].get(key, 0.0) for k in ks]
    den = [cl[k]["hands"] for k in ks]
    pt = sum(num) / max(1, sum(den)) * 100
    rng = random.Random(seed)
    bs = sorted(sum(num[i] for i in idx) / max(1, sum(den[i] for i in idx)) * 100 for idx in ([rng.randrange(len(ks)) for _ in ks] for _ in range(n)))
    return [round(pt, 2), round(bs[int(.025 * n)], 2), round(bs[int(.975 * n) - 1], 2)]


def main():
    out = {}
    for f in ("rival", "ghost4", "house5ref"):
        p = S2 / "results/runs" / ("ev8_%s_ev9bd_x" % f) / "matches.jsonl"
        if not p.exists():
            continue
        first = {}
        p0 = S2 / "results/runs" / ("ev8_%s_ev9bd" % f) / "matches.jsonl"
        if p0.exists():
            first = {json.loads(l)["spec"]["match_id"]: json.loads(l) for l in p0.read_text().splitlines()}
        same = diff = 0
        cl = collections.defaultdict(lambda: collections.defaultdict(float))
        cnt = collections.Counter()
        chk = collections.Counter()
        for l in p.read_text().splitlines():
            r = json.loads(l)
            if r.get("status") != "ok" or any(v for v in (r.get("bot_errors") or {}).values()):
                continue
            o = first.get(r["spec"]["match_id"])
            if o is not None:
                same += o["per_hand_net"] == r["per_hand_net"]
                diff += o["per_hand_net"] != r["per_hand_net"]
            t = r["spec"]["tag"]
            c = cl[(t["table"], t["seed"])]
            c["hands"] += hero_hands(r)
            seen = set()
            for a in r.get("added", []):
                ev, raw = e_v_of(a)
                price = a["price_m"] / 1000.0
                e = a["e"] / 1000.0
                chk["raw_match"] += abs(round(1000 * raw) - a["raw"]) <= 1
                chk["n"] += 1
                cls = "tipped" if ev < price else "static"
                a["cls"] = cls
                if a["hand"] in seen or a["net"] is None:
                    continue
                seen.add(a["hand"])
                v = a["net"] / 100.0
                for k in (cls, cls + "|" + a["street"], cls + "|fv" + band(a["fv"])):
                    c[k] += v
                    cnt[k] += 1
        res = {"matches_same_as_first_run": same, "matches_differing": diff, "raw_check": dict(chk), "hero_hands": int(sum(c["hands"] for c in cl.values()))}
        for k in sorted(cnt):
            res[k] = {"n": cnt[k], "bb100": boot(cl, k), "bb_per_call": round(sum(c[k] for c in cl.values()) / cnt[k], 2)}
        out[f] = res
    json.dump(out, open(HERE / "tipsplit.json", "w"), indent=1)
    for f, r in out.items():
        print(f, {k: v for k, v in r.items() if not isinstance(v, dict) or k == "raw_check"})
        for k, v in r.items():
            if isinstance(v, dict) and "n" in v and k != "raw_check":
                print("   %-22s n=%-5d %s  per call %+.2f BB" % (k, v["n"], v["bb100"], v["bb_per_call"]))


if __name__ == "__main__":
    main()
