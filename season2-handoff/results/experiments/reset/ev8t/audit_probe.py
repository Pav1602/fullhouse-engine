"""Audit probe for rules that have no debug counter. Part 1 (capture): one reset-mode match (ev8t_debug, rival seed 1501, rotation 0), every hero request stored.
Part 2 (replay): the stored requests through the frozen ev8t_debug bundle in-process; after each decide() read the bundle's own globals.
From season2-handoff/: PYTHONHASHSEED=0 nice -n 19 .venv/bin/python results/experiments/reset/ev8t/audit_probe.py capture|replay"""
import copy, importlib.util, json, os, sys
from pathlib import Path
S2 = Path(__file__).resolve().parents[4]; H = Path(__file__).parent
sys.path.insert(0, str(S2)); sys.path.insert(0, str(S2 / "results/experiments/ev3"))
os.environ["PYTHONHASHSEED"] = "0"
BUNDLE = S2 / "results/experiments/ev3/frozen/ev8t_debug/bot.py"
if sys.argv[1] == "capture":
    os.environ["BENCH_COLLECT_DBG"] = "1"; (H / "states").mkdir(exist_ok=True); os.environ["BENCH_STATE_LOG"] = str(H / "states")
    src = (S2 / "results/experiments/reset/run_reset.py").read_text().replace("\nmain()\n", "\n")
    ns = {"__file__": str(S2 / "results/experiments/reset/run_reset.py"), "__name__": "rr"}; exec(compile(src, "rr", "exec"), ns)
    from bench.reset_runner import run_specs_reset
    spec = [s for s in ns["make_specs"]("rival", [1501], str(BUNDLE.parent), "ev8t_debug") if s.tag["rot"] == 0]
    r = run_specs_reset(spec, "ev8t_audit_probe", reset=True, workers=1, resume=False)[0]
    print(r["status"], r["chip_delta"]["hero"])
else:
    f = next((H / "states").glob("*.states.jsonl")); states = [json.loads(l) for l in f.read_text().splitlines()]
    spec = importlib.util.spec_from_file_location("b", str(BUNDLE)); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    assert m.decide({"type": "warmup"}) == {"ok": True}
    C = m.CONFIG
    out = {"requests": 0, "action_requests": 0, "match_delta_nonzero": 0, "match_delta_max_abs": 0, "init_stack_values": {}, "pre_stack_bb_min": None, "pre_stack_bb_below_full_threshold": 0,
           "preflop_requests": 0, "any_busted_player": 0, "players_len": {}, "hand_num_max": 0, "stack_full_threshold_bb": C.stack_full_threshold_bb, "stack_short_threshold_bb": C.stack_short_threshold_bb}
    for s in states:
        out["requests"] += 1
        if s.get("type") != "action_request": continue
        out["action_requests"] += 1
        m.decide(copy.deepcopy(s))
        d = m.our_match_delta; out["match_delta_max_abs"] = max(out["match_delta_max_abs"], abs(d)); out["match_delta_nonzero"] += d != 0
        i = m._init_stack(); out["init_stack_values"][str(i)] = out["init_stack_values"].get(str(i), 0) + 1
        out["players_len"][str(len(s["players"]))] = out["players_len"].get(str(len(s["players"])), 0) + 1
        out["any_busted_player"] += any(p.get("state") == "busted" for p in s["players"])
        if s["street"] == "preflop":
            out["preflop_requests"] += 1; sb = s["your_stack"] / s.get("big_blind", 100)
            out["pre_stack_bb_min"] = sb if out["pre_stack_bb_min"] is None else min(out["pre_stack_bb_min"], sb)
            out["pre_stack_bb_below_full_threshold"] += sb < C.stack_full_threshold_bb
        out["hand_num_max"] = max(out["hand_num_max"], int(str(s["hand_id"]).rsplit("_h", 1)[1]))
    print(json.dumps(out)); (H / "audit_probe.json").write_text(json.dumps(out, indent=1))
