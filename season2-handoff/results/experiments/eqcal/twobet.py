"""A call as a plan: split ev9b's added flop and turn calls by whether the rule's equity e covers the two-bet price.

  .venv/bin/python results/experiments/eqcal/twobet.py      -> twobet.json and a printed table

price2 = (1 - b) price + b (c1 + c2) / (P1 + 2 c2), where
- c1 = owed now and price = c1 / (pot + c1);
- P1 = pot after our call;
- c2 = the same pot fraction bet on the next street, r P1, capped at our remaining stack (r = owed / (pot - owed));
- b = the bettor's frequency of betting again on the next street after being called. A chance = the bettor made the street's last
  bet or raise on flop or turn, was called, nobody raised after, and the next street came with the bettor still in; a re-bet = its
  first action on that street was a bet or raise. Counted over earlier hands of the match, shrunk to the field rate with weight 2.
River calls keep the plain price (not in this split).

Sources, both re-plays with full hand records:
- rival: results/runs/ev8_rival_ev9bd_z (94 matches, hero ev9b_debug). The field rate is pooled over the non-hero seats of these matches.
- pressure table: results/experiments/eqcal/press (ev9b vs adaptive x03, seeds 1401-1420, rot 0-5); calls against the x03 seat. The
  field rate is pooled over its non-hero, non-x03 seats.
Only the first added call of a hand counts (its net carries the hand). Interval: bootstrap of the mean per call over matches.
"""
import collections, glob, gzip, json, random, sys
from pathlib import Path

S2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S2))
from s9 import eq_cal3 as E3
from s9.eq_cal import EQC_STREETS

HERE = Path(__file__).resolve().parent
W = 2.0
NEXT = {"flop": "turn", "turn": "river"}


def acts(h):
    return [e for e in h["events"] if e.get("type") == "action"]


def rebet_events(h):
    """[(bot, rebet bool)] chances in one hand."""
    out = []
    A = acts(h)
    for st in ("flop", "turn"):
        on = [e for e in A if e["street"] == st]
        ag = [i for i, e in enumerate(on) if e["action"] in ("raise", "all_in") and e["action"] != "fold"]
        if not ag:
            continue
        last = ag[-1]
        b = on[last]["bot_id"]
        after = on[last + 1:]
        if not any(e["action"] == "call" for e in after):
            continue
        nxt = [e for e in A if e["street"] == NEXT[st]]
        mine = [e for e in nxt if e["bot_id"] == b]
        if not mine:
            continue
        out.append((b, mine[0]["action"] in ("raise", "all_in")))
    return out


def bettor_at(h, k, hero="hero"):
    A = acts(h)
    hero_i = [i for i, e in enumerate(A) if e["bot_id"] == hero]
    if k is None or k >= len(hero_i):
        return None, None
    i = hero_i[k]
    st = A[i]["street"]
    b = None
    for e in A[:i]:
        if e["street"] == st and e["bot_id"] != hero and e["action"] in ("raise", "all_in"):
            b = e["bot_id"]
    later = [e for e in A[i + 1:] if e["bot_id"] == hero]
    return b, any(e["action"] == "fold" for e in later)


def e_v_of(a):
    raw = E3.eqc3_raw(a["cards"], a["board"])
    ratio = a["owed"] / float(max(1, a["pot"] - a["owed"]))
    return E3._EQC3_EV[E3.eqc3_ev_index(E3.eqc3_raw_band(raw), EQC_STREETS.index(a["street"]), E3.eqc3_size_band(ratio), a["n_live"] > 1)] / 1000.0


