"""Step-1 diagnosis: are eq_cal vetoes of calls wrong mostly against opponents who bet and raise often?

  nice -n 19 .venv/bin/python results/experiments/eqcal/diag_bettor.py OUT.json

For every hero post-flop decision facing a bet in the stored ev6 base records: the bettor (last opponent to bet or raise on the
street before the decision), the bettor's post-flop bet-plus-raise frequency in the match before this hand (bets+raises / all
post-flop actions of that bot in earlier hands; `n` = those actions), hero's true equity against every live opponent, and the price.
The veto is emulated offline (first order, on the base records) with the table the corresponding arm used. A veto of a call is
"right" when true equity < call price. Frequency cut points: terciles of the bettor frequency over the calibration records' facing
rows (fit filter: commitment >= 10% of the hand-start stack, or triggered), with n >= MIN_N.
"""
import glob, gzip, importlib.util, json, statistics, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
S2 = HERE.parents[2]
sys.path.insert(0, str(S2)); sys.path.insert(0, str(HERE))
import extract as X
from s9 import eq_cal as E

MIN_N = 10
_EQ = X.equity
CALIB = [("bust", str(S2 / "results/experiments/bust/raw2/*.json.gz")), ("pp", str(S2 / "results/experiments/postflop_pricing/base/*.json.gz")),
         ("fc", str(S2 / "results/experiments/forecast/bust/raw/*.json.gz")), ("rec", str(HERE / "runs/fit_rival/*.json.gz"))]
EVAL = {"ref": ("tables/eqc_noHouseRef_v1.py", ["runs/q4_base_ref"]),
        "house": ("tables/eqc_noHouseRef_v1.py", ["runs/q4_base_house"]),
        "ghost": ("tables/eqc_noGhost_v1.py", ["runs/q4_base_ghost"]),
        "rival": ("tables/eqc_noRival_v1.py", ["runs/q3_base", "runs/x1_base", "runs/fit_rival", "runs/fit_rival2", "runs/x3_base"])}


def bettors(ev, hero):
    """{hero decision index k: bettor bot id or None} over the normalized events of one hand."""
    out, k, contrib, last = {}, -1, {}, None
    for kind, st, bot, act, amt, cards in ev:
        if kind == "s":
            contrib, last = {}, None
            continue
        if kind == "b":
            contrib[bot] = contrib.get(bot, 0) + amt
            continue
        cur = max(contrib.values() or [0])
        to_call = max(0, cur - contrib.get(bot, 0))
        if bot == hero:
            k += 1
            out[k] = last
        elif act != "fold" and E.eqc_aggressive(act, amt, to_call):
            last = bot
        if act != "fold":
            contrib[bot] = contrib.get(bot, 0) + amt
    return out


def walk(path, src, with_eq):
    rec = json.load(gzip.open(path, "rt"))
    if rec.get("mode") not in ({}, "base", None):
        return []
    fam = X.fam_of(rec, "fc" if src == "fc" else ("pp" if src == "pp" else "rec"))
    s = "pp" if src == "pp" else "rec"
    X.equity = _EQ if with_eq else (lambda *a: 0.0)      # worker processes are reused: set it every call
    cnt, rows = {}, []
    for h in sorted(rec["hands"], key=lambda h: h.get("n", 0)):
        if rec["hero"] not in (h.get("start") or h.get("start_all") or {}):
            break
        hero, S0, hole, ev, own, net = X.norm_hand(rec, h, s)
        bt = bettors(ev, hero)
        for r in X.hand_rows(rec, h, s, fam):
            if r["owed"] <= 0:
                continue
            b = bt.get(r["k"])
            a, g = cnt.get(b, (0, 0))
            r.update(bettor=b, b_n=a, b_freq=(g / a) if a else None, table=(rec.get("tag") or {}).get("table"), fam=fam)
            rows.append(r)
        street = "preflop"
        contrib = {}
        for kind, st, bot, act, amt, cards in ev:      # update counts with this hand (post-flop actions of every bot)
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
    keep = ("fam", "table", "seed", "hand", "k", "street", "act", "owed", "pot", "S0", "inv", "add", "cls", "band_face", "n_opp", "agg",
            "cell_face", "trig", "call_price", "p_live", "bettor", "b_n", "b_freq", "net")
    return [{x: r.get(x) for x in keep} for r in rows]


def job(a):
    return walk(*a)


def load_table(p):
    spec = importlib.util.spec_from_file_location("t", HERE / p)
    T = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(T)
    return T


def main():
    out = Path(sys.argv[1])
    with ProcessPoolExecutor(4) as ex:
        calib = [r for rows in ex.map(job, [(p, s, False) for s, g in CALIB for p in sorted(glob.glob(g))], chunksize=4) for r in rows]
        cf = sorted(r["b_freq"] for r in calib if r["b_freq"] is not None and r["b_n"] >= MIN_N and (r["trig"] or r["inv"] + r["add"] >= 0.10 * r["S0"]))
        cuts = (cf[len(cf) // 3], cf[2 * len(cf) // 3])
        res = {"cuts": cuts, "n_calib": len(cf), "min_n": MIN_N, "units": {}}
        for unit, (tp, dirs) in EVAL.items():
            T = load_table(tp)
            rows = [r for rows in ex.map(job, [(p, "rec", True) for d in dirs for p in sorted(glob.glob(str(HERE / d / "*.json.gz")))], chunksize=2) for r in rows]
            vet = []
            for r in rows:
                if not r["trig"] or r["act"] != "call" or r["cell_face"] is None:
                    continue
                cal = T.EQC_FACE[r["cell_face"]] / 1000
                if cal >= r["call_price"]:
                    continue
                f = r["b_freq"]
                r["fband"] = "few" if (f is None or r["b_n"] < MIN_N) else (0 if f < cuts[0] else (1 if f < cuts[1] else 2))
                r["cal"] = cal
                r["right"] = r["p_live"] < r["call_price"]
                vet.append(r)
            res["units"][unit] = vet
    json.dump(res, open(out, "w"))
    print("cuts", cuts, "calib rows", len(cf))
    for unit, vet in res["units"].items():
        for fb in (0, 1, 2, "few", "all"):
            v = [r for r in vet if fb == "all" or r["fband"] == fb]
            if v:
                print(unit, fb, len(v), "eq %.3f price %.3f right %.2f" % (statistics.mean(r["p_live"] for r in v), statistics.mean(r["call_price"] for r in v),
                                                                        statistics.mean(r["right"] for r in v)))


if __name__ == "__main__":
    main()
