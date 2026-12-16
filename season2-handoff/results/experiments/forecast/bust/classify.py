"""Classify hero hands from raw/*.json.gz -> rows.jsonl (one row per hero hand that is fatal (bust or loss >= half the hand-start stack),
a big win (gain >= half the hand-start stack) or that has any crossing decision), matches.jsonl.  Usage: classify.py [RAW=raw]"""
import gzip, json, sys, glob, collections
from pathlib import Path
import eval7
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import *
raw = Path(sys.argv[1] if len(sys.argv) > 1 else "raw"); OUT = Path(__file__).resolve().parent
Q = 0.25
RV = {r: i for i, r in enumerate(RK)}
FIRED = ("ev.fired", "evs.fired", "ev4.fired")


def stackb(bb): return "<=10" if bb <= 10 else "10-20" if bb <= 20 else "20-40" if bb <= 40 else "40-100" if bb <= 100 else ">100"


def draw(hole, board):
    if len(board) >= 5: return False
    allc = hole + board
    for s in "shdc":
        if sum(c[1] == s for c in allc) == 4 and any(c[1] == s for c in hole): return True
    rs = sorted({RV[c[0]] for c in allc} | ({-1} if 12 in {RV[c[0]] for c in allc} else set())); hr = {RV[c[0]] for c in hole} | ({-1} if any(c[0] == "A" for c in hole) else set())
    for lo in range(-1, 9):
        w = set(range(lo, lo + 5)); have = w & set(rs)
        if len(have) >= 4 and (have & hr): return True
    return False


def made(hole, board):
    if not board: return pre_class(hole)
    hc = [eval7.Card(c) for c in hole]; bc = [eval7.Card(c) for c in board]
    ch = eval7.handtype(eval7.evaluate(hc + bc)); cb = eval7.handtype(eval7.evaluate(bc)) if len(bc) >= 5 else None
    hr = sorted((RV[c[0]] for c in hole), reverse=True); br = sorted((RV[c[0]] for c in board), reverse=True)
    allr = collections.Counter(RV[c[0]] for c in hole + board)
    if ch in ("Straight Flush", "Quads", "Full House"): lab = "full house+" if ch != "Straight Flush" else "full house+"
    elif ch == "Flush": lab = "flush"
    elif ch == "Straight": lab = "straight"
    elif ch == "Trips": lab = "set" if hr[0] == hr[1] else ("trips" if any(allr[r] == 3 and r in hr for r in allr) else "board trips")
    elif ch == "Two Pair":
        prs = sorted([r for r, n in allr.items() if n == 2], reverse=True)
        lab = "two pair" if sum(r in hr for r in prs[:2]) >= 1 and any(r in hr for r in prs[:2]) else "board two pair"
        if len(prs) >= 2 and not any(r in hr for r in prs): lab = "nothing (board pairs)"
    elif ch == "Pair":
        if hr[0] == hr[1]:
            lab = "overpair" if hr[0] > br[0] else ("underpair" if hr[0] < br[0] else "pair")
            if lab == "pair": lab = "overpair"
        else:
            pr = [r for r, n in allr.items() if n == 2][0]
            if pr in hr:
                ds = sorted(set(br), reverse=True)
                lab = "top pair" if pr == ds[0] else ("second pair" if len(ds) > 1 and pr == ds[1] else "low pair")
            else: lab = "nothing (board pair)"
    else: lab = "nothing"
    if lab.startswith("nothing") and draw(hole, board): lab = "draw"
    return lab


def pre_class(h):
    a, b = sorted((RV[h[0][0]], RV[h[1][0]]), reverse=True); su = h[0][1] == h[1][1]
    if a == b: return "pair QQ+" if a >= 10 else "pair 88-JJ" if a >= 6 else "pair 22-77"
    if a == 12 and b >= 11: return "AK"
    if a == 12 and (b >= 9 or su): return "AQ/AJ/ATs/Axs"
    if a >= 8 and b >= 8: return "broadway"
    if su and a - b <= 2 and b >= 3: return "suited connector"
    return "other"


