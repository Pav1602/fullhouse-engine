"""Reset-stacks match runner (new file; engine/, sandbox/ and bench/runner.py are untouched).

Same as the standard path (bench/runner.py -> sandbox/match.py:run_match) except, with reset=True, every seat's stack is
set back to 10,000 before each hand and nobody is eliminated. With reset=False the loop is the same as
sandbox/match.py:run_match line for line (checked by tests/test_reset_runner.py on 6 matches: identical final stacks).
Same: warm-up call, hand ids, per-hand seed (seed*1000003 + hand_num), dealer rotation (dealer % n), the message each bot
receives (match_action_log with the last 200 actions across hands, its own stack in players[].stack), bot shims (seeded),
subprocess sandbox mode, watchdog.

Usage (from season2-handoff/, under nice): see run_specs_reset(); one match from the shell:
  .venv/bin/python -m bench.reset_runner --bots d1 .. d6 --seed N --hands 400 [--no-reset]
"""
import argparse, json, os, shutil, signal, subprocess, sys, threading, time, traceback, uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path

from . import S2_ROOT
from .runner import MatchSpec, STARTING_STACK, RUNS_ROOT, _kill_group


def run_match_reset(M, match_id, bot_paths, n_hands=400, seed=None, reset=True):
    """M = the imported sandbox.match module. Mirrors M.run_match (sandbox/match.py:225-283)."""
    bot_ids = list(bot_paths.keys())
    n = len(bot_ids)
    assert 2 <= n <= 9
    procs = {bid: M.BotProcess(bid, path) for bid, path in bot_paths.items()}
    stacks = {bid: M.STARTING_STACK for bid in bot_ids}
    hand_log, match_action_log, dealer, start_ts = [], [], 0, time.time()
    for p in procs.values():
        p.warmup()
    try:
        for hand_num in range(n_hands):
            if reset:
                stacks = {bid: M.STARTING_STACK for bid in bot_ids}      # the only difference: fresh stacks, nobody out
            alive = [bid for bid in bot_ids if stacks[bid] > 0]
            if len(alive) < 2:
                break
            hand_id = match_id + "_h" + str(hand_num).zfill(4)
            hand_seed = (seed * 1000003 + hand_num) if seed is not None else None
            start = {bid: stacks[bid] for bid in alive}
            engine = M.PokerEngine(hand_id=hand_id, bot_ids=alive, dealer_seat=dealer % len(alive),
                                   starting_stacks=dict(start), seed=hand_seed)
            result = M._play_hand(engine, procs, alive, match_action_log, hand_num, False)
            hand_log.append({"hand_num": hand_num, "hand_id": hand_id, "start_stacks": start, **result})
            for bid, s in result["final_stacks"].items():
                stacks[bid] = s
            dealer += 1
    finally:
        for p in procs.values():
            p.stop()
    return {"match_id": match_id, "bot_ids": bot_ids, "seed": seed, "n_hands": len(hand_log),
            "duration_s": round(time.time() - start_ts, 2), "final_stacks": stacks,
            "bot_errors": {bid: procs[bid].errors for bid in bot_ids}, "hands": hand_log}


def run_match_state(M, match_id, bot_paths, n_hands, seed, state, restore=True):
    """State bench. state = {"alive": [indices into the bot list, dealt in], "stacks": [chips per alive seat], "button": int}.
    restore=True: before every hand the dealt-in seats get the state's stacks again, nobody is eliminated, the others are never dealt in and never called;
    the button starts at state["button"] (an index into the alive list) and moves one seat per hand, as the standard loop does (dealer % len(alive)).
    restore=False: stacks carry over and bots at 0 drop out, exactly as M.run_match (with all six at 10,000 and button 0 it reproduces it)."""
    ids = list(bot_paths.keys())
    alive0 = [ids[i] for i in state["alive"]]
    start0 = dict(zip(alive0, state["stacks"]))
    procs = {bid: M.BotProcess(bid, bot_paths[bid]) for bid in alive0}
    stacks, hand_log, match_action_log, dealer, start_ts = dict(start0), [], [], state["button"], time.time()
    for p in procs.values():
        p.warmup()
    try:
        for hand_num in range(n_hands):
            if restore:
                stacks = dict(start0)
            alive = [bid for bid in alive0 if stacks[bid] > 0]
            if len(alive) < 2:
                break
            hand_id = match_id + "_h" + str(hand_num).zfill(4)
            hand_seed = (seed * 1000003 + hand_num) if seed is not None else None
            start = {bid: stacks[bid] for bid in alive}
            engine = M.PokerEngine(hand_id=hand_id, bot_ids=alive, dealer_seat=dealer % len(alive), starting_stacks=dict(start), seed=hand_seed)
            result = M._play_hand(engine, procs, alive, match_action_log, hand_num, False)
            hand_log.append({"hand_num": hand_num, "hand_id": hand_id, "start_stacks": start, **result})
            for bid, s in result["final_stacks"].items():
                stacks[bid] = s
            dealer += 1
    finally:
        for p in procs.values():
            p.stop()
    return {"match_id": match_id, "bot_ids": ids, "seed": seed, "n_hands": len(hand_log), "duration_s": round(time.time() - start_ts, 2),
            "final_stacks": stacks, "bot_errors": {bid: procs[bid].errors for bid in alive0}, "hands": hand_log}


