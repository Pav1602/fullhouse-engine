"""eq_cal=both, mixture call side (s9/eq_cal3.py): rows, tables, checks, replay.

  nice -n 19 .venv/bin/python results/experiments/eqcal/mix.py rows        -> mix_rows.json.gz (develop records) and mix_spar.json.gz (x03 sparring, test only)
  nice -n 19 .venv/bin/python results/experiments/eqcal/mix.py report      -> mix_report.json (+ printed): reliability by f/v band, replay, f=1 share, sparring test, at C = 2, 5, 10
  nice -n 19 .venv/bin/python results/experiments/eqcal/mix.py write       -> s9/eq_cal3_tables.py from every develop row

Develop records: eqcal/runs (ev6 base; rival 421-516, ghost and house+reference 421-460); the walker skips any record containing t02, t04,
t07 or t10 (callside/price.py FORBID). Sparring: pool/forecast/x03_blackbox/records/A_s1..A_s20 (x03 against five ev8b); hole cards are not
stored there, so they are re-dealt from the seed exactly as engine/game.py does (checked against the stored boards and showdown cards).
Nothing is fitted on the sparring matches.

The bot's own code computes every key: s9/eq_cal3.py eqc3_scan / eqc3_count_hand / eqc3_facing / eqc3_raw / eqc3_mix on tracker-like
action dicts built here from the records.
"""
import collections, glob, gzip, itertools, json, random, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
S2 = HERE.parents[2]
sys.path.insert(0, str(S2)); sys.path.insert(0, str(HERE)); sys.path.insert(0, str(S2 / "results/experiments/callside"))
sys.dont_write_bytecode = True
import extract as X
import price as PR
import fo as FO
from s9 import eq_cal3 as E3
from s9.eq_cal import eqc_aggressive

_EQ = X.equity
K = 30.0
QUARTER = 0.25
CS = (2.0,)
FORM = "top"                           # "top" = the shipped form (s9/eq_cal3.py eqc3_mix); "v1" = the first mixture                  # 2 = the bot's usual prior weight (s9/ev_tables.py C_PRIOR)
STREETS = ("flop", "turn", "river")
DIRS = {"rival": ["q3_base", "x1_base", "fit_rival", "fit_rival2", "x3_base"], "ghost": ["q4_base_ghost", "q4x_base_ghost"],
        "houseref": ["q4_base_house", "q4_base_ref", "q4x_base_house", "q4x_base_ref"]}
VETO_TABLES = {"rival": "tables/eqc_noRival_v1.py", "ghost": "tables/eqc_noGhost_v1.py", "houseref": "tables/eqc_noHouseRef_v1.py"}
SPAR = S2 / "pool/forecast/x03_blackbox/records"


