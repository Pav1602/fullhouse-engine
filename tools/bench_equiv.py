"""Identity suite for the bench's opt-in speed paths (bench/inproc.py, BENCH_ONE_THREAD).

For each unit the gates run in subprocess mode, sample stored matches (status ok, 2026 engine, spread over seeds and
rotations, never a held-back rival id, never third-party code), re-run each one in
  (i)   subprocess mode with BENCH_ONE_THREAD=1,
  (ii)  mode inproc (BENCH_INPROC_COPY=json, the default) with BENCH_ONE_THREAD=1,
  (iii) mode inproc with BENCH_INPROC_COPY=fast,
  (d)   the default path: mode subprocess with no special environment (since D1 this runs in-process, record field runner_path),
        arms i and plain set BENCH_FAST=0 so they still mean the process-per-bot path,
and compare per_hand_net, final_stacks, bot_errors and (where the stored record has them) the debug counters against the
STORED record. Where (i) differs from the stored record, the match is also re-run in plain subprocess mode (no pinning) to
tell a pinning effect from a bench that does not reproduce on its own.

  .venv/bin/python -m tools.bench_equiv [--per-unit 20] [--workers 8] [--units house,ghost,...] [--arms i,ii,iii]

Output: results/experiments/benchspeed/equiv.json (+ a table on stdout). PYTHONHASHSEED=0 must be set by the caller.
Debug counters named live.t_*_us are wall-clock timings and are left out of the comparison.
"""
import argparse
import json
import os
import random
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

S2 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(S2))
from bench.runner import MatchSpec, run_one, RUNS_ROOT           # noqa: E402

OUT_DIR = S2 / "results" / "experiments" / "benchspeed"
HELD_BACK = ("t02", "t04", "t07", "t10", "u02", "u03", "u06", "u08", "u10", "u12")
THIRD_PARTY_DIRS = ("/pool/candidates/", "/pool/staged/", "/pool/staged_husky/", "/pool/src/", "/pool/qual/", "/pool/adapters/")
THIRD_PARTY_NAMES = ("clarkechong_", "rdimitrescu_", "advitrocks9_", "linxkon_")
TIMING_KEY = re.compile(r"(^|\.)t_\w*us(_max)?$")

# unit -> (what, stored run ids). All subprocess-mode runs of the Gate 2 candidate era.
UNITS = {
    "house":   ("house plus reference bots (g21h validate scenarios; house5ref develop)", ["g2b_ev8t_g21h", "ev8_house5ref_ev8b"]),
    "ghost":   ("stand-ins / ghosts (g21g validate ghosts; ghost4 develop)", ["g2b_ev8t_g21g", "ev8_ghost4_ev8b"]),
    "rival1":  ("first-generation rival develop field (t01 t03 t05 t06 t08 t09 t11 t12)", ["ev8_rival_ev8b", "ev8t_t1_ev8t_debug"]),
    "sparring": ("sparring pressure tables: five copies plus one crude-habit bot (g24b)", ["g2b_ev8t_g24b_atlas_fourbet", "g2b_ev8t_g24b_atlas_reraise", "g2b_ev8t_g24b_base_flags_off", "g2b_ev8t_g24b_defender_raise"]),
    "clone":   ("clone tables (five copies of a second-generation rival plus the hero, and the reverse)", ["gen2swap_clone_ev8t_in_u01", "gen2swap_clone_ev8t_in_u11", "gen2swap_clone_u01_in_ev8t", "gen2swap_clone_u11_in_ev8t"]),
    "gen2":    ("second-generation develop field (u01 u04 u05 u07 u09 u11)", ["gen2_dev_ev8t", "gen2swap_rival_u01", "gen2swap_rival_u11"]),
    "formats": ("g25 formats (800 hands, 25/50 BB start_stacks, 8 seats) and 25 BB rival tables", ["g2b_ev8t_g25", "ev8u_t5_ev8u_debug"]),
}


def held_back(spec):
    names = list(spec.get("ids") or []) + [os.path.basename(b) for b in spec["bots"]]
    return any(n.startswith(HELD_BACK) for n in names)


def third_party(spec):
    for b in spec["bots"]:
        bb = str(b) + "/"
        if any(d in bb for d in THIRD_PARTY_DIRS) or os.path.basename(str(b)).startswith(THIRD_PARTY_NAMES):
            return True
    return False


