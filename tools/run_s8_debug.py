"""Play 12 seeded official 400-hand matches of bots/skantbot8_debug against the five reference bots
(real sandbox/match.py, no opponent-statistics update is ever delivered) and sum its counters.

  .venv/bin/python tools/run_s8_debug.py [--bot bots/skantbot8_debug] [--out results/s9_equiv/s8_debug_counts.json]
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

S2 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(S2))
REFS = ["aggressor", "mathematician", "ref_bot_2", "shark", "template"]


def run(bot_dir, seeds=range(201, 213), hands=400, workers=12, run_id="s8_debug_counts"):
    os.environ["BENCH_COLLECT_DBG"] = "1"
    from bench.runner import MatchSpec, run_specs
    bot_dir = str(Path(bot_dir).resolve())
    specs = []
    for i, seed in enumerate(seeds):
        rot = i % 6
        bots = [str(S2 / "bots" / r) for r in REFS]
        bots = bots[:rot] + [bot_dir] + bots[rot:]
        ids = REFS[:rot] + [Path(bot_dir).name] + REFS[rot:]
        specs.append(MatchSpec(bots=bots, ids=ids, seed=seed, hands=hands, match_id="dbg_s%d" % seed,
                               tag={"rot": rot}))
    recs = run_specs(specs, run_id=run_id, workers=workers, resume=False, progress=False)
    me = Path(bot_dir).name
    tot, replies, bad = {}, 0, 0
    for r in recs:
        if r["status"] != "ok":
            bad += 1
            continue
        d = r["dbg"].get(me, {"replies": 0, "counts": {}})
        replies += d["replies"]
        for k, v in d["counts"].items():
            tot[k] = tot.get(k, 0) + v
    return {"matches": len(recs), "failed": bad, "hands": hands, "decisions": replies, "counts": dict(sorted(tot.items())),
            "bot_errors": {r["spec"]["match_id"]: r["bot_errors"].get(me) for r in recs if r["status"] == "ok" and r["bot_errors"].get(me)}}


def table(res):
    src = (S2 / "bots" / "skantbot8_debug" / "bot.py").read_text()
    sites = sorted(set(re.findall(r"_cnt\('([^']+)'", src)))
    rows = ["%-52s %10s %10s" % ("site", "evaluated", "non-default")]
    for s in sites:
        rows.append("%-52s %10d %10d" % (s, res["counts"].get("eval:" + s, 0), res["counts"].get("nondef:" + s, 0)))
    return "\n".join(rows)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--bot", default=str(S2 / "bots" / "skantbot8_debug"))
    ap.add_argument("--out", default=str(S2 / "results" / "s9_equiv" / "s8_debug_counts.json"))
    a = ap.parse_args()
    res = run(a.bot)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(res, indent=1))
    print("matches %(matches)d failed %(failed)d decisions %(decisions)d" % res)
    print(table(res))
    tot_e = sum(v for k, v in res["counts"].items() if k.startswith("eval:"))
    tot_n = sum(v for k, v in res["counts"].items() if k.startswith("nondef:"))
    print("TOTAL evaluated %d non-default %d" % (tot_e, tot_n))
    print("bot errors:", res["bot_errors"])
