"""First-order value of eq_cal's changes (veto and veto2), from the stored ev6 base records with every card known.

  nice -n 19 .venv/bin/python results/experiments/eqcal/fo.py OUT.json [UNIT ...]       units: rival ghost houseref (default all)

Each rule is emulated on the base's own triggered decisions (the trigger, cells, prices and tables of the arm builds; veto2 also reads
the bettor's post-flop bet+raise frequency over the match's earlier hands, as the bot does). For every decision the rule changes:
value(new action) - value(base action), "this street, to showdown, no further betting":
  call -> fold        value(call) = p * (pot + owed) - owed, p = true equity against every opponent still in; value(fold) = 0.
  raise -> call/fold  value(raise) = add * (p_called / allin_price - 1) when someone called or raised it, else the pot (they folded);
                      call and fold as above.
  bet -> smaller/check (TRIM, kept apart): if m opponents called the base bet B, they are assumed to call the smaller bet b too:
                      delta = (B - b) * (1 - (m + 1) * p_called); if nobody called B, a smaller bet is assumed to win too (delta 0),
                      and a check goes to showdown against everyone in: delta = p * pot - pot.
Totals per 100 hero hands of the base, in big blinds (100 chips); 95% interval = bootstrap over matches (4,000 resamples, ratio of sums).
Split by kind (calls incl. heads-up river calls; raises; trims) and, for facing decisions, by the bettor's frequency band (fit2.CUTS;
'none' = fewer than 10 actions observed or no bettor).
"""
import glob, gzip, importlib.util, json, random, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
S2 = HERE.parents[2]
sys.path.insert(0, str(S2)); sys.path.insert(0, str(HERE))
import extract as X
import diag_bettor as D
import fit2 as G
from s9 import eq_cal as E

UNITS = {"rival": (["runs/q3_base", "runs/x1_base", "runs/fit_rival", "runs/fit_rival2", "runs/x3_base"], "tables/eqc_noRival_v1.py", "tables/eqc2_noRival.py"),
         "ghost": (["runs/q4_base_ghost", "runs/q4x_base_ghost"], "tables/eqc_noGhost_v1.py", "tables/eqc2_noGhost.py"),
         "houseref": (["runs/q4_base_house", "runs/q4_base_ref", "runs/q4x_base_house", "runs/q4x_base_ref"], "tables/eqc_noHouseRef_v1.py", "tables/eqc2_noHouseRef.py")}


def rows_of(path):
    """All hero post-flop call/bet/raise rows of one base record, with the bettor's frequency on facing rows; and hero hands."""
    rec = json.load(gzip.open(path, "rt"))
    X.equity = D._EQ
    cnt, out, hh = {}, [], 0
    for h in sorted(rec["hands"], key=lambda h: h.get("n", 0)):
        if rec["hero"] not in (h.get("start") or {}):
            break
        hh += 1
        hero, S0, hole, ev, own, net = X.norm_hand(rec, h, "rec")
        bt = D.bettors(ev, hero)
        for r in X.hand_rows(rec, h, "rec", "x"):
            if not r["trig"]:
                continue
            b = bt.get(r["k"]) if r["owed"] > 0 else None
            a, g = cnt.get(b, (0, 0)) if b is not None else (0, 0)
            r["b_n"], r["b_freq"] = a, (g / a if a else None)
            out.append({k: r.get(k) for k in ("hand", "k", "street", "act", "owed", "pot", "S0", "inv", "add", "my_bet", "stack", "cell_face", "cell_bet",
                                               "call_price", "allin_price", "p_live", "p_called", "called_by", "b_n", "b_freq")})
        street, contrib = "preflop", {}
        for kind, st, bot, act, amt, cards in ev:
            if kind == "s":
                street, contrib = st, {}
                continue
            if kind == "b":
                contrib[bot] = contrib.get(bot, 0) + amt
                continue
            cur = max(contrib.values() or [0])
            to_call = max(0, cur - contrib.get(bot, 0))
            if street != "preflop":
                a, g = cnt.get(bot, (0, 0))
                cnt[bot] = (a + 1, g + int(act != "fold" and E.eqc_aggressive(act, amt, to_call)))
            if act != "fold":
                contrib[bot] = contrib.get(bot, 0) + amt
    return path, hh, out


def load(p):
    spec = importlib.util.spec_from_file_location("t_" + Path(p).stem, str(HERE / p))
    T = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(T)
    return T


def v_call(r):
    return r["p_live"] * (r["pot"] + r["owed"]) - r["owed"] if r["owed"] > 0 else 0.0