def summarize(spec, res, reset, timing=None):
    per_hand = {b: [] for b in spec.ids}
    for h in res["hands"]:
        for b in spec.ids:
            per_hand[b].append(h["final_stacks"][b] - h["start_stacks"][b] if b in h["final_stacks"] else 0)
    chip = {b: sum(v) for b, v in per_hand.items()}            # reset: sum of per-hand nets; standard: final - 10,000
    start_ok = all(all(v == STARTING_STACK for v in h["start_stacks"].values()) and len(h["start_stacks"]) == len(spec.ids)
                   for h in res["hands"]) if reset else None
    return {"status": "ok", "reset": reset, "n_hands_played": res["n_hands"], "duration_s": res["duration_s"],
            "chip_delta": chip, "final_stacks": res["final_stacks"], "bot_errors": res["bot_errors"],
            "per_hand_net": per_hand, "all_hands_start_10000": start_ok,
            "per_hand_zero_sum": all(sum(h["final_stacks"][b] - h["start_stacks"][b] for b in h["final_stacks"]) == 0 for h in res["hands"]),
            "decision_time": timing or {}}


def hero_rows(res, hero="hero"):
    """Per hand with all six dealt in: [hand_num, pos, vpip, pfr, folded_preflop, net, hero_start_stack]. pos: 0 SB, 1 BB, 2 UTG (early), 3 HJ, 4 CO, 5 BTN
    (relative to the small-blind seat from the engine's blind events). vpip = a preflop call/raise/all_in by the hero; pfr = a preflop raise/all_in."""
    rows = []
    for h in res["hands"]:
        st = h["start_stacks"]
        if len(st) != 6 or hero not in st:
            continue
        ids = list(st)                              # engine seat order = order of the alive list
        sb = next(e for e in h["events"] if e["type"] == "blind" and e["action"] == "small_blind")
        pos = (ids.index(hero) - ids.index(sb["bot_id"])) % 6
        mine = [e["action"] for e in h["events"] if e["type"] == "action" and e["street"] == "preflop" and e["bot_id"] == hero]
        rows.append([h["hand_num"], pos, int(any(a in ("call", "raise", "all_in") for a in mine)), int(any(a in ("raise", "all_in") for a in mine)),
                     int("fold" in mine), h["final_stacks"][hero] - st[hero], st[hero]])
    return rows


def _worker(spec_path, out_path, reset, record=None):
    os.environ["USE_DOCKER"] = "false"
    spec = MatchSpec(**json.loads(Path(spec_path).read_text()))
    assert spec.engine == "2026" and not spec.stable_decks and not spec.start_stacks
    sys.path.insert(0, str(S2_ROOT))
    import sandbox.match as M
    from .seedshim import make_shim, read_timing
    collector = None
    if os.environ.get("BENCH_COLLECT_DBG"):          # debug-build counters, bench/dbgcollect.py (same as bench.runner)
        from .dbgcollect import install
        collector = install()
    assert Path(M.__file__).resolve().parent.parent == S2_ROOT, M.__file__
    tmp = Path(out_path).parent / ("tmp_" + spec.match_id)
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    try:
        paths, shim_dirs = {}, {}
        for bid, bdir in zip(spec.ids, spec.bots):
            d = make_shim(bdir, bid, spec.seed, tmp, copy_real=False)
            paths[bid], shim_dirs[bid] = str(d), d
        if spec.tag.get("state"):                     # state bench (tag["state"]); `reset` then means restore
            res = run_match_state(M, spec.match_id, paths, spec.hands, spec.seed, spec.tag["state"], restore=reset)
            res["bot_errors"].update({b: [] for b in spec.ids if b not in res["bot_errors"]})
            res["final_stacks"].update({b: 0 for b in spec.ids if b not in res["final_stacks"]})
        else:
            res = run_match_reset(M, spec.match_id, paths, spec.hands, spec.seed, reset)
        out = summarize(spec, res, reset, {b: read_timing(d) for b, d in shim_dirs.items()})
        if os.environ.get("BENCH_RESET_STATS"):
            out["hero_rows"] = hero_rows(res)
        if collector is not None:
            out["dbg"] = collector.summary()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    Path(out_path).write_text(json.dumps(out))


