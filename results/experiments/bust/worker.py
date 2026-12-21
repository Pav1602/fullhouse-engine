"""One match with full hand records. Usage: worker.py JOB_JSON OUT_JSON.GZ
JOB = {"spec": MatchSpec dict, "mode": {...}}.  mode: {} (record)  |  {"force": {"hand_id","k","expect_action"}}  |  {"rule": {"which":"a"|"b","info":"true"|"bot","fv":{...},"fv_by_seed":bool}}
Hero = id "hero" (ev3g_debug, run through a seed shim identical to bench/seedshim.py plus a `_log_decision` hook). Records every hero decision with the engine's true cards."""
import gzip, json, os, shutil, sys, zlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import *
os.environ["USE_DOCKER"] = "false"
from bench.runner import MatchSpec, STARTING_STACK
from bench.seedshim import make_shim, base_seed
import sandbox.match as M

job = json.loads(Path(sys.argv[1]).read_text()); out_path = Path(sys.argv[2])
spec = MatchSpec(**job["spec"]); mode = job.get("mode") or {}
hero = spec.tag["hero"]; Q = 0.25
CUR = {"eng": None, "k": 0, "hid": None}
HANDS, DEC, VETO = {}, {}, []      # per hand_id: engine info; hero decisions; rule vetoes
fv = mode.get("rule", {}).get("fv")


def cautious(owed, kind):
    return {"action": "fold"} if kind == "call" else ({"action": "call"} if owed > 0 else {"action": "check"})


orig_play = M._play_hand
def play(engine, *a, **kw):
    CUR["eng"] = engine; CUR["k"] = 0; CUR["hid"] = engine.hand_id
    try:
        return orig_play(engine, *a, **kw)
    finally:
        n = engine.n
        HANDS[engine.hand_id] = {"hole": {p.bot_id: [str(c) for c in p.hole_cards] for p in engine.players},
                                 "board5": [str(c) for c in engine._deck_cards[2 * n: 2 * n + 5]], "seat": {p.bot_id: p.seat for p in engine.players}}
M._play_hand = play

orig_act = M.BotProcess.act
def act(self, state):
    if self.bot_id != hero or state.get("type") != "action_request":
        return orig_act(self, state)
    r = orig_act(self, state)
    if not isinstance(r, dict): return r
    xq = r.pop("_xq", None); dbg = r.pop("_dbg", None); r.pop("_dbg_timing", None)
    eng = CUR["eng"]; hid = state["hand_id"]; k = CUR["k"]; CUR["k"] += 1
    seat = state["seat_to_act"]; p = eng.players[seat]
    S0 = eng._starting_stacks[hero]; inv = p.total_invested; stack = p.stack; owed = state["amount_owed"]
    act_ = r.get("action"); amt = int(r.get("amount") or 0)
    if act_ == "fold": a = 0
    elif act_ in ("check",): a = 0
    elif act_ == "call": a = min(owed, stack)
    elif act_ == "all_in": a = stack
    elif act_ == "raise": a = min(max(amt, state["min_raise_to"]) - p.bet_this_street, stack)
    else: a = 0
    if act_ == "call" and owed == 0: act_eff = "check"
    else: act_eff = act_
    kind = None
    if act_eff in ("call",) or (act_eff == "all_in" and owed > 0 and stack <= owed): kind = "call"
    elif act_eff in ("raise", "all_in"): kind = "raise"
    live = [q for q in eng.players if not q.is_folded and q.seat != seat]
    dec = {"hid": hid, "k": k, "street": state["street"], "S0": S0, "stack": stack, "inv": inv, "owed": owed, "pot": state["pot"], "act": act_eff, "amt": amt, "a": a,
           "cum": inv + a, "kind": kind, "n_live": len(live), "n_alive": eng.n, "dbg": {x: y for x, y in (dbg or {}).items() if isinstance(y, (int, float))}, "xq": xq,
           "pot_all_in_opps": sum(1 for q in live if q.is_all_in or q.stack == 0)}
    commit = kind is not None and a > 0 and inv + a > Q * S0
    if commit:
        hole = [str(c) for c in p.hole_cards]; opps = [[str(c) for c in q.hole_cards] for q in live]; board = [str(c) for c in eng.community_cards]
        dec["p_true"] = round(equity(hole, opps, board, "%s|%d" % (hid, k)), 5)
        cap = inv + a
        dec["P_eff"] = cap + sum(min(q.total_invested, cap) for q in eng.players if q.seat != seat) - a      # winnable excluding the chips added now, side pots above the hero's cap removed
        if kind == "raise":                                                                                   # opponents can match the raise-over-bet portion, up to their stacks
            extra = max([min(a - owed, q.stack) for q in live if not q.is_all_in] or [0])
            dec["P_raise"] = dec["P_eff"] + extra
    # ---- overrides
    new = None
    fo = mode.get("force")
    if fo and fo["hand_id"] == hid and fo["k"] == k:
        dec["forced_expect_ok"] = (act_eff == fo["expect_action"] and stack == fo["expect_stack"])
        new = cautious(owed, kind or "raise")
        dec["forced"] = new["action"]
    ru = mode.get("rule")
    if ru and commit and new is None:
        which = ru["which"]; hno = int(hid.rsplit("_h", 1)[1])
        inscope = (which == "a" and kind == "call") or (which == "b" and kind == "raise" and state["street"] != "preflop")
        if inscope:
            tab = fv["by_seed"][str(spec.seed % 2)] if "by_seed" in fv else fv
            P = dec["P_eff"] if kind == "call" else dec["P_raise"]
            req = required_eq(tab, hno, eng.n, stack, a, P)
            if ru["info"] == "true": pe = dec["p_true"]
            else:
                pe = None
                if xq:
                    for key in ("eq", "equity", "eq_est", "eq_final"):
                        if key in xq: pe = xq[key]; break
            dec["req"] = round(req, 4); dec["p_used"] = pe
            if pe is not None and pe < req:
                new = cautious(owed, kind); dec["veto"] = new["action"]
    dec["reply"] = new if new else {"action": act_, "amount": amt}
    DEC.setdefault(hid, []).append(dec)
    return new if new else r