# ------------------------------------------------------------------------------------------------ walker (one hand)
def walk_hand(ev, hole, S0s, heroes, meta, cnt, vcnt, hrows=None, own=None, want_checks=True, bettor_only=None, rbc=None, rbf=None):
    """ev: [(kind, street, bot, action, chips, cards)] with chips put in. Returns (facing rows, check rows); updates cnt / vcnt after the hand."""
    stacks = dict(S0s)
    contrib, pot, street, board = {}, 0, "preflop", []
    folded = set()
    acts, blinds = [], 0
    k = {h: -1 for h in heroes}
    pre_aggr = set()
    face, checks = [], []
    for kind, st, bot, act, amt, cards in ev:
        if kind == "s":
            street, board, contrib = st, list(cards), {}
            continue
        if kind == "b":
            contrib[bot] = contrib.get(bot, 0) + amt
            stacks[bot] = stacks.get(bot, 0) - amt
            pot += amt
            blinds += amt
            continue
        cur = max(contrib.values() or [0])
        to_call = max(0, cur - contrib.get(bot, 0))
        aggr = act != "fold" and eqc_aggressive(act, amt, to_call)
        if bot in heroes:
            k[bot] += 1
        if street == "preflop" and aggr:
            pre_aggr.add(bot)
        if bot in heroes and street != "preflop" and bot in hole:
            live = [b for b in hole if b != bot and b not in folded and b in S0s]
            if to_call > 0 and bot in stacks and stacks[bot] > 0:
                owed = min(to_call, stacks[bot])
                fac = E3.eqc3_facing(acts, blinds, street, bot)
                pe = pot - (to_call - owed)
                r = {"unit": meta["unit"], "mid": meta["mid"], "seed": meta["seed"], "hand": meta["hand"], "hero": bot, "street": street,
                     "role": "raiser" if bot in pre_aggr else "caller", "ratio": to_call / max(1, pot - to_call), "owed": owed, "pot": pot,
                     "stack": stacks[bot], "S0": S0s[bot], "inv0": S0s[bot] - stacks[bot], "price": owed / (pe + owed), "pot_eff": pe,
                     "n_live": len(live), "act": "fold" if act == "fold" else ("raise" if aggr else "call"),
                     "closed": bool(owed >= stacks[bot] or all(stacks.get(b, 0) <= 0 for b in live)), "k": k[bot]}
                if fac is not None:
                    b, S, ratio = fac
                    z = E3.eqc3_zclass(ratio)
                    rec = cnt.get(b)
                    r.update(bettor=b, S=S, z=z, bratio=ratio, o=rec[S][0] if rec else 0, nb=list(rec[S][1:]) if rec else [0, 0, 0])
                if rbc is not None:
                    la = E3.eqc3_last_aggressor(acts, street, bot)
                    r.update(lastagg=la, rb=list(rbc.get(la, (0, 0))))
                if bettor_only is not None and r.get("bettor") != bettor_only:
                    pass
                else:
                    if hrows is not None and k[bot] in hrows:
                        h = hrows[k[bot]]
                        r.update(trig=h["trig"], cell_face=h["cell_face"], call_price=h["call_price"])
                    if own is not None:
                        r["own"] = own.get(k[bot])
                    if act == "fold" and live:
                        r["p"] = round(_EQ(hole[bot], [hole[x] for x in live], board), 5)
                        r["raw"] = E3.eqc3_raw(hole[bot], board)
                    face.append(r)
            elif want_checks and to_call == 0 and live:
                on = [a for a in acts if a["street"] == street]
                if on and not any(a["action"] != "fold" and eqc_aggressive(a["action"], a["put_in"], a["to_call"]) for a in on) \
                        and any(a["bot_id"] != bot and a["action"] == "check" for a in on):
                    checks.append({"unit": meta["unit"], "seed": meta["seed"], "street": street, "n_live": len(live),
                                   "p": round(_EQ(hole[bot], [hole[x] for x in live], board), 5), "raw": E3.eqc3_raw(hole[bot], board)})
        acts.append({"street": street, "bot_id": bot, "action": act, "put_in": amt if act != "fold" else 0, "to_call": to_call, "pot_before": pot})
        if act == "fold":
            folded.add(bot)
        else:
            contrib[bot] = contrib.get(bot, 0) + amt
            stacks[bot] = stacks.get(bot, 0) - amt
            pot += amt
    # field frequencies (non-heroes) and per-bot counts, after the hand
    for i, b, S, is_bet, ratio in E3.eqc3_scan(acts, blinds):
        if b in heroes:
            continue
        v = vcnt[S]
        v[0] += 1
        if is_bet:
            for z in range(E3.eqc3_zclass(ratio) + 1):
                v[1 + z] += 1
    E3.eqc3_count_hand(acts, blinds, cnt)
    if rbc is not None:
        for b, g in E3.eqc3_rebet_hand(acts):
            x = rbc.setdefault(b, [0, 0])
            x[0] += 1; x[1] += 1 if g else 0
            if b not in heroes and rbf is not None:
                rbf[0] += 1; rbf[1] += 1 if g else 0
    return face, checks


