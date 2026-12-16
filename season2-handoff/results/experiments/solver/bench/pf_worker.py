"""One match for the format-robustness experiment (own process). Same flow as bench/runner.py:_worker (read, not edited) plus
recording hooks installed from outside: (1) engine._validate wrapper for the hero: every reply the engine corrected or turned
into a fold, and the hero's tracker belief vs engine truth; (2) BotProcess.act wrapper (outermost): first request evidence,
removes `_fmt_belief` from the reply. Usage: python fmt_worker.py SPEC OUT"""
import json, os, shutil, sys, traceback
from pathlib import Path
S2 = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(S2))
from bench.runner import MatchSpec, ENGINE_2027_ROOT, _summarize   # noqa: E402

HERO = "hero"
LEGAL = ("fold", "check", "call", "raise", "all_in")


def main(spec_path, out_path):
    os.environ["USE_DOCKER"] = "false"
    spec = MatchSpec(**json.loads(Path(spec_path).read_text()))
    cfg = spec.tag.get("fmt", {})
    if spec.engine == "2027":
        sys.path.insert(0, str(ENGINE_2027_ROOT))
    import sandbox.match as match_mod
    from sandbox.match import run_match
    from bench.seedshim import make_shim, read_timing
    probe_fired = collector = None
    if True:   # both arms are debug twins: collect counters
        from bench import evcollect
        probe_fired = evcollect.install()
        from bench.dbgcollect import install as dbg_install
        collector = dbg_install()
    assert Path(match_mod.__file__).resolve().parent.parent == (ENGINE_2027_ROOT if spec.engine == "2027" else S2), match_mod.__file__

    F = {"engine_file": str(match_mod.__file__), "first_request": None, "hero_decisions": 0, "corr": {}, "corr_examples": [],
         "belief_n": 0, "belief_none": 0, "belief_err": 0, "belief_mismatch": {}, "belief_examples": [], "belief_rows": 0,
         "selfcheck_last": None, "degraded_seen": 0, "unknown_stack": 0}
    pend = {"b": None}
    cls = match_mod.BotProcess
    orig_act = cls.act

    def act(self, gs):
        reply = orig_act(self, gs)
        if isinstance(gs, dict) and gs.get("type") == "action_request":
            if F["first_request"] is None:
                F["first_request"] = {"keys_has_can_raise": "can_raise" in gs, "keys_has_small_blind": "small_blind" in gs,
                                      "n_players": len(gs["players"]), "hand_id": gs.get("hand_id"),
                                      "stack_plus_bet": [(p["bot_id"], (p.get("stack") or 0) + (p.get("bet_this_street") or 0)) for p in gs["players"]]}
            if self.bot_id == HERO:
                F["hero_decisions"] += 1
                pend["b"] = reply.pop("_fmt_belief", None) if isinstance(reply, dict) else None
        return reply
    cls.act = act

    EP = match_mod.PokerEngine
    orig_val = EP._validate

    def _validate(self, seat, raw):
        res = orig_val(self, seat, raw)
        p = self.players[seat]
        if p.bot_id != HERO:
            return res
        try:
            owed = max(0, self.current_bet - p.bet_this_street)
            ra = str(raw.get("action", "fold")).lower().strip() if isinstance(raw, dict) else "<nondict>"
            try:
                ramt = int(raw.get("amount") or 0)
            except Exception:
                ramt = 0
            if spec.engine == "2026" and ra in ("raise", "all_in"):       # shadow of the 2027 rule (engine_2027/engine/game.py:294-302), conditions 1 and 2
                c1, c2 = p.stack <= owed, not any(o.is_active for o in self.players if o.seat != seat)
                if c1 or c2:                                              # (condition 3, a seat that already acted after a short all-in, cannot be asked in 2026)
                    sh = F.setdefault("shadow", {"stack_le_owed": 0, "nobody_active": 0, "any": 0, "engine_fold": 0, "res": {}})
                    sh["stack_le_owed"] += c1; sh["nobody_active"] += c2; sh["any"] += 1; sh["engine_fold"] += res.action == "fold"
                    k2 = "%s->%s" % (ra, res.action); sh["res"][k2] = sh["res"].get(k2, 0) + 1
            if spec.engine == "2027" and ra in ("raise", "all_in") and not self._can_raise(seat):     # engine's own rule, called before the action is applied
                F["sent_disallowed"] = F.get("sent_disallowed", 0) + 1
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
                if len(F["corr_examples"]) < 12 and not kind.endswith("benign"):
                    F["corr_examples"].append({"hand_id": self.hand_id, "kind": kind, "raw": raw, "res": [res.action, res.amount], "owed": owed, "stack": p.stack})
            b = pend["b"]
            pend["b"] = None
            if cfg.get("belief"):
                F["belief_rows"] += 1
                if b is None:
                    F["belief_none"] += 1
                elif "error" in b:
                    F["belief_err"] += 1
                    if len(F["belief_examples"]) < 12:
                        F["belief_examples"].append({"hand_id": self.hand_id, "error": b["error"]})
                else:
                    F["belief_n"] += 1
                    F["selfcheck_last"] = b["selfcheck"]
                    F["degraded_seen"] += int(b["degraded"])
                    truth = {"hand_id": self.hand_id, "pot": self.pot, "stack": p.stack, "cur": self.current_bet, "bet": p.bet_this_street,
                             "owed": owed, "mrt": self.current_bet + self.min_raise, "n": self.n, "actor_ok": True,
                             "stacks": {q.bot_id: q.stack for q in self.players}}
                    for k, v in truth.items():
                        bv = b.get(k)
                        if k == "stack" and bv is None:
                            F["unknown_stack"] += 1
                            continue
                        if k == "stacks":
                            bad = {i: (bv.get(i), v[i]) for i in v if bv.get(i) is not None and bv.get(i) != v[i]}
                            if not bad:
                                continue
                            bv, v = bad, "engine"
                        if bv != v:
                            F["belief_mismatch"][k] = F["belief_mismatch"].get(k, 0) + 1
                            if len(F["belief_examples"]) < 12:
                                F["belief_examples"].append({"hand_id": self.hand_id, "field": k, "belief": bv, "engine": v, "n_actions": len(self.action_log)})
        except Exception:
            F["hook_error"] = traceback.format_exc()[-400:]
        return res
    EP._validate = _validate
    if spec.start_stacks:
        assert not spec.stable_decks and len(spec.start_stacks) == len(spec.ids)
        from bench.short_start import install as _install_start
        _install_start(match_mod, dict(zip(spec.ids, spec.start_stacks)))

    tmp = Path(out_path).parent / ("tmp_" + spec.match_id)
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    try:
        paths, shim_dirs = {}, {}
        for bid, bdir in zip(spec.ids, spec.bots):
            d = make_shim(bdir, bid, spec.seed, tmp, copy_real=False)
            paths[bid] = str(d)
            shim_dirs[bid] = d
        res = run_match(spec.match_id, paths, n_hands=spec.hands, seed=spec.seed)
        timing = {b: read_timing(d) for b, d in shim_dirs.items()}
        out = _summarize(spec, res, timing)
        F["hero_hands"] = sum(1 for h in res["hands"] if HERO in h["final_stacks"])
        F["n_seats"] = len(spec.ids)
        F["final_sum"] = sum(res["final_stacks"].values())
        F["start_sum"] = sum(spec.start_stacks) if spec.start_stacks else 10_000 * len(spec.ids)
        out["fmt"] = F
        if probe_fired is not None:
            out["probe"] = evcollect.summarize(res, probe_fired)
        if collector is not None:
            out["dbg"] = collector.summary()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    Path(out_path).write_text(json.dumps(out))


if __name__ == "__main__":
    try:
        main(sys.argv[1], sys.argv[2])
    except Exception:
        traceback.print_exc()
        sys.exit(2)