def rows_for(matches, exclude_prior):
    """matches: [(mid, hands list, added list)]. Returns rows of added flop/turn calls with price2 fields."""
    tot = [0, 0]
    for _, hands, _ in matches:
        for h in hands:
            for b, rb in rebet_events(h):
                if b not in exclude_prior:
                    tot[0] += 1
                    tot[1] += rb
    field = tot[1] / max(1, tot[0])
    rows = []
    for mid, hands, added in matches:
        by = {h["hand_id"]: h for h in hands}
        cnt = collections.defaultdict(lambda: [0, 0])
        first = {}
        for a in added:
            first.setdefault(a["hand_id"], a)
        for h in hands:
            a = first.get(h["hand_id"])
            if a is not None and a["street"] in ("flop", "turn") and a.get("net") is not None:
                bt, folded = bettor_at(h, a.get("k"))
                n, g = cnt[bt] if bt else (0, 0)
                b = (g + W * field) / (n + W)
                owed = min(a["owed"], a["stack"])
                pot = a["pot"]
                price = a["price_m"] / 1000.0
                r = a["owed"] / float(max(1, pot - a["owed"]))
                P1 = pot + owed
                c2 = min(r * P1, max(0, a["stack"] - owed))
                p2 = (1 - b) * price + b * (owed + c2) / (P1 + 2 * c2)
                e = a["e"] / 1000.0
                ev = e_v_of(a)
                rows.append({"mid": mid, "bettor": bt, "b": b, "n_b": n, "price": price, "price2": p2, "e": e, "e_v": ev, "fv": a.get("fv"),
                             "covers": e >= p2, "static": ev >= price, "net": a["net"] / 100.0, "folded_later": folded, "street": a["street"]})
            for bb, rb in rebet_events(h):
                cnt[bb][0] += 1
                cnt[bb][1] += rb
    return rows, field


def summ(rows, seed=7, nb=5000):
    if not rows:
        return {"n": 0}
    by = collections.defaultdict(list)
    for r in rows:
        by[r["mid"]].append(r)
    ks = sorted(by)
    rng = random.Random(seed)
    bs = []
    for _ in range(nb):
        s = [x for k in (rng.choice(ks) for _ in ks) for x in by[k]]
        bs.append(sum(x["net"] for x in s) / len(s))
    bs.sort()
    return {"n": len(rows), "bb_per_call": round(sum(r["net"] for r in rows) / len(rows), 2), "ci": [round(bs[int(.025 * nb)], 2), round(bs[int(.975 * nb) - 1], 2)],
            "folded_later": round(sum(r["folded_later"] for r in rows) / len(rows), 3)}


def table(rows):
    out = {}
    for name, sel in (("all", lambda r: True), ("static", lambda r: r["static"]), ("fv>2", lambda r: (r["fv"] or 0) > 2000)):
        for cv in (True, False):
            out["%s|%s" % (name, "covers" if cv else "not")] = summ([r for r in rows if sel(r) and r["covers"] == cv])
    return out


def main():
    rv = []
    for p in sorted(glob.glob(str(S2 / "results/runs/ev8_rival_ev9bd_z/hands/*.json.gz"))):
        mid = Path(p).name[:-8]
        rv.append(mid)
    recs = {}
    for l in (S2 / "results/runs/ev8_rival_ev9bd_z/matches.jsonl").read_text().splitlines():
        r = json.loads(l)
        if r.get("status") == "ok" and not any(v for v in (r.get("bot_errors") or {}).values()):
            recs[r["spec"]["match_id"]] = r["added"]
    M = [(mid, json.load(gzip.open(S2 / "results/runs/ev8_rival_ev9bd_z/hands" / (mid + ".json.gz"), "rt"))["hands"], recs[mid]) for mid in rv if mid in recs]
    rrows, rfield = rows_for(M, {"hero"})
    out = {"rival": {"matches": len(M), "field_rebet": round(rfield, 3), "split": table(rrows)}}
    pp = S2 / "results/experiments/eqcal/press/records.jsonl"
    if pp.exists():
        PM = []
        for l in pp.read_text().splitlines():
            r = json.loads(l)
            if "error" in r or any(r["errors"].values()):
                continue
            tag = "ev9b_adaptive_s%d_r%d" % (r["seed"], r["rot"])
            PM.append((tag, json.load(gzip.open(S2 / "results/experiments/eqcal/press" / (tag + ".hands.json.gz"), "rt"))["hands"], r["added"]))
        prows, pfield = rows_for(PM, {"hero", "x03"})
        xrows = [r for r in prows if r["bettor"] == "x03"]
        out["pressure_x03"] = {"matches": len(PM), "field_rebet": round(pfield, 3), "x03_b_median": sorted(r["b"] for r in xrows)[len(xrows) // 2] if xrows else None,
                               "split": table(xrows)}
        out["pressure_others"] = {"split": table([r for r in prows if r["bettor"] != "x03"])}
    json.dump(out, open(HERE / "twobet.json", "w"), indent=1)
    for u, o in out.items():
        print(u, {k: v for k, v in o.items() if k != "split"})
        for k, v in o["split"].items():
            print("   %-16s %s" % (k, v))


if __name__ == "__main__":
    main()