def job_dev(a):
    path, unit, d = a
    rec = json.load(gzip.open(path, "rt"))
    if rec.get("mode") not in ({}, "base", None) or any(f in i for i in rec["ids"] for f in PR.FORBID):
        return None
    hero = rec["hero"]
    fam = X.fam_of(rec, "rec")
    cnt, vcnt = {}, [[0, 0, 0, 0] for _ in range(6)]
    rbc, rbf = {}, [0, 0]
    face, checks, hands = [], [], 0
    for h in sorted(rec["hands"], key=lambda h: h.get("n", 0)):
        if hero not in (h.get("start") or {}):
            break
        hero_, S0, hole, ev, own, net = X.norm_hand(rec, h, "rec")
        if not hole or hero not in hole:
            continue
        hands += 1
        X.equity = lambda *a: 0.0
        hrows = {r["k"]: r for r in X.hand_rows(rec, h, "rec", fam) if r["owed"] > 0}
        X.equity = _EQ
        f, c = walk_hand(ev, hole, dict(h["start"]), {hero}, {"unit": unit, "mid": rec["match_id"], "seed": rec["seed"], "hand": h["n"]},
                         cnt, vcnt, hrows=hrows, own=own, rbc=rbc, rbf=rbf)
        face += f
        checks += c
    return {"match": {"mid": rec["match_id"], "seed": rec["seed"], "hands": hands, "unit": unit, "dir": d, "v": vcnt, "rbf": rbf}, "face": face, "checks": checks}


def redeal(hand_seed, n_players):
    import eval7
    cards = [str(eval7.Card(r + s)) for r in "23456789TJQKA" for s in "shdc"]
    return cards


def job_spar(path):
    sys.path.insert(0, str(S2))
    from engine.game import PokerEngine
    r = json.load(gzip.open(path, "rt"))
    seed, ids = r["seed"], r["bot_ids"]
    heroes = {b for b in ids if b != "x03"}
    stacks = {b: 10000 for b in ids}
    dealer = 0
    cnt, vcnt = {}, [[0, 0, 0, 0] for _ in range(6)]
    face, bad = [], 0
    for h in r["hands"]:
        alive = [b for b in ids if stacks[b] > 0]
        eng = PokerEngine(hand_id=h["hand_id"], bot_ids=alive, dealer_seat=dealer % len(alive),
                          starting_stacks={b: stacks[b] for b in alive}, seed=seed * 1000003 + h["hand_num"])
        eng.start_hand()
        hole = {p.bot_id: [str(c) for c in p.hole_cards] for p in eng.players}
        for b, cs in (h.get("revealed_cards") or {}).items():
            bad += sorted(cs) != sorted(hole[b])
        dealer += 1
        ev, pot = [], 0
        for e in h["events"]:
            t = e["type"]
            if t == "blind":
                ev.append(("b", e["street"], e["bot_id"], e["action"], int(e["amount"]), None))
                pot += int(e["amount"])
            elif t == "street_start":
                ev.append(("s", e["street"], None, None, 0, list(e["community_cards"])))
            elif t == "action":
                ev.append(("a", e["street"], e["bot_id"], e["action"], int(e["pot"]) - pot, None))
                pot = int(e["pot"])
        f, _ = walk_hand(ev, hole, {b: stacks[b] for b in alive}, heroes, {"unit": "spar", "mid": r["match_id"], "seed": seed, "hand": h["hand_num"]},
                         cnt, vcnt, want_checks=False, bettor_only="x03")
        face += f
        for b, s in h["final_stacks"].items():
            stacks[b] = s
    return {"match": {"mid": r["match_id"], "seed": seed, "hands": len(r["hands"]), "unit": "spar", "redeal_mismatch": bad}, "face": face}


def rows_main():
    jobs = [(p, u, d) for u, ds in DIRS.items() for d in ds for p in sorted(glob.glob(str(HERE / "runs" / d / "*.json.gz")))]
    matches, face, checks = [], [], []
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(job_dev, jobs, chunksize=2):
            if r is None:
                continue
            matches.append(r["match"]); face += r["face"]; checks += r["checks"]
    with gzip.open(HERE / "mix_rows.json.gz", "wt") as f:
        json.dump({"matches": matches, "face": face, "checks": checks}, f)
    print("develop:", len(matches), "matches", len(face), "facing", len(checks), "check rows")
    sp = sorted(glob.glob(str(SPAR / "A_s*.match.json.gz")))
    ms, fc = [], []
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(job_spar, sp):
            ms.append(r["match"]); fc += r["face"]
    with gzip.open(HERE / "mix_spar.json.gz", "wt") as f:
        json.dump({"matches": ms, "face": fc}, f)
    print("sparring:", len(ms), "matches", len(fc), "rows facing x03 bets; re-deal mismatches", sum(m["redeal_mismatch"] for m in ms))


