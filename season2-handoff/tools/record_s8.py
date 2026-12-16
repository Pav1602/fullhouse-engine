"""Record real action_request messages (and skantbot8's replies) from seeded official matches.

  .venv/bin/python tools/record_s8.py [--seeds 101-112] [--hands 400] [--out results/s9_equiv/records.jsonl.gz]

Tables: skantbot8 in each of the 6 seats among aggressor, mathematician, ref_bot_2, shark,
template (opponents seeded with bench.seedshim). Matches run through the official
sandbox/match.py run_match in subprocess mode, one worker process per match
(PYTHONHASHSEED=0 like bench.runner). A recorder wrapper around bots/skantbot8 appends
{"m": match, "state": request, "reply": reply} per decision; it is a local tool, never a submission.
Also writes <out>.hands.json: per match, skantbot8's stack after every hand (ground truth for
the match-delta check).
"""
import argparse
import gzip
import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

S2 = Path(__file__).resolve().parents[1]
REFS = ["aggressor", "mathematician", "ref_bot_2", "shark", "template"]

WRAPPER = '''\
import importlib.util, json
_REAL = %(real)r
_OUT = %(out)r
_M = %(match)r
_spec = importlib.util.spec_from_file_location("real_bot", _REAL)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)

def decide(state):
    r = _mod.decide(state)
    if state.get("type") == "action_request":
        with open(_OUT, "a") as f:
            f.write(json.dumps({"m": _M, "state": state, "reply": r}) + "\\n")
    return r
'''


def worker(match_id, rot, seed, hands, real_bot, out_jsonl, out_hands):
    os.environ["USE_DOCKER"] = "false"
    sys.path.insert(0, str(S2))
    from sandbox.match import run_match
    from bench.seedshim import make_shim
    tmp = Path(tempfile.mkdtemp(prefix="rec_"))
    try:
        paths = {}
        ids = REFS[:rot] + ["skantbot8"] + REFS[rot:]
        for bid in ids:
            if bid == "skantbot8":
                d = tmp / bid
                d.mkdir()
                (d / "bot.py").write_text(WRAPPER % {"real": str(Path(real_bot).resolve()), "out": str(out_jsonl), "match": match_id})
                paths[bid] = str(d)
            else:
                paths[bid] = str(make_shim(S2 / "bots" / bid, bid, seed, tmp))
        res = run_match(match_id, paths, n_hands=hands, seed=seed)
        per_hand = [h["final_stacks"].get("skantbot8") for h in res["hands"]]
        Path(out_hands).write_text(json.dumps({"match": match_id, "seed": seed, "rot": rot, "stacks": per_hand,
                                               "errors": res["bot_errors"]["skantbot8"]}))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="101-112")
    ap.add_argument("--hands", type=int, default=400)
    ap.add_argument("--bot", default=str(S2 / "bots" / "skantbot8" / "bot.py"))
    ap.add_argument("--out", default=str(S2 / "results" / "s9_equiv" / "records.jsonl.gz"))
    ap.add_argument("--workers", type=int, default=20)
    ap.add_argument("--worker", nargs=7, help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    if a.worker:
        m, rot, seed, hands, bot, oj, oh = a.worker
        worker(m, int(rot), int(seed), int(hands), bot, oj, oh)
        return 0
    lo, _, hi = a.seeds.partition("-")
    seeds = range(int(lo), int(hi or lo) + 1)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="rec_run_"))
    jobs = [("rec_s%d_r%d" % (s, r), r, s) for s in seeds for r in range(6)]

    def run(job):
        m, r, s = job
        env = {**os.environ, "PYTHONHASHSEED": "0", "PYTHONPATH": str(S2)}
        cmd = [sys.executable, str(Path(__file__).resolve()), "--worker", m, str(r), str(s), str(a.hands), a.bot,
               str(work / (m + ".jsonl")), str(work / (m + ".hands.json"))]
        p = subprocess.run(cmd, env=env, cwd=str(S2), capture_output=True, text=True, timeout=1800)
        if p.returncode != 0:
            raise RuntimeError("%s failed: %s" % (m, p.stderr[-2000:]))
    with ThreadPoolExecutor(a.workers) as ex:
        list(ex.map(run, jobs))
    n = 0
    hands = []
    with gzip.open(out, "wt", encoding="utf-8") as g:
        for m, r, s in jobs:                       # fixed order: deterministic file
            for line in (work / (m + ".jsonl")).read_text().splitlines():
                g.write(line + "\n")
                n += 1
            hands.append(json.loads((work / (m + ".hands.json")).read_text()))
    Path(str(out) + ".hands.json").write_text(json.dumps(hands))
    shutil.rmtree(work, ignore_errors=True)
    print("recorded %d action_requests from %d matches -> %s" % (n, len(jobs), out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