def candidates(run_ids):
    out = []
    for rid in run_ids:
        p = RUNS_ROOT / rid / "matches.jsonl"
        if not p.exists():
            continue
        for line in p.read_text().splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            s = r.get("spec") or {}
            if r.get("status") != "ok" or "bots" not in s or s.get("engine", "2026") != "2026" or s.get("stable_decks"):
                continue
            if "probe" in r or held_back(s) or third_party(s):
                continue
            r["_run"] = rid
            out.append(r)
    return out


def sample(cands, k, seed=20261219):
    """Greedy spread: prefer rotations picked least often, then seeds not yet used, from a seeded shuffle."""
    rng = random.Random(seed)
    pool = list(cands)
    rng.shuffle(pool)
    picked, rots, seeds, runs = [], {}, set(), {}
    while pool and len(picked) < k:
        pool.sort(key=lambda r: (rots.get(r["spec"]["tag"].get("rot"), 0), r["spec"]["seed"] in seeds, runs.get(r["_run"], 0)))
        r = pool.pop(0)
        picked.append(r)
        rots[r["spec"]["tag"].get("rot")] = rots.get(r["spec"]["tag"].get("rot"), 0) + 1
        seeds.add(r["spec"]["seed"])
        runs[r["_run"]] = runs.get(r["_run"], 0) + 1
    return picked


def strip_dbg(d):
    if not isinstance(d, dict):
        return d
    return {b: {"replies": v.get("replies"), "dbg_replies": v.get("dbg_replies"),
                "counts": {k: c for k, c in (v.get("counts") or {}).items() if not TIMING_KEY.search(k)}} for b, v in d.items()}


def compare(stored, new):
    """-> (exact, [differences]); first differing hand = smallest hand index at which any bot's per_hand_net differs."""
    diffs = []
    if new.get("status") != "ok":
        return False, ["status %s: %s" % (new.get("status"), new.get("detail"))]
    a, b = stored["per_hand_net"], new["per_hand_net"]
    if a != b:
        first = None
        for bot in a:
            x, y = a[bot], b.get(bot, [])
            for i in range(max(len(x), len(y))):
                if (x[i] if i < len(x) else None) != (y[i] if i < len(y) else None):
                    first = i if first is None else min(first, i)
                    break
        diffs.append("per_hand_net: first differing hand %s (stored %d hands, new %d)" % (first, len(next(iter(a.values()))), len(next(iter(b.values()), []))))
    if stored["final_stacks"] != new["final_stacks"]:
        diffs.append("final_stacks")
    if stored["bot_errors"] != new["bot_errors"]:
        diffs.append("bot_errors: stored %s new %s" % ({k: v[:3] for k, v in stored["bot_errors"].items() if v}, {k: v[:3] for k, v in new["bot_errors"].items() if v}))
    if "dbg" in stored:
        sd, nd = strip_dbg(stored["dbg"]), strip_dbg(new.get("dbg"))
        if sd != nd:
            bad = []
            for bot in sd:
                if (nd or {}).get(bot) != sd[bot]:
                    ks = set(sd[bot]["counts"]) | set(((nd or {}).get(bot) or {}).get("counts", {}))
                    bad += [bot + ":" + k for k in sorted(ks) if sd[bot]["counts"].get(k) != (((nd or {}).get(bot) or {}).get("counts", {})).get(k)][:4]
            diffs.append("dbg counters differ: " + ", ".join(bad[:6]))
    return not diffs, diffs


def load1():
    return float(open("/proc/loadavg").read().split()[0])


