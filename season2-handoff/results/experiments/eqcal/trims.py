"""Are veto's bet trims fairly valued at first order? Offline on the stored ev6 base records (no matches).

  nice -n 19 .venv/bin/python results/experiments/eqcal/trims.py OUT.json

Units: rival (seeds 421-516) and no-harm (ghost + house + ref, seeds 421-460), tables as in fo.py.
(2) every trim veto would make, split by the reply to the base's bet in the stored hand (all folded / called / raised: the first
    opponent reply after our bet on that street, aggression wins over a call), the bet as a share of hero's stack before it
    (<10%, 10-33%, >33%), and street; per cell: count, first-order value per trim (BB), total in BB/100 hero hands (fo.py valuation).
(3) hands where hero lost >= 50 BB or busted: share containing a trim / a vetoed call; and hero's chips per 100 hands over the rest of
    the match after such a hand when hero survived it.
"""
import glob, gzip, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fo as FO
import extract as X
import diag_bettor as D

UNITS = {"rival": FO.UNITS["rival"], "noharm_ghost": FO.UNITS["ghost"], "noharm_houseref": FO.UNITS["houseref"]}


def replies(ev, hero):
    """{hero decision k: 'folded' | 'called' | 'raised' | None} for hero's aggressive actions (reply on the same street)."""
    out, k, contrib, street = {}, -1, {}, None
    pend = None
    for kind, st, bot, act, amt, cards in ev:
        if kind == "s":
            if pend is not None and out.get(pend) is None:
                out[pend] = "folded"
            pend, contrib, street = None, {}, st
            continue
        if kind == "b":
            contrib[bot] = contrib.get(bot, 0) + amt
            continue
        cur = max(contrib.values() or [0])
        to_call = max(0, cur - contrib.get(bot, 0))
        if bot == hero:
            if pend is not None and out.get(pend) is None:
                out[pend] = "folded"
            k += 1
            pend = k if (act != "fold" and amt > 0 and X.E.eqc_aggressive(act, amt, to_call)) else None
            if pend is not None:
                out[pend] = None
        elif pend is not None and act != "fold":
            if X.E.eqc_aggressive(act, amt, to_call):
                out[pend] = "raised"
            elif amt > 0 and out.get(pend) is None:
                out[pend] = "called"
        if act != "fold":
            contrib[bot] = contrib.get(bot, 0) + amt
    if pend is not None and out.get(pend) is None:
        out[pend] = "folded"
    return out


def one(path):
    p, hh, rows = FO.rows_of(path)
    rec = json.load(gzip.open(path, "rt"))
    hands = []
    for h in sorted(rec["hands"], key=lambda h: h.get("n", 0)):
        if rec["hero"] not in (h.get("start") or {}):
            break
        hero, S0, hole, ev, own, net = X.norm_hand(rec, h, "rec")
        rp = replies(ev, hero)
        hid = h["hid"] if "hid" in h else "%s_h%04d" % (rec["match_id"], h["n"])
        hands.append({"hand": hid, "S0": S0, "net": net, "end": h["final"].get(hero, 0), "rp": rp})
    return {"path": path, "hh": hh, "rows": rows, "hands": hands, "final": rec["final_stacks"]["hero"]}


def main():
    out = {}
    with ProcessPoolExecutor(4) as ex:
        for u, (dirs, tp, tp2) in UNITS.items():
            T = FO.load(tp)
            files = [p for d in dirs for p in sorted(glob.glob(str(HERE / d / "*.json.gz")))]
            out[u] = list(ex.map(one, files, chunksize=2))
            for m in out[u]:
                rp = {h["hand"]: h["rp"] for h in m["hands"]}
                for r in m["rows"]:
                    x = FO.decide(r, T.EQC_FACE, T.EQC_BET)
                    r["chg"] = None if x is None else x[0]
                    r["dv"] = None if x is None else x[1]
                    r["reply"] = rp.get(r["hand"], {}).get(r["k"]) if r["act"] in ("bet", "raise") else None
    json.dump(out, open(sys.argv[1], "w"))


if __name__ == "__main__":
    main()
