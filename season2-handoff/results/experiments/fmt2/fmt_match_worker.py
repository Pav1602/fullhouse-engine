"""One match under engine_2027/ with per-table blinds, starting stack and seat count (own process). Usage: python fmt_match_worker.py SPEC.json OUT.json
SPEC: {"bots": [dirs], "ids": [ids], "seed": int, "hands": int, "small_blind": int, "big_blind": int, "stack": int, "match_id": str, "hero": "hero"}
Same flow as bench/runner.py:_worker (read, not edited): seedshim for every bot, dbgcollect for the debug counters, official engine_2027 run_match(small_blind, big_blind, starting_stack).
Extra: a wrapper on PokerEngine._validate records every hero reply the engine corrected or turned into a fold (illegal replies); nothing is changed.
OUT: per-id chip delta against `stack`, per-hand net, errors/timeouts (res["bot_errors"]), hero decision timing, dbg counters, the hero's first request facts."""
import json, os, shutil, sys, traceback
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S2))
sys.path.insert(0, str(S2 / "engine_2027"))
LEGAL = ("fold", "check", "call", "raise", "all_in")


def main(spec_path, out_path):
    os.environ["USE_DOCKER"] = "false"
    spec = json.loads(Path(spec_path).read_text())
    import sandbox.match as match_mod
    from sandbox.match import run_match
    from bench.seedshim import make_shim, read_timing
    from bench.dbgcollect import install as dbg_install
    assert Path(match_mod.__file__).resolve().parent.parent == S2 / "engine_2027", match_mod.__file__
    hero = spec.get("hero", "hero")
    collector = dbg_install()
    F = {"first_request": None, "hero_decisions": 0, "corr": {}, "corr_examples": [], "max_players_seen": 0, "bb_keys": set()}
    cls = match_mod.BotProcess
    orig_act = cls.act

    def act(self, gs):
        reply = orig_act(self, gs)
        if isinstance(gs, dict) and gs.get("type") == "action_request" and self.bot_id == hero:
            F["hero_decisions"] += 1
            F["max_players_seen"] = max(F["max_players_seen"], len(gs.get("players") or []))
            F["bb_keys"].add((gs.get("small_blind"), gs.get("big_blind")))
            if F["first_request"] is None:
                F["first_request"] = {"n_players": len(gs["players"]), "hand_id": gs.get("hand_id"), "small_blind": gs.get("small_blind"), "big_blind": gs.get("big_blind"),
                                      "your_stack": gs.get("your_stack"), "pot": gs.get("pot")}
        return reply
    cls.act = act
    EP = match_mod.PokerEngine
    orig_val = EP._validate

    def _validate(self, seat, raw):
        res = orig_val(self, seat, raw)
        try:
            p = self.players[seat]
            if p.bot_id == hero:
                owed = max(0, self.current_bet - p.bet_this_street)
                ra = str(raw.get("action", "fold")).lower().strip() if isinstance(raw, dict) else "<nondict>"
                try:
                    ramt = int(raw.get("amount") or 0)
                except Exception:
                    ramt = 0
                kind = None
                if ra not in LEGAL:
                    kind = "invalid_to_fold"
                elif ra == "check" and owed > 0:
                    kind = "check_but_owed"
                elif ra == "call" and owed == 0:
                    kind = "call_when_free_benign"
                elif ra in ("raise", "all_in") and res.action in ("check", "call"):
                    kind = "raise_when_cannot"
                elif ra == "raise" and res.action == "raise" and res.amount != ramt:
                    kind = "raise_clamped_to_min"
                elif ra == "raise" and res.action == "all_in":
                    kind = "raise_to_allin_benign"
                elif ra != res.action:
                    kind = "other_changed"
                if kind:
                    F["corr"][kind] = F["corr"].get(kind, 0) + 1
                    if len(F["corr_examples"]) < 8 and not kind.endswith("benign"):
                        F["corr_examples"].append({"hand_id": self.hand_id, "kind": kind, "raw": raw, "res": [res.action, res.amount], "owed": owed, "stack": p.stack})
        except Exception:
            F["hook_error"] = traceback.format_exc()[-300:]
        return res
    EP._validate = _validate
    tmp = Path(out_path).parent / ("tmp_" + spec["match_id"])
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    try:
        paths, shim_dirs = {}, {}
        for bid, bdir in zip(spec["ids"], spec["bots"]):
            d = make_shim(bdir, bid, spec["seed"], tmp, copy_real=False)
            paths[bid], shim_dirs[bid] = str(d), d
        res = run_match(spec["match_id"], paths, n_hands=spec["hands"], seed=spec["seed"], small_blind=spec["small_blind"], big_blind=spec["big_blind"], starting_stack=spec["stack"])
        timing = {b: read_timing(d) for b, d in shim_dirs.items()}
        start, per_hand, prev = spec["stack"], {b: [] for b in spec["ids"]}, {b: spec["stack"] for b in spec["ids"]}
        for h in res["hands"]:
            fs = h["final_stacks"]
            for b in spec["ids"]:
                if b in fs:
                    per_hand[b].append(fs[b] - prev[b]); prev[b] = fs[b]
                else:
                    per_hand[b].append(0)
        F["bb_keys"] = sorted(map(list, F["bb_keys"]))
        out = {"status": "ok", "n_hands_played": res["n_hands"], "duration_s": res["duration_s"], "final_stacks": res["final_stacks"],
               "chip_delta": {b: res["final_stacks"][b] - start for b in spec["ids"]}, "bot_errors": res["bot_errors"], "per_hand_net": per_hand,
               "decision_time": timing, "dbg": collector.summary(), "fmt": F, "n_seats": len(spec["ids"]),
               "chips_sum": sum(res["final_stacks"].values()), "chips_start_sum": start * len(spec["ids"])}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    Path(out_path).write_text(json.dumps(out))


if __name__ == "__main__":
    try:
        main(sys.argv[1], sys.argv[2])
    except Exception:
        traceback.print_exc()
        sys.exit(2)