def run_one_reset(spec, run_dir, reset, timeout_s):
    spec = spec.resolved()
    key = spec.key()
    work = run_dir / "work" / (key + "_" + uuid.uuid4().hex[:6])
    work.mkdir(parents=True, exist_ok=True)
    sp, op, lp = work / "spec.json", work / "result.json", work / "worker.log"
    sp.write_text(json.dumps(asdict(spec)))
    env = {**os.environ, "PYTHONHASHSEED": "0", "PYTHONPATH": str(S2_ROOT)}
    env.pop("SKANT_MATCH_ID", None)
    t0, status, detail, body = time.time(), "ok", None, {}
    with open(lp, "w") as log:
        proc = subprocess.Popen([sys.executable, "-m", "bench.reset_runner", "--worker", str(sp), str(op), "--reset", "1" if reset else "0"],
                                cwd=str(S2_ROOT), env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            rc = proc.wait(timeout=timeout_s)
            if rc != 0 or not op.exists():
                status, detail = "failed", "worker exit code %s (see %s)" % (rc, lp)
        except subprocess.TimeoutExpired:
            status, detail = "timeout", "watchdog killed match after %.0fs" % timeout_s
        finally:
            _kill_group(proc)
    if status == "ok":
        body = json.loads(op.read_text())
        shutil.rmtree(work, ignore_errors=True)
    return {"key": key, "spec": asdict(spec), "mode": "subprocess-reset" if reset else "subprocess-standard-loop",
            "status": status, "detail": detail, "wall_s": round(time.time() - t0, 2), **body}


def run_specs_reset(specs, run_id, reset=True, workers=4, timeout_s=900.0, resume=True):
    """Records -> results/runs/<run_id>/matches.jsonl (same layout as bench.runner.run_specs). workers <= 6 (coordinator's cap)."""
    assert workers <= 6
    run_dir = RUNS_ROOT / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    jl, done = run_dir / "matches.jsonl", {}
    if resume and jl.exists():
        for line in jl.read_text().splitlines():
            r = json.loads(line)
            if r["status"] == "ok":
                done[r["key"]] = r
    lock, results = threading.Lock(), {}

    def task(i, spec):
        k = spec.key()
        if k in done:
            results[i] = done[k]
            return
        rec = run_one_reset(spec, run_dir, reset, timeout_s)
        with lock:
            with open(jl, "a") as f:
                f.write(json.dumps(rec) + "\n")
            results[i] = rec

    with ThreadPoolExecutor(max_workers=workers) as ex:
        for f in [ex.submit(task, i, s) for i, s in enumerate(specs)]:
            f.result()
    shutil.rmtree(run_dir / "work", ignore_errors=True)
    return [results[i] for i in range(len(specs))]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--worker", nargs=2)
    ap.add_argument("--reset", default="1")
    ap.add_argument("--bots", nargs="+")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--hands", type=int, default=400)
    ap.add_argument("--no-reset", action="store_true")
    a = ap.parse_args()
    if a.worker:
        try:
            _worker(a.worker[0], a.worker[1], a.reset == "1")
        except Exception:
            traceback.print_exc()
            sys.exit(2)
    elif a.bots:
        r = run_specs_reset([MatchSpec(bots=a.bots, seed=a.seed, hands=a.hands)], "reset_cli", reset=not a.no_reset, workers=1, resume=False)[0]
        print(json.dumps({k: r.get(k) for k in ("status", "detail", "n_hands_played", "chip_delta", "bot_errors")}, indent=1))
