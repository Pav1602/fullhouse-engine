"""Close-out diagnostic for ev9e (rejected at P2): realised result of ev9e's added calls by the bettor's bot, on house5ref and ghost4,
and within each unit by static (e_v >= price: the static table alone would call) against tipped (e_v < price: the bettor's frequency
changed the answer). Records: results/runs/ev8_<field>_ev9ed/matches.jsonl (c1real.py, added calls) and hands/ (full hand logs).
Bettor = the last seat to bet or raise on the call's street before hero's call of that size. Bot = the seat's bot folder name with any
seat-copy suffix (-sN, _N) removed. Net per call as c1report.py: first added call of a hand carries the hand.
No new matches.

  .venv/bin/python results/experiments/eqcal/bettorsplit.py    -> bettorsplit.json and a printed table
"""
import collections, gzip, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
S2 = HERE.parents[2]
sys.path.insert(0, str(HERE))
from tipsplit import e_v_of  # noqa: E402

AGG = ("bet", "raise", "all_in", "allin")


def base(path):
    return re.sub(r"(-s\d+)$", "", Path(path).name)


def bettor(hand, street, owed):
    last, cands = None, []
    for ev in hand["events"]:
        if ev.get("type") != "action" or ev.get("street") != street:
            continue
        if ev["bot_id"] == "hero":
            if ev["action"] == "call":
                cands.append((abs(ev["amount"] - owed), last))
            continue
        if ev["action"] in AGG:
            last = ev["bot_id"]
    if not cands:
        return None
    return min(cands, key=lambda c: c[0])[1]


def main():
    out = {}
    for f in ("house5ref", "ghost4"):
        d = S2 / "results/runs" / ("ev8_%s_ev9ed" % f)
        seen_m = set()
        agg = collections.defaultdict(lambda: [0, 0.0])
        miss = 0
        for l in (d / "matches.jsonl").read_text().splitlines():
            r = json.loads(l)
            mid = r["spec"]["match_id"]
            if mid in seen_m or r.get("status") != "ok" or any(v for v in (r.get("bot_errors") or {}).values()):
                continue
            seen_m.add(mid)
            idmap = dict(zip(r["spec"]["ids"], r["spec"]["bots"]))
            hp = d / "hands" / (mid + ".json.gz")
            hands = {h["hand_id"]: h for h in json.load(gzip.open(hp))["hands"]} if hp.exists() else {}
            seen = set()
            for a in r.get("added", []):
                if a["hand"] in seen or a["net"] is None:
                    continue
                seen.add(a["hand"])
                ev, _ = e_v_of(a)
                cls = "tipped" if ev < a["price_m"] / 1000.0 else "static"
                h = hands.get(a["hand_id"])
                b = bettor(h, a["street"], a["owed"]) if h else None
                name = base(idmap[b]) if b in idmap else "?"
                miss += name == "?"
                for k in ((name, "all"), (name, cls), ("ALL", cls), ("ALL", "all")):
                    agg[k][0] += 1
                    agg[k][1] += a["net"] / 100.0
        rows = {"%s|%s" % k: {"n": v[0], "bb_per_call": round(v[1] / v[0], 2), "bb_total": round(v[1], 1)} for k, v in agg.items()}
        out[f] = {"matches": len(seen_m), "bettor_unresolved": miss, "rows": rows}
    json.dump(out, open(HERE / "bettorsplit.json", "w"), indent=1)
    for f, r in out.items():
        print(f, "matches", r["matches"], "unresolved", r["bettor_unresolved"])
        for k, v in sorted(r["rows"].items(), key=lambda kv: kv[1]["bb_total"]):
            print("   %-40s n=%-5d per call %+6.2f  total %+8.1f" % (k, v["n"], v["bb_per_call"], v["bb_total"]))


if __name__ == "__main__":
    main()
