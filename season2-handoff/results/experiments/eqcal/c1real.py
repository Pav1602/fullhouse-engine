"""USAGE (standard tool: the realised result of any rule that adds calls or bets). Point HERO at a debug build whose replies carry the
rule's counters, set the capture test in act() to the rule's counter names (now: keys starting "eqc3.call."), then:
  nice -n 19 .venv/bin/python results/experiments/eqcal/c1real.py --field rival|ghost4|house5ref --seeds A-B [--workers 2] [--suffix NAME]
      [--only-done-in OTHER/matches.jsonl]       (re-run exactly the matches of an earlier run, e.g. to capture more fields)
      [--hero DEBUG_BUILD_DIR --arm NAME]        (default frozen ev9b_debug, arm ev9b)
      [--save-hands]                             (store full hand records, <out>/hands/<match_id>.json.gz, so later analyses need no replay)
Same specs and match_ids as results/experiments/ev8/run_ev8.py (pairs with its arms). Hash seed: export PYTHONHASHSEED as the paired arm
did (rival arms unset, ghost4/house5ref =0); with it unset, about 2 in 100 matches do not reproduce. Then c1report.py (edit its path suffix).

Bar C1 for ev9b with the realised result of every call the rule added. Runs the ev8d match ids (results/experiments/ev8/run_ev8.py
make_specs) with hero = frozen ev9b_debug (same play as ev9b; checked against the ev9b records already run), through the official
sandbox/match.py run_match with bench seed shims, exactly as bench/runner.py's worker does; additionally wraps BotProcess.act (from
outside, nothing vendored edited) to keep, per hero reply, the eq_cal3 debug counters.

  nice -n 19 .venv/bin/python results/experiments/eqcal/c1real.py --field rival --seeds 501-548 [--workers 2]
Records: results/runs/ev8_<field>_ev9bd/matches.jsonl, the bench record format (bench/runner.py _summarize) plus "added": one entry per call
the rule added {hand, street, owed, stack, fv (f/v x 1000 or None), net = hero's stack after the hand - stack at the decision}. Folding
instead would have netted 0 from that decision on, so net is the realised result of the added call. Resumable by match_id.
"""
import argparse, json, os, sys, shutil, traceback
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

S2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S2))
HERO = S2 / "results/experiments/ev3/frozen/ev9b_debug"


def specs_for(field, seeds, hero=None, arm="ev9b"):
    src = (S2 / "results/experiments/ev8/run_ev8.py").read_text().replace("\nmain()\n", "\n")
    ns = {"__file__": str(S2 / "results/experiments/ev8/run_ev8.py"), "__name__": "run_ev8_lib"}
    argv = sys.argv
    exec(compile(src, "run_ev8.py", "exec"), ns)
    sys.argv = argv
    return ns["make_specs"](field, seeds, str((hero or HERO).resolve()), arm)