# ------------------------------------------------------------------------------------------------ tables
def risk(r):
    return r["inv0"] + r["owed"] > QUARTER * r["S0"]


def is_fold(r):
    return r["act"] == "fold" and "p" in r and r.get("raw") is not None


class Nest:
    def __init__(self, items):            # items: (key tuple, y)
        self.L = None
        self.lv = None
        for kk, y in items:
            if self.lv is None:
                self.L = len(kk) + 1
                self.lv = [collections.defaultdict(lambda: [0, 0.0]) for _ in range(self.L)]
            for i in range(self.L):
                c = self.lv[i][kk[:i]]
                c[0] += 1
                c[1] += y

    def pred(self, kk):
        c = self.lv[0].get((), [0, 0.0])
        m = c[1] / c[0] if c[0] else 0.0
        for i in range(1, self.L):
            c = self.lv[i].get(kk[:i])
            if c and c[0]:
                m = (c[1] + K * m) / (c[0] + K)
        return m


def ev_key(r):
    return (E3.eqc3_raw_band(r["raw"]), STREETS.index(r["street"]), E3.eqc3_size_band(r["ratio"]), 1 if r["n_live"] > 1 else 0)


def ea_key(r):
    return (E3.eqc3_raw_band(r["raw"]), STREETS.index(r["street"]), 1 if r["n_live"] > 1 else 0)


def fit(matches, face, checks):
    """-> (V [6][3] floats, EV Nest, EA Nest)."""
    v = [[0, 0, 0, 0] for _ in range(6)]
    for m in matches:
        for S in range(6):
            for j in range(4):
                v[S][j] += m["v"][S][j]
    V = [[(v[S][1 + z] / v[S][0]) if v[S][0] else 0.0 for z in range(3)] for S in range(6)]
    EV = Nest((ev_key(r), r["p"]) for r in face if is_fold(r) and not risk(r))
    EA = Nest((ea_key(r), r["p"]) for r in checks if r.get("raw") is not None)
    return V, EV, EA, v


def predict(r, V, EV, EA, c, f_override=None):
    """-> (e, e_v, f, v, mixed)."""
    e_v = EV.pred(ev_key(r))
    if r.get("S") is None or r.get("z", -1) < 0:
        return e_v, e_v, None, None, False
    S, z = r["S"], r["z"]
    vv = V[S][z]
    e_a = EA.pred((E3.eqc3_raw_band(r["raw"]), STREETS.index(r["street"]), 1 if r["n_live"] > 1 else 0))
    if f_override is not None:
        f = f_override
        e = e_v if f <= vv else e_v + (1 - vv / f) * min(1.0, (f - vv) / (1 - vv)) * (e_a - e_v)
        return e, e_v, f, vv, True
    e, f = E3.eqc3_mix(e_v, e_a, vv, r["nb"][z], r["o"], c, "bothq")       # explicit: the module's default is the plain form
    if FORM == "v1" and f > vv:                    # the first mixture, (v/f) e_v + (1 - v/f) e_a, for comparison only
        e = (vv / f) * e_v + (1 - vv / f) * e_a
    return e, e_v, f, vv, True


def crossfit(matches, face, checks, c):
    out = {}
    for par in (0, 1):
        V, EV, EA, _ = fit([m for m in matches if m["seed"] % 2 == par], [r for r in face if r["seed"] % 2 == par],
                           [r for r in checks if r["seed"] % 2 == par])
        for r in face:
            if r["seed"] % 2 != par and is_fold(r):
                out[id(r)] = predict(r, V, EV, EA, c)
    return out


# ------------------------------------------------------------------------------------------------ report
def boot(per, key, n=3000, seed=7):
    H = [m["hands"] for m in per]
    Vv = [m.get(key, 0.0) for m in per]
    pt = sum(Vv) / max(1, sum(H))
    rng = random.Random(seed)
    idx = range(len(per))
    bs = sorted(sum(Vv[i] for i in s) / max(1, sum(H[i] for i in s)) for s in ([rng.choice(idx) for _ in idx] for _ in range(n)))
    return [round(pt, 2), round(bs[int(.025 * n)], 2), round(bs[int(.975 * n) - 1], 2)]