def decide(r, face_tab, bet_tab):
    """-> (kind, delta) or None when the rule keeps the base action. Mirrors eq_cal.eqc_decide (veto)."""
    face = face_tab[r["cell_face"]] / 1000.0 if r["cell_face"] is not None else None
    bet = bet_tab[r["cell_bet"]] / 1000.0 if r["cell_bet"] is not None else None
    if r["act"] == "call":
        if face < r["call_price"]:
            return "call", -v_call(r)
        return None
    if r["act"] == "raise":
        if bet < r["allin_price"]:
            vr = r["add"] * (r["p_called"] / max(1e-9, r["allin_price"]) - 1) if r.get("p_called") is not None else float(r["pot"])
            vn = v_call(r) if face >= r["call_price"] else 0.0
            return "raise", vn - vr
        return None
    if bet < 0.5:                                         # own bet
        allowed = int(E.EQC_QUARTER * r["S0"]) - r["inv"]
        if allowed < r["add"]:
            b = 0 if (allowed < r["pot"] / 3.0 or r["my_bet"] + allowed < 100) else allowed
            B = r["add"]
            if r.get("p_called") is not None and r.get("called_by"):
                return "trim", (B - b) * (1 - (r["called_by"] + 1) * r["p_called"])
            return "trim", (r["p_live"] * r["pot"] - r["pot"]) if b == 0 else 0.0
    return None


def boot(per, key, n=4000):
    """per: list of (hero hands, {key: chips}) per match -> (BB/100, lo, hi)."""
    hands = [h for h, _ in per]
    vals = [d.get(key, 0.0) for _, d in per]
    est = 100 * sum(vals) / max(1, sum(hands)) / 100
    rng = random.Random(7)
    bs = []
    idx = range(len(per))
    for _ in range(n):
        s = [rng.choice(idx) for _ in idx]
        bs.append(100 * sum(vals[i] for i in s) / max(1, sum(hands[i] for i in s)) / 100)
    bs.sort()
    return round(est, 3), round(bs[int(0.025 * n)], 3), round(bs[int(0.975 * n)], 3)


def main():
    out = Path(sys.argv[1])
    units = sys.argv[2:] or list(UNITS)
    res = {}
    with ProcessPoolExecutor(4) as ex:
        for u in units:
            dirs, tp, tp2 = UNITS[u]
            T, T2 = load(tp), load(tp2)
            files = [p for d in dirs for p in sorted(glob.glob(str(HERE / d / "*.json.gz")))]
            recs = list(ex.map(rows_of, files, chunksize=2))
            res[u] = {"matches": len(recs), "hero_hands": sum(h for _, h, _ in recs)}
            for arm in ("veto", "veto2"):
                per, counts = [], {}
                for _, hh, rows in recs:
                    d = {}
                    for r in rows:
                        fb = G.fband(r["b_n"], r["b_freq"]) if r["owed"] > 0 else None
                        ft = T.EQC_FACE if (arm == "veto" or fb is None) else T2.EQC2_FACE[fb * E.EQC_NCELL:(fb + 1) * E.EQC_NCELL]
                        x = decide(r, ft, T.EQC_BET)
                        if x is None:
                            continue
                        kind, dv = x
                        keys = ["all", kind]
                        if kind != "trim":
                            keys += ["face", "face_fb_" + ("none" if fb is None else str(fb))]
                        for k in keys:
                            d[k] = d.get(k, 0.0) + dv
                            counts[k] = counts.get(k, 0) + 1
                    per.append((hh, d))
                res[u][arm] = {k: {"bb100": boot(per, k), "n": counts.get(k, 0)} for k in sorted(set(counts) | {"all", "face"})}
                res[u]["_per_" + arm] = per
            pv, p2 = res[u].pop("_per_veto"), res[u].pop("_per_veto2")
            dif = [(h, {k: d2.get(k, 0.0) - d1.get(k, 0.0) for k in set(d1) | set(d2)}) for (h, d1), (_, d2) in zip(pv, p2)]
            res[u]["veto2_minus_veto"] = {k: boot(dif, k) for k in ("all", "face", "trim")}
            # veto2 minus veto, paired by match
            print(u, res[u]["matches"], "matches", res[u]["hero_hands"], "hero hands", flush=True)
            for a in ("veto", "veto2"):
                print("  ", a, {k: (v["bb100"], v["n"]) for k, v in res[u][a].items()}, flush=True)
            print("   veto2-veto", res[u]["veto2_minus_veto"], flush=True)
    json.dump(res, open(out, "w"), indent=1)


if __name__ == "__main__":
    main()