def facing(d):
    owed, pot, S = d["owed"], d["pot"], d["S0"]
    if d["street"] == "preflop":
        x = d["owed"] / BB
        return "pre: unopened/limp" if x <= 1 else "pre: vs open (<=4bb)" if x <= 4 else "pre: vs 3bet+ (>4bb)" if x < d["stack"] / BB - 0.5 else "pre: vs shove"
    if owed == 0: return "post: no bet"
    r = owed / max(1, pot - owed)
    return "post: vs <=1/2 pot" if r <= 0.55 else "post: vs <=1 pot" if r <= 1.05 else "post: vs >1 pot" if owed < d["stack"] else "post: vs >1 pot"


def crossing(h):
    for d in h["dec"]:
        if d["kind"] is not None and d["a"] > 0 and d["cum"] > Q * d["S0"]: return d
    return None


mrows, rows = [], []
for f in sorted(glob.glob(str(raw / "*.json.gz"))):
    m = json.load(gzip.open(f)); hero = m["hero"]; tag = m["tag"]; fin = m["final_stacks"][hero]; nh = 0
    for h in m["hands"]:
        if hero not in h["alive"]: continue
        nh += 1
        S0 = h["start"][hero]; end = h["final"].get(hero, 0); net = end - S0
        bust = end == 0; fatal = bust or -net >= 0.5 * S0; big = net >= 0.5 * S0
        d = crossing(h)
        if not (fatal or big or d): continue
        r = {"mid": m["match_id"], "seed": tag["seed"], "rot": tag["rot"], "hand": h["n"], "hid": h["hid"], "S0": S0, "S0_bb": S0 / BB, "stack_b": stackb(S0 / BB), "net": net, "bust": bust, "fatal": fatal, "big": big, "showdown": h["showdown"], "n_alive": len(h["alive"])}
        r["opp_winner"] = [w["bot_id"] for w in h["winners"] if w["bot_id"] != hero]
        r["opp_in"] = [b for b in h["alive"] if b != hero and not any(e[0] == "a" and False for e in h["ev"])]
        rungs = set()
        for x in h["dec"]:
            if x["street"] == "preflop":
                for k in FIRED:
                    if x["dbg"].get(k, 0) > 0: rungs.add(k.split(".")[0])
        r["rungs"] = sorted(rungs)
        if d is None: r["cls"] = None
        else:
            hole = h["hole"][hero]; nb = {"preflop": 0, "flop": 3, "turn": 4, "river": 5}[d["street"]]; board = h["board5"][:nb]
            typ = "call" if d["kind"] == "call" else ("bet" if d["owed"] == 0 else "raise")
            xq = d.get("xq") or {}
            r.update(street=d["street"], typ=typ, facing=facing(d), n_opp=min(3, d["n_live"]), made=made(hole, board), hole=hole, board=board, a=d["a"], owed=d["owed"], pot=d["pot"], stack=d["stack"], cum=d["cum"], p_true=d.get("p_true"), bot_eq=xq.get("eq"),
                     xq=xq, k=d["k"], act=d["act"], opp_hole={b: h["hole"][b] for b in h["alive"] if b != hero and not (b in h["final"] and False)}, hero_pos=h["seat"][hero])
            P = d["P_eff"] if typ == "call" else d.get("P_raise", d["P_eff"]); r["need"] = d["a"] / (P + d["a"]) if P + d["a"] > 0 else 1.0
            r["cls"] = "%s %s" % (d["street"], typ)
        rows.append(r)
    mrows.append({"mid": m["match_id"], "seed": tag["seed"], "rot": tag["rot"], "final": fin, "score": fin - 10000, "bust": fin == 0, "hands_dealt": nh, "n_hands": m["n_hands"], "errors": sum(len(v) for v in m["bot_errors"].values())})
with open(OUT / "rows.jsonl", "w") as fo:
    for r in rows: fo.write(json.dumps(r) + "\n")
with open(OUT / "matches.jsonl", "w") as fo:
    for r in mrows: fo.write(json.dumps(r) + "\n")
print(len(mrows), "matches", len(rows), "rows", sum(r["bust"] for r in rows), "busts", sum(r["fatal"] for r in rows), "fatal", sum(r["big"] for r in rows), "big wins")