def fvband(f, v):
    if f is None or not v:
        return None
    x = f / v
    return "<=1" if x <= 1 else ("1-1.5" if x <= 1.5 else ("1.5-2" if x <= 2 else ">2"))


def reliability(face, pred):
    out = collections.OrderedDict()
    for bnd in ("<=1", "1-1.5", "1.5-2", ">2", "unmixed"):
        out[bnd] = [0, 0.0, 0.0, 0.0]
    for r in face:
        if id(r) not in pred or risk(r):
            continue
        e, e_v, f, v, mixed = pred[id(r)]
        b = fvband(f, v) if mixed else "unmixed"
        o = out[b]
        o[0] += 1; o[1] += e; o[2] += e_v; o[3] += r["p"]
    return {b: {"n": o[0], "pred": round(o[1] / o[0], 3), "true": round(o[3] / o[0], 3), "signed": round((o[1] - o[3]) / o[0], 3),
                "signed_e_v_only": round((o[2] - o[3]) / o[0], 3)} for b, o in out.items() if o[0]}


def replay(matches, face, pred, units):
    res = {}
    for u in units:
        ms = [m for m in matches if m["unit"] == u]
        acc = collections.defaultdict(lambda: collections.defaultdict(float))
        for r in face:
            if r["unit"] != u or id(r) not in pred:
                continue
            e = pred[id(r)][0]
            if e < r["price"]:
                continue
            g = "risk" if risk(r) else "scoped"
            a = acc[r["mid"]]
            val = r["p"] * (r["pot_eff"] + r["owed"]) - r["owed"]
            a[g + "_n"] += 100.0
            a[g + "_right"] += 100.0 * (r["p"] > r["price"])
            a[g + "_v"] += val / 100.0                     # big blinds
            a[g + "_v_" + ("exact" if (r["street"] == "river" or r["closed"]) else "bound")] += val / 100.0
        per = [dict(acc.get(m["mid"], {}), hands=m["hands"] / 100.0) for m in ms]
        o = {"matches": len(ms), "hands": sum(m["hands"] for m in ms)}
        for g in ("scoped", "risk"):
            n = sum(p.get(g + "_n", 0) for p in per) / 100
            o[g] = {"calls_per100": round(n / max(1, o["hands"]) * 100, 2), "n": int(n),
                    "right": round(sum(p.get(g + "_right", 0) for p in per) / 100 / max(1, n), 3),
                    "bb100": boot(per, g + "_v"), "exact_bb100": boot(per, g + "_v_exact")}
        res[u] = o
    return res


def fold_rates(face, pred, u):
    T = FO.load(VETO_TABLES[u])
    cells = collections.defaultdict(lambda: [0, 0, 0])
    for r in face:
        if r["unit"] != u:
            continue
        spot = ("flop_" + r["role"]) if r["street"] == "flop" else r["street"]
        veto = r["act"] == "call" and r.get("trig") and r.get("cell_face") is not None and T.EQC_FACE[r["cell_face"]] / 1000 < r["call_price"]
        before = r["act"] == "fold" or veto
        added = id(r) in pred and not risk(r) and pred[id(r)][0] >= r["price"]
        for sz in (PR.SIZE_NAMES[PR.sband(r["ratio"])], "all"):
            c = cells[spot + "|" + sz]
            c[0] += 1; c[1] += before; c[2] += added
    return {k: [v[0], round(v[1] / v[0], 3), round((v[1] - v[2]) / v[0], 3)] for k, v in sorted(cells.items())}


def f1_share(face, V, EV, EA):
    """Develop folds facing a flop bet by the preflop raiser (spot 0, not stack-risk): share the rule would call against f = 1 at pot size."""
    rows = [r for r in face if is_fold(r) and not risk(r) and r.get("S") == 0]
    n = hit = 0
    for r in rows:
        rr = dict(r, z=2, ratio=1.0)
        e = predict(rr, V, EV, EA, 2.0, f_override=1.0)[0]
        price = 1.0 / 3.0 if r["n_live"] <= 1 else 1.0 / (3.0 + 0.0)
        n += 1; hit += e >= price
    return {"rows": n, "share_called": round(hit / max(1, n), 3), "v_pot": round(V[0][2], 3)}