M.BotProcess.act = act

tmp = out_path.parent / ("tmp_" + spec.match_id + "_" + str(os.getpid()))
shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(parents=True)
try:
    paths = {}
    for bid, bdir in zip(spec.ids, spec.bots):
        if bid == hero:
            d = tmp / bid; d.mkdir(); real = str(Path(bdir).resolve() / "bot.py")
            (d / "bot.py").write_text(hooked_shim_source(base_seed(spec.seed, bid), real))
            if (Path(bdir) / "data").is_dir(): os.symlink(Path(bdir).resolve() / "data", d / "data")
            paths[bid] = str(d)
        else:
            paths[bid] = str(make_shim(bdir, bid, spec.seed, tmp))
    res = M.run_match(spec.match_id, paths, n_hands=spec.hands, seed=spec.seed)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
prev = {b: STARTING_STACK for b in spec.ids}; hands = []
for h in res["hands"]:
    fs = h["final_stacks"]; start = dict(prev)
    for b in fs: prev[b] = fs[b]
    ev = []
    for e in h["events"]:
        if e["type"] == "action": ev.append(["a", e["seat"], e["street"], e["action"], e["amount"], e["pot_after"], e["stack_after"]])
        elif e["type"] == "blind": ev.append(["b", e["seat"], e["street"], e["action"], e["amount"]])
        elif e["type"] == "street_start": ev.append(["s", e["street"], e["community_cards"]])
    hid = h["hand_id"]; hi = HANDS.get(hid, {})
    hands.append({"n": h["hand_num"], "hid": hid, "alive": list(fs.keys()), "start": {b: start[b] for b in fs}, "final": fs, "pot": h["pot"], "street": h["street"], "showdown": h["showdown"],
                  "board": h["community_cards"], "winners": h["winners"], "ev": ev, "hole": hi.get("hole"), "board5": hi.get("board5"), "seat": hi.get("seat"), "dec": DEC.get(hid, [])})
out = {"match_id": spec.match_id, "ids": spec.ids, "hero": hero, "seed": spec.seed, "tag": spec.tag, "mode": mode if "rule" not in mode else {"rule": {k: v for k, v in mode["rule"].items() if k != "fv"}},
       "final_stacks": res["final_stacks"], "n_hands": res["n_hands"], "bot_errors": res["bot_errors"], "hands": hands}
tmpf = str(out_path) + ".part"
with gzip.open(tmpf, "wt") as f: json.dump(out, f)
os.replace(tmpf, out_path)
