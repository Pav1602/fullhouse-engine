"""Replay of rung one on the stored probe arm of results/experiments/ev11/rec_{dev,ref} (arm B = the hero re-raises every lone open; seeds 1-10; not test seeds), with the GENERATED
tables s9/ev_tables12.py and s9/ev_tables13.py: which prior mean should v13 / v13p carry? From season2-handoff/:  .venv/bin/python results/experiments/ev4/replay13.py
A rule sees an opener's answer only when it fires (as results/experiments/ev_audit/rung_one_replay.py). Output: BB/100 against never firing, per variant, house and reference."""
import gzip, json, sys
from collections import defaultdict, Counter
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S2))
from s9.ev_tables12 import EV_TABLE12 as T12, M_PRIOR12 as M12        # noqa: E402
from s9.ev_tables13 import EV13_L, EV13_K, EV13_VCALL, M_PRIOR13 as M13   # noqa: E402
BL = {"small_blind": 50, "big_blind": 100}
diag = json.load(open(S2 / "results/experiments/ev11/tables_diag.json"))


def hero_hands(rec, hero):
    s, n = 10000, 0
    for d in rec["per_hand_net"][hero]:
        n += 1; s += d
        if s <= 0:
            break
    return n


VARS = [("v12", "12", M12, False), ("v13 m=.647", "13", M12, False), ("v13 m=M13", "13", M13, False), ("v13p M=.647", "13", M12, True), ("v13p M=M13", "13", M13, True), ("v12 pooled", "12", M12, True)]


def sim(path, label, vcall_key):
    VC = {}
    for k, v in diag.items():
        g, p = k.split("|"); VC[(int(g), p)] = v[vcall_key][0]
    out = defaultdict(float); fires = Counter(); hands = 0; by_t = defaultdict(lambda: defaultdict(float)); th = Counter()
    for line in gzip.open(path, "rt"):
        rec = json.loads(line)
        t = rec["spec"]["tag"]
        if t["arm"] != "B":
            continue
        hh = hero_hands(rec, t["hero"]); hands += hh; th[t["table"]] += hh
        rows = [x for x in rec.get("probe", []) if x.get("pos") is not None and x.get("opener_start") is not None and not x.get("opener_allin") and x.get("base") in ("fold", "call")
                and x.get("opener_resp") in ("fold", "call", "raise", "all_in") and x["opener_start"] >= 600]
        rows.sort(key=lambda x: x["hand_num"])
        cnt = {v[0]: defaultdict(lambda: [0.0, 0.0]) for v in VARS}
        for x in rows:
            pos, g = x["pos"], x["group"]; b = BL.get(pos, 0)
            W = x["pot"] - b; mn = x["min_raise_to"]; mx = x["hero_stack"] + b; amt = mn if mn < mx else mx; cost = amt - b
            cell = T12[(g, pos)]; op = x["opener"]
            hold = -b if x["base"] == "fold" else (VC.get((g, pos)) if VC.get((g, pos)) is not None else cell[5])
            isfold = x["opener_resp"] == "fold"
            for name, tab, M, pool in VARS:
                c = cnt[name]
                f, n = c[op]
                mm = M
                if pool:
                    fo = sum(a for k, (a, _) in c.items() if k != op); no = sum(bn for k, (_, bn) in c.items() if k != op)
                    mm = (fo + M * 2.0) / (no + 2.0)
                q = (f + mm * 2.0) / (n + 2.0)
                if tab == "12":
                    vf, vc, vcall = cell[1] * W / cell[3], cell[2] * cost / cell[4], cell[5]
                    thr = 0.0 if x["base"] == "fold" else vcall
                else:
                    vf, vc, vcall = EV13_L[pos] * W, -b + EV13_K[(g, pos)] * cost, EV13_VCALL[(g, pos)]
                    thr = -b if x["base"] == "fold" else vcall
                fire = thr is not None and q * vf + (1 - q) * vc > thr
                pay = x["net"] if fire else hold
                out[name] += pay; by_t[t["table"]][name] += pay
                if fire:
                    fires[name] += 1; c[op][0] += isfold; c[op][1] += 1
            out["never"] += hold; by_t[t["table"]]["never"] += hold
    print(label, "hero hands", hands)
    for name, *_ in VARS:
        print("   %-12s fires/100 %5.2f   BB/100 vs never firing %+6.2f   by table: %s" % (name, 100 * fires[name] / hands, (out[name] - out["never"]) / hands,
              " ".join("%s %+.1f" % (str(tb).replace("develop_", ""), (by_t[tb][name] - by_t[tb]["never"]) / th[tb]) for tb in sorted(th))))


print("M_PRIOR12 %.4f  M_PRIOR13 %.4f" % (M12, M13))
sim(S2 / "results/experiments/ev11/rec_dev/matches.jsonl.gz", "HOUSE (five develop tables, seeds 1-10)", "vcall_house")
sim(S2 / "results/experiments/ev11/rec_ref/matches.jsonl.gz", "REFERENCE bots (seeds 1-10)", "vcall_ref")