def spar_report(sm, sf, V, EV, EA, c):
    pred = {id(r): predict(r, V, EV, EA, c) for r in sf if is_fold(r)}
    rep = replay(sm, sf, pred, ["spar"])["spar"]
    by = collections.defaultdict(lambda: [0, 0, 0])
    for r in sf:
        if r.get("bratio", 0) < 0.85 - 1e-9:
            continue
        b = by["%d-%d" % (r["hand"] // 100 * 100, r["hand"] // 100 * 100 + 99)]
        b[0] += 1
        b[1] += r["act"] == "fold"
        b[2] += id(r) in pred and not risk(r) and pred[id(r)][0] >= r["price"]
    rep["reliability"] = reliability([r for r in sf if is_fold(r)], pred)
    rep["fold_085"] = {k: [v[0], round(v[1] / v[0], 3), round((v[1] - v[2]) / v[0], 3)] for k, v in sorted(by.items())}
    fv = [pred[id(r)][2] / pred[id(r)][3] for r in sf if id(r) in pred and pred[id(r)][4] and pred[id(r)][3]]
    rep["f_over_v_median"] = round(sorted(fv)[len(fv) // 2], 2) if fv else None
    return rep


def report_all():
    global FORM
    FORM = "v1"
    d = json.load(gzip.open(HERE / "mix_rows.json.gz", "rt"))
    sp = json.load(gzip.open(HERE / "mix_spar.json.gz", "rt"))
    V, EV, EA, _ = fit(d["matches"], d["face"], d["checks"])
    v1 = spar_report(sp["matches"], sp["face"], V, EV, EA, 2.0)
    FORM = "top"
    report()
    out = json.load(open(HERE / "mix_report.json"))
    out["spar_v1"] = v1
    json.dump(out, open(HERE / "mix_report.json", "w"), indent=1)
    print("spar v1 form:", json.dumps(v1))


def report():
    d = json.load(gzip.open(HERE / "mix_rows.json.gz", "rt"))
    matches, face, checks = d["matches"], d["face"], d["checks"]
    sp = json.load(gzip.open(HERE / "mix_spar.json.gz", "rt"))
    V, EV, EA, vraw = fit(matches, face, checks)
    out = {"V": [[round(x, 3) for x in row] for row in V], "V_opps": [row[0] for row in vraw], "rows": len(face), "checks": len(checks),
           "spar_redeal_mismatch": sum(m["redeal_mismatch"] for m in sp["matches"]), "by_c": {}}
    for c in CS:
        pred = crossfit(matches, face, checks, c)
        o = {"reliability": reliability(face, pred), "replay": replay(matches, face, pred, ("rival", "ghost", "houseref")),
             "spar": spar_report(sp["matches"], sp["face"], V, EV, EA, c)}
        if c == CS[0]:
            o["fold_rates"] = {u: fold_rates(face, pred, u) for u in ("rival", "ghost", "houseref")}
        out["by_c"][str(c)] = o
    out["f1_pot_flop_raiser"] = f1_share(face, V, EV, EA)
    json.dump(out, open(HERE / "mix_report.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "by_c"}))
    for c, o in out["by_c"].items():
        print("C =", c)
        print("  rel", json.dumps(o["reliability"]))
        for u, x in o["replay"].items():
            print("  ", u, json.dumps(x))
        print("   spar", json.dumps(o["spar"]))
        if "fold_rates" in o:
            for u, fr in o["fold_rates"].items():
                print("   fold", u, {k: v for k, v in fr.items() if k.endswith("|all") or "|>1" in k or u == "rival"})


def plan_calls():
    """veto_plan: calls added per 100 hands by unit on the develop records (cross-fit tables; b from the walker's re-bet counts)."""
    d = json.load(gzip.open(HERE / "mix_rows.json.gz", "rt"))
    matches, face, checks = d["matches"], d["face"], d["checks"]
    out = {}
    for par in (0, 1):
        ms = [m for m in matches if m["seed"] % 2 == par]
        V, EV, EA, _ = fit(ms, [r for r in face if r["seed"] % 2 == par], [r for r in checks if r["seed"] % 2 == par])
        rb0 = sum(m["rbf"][1] for m in ms) / max(1, sum(m["rbf"][0] for m in ms))
        for r in face:
            if r["seed"] % 2 == par or not is_fold(r) or risk(r):
                continue
            e = predict(r, V, EV, EA, 2.0)[0]
            if r["street"] in ("flop", "turn"):
                n, g = r.get("rb", [0, 0])
                b = (g + 2.0 * rb0) / (n + 2.0)
                p2, _ = E3.eqc3_price2(int(round(r["pot"] * r["ratio"] / (1 + r["ratio"]))), r["owed"], r["stack"], r["pot"], b)
            else:
                p2 = r["price"]
            u = out.setdefault(r["unit"], {"calls": 0, "calls_plain_bothq": 0, "value_bb": 0.0})
            if e >= p2:
                u["calls"] += 1
                u["value_bb"] += (r["p"] * (r["pot_eff"] + r["owed"]) - r["owed"]) / 100.0
            u["calls_plain_bothq"] += e >= r["price"]
    for u, o in out.items():
        H = sum(m["hands"] for m in matches if m["unit"] == u)
        o["hands"] = H
        o["calls_per100"] = round(o["calls"] / H * 100, 2)
        o["bothq_calls_per100"] = round(o["calls_plain_bothq"] / H * 100, 2)
        o["first_order_bb100"] = round(o["value_bb"] / H * 100, 2)
    json.dump(out, open(HERE / "plan_calls.json", "w"), indent=1)
    print(json.dumps(out, indent=1))


def write():
    d = json.load(gzip.open(HERE / "mix_rows.json.gz", "rt"))
    V, EV, EA, vraw = fit(d["matches"], d["face"], d["checks"])
    ev = [int(round(1000 * EV.pred(kk))) for kk in itertools.product(range(E3.EQC3_NRAW), range(3), range(E3.EQC3_NSIZE), range(2))]
    ea = [int(round(1000 * EA.pred(kk))) for kk in itertools.product(range(E3.EQC3_NRAW), range(3), range(2))]
    vv = tuple(tuple(int(round(1000 * x)) for x in row) for row in V)
    n_ev = sum(1 for r in d["face"] if is_fold(r) and not risk(r))
    txt = ('"""eq_cal=both tables (generated by results/experiments/eqcal/mix.py write; do not edit). ev6 develop records: rival 421-516, ghost\n'
           'and house+reference 421-460, no match containing t02, t04, t07 or t10, no sparring-bot match.\n'
           'EQC3_V[S][z]: field (non-hero) frequency x 1000 of a first bet on the street of at least 1/3, 2/3, 1 pot given the opportunity, spot S.\n'
           'EQC3_EV: mean true equity x 1000 at the base\'s non-stack-risk folds facing a bet; index ((raw band x 3 + street) x 3 + size band) x 2 + multiway.\n'
           'EQC3_EA: mean true equity x 1000 at hero decisions after an opponent checked; index (raw band x 3 + street) x 2 + multiway.\n'
           'Nested shrinkage K = 30 (root -> raw band -> street [-> size band] -> multiway)."""\n')
    txt += "EQC3_META = %r\n" % ({"fold_rows": n_ev, "check_rows": len(d["checks"]), "opportunities": [row[0] for row in vraw], "k": K},)
    txt += "EQC3_V = %r\nEQC3_EV = (%s)\nEQC3_EA = (%s)\n" % (vv, ",".join(map(str, ev)), ",".join(map(str, ea)))
    if all("rbf" in m for m in d["matches"]):
        n = sum(m["rbf"][0] for m in d["matches"]); g = sum(m["rbf"][1] for m in d["matches"])
        txt += "# EQC3_REBET: field (non-hero) rate of betting again on the next street after a flop or turn bet was called (eqc3_rebet_hand), %d chances\n" % n
        txt += "EQC3_REBET = %r\n" % (round(g / n, 4),)
    (S2 / "s9" / "eq_cal3_tables.py").write_text(txt)
    print("wrote s9/eq_cal3_tables.py", len(ev), len(ea), vv)


if __name__ == "__main__":
    {"rows": rows_main, "report": report_all, "write": write, "plan": plan_calls}[sys.argv[1]]()