def run_arm(arm, recs, workers, run_dir, env, mode, gate=24.0):
    """Run every sampled record in one arm; `env` is applied to os.environ for the arm's duration."""
    saved = {k: os.environ.get(k) for k in ("BENCH_ONE_THREAD", "BENCH_INPROC_COPY", "BENCH_COLLECT_DBG", "BENCH_FAST", "BENCH_SLOTS")}
    for k in saved:
        os.environ.pop(k, None)
    os.environ.update(env)
    out = {}

    def one(r):
        while load1() > gate:
            time.sleep(2)
        spec = MatchSpec(**r["spec"])
        rec = run_one(spec, run_dir, mode, 1500.0)
        return r["key"], rec

    try:
        with ThreadPoolExecutor(workers) as ex:
            for key, rec in ex.map(one, recs):
                out[key] = rec
    finally:
        for k, v in saved.items():
            os.environ.pop(k, None)
            if v is not None:
                os.environ[k] = v
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-unit", type=int, default=20)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--units", default=",".join(UNITS))
    ap.add_argument("--arms", default="i,ii,iii")
    ap.add_argument("--gate", type=float, default=24.0, help="do not start a match while the 1-minute load is above this")
    ap.add_argument("--out", default=str(OUT_DIR / "equiv.json"))
    a = ap.parse_args()
    if os.environ.get("PYTHONHASHSEED") != "0":
        sys.exit("run with PYTHONHASHSEED=0")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    arms = a.arms.split(",")
    picked = {}
    for u in a.units.split(","):
        what, runs = UNITS[u]
        c = candidates(runs)
        picked[u] = sample(c, a.per_unit)
        print("unit %-9s %d eligible, %d sampled" % (u, len(c), len(picked[u])), flush=True)
    allrecs = [(u, r) for u in picked for r in picked[u]]
    arm_def = {"i": ("subprocess", {"BENCH_FAST": "0", "BENCH_ONE_THREAD": "1"}), "ii": ("inproc", {"BENCH_ONE_THREAD": "1", "BENCH_INPROC_COPY": "json"}),
               "iii": ("inproc", {"BENCH_ONE_THREAD": "1", "BENCH_INPROC_COPY": "fast"}), "plain": ("subprocess", {"BENCH_FAST": "0"}),
               "d": ("subprocess", {})}      # d = the default path, no special environment (bench/runner.py run_one: in-process, threads pinned)
    results = {}                     # arm -> key -> record

    def run_group(arm, recs):
        mode, env = arm_def[arm]
        res = {}
        for dbg in (False, True):
            part = [r for r in recs if ("dbg" in r) == dbg]
            if part:
                e = dict(env)
                if dbg:
                    e["BENCH_COLLECT_DBG"] = "1"
                res.update(run_arm(arm, part, a.workers, OUT_DIR / "equiv_runs" / arm, e, mode, a.gate))
        return res

    flat = [r for _, r in allrecs]
    t0 = time.time()
    for arm in arms:
        results[arm] = run_group(arm, flat)
        print("arm %s done: %d matches, %.0f s, load %.1f" % (arm, len(results[arm]), time.time() - t0, load1()), flush=True)
    if "d" in arms:
        rp = {}
        for r in flat:
            k = results["d"][r["key"]].get("runner_path")
            rp[k] = rp.get(k, 0) + 1
        print("arm d runner_path:", rp, flush=True)
    # plain subprocess re-run for matches where arm i differs from stored
    if "i" in arms:
        miss = [r for r in flat if not compare(r, results["i"][r["key"]])[0]]
        if miss:
            results["plain"] = run_group("plain", miss)
            print("plain subprocess re-run of %d matches that (i) did not reproduce" % len(miss), flush=True)
    if "d" in arms:
        assert all(results["d"][r["key"]].get("runner_path") == "inproc" for r in flat), "default path did not run in-process"
    report = {"generated": time.strftime("%Y-%m-%d %H:%M:%S"), "per_unit": a.per_unit, "arms": arms, "units": {}}
    for u, (what, runs) in UNITS.items():
        if u not in picked:
            continue
        ent = {"what": what, "runs": runs, "matches": len(picked[u]), "exact": {}, "mismatches": []}
        for arm in arms:
            ent["exact"][arm] = sum(compare(r, results[arm][r["key"]])[0] for r in picked[u])
        for r in picked[u]:
            row = {"match_id": r["spec"]["match_id"], "run": r["_run"], "seed": r["spec"]["seed"], "rot": r["spec"]["tag"].get("rot"),
                   "bots": [os.path.basename(b) for b in r["spec"]["bots"]], "arms": {}}
            bad = False
            for arm in arms + (["plain"] if "plain" in results else []):
                if r["key"] in results.get(arm, {}):
                    ok, d = compare(r, results[arm][r["key"]])
                    if not ok:
                        row["arms"][arm] = d
                        bad = True
            if bad:
                ent["mismatches"].append(row)
        report["units"][u] = ent
    Path(a.out).write_text(json.dumps(report, indent=1))
    print("\n| unit | matches | " + " | ".join("exact in (%s)" % x for x in arms) + " |\n|---|---|" + "---|" * len(arms))
    for u, e in report["units"].items():
        print("| %s | %d | " % (u, e["matches"]) + " | ".join("%d/%d" % (e["exact"][x], e["matches"]) for x in arms) + " |")
    for u, e in report["units"].items():
        for m in e["mismatches"]:
            print("MISMATCH", u, m["match_id"], json.dumps(m["arms"])[:400])


if __name__ == "__main__":
    main()