def play(spec_json, outdir):
    os.environ["USE_DOCKER"] = "false"
    from bench.runner import MatchSpec, _summarize
    from bench.seedshim import make_shim, read_timing
    import sandbox.match as M
    spec = MatchSpec(**json.loads(spec_json)).resolved()
    cap = []
    if not getattr(M.BotProcess, "_c1real", False):
        orig = M.BotProcess.act

        def act(self, game_state):
            reply = orig(self, game_state)
            if self.bot_id == "hero" and isinstance(game_state, dict) and game_state.get("type") != "hand_complete" and game_state.get("street"):
                hid = game_state.get("hand_id")
                play.k[hid] = play.k.get(hid, -1) + 1
            if isinstance(reply, dict) and "_dbg" in reply:
                d = reply.pop("_dbg") or {}
                reply.pop("_dbg_timing", None)
                calls = [k for k in d if k.startswith("eqc3.call.")]
                if calls and self.bot_id == "hero":
                    play.cap.append({"hand_id": game_state.get("hand_id"), "street": game_state.get("street"), "owed": game_state.get("amount_owed"),
                                     "stack": game_state.get("your_stack"), "pot": game_state.get("pot"), "fv": d.get("eqc3.fv_milli"),
                                     "k": play.k.get(game_state.get("hand_id")),
                                     "spot": next((int(k.split(".")[-1]) for k in d if k.startswith("eqc3.spot.")), None),
                                     "action": reply.get("action"), "cards": game_state.get("your_cards"), "board": game_state.get("community_cards"),
                                     "n_live": sum(1 for q in (game_state.get("players") or []) if q.get("seat") != game_state.get("seat_to_act")
                                                   and not q.get("is_folded") and q.get("state") not in ("busted", "folded")),
                                     "e": d.get("eqc3.e_milli"), "price_m": d.get("eqc3.price_milli"), "raw": d.get("eqc3.raw_milli")})
            return reply
        M.BotProcess.act = act
        M.BotProcess._c1real = True
    play.cap = cap
    play.k = {}
    tmp = Path(outdir) / ("tmp_" + spec.match_id)
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    try:
        paths, shim = {}, {}
        for bid, bdir in zip(spec.ids, spec.bots):
            d = make_shim(bdir, bid, spec.seed, tmp, copy_real=False)
            paths[bid] = str(d); shim[bid] = d
        res = M.run_match(spec.match_id, paths, n_hands=spec.hands, seed=spec.seed)
        out = _summarize(spec, res, {b: read_timing(d) for b, d in shim.items()})
        hands = {h["hand_id"]: h for h in res["hands"]}
        added = []
        for c in cap:
            h = hands.get(c["hand_id"])
            fin = (h or {}).get("final_stacks", {}).get("hero")
            added.append(dict(c, hand=int(c["hand_id"].rsplit("_h", 1)[1]), net=(fin - c["stack"]) if fin is not None else None,
                              after=_after(h, c.get("k"))))
        out["added"] = added
        if os.environ.get("C1REAL_SAVE_HANDS"):          # full engine hand records (events, winners, final stacks), one file per match
            import gzip
            hd = Path(outdir) / "hands"
            hd.mkdir(exist_ok=True)
            with gzip.open(hd / (spec.match_id + ".json.gz"), "wt") as fh:
                json.dump({"ids": spec.ids, "seed": spec.seed, "hands": res["hands"]}, fh)
    except Exception:
        out = {"status": "error", "detail": traceback.format_exc()[-2000:], "bot_errors": {}, "final_stacks": {}}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    out["spec"] = json.loads(spec_json)
    out["spec"]["bots"] = spec.bots
    out["spec"]["ids"] = spec.ids
    out["spec"]["match_id"] = spec.match_id
    return out


play.cap = []
play.k = {}


def _after(h, k):
    """What happened after hero's k-th action of the hand (the added call): folded later / showdown won or lost / won without showdown."""
    if h is None or k is None:
        return None
    acts = [e for e in h.get("events", []) if e.get("type") == "action" and e.get("bot_id") == "hero"]
    if k >= len(acts):
        return {"bad_index": True}
    later = acts[k + 1:]
    folded = any(e.get("action") == "fold" for e in later)
    won = any(w.get("bot_id") == "hero" for w in (h.get("winners") or []))
    return {"call_action": acts[k].get("action"), "call_street": acts[k].get("street"), "folded_later": folded,
            "showdown": bool(h.get("showdown")) and not folded, "won": won, "later_actions": [e.get("action") for e in later]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--field", required=True)
    ap.add_argument("--seeds", required=True)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--suffix", default="ev9bd")
    ap.add_argument("--hero", default=str(HERO), help="debug build directory (default frozen ev9b_debug)")
    ap.add_argument("--arm", default="ev9b", help="tag.arm written in the records")
    ap.add_argument("--save-hands", action="store_true", help="also store every hand record under <out>/hands/<match_id>.json.gz")
    ap.add_argument("--only-done-in", default=None, help="run only the match_ids present in this matches.jsonl (re-capture)")
    a = ap.parse_args()
    lo, hi = map(int, a.seeds.split("-"))
    specs = specs_for(a.field, list(range(lo, hi + 1)), Path(a.hero), a.arm)
    out = S2 / "results/runs" / ("ev8_%s_%s" % (a.field, a.suffix))
    out.mkdir(parents=True, exist_ok=True)
    f = out / "matches.jsonl"
    done = set()
    if f.exists():
        for l in f.read_text().splitlines():
            r = json.loads(l)
            if r.get("status") == "ok":
                done.add(r["spec"]["match_id"])
    import dataclasses
    keep = None
    if a.only_done_in:
        keep = {json.loads(l)["spec"]["match_id"] for l in Path(a.only_done_in).read_text().splitlines()}
    todo = [json.dumps(dataclasses.asdict(s)) for s in specs if s.match_id not in done and (keep is None or s.match_id in keep)]
    if a.save_hands:
        os.environ["C1REAL_SAVE_HANDS"] = "1"
    print(a.field, len(specs), "specs", len(todo), "to run", flush=True)
    with ProcessPoolExecutor(a.workers) as ex:
        for r in ex.map(play, todo, [str(out)] * len(todo)):
            with open(f, "a") as fh:
                fh.write(json.dumps(r) + "\n")
    print("DONE", a.field, flush=True)


if __name__ == "__main__":
    main()
