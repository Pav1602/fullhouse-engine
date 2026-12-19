"""T5: ev8u_debug (three flags) vs ev8t_debug, paired matches on the same seeds, ids and decks, standard loop, rival develop field, six rotations: seeds 701-714 at 10,000 (84 matches)
and seeds 701-707 at 2,500 each (25 BB, 42 matches), 126 pairs. Compared per match: final stacks, per-hand net of every seat, hands played. Counted: replies changed form (`guard.short_raise` in the ev8u_debug records).
From season2-handoff/: PYTHONHASHSEED=0 nice -n 19 .venv/bin/python results/experiments/reset/ev8t/u_t5.py run|report"""
import json, os, sys
from pathlib import Path
S2 = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(S2)); sys.path.insert(0, str(S2 / "results/experiments/ev3"))
os.environ["PYTHONHASHSEED"] = "0"; os.environ["BENCH_COLLECT_DBG"] = "1"
F = S2 / "results/experiments/ev3/frozen"; BUILDS = ("ev8t_debug", "ev8u_debug")
if sys.argv[1] == "run":
    src = (S2 / "results/experiments/ev8/run_ev8.py").read_text().replace("\nmain()\n", "\n")
    ns = {"__file__": str(S2 / "results/experiments/ev8/run_ev8.py"), "__name__": "run_ev8"}; exec(compile(src, "run_ev8.py", "exec"), ns)
    import dataclasses
    from bench.runner import run_specs
    for b in (sys.argv[2:] or BUILDS):
        full = ns["make_specs"]("rival", list(range(701, 715)), str(F / b), b)
        short = [dataclasses.replace(s, match_id=s.match_id.replace("e8_rival", "e8_rival25"), start_stacks=[2500] * 6, tag=dict(s.tag, bb25=True)) for s in ns["make_specs"]("rival", list(range(701, 708)), str(F / b), b)]
        recs = run_specs(full + short, run_id="ev8u_t5_" + b, workers=4, mode="subprocess", progress=False)
        print(b, len(recs), [r["status"] for r in recs].count("ok"), flush=True)
else:
    def load(b): return {r["spec"]["match_id"]: r for r in (json.loads(l) for l in open(str(S2 / "results/runs") + "/ev8u_t5_%s/matches.jsonl" % b))}
    A, B = load(BUILDS[0]), load(BUILDS[1]); out = {"pairs": 0, "bb25_pairs": 0, "differ": [], "short_raise_replies": 0, "short_raise_matches": 0, "short_raise_replies_25bb": 0, "bot_errors": 0, "hero_decisions": 0}
    for k in sorted(set(A) & set(B)):
        a, b = A[k], B[k]; out["pairs"] += 1; out["bb25_pairs"] += "rival25" in k
        out["bot_errors"] += any(a["bot_errors"].values()) or any(b["bot_errors"].values())
        same = a["status"] == b["status"] == "ok" and a["final_stacks"] == b["final_stacks"] and a["per_hand_net"] == b["per_hand_net"] and a["n_hands_played"] == b["n_hands_played"]
        if not same: out["differ"].append(k)
        c = b["dbg"]["hero"]["counts"]; n = c.get("guard.short_raise", 0); out["short_raise_replies"] += n; out["short_raise_matches"] += n > 0; out["short_raise_replies_25bb"] += n if "rival25" in k else 0
        out["hero_decisions"] += c.get("dbg.decisions", 0)
    print(json.dumps(out, indent=1)); (Path(__file__).parent / "u_t5.json").write_text(json.dumps(out, indent=1))
