"""Postflop-pricing worker. Plays ONE match with the official engine (engine/game.py, sandbox/match.BotProcess, seed shim; none edited).
Own copy of the sandbox/match.py hand loop so that the hero's reply can be forced and the state reset between hands.

  pp_worker.py SPEC.json OUT.json.gz base
      plain match; records per hand: start stacks (all ids), final stacks, hole cards of every seat, board, compact events, the raw
      action log entries (the exact dicts the runner appends to match_action_log), signature of every hero request, and every
      postflop hero request + reply (without match_action_log).
  pp_worker.py SPEC.json OUT.json.gz cf BASE.json.gz FORCED.json
      counterfactual pass. FORCED = {hand_num: {"idx": k, "reply": {...}}}: at the k-th hero action_request of that hand the
      hero is still sent the request (so its internal state is as in the baseline) but the reply is replaced by the forced one.
      Every hand starts from the BASELINE state: stacks of all seats and match_action_log are reset to the baseline's, so a
      deviated hand changes nothing after it and every hand is priced from the same state as in the baseline.
      Records per hand: hero start/final stack, whether the hero's requests before the deviation equal the baseline's
      (`same_prefix`), and for non-forced hands whether all hero requests and the hero's net equal the baseline's.
"""
import gzip, hashlib, json, os, shutil, sys, time
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S2))
os.environ["USE_DOCKER"] = "false"
from bench.runner import MatchSpec, STARTING_STACK            # noqa: E402
from bench.seedshim import make_shim                          # noqa: E402
import sandbox.match as M                                     # noqa: E402
from engine.game import PokerEngine                           # noqa: E402

DROP = ("match_action_log",)


def sig(state):
    return hashlib.sha1(json.dumps({k: v for k, v in state.items() if k not in DROP}, sort_keys=True).encode()).hexdigest()[:12]


def compact_req(st):
    keep = ("hand_id", "street", "pot", "community_cards", "current_bet", "min_raise_to", "amount_owed", "your_cards", "your_stack",
            "your_bet_this_street", "seat_to_act", "action_log")
    d = {k: st[k] for k in keep if k in st}
    d["players"] = [[p["seat"], p["bot_id"], p["stack"], p["state"], p["bet_this_street"]] for p in st["players"]]
    return d


def compact_events(evs):
    out = []
    for e in evs:
        if e["type"] == "action":
            out.append({k: e[k] for k in ("type", "street", "pot", "seat", "bot_id", "action", "amount", "pot_after", "stack_after")})
        else:
            out.append(dict(e))
    return out


def main():
    spec = MatchSpec(**json.loads(Path(sys.argv[1]).read_text()))
    out_path = Path(sys.argv[2]); mode = sys.argv[3]
    hero = spec.tag["hero"]
    base = forced = None
    if mode == "cf":
        base = json.load(gzip.open(sys.argv[4], "rt"))
        forced = {int(k): v for k, v in json.load(open(sys.argv[5])).items()}
        # cumulative baseline match log: entries of hands < h
        L, E = [], []
        for h in base["hands"]:
            L += h["rawlog"]; E.append(len(L))
    tmp = out_path.parent / ("tmp_" + spec.match_id + "_" + str(os.getpid()))
    shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(parents=True)
    ids = list(spec.ids)
    procs = {}
    t0 = time.time()
    try:
        for bid, bdir in zip(ids, spec.bots):
            p = make_shim(bdir, bid, spec.seed, tmp) if spec.shim else bdir
            procs[bid] = M.BotProcess(bid, str(p))
        for p in procs.values():
            p.warmup()
        stacks = {b: STARTING_STACK for b in ids}
        log = []
        dealer = 0
        hands_out = []
        last_forced = max(forced) if forced else -1
        for hand_num in range(spec.hands):
            if mode == "cf" and hand_num > last_forced:
                break
            if mode == "cf":
                if hand_num >= len(base["hands"]):
                    break
                bh = base["hands"][hand_num]
                stacks = dict(bh["start_all"])
                e = E[hand_num - 1] if hand_num > 0 else 0
                if os.environ.get("PP_LOG") != "keep" or hand_num == 0:
                    log = [dict(x) for x in L[max(0, e - 200):e]]
                alive_expected = bh["alive"]
            alive = [b for b in ids if stacks[b] > 0]
            if len(alive) < 2:
                break
            hand_id = spec.match_id + "_h" + str(hand_num).zfill(4)
            engine = PokerEngine(hand_id=hand_id, bot_ids=alive, dealer_seat=dealer % len(alive),
                                 starting_stacks={b: stacks[b] for b in alive}, seed=spec.seed * 1000003 + hand_num)
            start_all = dict(stacks)
            state = M._inject_match_log(engine.start_hand(), log)
            hole = {p.bot_id: [str(c) for c in p.hole_cards] for p in engine.players}
            sigs, hero_reqs, rawlog = [], [], []
            hidx = -1
            f = forced.get(hand_num) if forced else None
            applied = False
            steps = 0
            while state.get("type") == "action_request":
                seat = state["seat_to_act"]; bid = alive[seat]
                action = procs[bid].act(state)
                if bid == hero:
                    hidx += 1
                    s = sig(state)
                    sigs.append(s)
                    if mode == "base" and state["street"] != "preflop":
                        hero_reqs.append([hidx, compact_req(state), {k: v for k, v in action.items() if k != "_dbg"}])
                    if f is not None and hidx == f["idx"] and not applied:
                        applied = True
                        action = dict(f["reply"])
                entry = {"hand_num": hand_num, "seat": seat, "bot_id": bid, "action": action.get("action"), "amount": action.get("amount")}
                log.append(entry); rawlog.append(entry)
                state = M._inject_match_log(engine.apply_action(seat, action), log)
                steps += 1
                if steps > 1000:
                    raise RuntimeError("hand too long")
            res = state
            for b, s in res["final_stacks"].items():
                stacks[b] = s
            dealer += 1
            rec = {"n": hand_num, "alive": alive, "start_all": start_all, "final": res["final_stacks"], "showdown": res["showdown"],
                   "sigs": sigs, "hole": hole, "board": [str(c) for c in engine.community_cards]}
            if mode == "base":
                rec["rawlog"] = rawlog
                rec["ev"] = compact_events(res["events"])
                rec["hero_reqs"] = hero_reqs
                rec["winners"] = res["winners"]
            else:
                rec["forced"] = f is not None
                rec["applied"] = applied
                rec["same_prefix"] = (f is None) or (sigs[:f["idx"] + 1] == bh["sigs"][:f["idx"] + 1])
                rec["rawlog"] = rawlog if f is not None else None
            hands_out.append(rec)
            if mode == "cf" and f is None:
                # fidelity: a non-forced hand must reproduce the baseline exactly
                rec["same_all"] = (sigs == bh["sigs"]) and (res["final_stacks"] == bh["final"])
    finally:
        for p in procs.values():
            p.stop()
        shutil.rmtree(tmp, ignore_errors=True)
    out = {"match_id": spec.match_id, "tag": spec.tag, "ids": ids, "hero": hero, "seed": spec.seed, "mode": mode,
           "n_hands": len(hands_out), "duration_s": round(time.time() - t0, 1),
           "errors": {b: procs[b].errors[:3] for b in ids}, "hands": hands_out}
    if mode == "cf":
        for h in out["hands"]:
            if not h.get("forced"):
                h.pop("sigs", None); h.pop("hole", None); h.pop("board", None)
    with gzip.open(out_path, "wt") as fh:
        json.dump(out, fh)


main()
