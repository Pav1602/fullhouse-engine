"""The standard A/B experiment, end to end, behind the front door:  python3 -m harness.cli compare --protocol ab ...

One command replaces the per-study scripts of results/experiments/v2/{k,t,v,c} (jobs_*.py, drive_*.py, an_leg*.py, rerun_*.py, gate_legB*.sh):
  1. job list for named fields (the line-ups those studies share), hero = bot A or bot B in each seat rotation, same seed and same match id for both arms;
  2. in-process runs (bench/inproc.py + bench/seedshim.py, the way v2/v/drive_v.py ran them), at most 4 at a time, a job starts only while the 1-minute load is under 26,
     one fresh interpreter per match, resume = skip every record already on disk;
  3. one compact record per match: <out>/runs/{A,B}/<match id>.json.gz  (match_id, ids, seed, n_hands, final_stacks, bot_errors, dur, hero_fs = hero stack after each hand);
  4. the table: per field and pooled (equal weight per field), each arm's BB/100, paired difference with a 95% bootstrap interval over seeds
     (cluster = seed, mean of its rotations; per field bootstrap n=10000 seed 7, pooled stratified n=4000 seed 12345: as v2/v/an_legA_v.py), matches in which the hero went broke per arm,
     and, with --twin, decisions changed per 100 hero hands (rows with "diff" true in the twin's log lines);
  5. --report-only recomputes the table from stored records (this tool's, or the drive.py format of the older studies);
  6. --container-ids FILE re-runs stored match ids in the container with the hero folder replaced by bot B (one container job at a time, waits for a free container) and compares to the stored results.

Fields: weak = house + cat + stand ; strong = S11 + S01 ; hu = R1 R2 R3 A1 A2 A3 (both orders). Single sub-fields can be named too (--fields house).
Seeds: 14501-14524 (all fields) | weak=14501-14524,strong=14401-14416 | a plain count N with --seed-start. A weak seed's house table and stand-in field depend on its position in the list (as in jobs_v.py).
Nothing here touches validation, held-back or sealed bots: every job is checked against the forbidden names before it runs.
"""
import argparse
import collections
import gzip
import json
import os
import random
import re
import statistics
import hashlib
import shutil
import subprocess
import sys
import time
from pathlib import Path

S2 = Path(__file__).resolve().parent.parent
ROOT = S2.parent
EXP = S2 / "results" / "experiments"
PY = str(S2 / ".venv" / "bin" / "python")
MAX_WORKERS = 14      # in-process matches, one process each; the load rule below does the rest (was 4, which silently capped --workers)
LOAD_LIMIT = 26.0
CONTAINER_LOAD = 20.0

GROUPS = {"weak": ["house", "cat", "stand"], "strong": ["S11", "S01"], "hu": ["R1", "R2", "R3", "A1", "A2", "A3"]}
SUB_TO_GROUP = {s: g for g, ss in GROUPS.items() for s in ss}
HOUSE = ["develop_one_neutral", "develop_one_tight", "develop_one_loose", "develop_one_aggressive"]
CAT_SKIP = ("B28", "B50", "B51")
_REG = {}


def registry():
    """pool/registry.json by id (one list of every bot we seat; entries have split, origin, container_only, role)."""
    if not _REG:
        _REG.update({e["id"]: e for e in json.load(open(S2 / "pool" / "registry.json"))})
    return _REG


def reg_dir(bot_id):
    return S2 / Path(registry()[bot_id]["path"]).parent


HU_DIRS = {i: reg_dir(i) for i in ("R1", "R2", "R3", "A1", "A2", "A3")}
CACHE = S2 / "results" / "cache" / "ab"
TWINS = S2 / "results" / "cache" / "twins"
SPEED = EXP / "speed"
EXPECTED_S = {"house": 5.7, "cat": 5.2, "stand": 5.4, "S11": 5.3, "S01": 21.9}   # stored play time per field, v2/v records (speed/SPEED.md section 2); hu not measured
FORBIDDEN = ("/val/", "pool/src", "redteam_heldout", "sealed") + tuple("/" + t for t in ("t02", "t04", "t07", "t10", "u02", "u03", "u06", "u08", "u10", "u12"))

USAGE = """\
Three commonest invocations of the A/B pipeline (--protocol ab):

  1. Fresh run, two builds, weak and strong fields (in-process, all six rotations, 400 hands):
     python3 -m harness.cli compare --protocol ab A/bot.py B/bot.py --fields weak,strong \\
         --seeds weak=14501-14524,strong=14401-14416 --workers 4 --out season2-handoff/results/experiments/<study>/ab
     (add --twin A_log/bot.py B_log/bot.py to count decisions changed per 100 hero hands; stop and re-issue the same line to resume)

  2. Recompute the table from stored records (nothing is run):
     python3 -m harness.cli compare --protocol ab --report-only --fields weak \\
         --runs-a season2-handoff/results/experiments/v2/v/runs/ev12a --runs-b season2-handoff/results/experiments/v2/v/runs/ev13v

  3. Arm B in the container on stored match ids (dry run first; it runs one container job at a time and waits for a free container):
     python3 -m harness.cli compare --protocol ab A/bot.py B/bot.py --container-ids ids.txt --out <dir> --dry-run
     ids.txt: one stored run folder per line (under season2-handoff/results/experiments/base2/runs, or absolute); '#' comments; 'skip RUN MATCH_ID' lines.
"""


# ---------------------------------------------------------------------------------------------- arguments
def add_arguments(p):
    g = p.add_argument_group("protocol ab (A/B pipeline, season2-handoff/bench/ab.py)")
    g.add_argument("--fields", default="weak,strong", help="ab: comma list of weak, strong, hu or sub-fields house cat stand S11 S01 R1 R2 R3 A1 A2 A3")
    g.add_argument("--seeds-count", default=None, metavar="K|weak=K,strong=K", help="ab: a fresh block of K seeds per field group starting at --start-seed N (same as --seeds N-(N+K-1)); overrides --seeds")
    g.add_argument("--rotations", type=int, default=6, help="ab: six-player seat rotations per seed and field (default 6)")
    g.add_argument("--twin", nargs=2, metavar=("A_LOG", "B_LOG"), default=None,
                   help="ab: logging twins of A and B (same decisions, write B_LOGDIR lines with a 'diff' flag); they play in place of A and B and decisions changed per 100 hero hands are reported")
    g.add_argument("--container-ids", default=None, metavar="FILE", help="ab: re-run stored match ids in the container with bot B as hero (see usage)")
    g.add_argument("--stored-arm", default="B", help="ab container mode: the stored arm tag whose matches are re-run (default B, the base in base2)")
    g.add_argument("--fast-twins", action="store_true", help="ab: seat a patched copy (results/cache/twins/<sha>/, decision-identical, speed/*.patch) in place of any seated bot whose original bot.py sha matches a patch; cache keys use the original sha")
    g.add_argument("--no-cache", action="store_true", help="ab: do not read or write results/cache/ab (twin-log runs never use it)")
    g.add_argument("--out", default=None, help="ab: output folder (records, table.md, summary.json)")
    g.add_argument("--report-only", action="store_true", help="ab: recompute the table from stored records, run nothing")
    g.add_argument("--dry-run", action="store_true", help="ab: print the jobs that would run and the machine state, run nothing")
    g.add_argument("--runs-a", default=None, help="ab report-only: folder of arm A records (*.json.gz); default <out>/runs/A")
    g.add_argument("--runs-b", default=None, help="ab report-only: folder of arm B records; default <out>/runs/B")
    g.add_argument("--hero-id", default="hero", help="ab: id the hero is seated under (shim seeding depends on it; default hero, as jobs_v.py)")
    g.add_argument("--container-chunk", type=int, default=12, help="ab container mode: matches per chunk; the free-container wait happens before each chunk")


# ---------------------------------------------------------------------------------------------- seeds and fields
def _rng(txt):
    txt = txt.strip()
    m = re.fullmatch(r"(\d+)-(\d+)", txt)
    if m:
        return list(range(int(m.group(1)), int(m.group(2)) + 1))
    if re.fullmatch(r"\d+", txt):
        return [int(txt)]
    raise SystemExit("REFUSED: cannot read seeds %r (use 14501-14524, or weak=14501-14524,strong=14401-14416)" % txt)


def parse_seeds(arg, seed_start=1):
    """-> {group or '*': [seeds]}"""
    if isinstance(arg, int):
        if arg > 2000:
            raise SystemExit("REFUSED: --seeds %d would be a count of %d seeds; write a single seed as %d-%d" % (arg, arg, arg, arg))
        return {"*": list(range(seed_start, seed_start + arg))}
    out = {}
    for part in str(arg).split(","):
        if "=" in part:
            k, v = part.split("=", 1)
            if k not in GROUPS:
                raise SystemExit("REFUSED: seed key %r is not one of %s" % (k, sorted(GROUPS)))
            out[k] = _rng(v)
        else:
            out.setdefault("*", [])
            out["*"] += _rng(part)
    return out


def seeds_from_count(count, start):
    """--seeds-count K (or weak=24,strong=16) with --start-seed N -> a --seeds string: every group gets N..N+K-1 (weak=N-..,strong=N-..)."""
    parts = [p for p in str(count).split(",") if p]
    out = []
    for p in parts:
        k, _, v = p.rpartition("=")
        if not v.isdigit() or int(v) < 1:
            raise SystemExit("REFUSED: cannot read --seeds-count %r (use 24 or weak=24,strong=16)" % count)
        if k and k not in GROUPS:
            raise SystemExit("REFUSED: seed key %r is not one of %s" % (k, sorted(GROUPS)))
        a, b = start, start + int(v) - 1
        out.append("%s%d-%d" % (k + "=" if k else "", a, b))
    return ",".join(out)


def parse_fields(txt):
    subs = []
    for f in [x for x in txt.split(",") if x]:
        if f in GROUPS:
            subs += GROUPS[f]
        elif f in SUB_TO_GROUP:
            subs.append(f)
        else:
            raise SystemExit("REFUSED: unknown field %r (weak, strong, hu, or %s)" % (f, " ".join(SUB_TO_GROUP)))
    return list(dict.fromkeys(subs))


def seeds_for(group, seedmap):
    s = seedmap.get(group) or seedmap.get("*")
    if not s:
        raise SystemExit("REFUSED: no seeds for group %r (give --seeds %s=A-B or a plain range)" % (group, group))
    return s


_T = {}


def tables():
    """Stored fx00 line-ups of the factorial runs: (table, rotation) -> (bots, ids) (as results/experiments/f1/jobs.py tables())."""
    if _T:
        return _T
    for st in "ABC":
        for line in open(S2 / ("results/runs/factorial_%s/matches.jsonl" % st)):
            if '"fx00"' not in line:
                continue
            sp = json.loads(line)["spec"]
            t, r = sp["tag"]["table"], sp["tag"]["rot"]
            if sp["tag"]["arm"] == "fx00" and (t, r) not in _T:
                _T[(t, r)] = (sp["bots"], sp["ids"])
    return _T


def _rot(bots, ids, r):
    return (bots[-r:] + bots[:-r], ids[-r:] + ids[:-r]) if r else (bots, ids)


def lineups(sub, seeds, rotations, hero_dir, hero_id):
    """Yield (match_id, seed, bots, ids) for one sub-field, hero seated as hero_dir under hero_id. Same lines as v2/v/jobs_v.py weak()/strong() and v2/t/jobs_t.py hu()."""
    if sub in ("house", "cat", "stand"):
        T = tables()
        cat = sorted(i for i, e in registry().items() if e.get("role") == "catalogue" and e["split"] == "develop" and i.endswith("_a") and i[:3] not in CAT_SKIP)
        stand = json.load(open(EXP / "pool2/standins/fields.json"))["real"][:4]
        for i, s in enumerate(seeds):
            for r in range(rotations):
                if sub == "house":
                    bots, ids = T[(HOUSE[i % 4], r)]
                    bots = list(bots); ids = list(ids)
                    bots[ids.index("hero")] = hero_dir
                    ids = [hero_id if x == "hero" else x for x in ids]
                elif sub == "cat":
                    opp = random.Random(s).sample(cat, 5)
                    bots, ids = _rot([hero_dir] + [str(reg_dir(o)) for o in opp], [hero_id] + opp, r)
                else:
                    sopp = stand[i % 4]["opp"]
                    bots, ids = _rot([hero_dir] + [str(reg_dir(o)) for o in sopp], [hero_id] + sopp, r)
                yield "fx_%s_s%d_r%d" % (sub, s, r), s, bots, ids
    elif sub in ("S11", "S01"):
        T = tables()
        for s in seeds:
            for r in range(rotations):
                bots, ids = T[(sub, r)]
                bots = list(bots); ids = list(ids)
                bots[ids.index("hero")] = hero_dir
                ids = [hero_id if x == "hero" else x for x in ids]
                yield "fx_%s_s%d_r%d" % (sub, s, r), s, bots, ids
    elif sub in HU_DIRS:
        for s in seeds:
            for o in "ab":
                R = str(HU_DIRS[sub])
                yield "%s_s%d_%s" % (sub, s, o), s, ([R, hero_dir] if o == "a" else [hero_dir, R]), ([sub, hero_id] if o == "a" else [hero_id, sub])
    else:
        raise SystemExit("unknown sub-field " + sub)


def bot_dir(path):
    p = Path(path).resolve()
    if p.is_file():
        if p.name != "bot.py":
            raise SystemExit("REFUSED: %s is not a bot.py" % p)
        p = p.parent
    if not (p / "bot.py").is_file():
        raise SystemExit("REFUSED: %s has no bot.py" % p)
    return str(p)


def check_forbidden(bots):
    for b in bots:
        if any(f in b for f in FORBIDDEN):
            raise SystemExit("REFUSED: %s is a validation, held-back or sealed bot (or third-party code)" % b)


# ---------------------------------------------------------------------------------------------- result cache, fast twins
_DS = {}


def file_sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def dir_sha(d):
    """sha256 over every file of a bot folder (sorted relative names and bytes); memoised per process."""
    if d not in _DS:
        h = hashlib.sha256()
        for f in sorted(x for x in Path(d).rglob("*") if x.is_file() and "__pycache__" not in x.parts):
            h.update(str(f.relative_to(d)).encode()); h.update(b"\0"); h.update(f.read_bytes()); h.update(b"\0")
        _DS[d] = h.hexdigest()
    return _DS[d]


def runner_version():
    h = hashlib.sha256()
    for f in ("bench/inproc.py", "bench/seedshim.py", "bench/runner.py", "bench/ab.py:one", "sandbox/match.py", "engine/game.py"):
        n = f.split(":")[0]
        h.update(n.encode()); h.update(Path(S2 / n).read_bytes() if ":" not in f else b"one-v1:ACTION_TIMEOUT=6")
    return h.hexdigest()[:16]


def cache_key(job):
    """Original (never twin) sha of every seated bot, seat ids, match id, seed, hands, runner version."""
    ob = job.get("orig_bots") or job["bots"]
    return hashlib.sha256(json.dumps([[dir_sha(b) for b in ob], job["ids"], job["match_id"], job["seed"], job["hands"], runner_version()]).encode()).hexdigest()


def cache_path(key):
    return CACHE / key[:2] / (key + ".json.gz")


def twin_map():
    """original bot.py sha -> patch file (speed/patch_*.patch; preimage = the file named in the patch header)."""
    m = {}
    for pf in sorted(SPEED.glob("patch_*.patch")):
        first = pf.read_text().splitlines()[0]
        target = S2 / first.split()[1][2:]
        m[file_sha(target)] = (pf, target)
    return m


def make_twin(orig_dir, patchfile):
    sha = file_sha(Path(orig_dir) / "bot.py")
    d = TWINS / sha
    if not (d / "bot.py").exists():
        tmp = TWINS / (sha + ".tmp")
        shutil.rmtree(tmp, ignore_errors=True); TWINS.mkdir(parents=True, exist_ok=True)
        shutil.copytree(orig_dir, tmp, ignore=shutil.ignore_patterns("__pycache__"))
        r = subprocess.run(["patch", "-s", str(tmp / "bot.py"), str(patchfile)], capture_output=True, text=True)
        if r.returncode:
            shutil.rmtree(tmp, ignore_errors=True)
            raise SystemExit("REFUSED: patch %s does not apply to %s: %s" % (patchfile, orig_dir, r.stdout + r.stderr))
        os.rename(tmp, d)
    return str(d)


def apply_twins(jobs):
    tm = twin_map(); done = {}
    for j in jobs:
        j["orig_bots"] = list(j["bots"])
        nb = []
        for b in j["bots"]:
            sha = file_sha(Path(b) / "bot.py")
            if sha in tm:
                if b not in done:
                    done[b] = make_twin(b, tm[sha][0])
                b = done[b]
            nb.append(b)
        j["bots"] = nb
        j["twin_sha"] = [file_sha(Path(b) / "bot.py") for b in nb]
    return jobs


def order_longest_first(jobs):
    return sorted(jobs, key=lambda j: -EXPECTED_S.get(j.get("field"), 3.0))


def build_jobs(a_dir, b_dir, subs, seedmap, rotations, hands, out, hero_id, twin=None):
    """Job list: both arms, same seed, same match id, same line-up. Arm names are A and B."""
    jobs = []
    arms = {"A": (twin[0] if twin else a_dir), "B": (twin[1] if twin else b_dir)}
    for sub in subs:
        seeds = seeds_for(SUB_TO_GROUP[sub], seedmap)
        for arm, d in arms.items():
            for mid, s, bots, ids in lineups(sub, seeds, rotations, d, hero_id):
                check_forbidden(bots)
                jobs.append({"bots": bots, "ids": ids, "seed": s, "hands": hands, "match_id": mid, "arm": arm, "field": sub, "hero": hero_id,
                             "out": str(Path(out) / "runs" / arm / mid), "log": (str(Path(out) / "twinlog" / arm) if twin else None)})
    return jobs


# ---------------------------------------------------------------------------------------------- one match (fresh interpreter), as v2/v/drive_v.py one()
def one(job):
    os.environ.update({"USE_DOCKER": "false", "ACTION_TIMEOUT": "6", "PYTHONHASHSEED": "0", "PYTHONDONTWRITEBYTECODE": "1"})
    for k in ("BLEND_FORCE", "BLEND_LOGDIR", "ADVISED_LOGDIR", "BENCH_COLLECT_DBG", "B_LOGDIR"):
        os.environ.pop(k, None)
    if job.get("log"):
        os.environ["B_LOGDIR"] = job["log"]
    sys.path.insert(0, str(S2))
    import shutil
    from bench.runner import MatchSpec
    from bench.seedshim import make_shim
    from bench.inproc import install
    import sandbox.match as M
    spec = MatchSpec(bots=job["bots"], seed=job["seed"], hands=job["hands"], match_id=job["match_id"], ids=job["ids"]).resolved()
    install(M, spec)
    tmp = Path(job["out"] + "_tmp")
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    try:
        paths = {bid: str(make_shim(bd, bid, spec.seed, tmp)) for bid, bd in zip(spec.ids, spec.bots)}
        t0 = time.time()
        res = M.run_match(spec.match_id, paths, n_hands=spec.hands, seed=spec.seed)
        dt = time.time() - t0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    hid = job.get("hero", "hero")
    out = {"match_id": spec.match_id, "ids": spec.ids, "seed": spec.seed, "n_hands": res["n_hands"], "final_stacks": res["final_stacks"],
           "bot_errors": {k: len(v) for k, v in res["bot_errors"].items()}, "bot_error_first": {k: str(v[0])[:300] for k, v in res["bot_errors"].items() if v}, "first_run": job.get("first_run"), "dur": round(dt, 1), "hero": hid, "orig_sha": [file_sha(Path(b) / "bot.py") for b in job.get("orig_bots") or job["bots"]], "seat_sha": [file_sha(Path(b) / "bot.py") for b in job["bots"]],
           "hero_fs": [h["final_stacks"].get(hid, 0) for h in res["hands"]]}
    Path(job["out"]).parent.mkdir(parents=True, exist_ok=True)
    tmpf = job["out"] + ".json.gz.part"
    with gzip.open(tmpf, "wt") as f:
        json.dump(out, f)
    os.replace(tmpf, job["out"] + ".json.gz")
    print("done", spec.match_id, res["n_hands"], res["final_stacks"].get(hid), round(dt, 1), flush=True)


def load1():
    return float(open("/proc/loadavg").read().split()[0])


def hero_errors_of(job):
    """(count, first error text) of the hero in the record this job just wrote, or None."""
    try:
        with gzip.open(job["out"] + ".json.gz", "rt") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return None
    hid = job.get("hero", "hero")
    n = (d.get("bot_errors") or {}).get(hid, 0)
    return (n, (d.get("bot_error_first") or {}).get(hid, "")) if n else None


def run_batch(jobs, workers, use_cache=True):
    from concurrent.futures import ThreadPoolExecutor
    workers = max(1, min(workers, MAX_WORKERS))
    todo = [j for j in jobs if not Path(j["out"] + ".json.gz").exists()]
    hits = 0
    for j in list(todo):
        j["_key"] = cache_key(j) if use_cache and not j.get("log") else None
        if j["_key"] and cache_path(j["_key"]).exists():
            Path(j["out"]).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(cache_path(j["_key"]), j["out"] + ".json.gz")
            todo.remove(j); hits += 1
    todo = order_longest_first(todo)
    print("%d jobs to run of %d (%d read from the cache; %d workers, longest first, start only while 1-minute load < %d)" % (len(todo), len(jobs), hits, workers, LOAD_LIMIT), flush=True)
    failed = []
    env = dict(os.environ, PYTHONHASHSEED="0", PYTHONPATH=str(S2))

    def run(j):
        while load1() >= LOAD_LIMIT:
            time.sleep(20)
        Path(j["out"]).parent.mkdir(parents=True, exist_ok=True)
        r = subprocess.run([PY, "-m", "bench.ab", "--job", json.dumps(j)], env=env, capture_output=True, text=True, cwd=str(S2), timeout=3600)
        if r.returncode == 0 and not j.get("first_run"):
            first = hero_errors_of(j)                # a match in which the hero had errors (process died under load, ...) is re-run ONCE; both counts are kept in the record
            if first:
                print("HERO_ERRORS %s first run: %d (%s); re-running once" % (j["match_id"], first[0], first[1][:120]), flush=True)
                j = dict(j, first_run={"hero_errors": first[0], "first_error": first[1]})
                r = subprocess.run([PY, "-m", "bench.ab", "--job", json.dumps(j)], env=env, capture_output=True, text=True, cwd=str(S2), timeout=3600)
        if r.returncode == 0:
            print(r.stdout.strip().splitlines()[-1], flush=True)
            if j.get("_key"):
                cp = cache_path(j["_key"]); cp.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(j["out"] + ".json.gz", str(cp) + ".part"); os.replace(str(cp) + ".part", cp)
        else:
            failed.append(j["match_id"])
            print("FAILED %s %s" % (j["match_id"], r.stderr[-600:]), flush=True)

    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(run, todo))
    print("BATCH_DONE failed=%d" % len(failed), flush=True)
    return failed


# ---------------------------------------------------------------------------------------------- records
def field_of(mid):
    p = mid.split("_")
    return p[1] if mid.startswith("fx_") else p[0]


def seed_of(mid):
    m = re.search(r"_s(\d+)", mid)
    return int(m.group(1)) if m else 0


def _norm(d, hero):
    """-> dict(final, hands, errs). Accepts this tool's records (hero_fs) and drive.py records (hands[].fs)."""
    if "hero_fs" in d:
        fs = d["hero_fs"]
    else:
        fs = [h["fs"].get(hero, 0) for h in d["hands"]]
    prev, alive = 10000, 0
    for s in fs:
        if prev > 0:
            alive += 1
        prev = s
    return {"final": d["final_stacks"].get(hero, 0), "hands": alive, "errs": d["bot_errors"].get(hero, 0), "first_errs": ((d.get("first_run") or {}).get("hero_errors", 0))}


def load_folder(folder, hero="hero"):
    out = {}
    for f in sorted(Path(folder).glob("*.json.gz")):
        d = json.load(gzip.open(f))
        out[d["match_id"]] = dict(_norm(d, d.get("hero", hero)), seed=d.get("seed", seed_of(d["match_id"])))
    return out


def load_jsonl_records(path):
    """bench/runner.py matches.jsonl: key = match id (hero is the spec's tag hero, or `hero`)."""
    out = {}
    for line in open(path):
        r = json.loads(line)
        if r.get("status") != "ok":
            continue
        sp = r["spec"]
        hid = sp.get("tag", {}).get("hero") or "hero"
        net = r["per_hand_net"].get(hid, [])
        prev, alive = 10000, 0
        for x in net:
            if prev > 0:
                alive += 1
            prev += x
        out[sp["match_id"]] = {"final": r["final_stacks"].get(hid, 0), "hands": alive, "errs": len(r["bot_errors"].get(hid) or []), "seed": sp["seed"]}
    return out


def twin_stats(logdir, recs):
    """changed decisions and decisions logged, and hero hands of the matches that have a log file."""
    ch = {}
    for f in sorted(Path(logdir).glob("*.jsonl")):
        mid = f.stem
        n = c = 0
        for line in open(f):
            try:
                r = json.loads(line)
            except Exception:
                continue
            if "use_u" in r and not r["use_u"]:
                continue
            n += 1
            c += 1 if r.get("diff") else 0
        ch[mid] = (n, c)
    return ch


# ---------------------------------------------------------------------------------------------- the table
def fmt(t):
    return "%+.2f [%+.2f, %+.2f]" % t


def analyse(A, B, subs=None, twinA=None, twinB=None, label=""):
    from harness import stats as ST
    ids = sorted(set(A) & set(B))
    unpaired = len(set(A) ^ set(B))
    present = collections.OrderedDict()
    for m in ids:
        present.setdefault(field_of(m), []).append(m)
    order = [s for s in (subs or []) if s in present] or sorted(present)
    rows, series = {}, {"A": {}, "B": {}, "D": {}}
    for f in order:
        cl = {"A": collections.defaultdict(list), "B": collections.defaultdict(list), "D": collections.defaultdict(list)}
        bk = [0, 0, 0]; errs = 0; ferr = 0; hh = [0, 0]
        for m in present[f]:
            a, b, s = A[m], B[m], seed_of(m)
            ya, yb = (a["final"] - 10000) / 400.0, (b["final"] - 10000) / 400.0
            cl["A"][s].append(ya); cl["B"][s].append(yb); cl["D"][s].append((b["final"] - a["final"]) / 400.0)
            bk[0] += 1; bk[1] += a["final"] == 0; bk[2] += b["final"] == 0; errs += a["errs"] + b["errs"]; ferr += a.get("first_errs", 0) + b.get("first_errs", 0)
            hh[0] += a["hands"]; hh[1] += b["hands"]
        for k in "ABD":
            series[k][f] = [statistics.fmean(v) for _, v in sorted(cl[k].items())]
        row = {"field": f, "seeds": len(series["D"][f]), "matches": bk[0], "A": ST.bootstrap_ci(series["A"][f], 10000, 7), "B": ST.bootstrap_ci(series["B"][f], 10000, 7),
               "diff": ST.bootstrap_ci(series["D"][f], 10000, 7), "broke_A": bk[1], "broke_B": bk[2], "hero_errors": errs, "hero_errors_first_run": ferr, "hero_hands_A": hh[0], "hero_hands_B": hh[1]}
        for arm, tw, hk in (("A", twinA, "hero_hands_A"), ("B", twinB, "hero_hands_B")):
            if tw is not None:
                sel = [m for m in present[f] if m in tw]
                hands = sum((A if arm == "A" else B)[m]["hands"] for m in sel)
                n = sum(tw[m][0] for m in sel); c = sum(tw[m][1] for m in sel)
                row["changed_" + arm] = (c, n, 100.0 * c / hands if hands else float("nan"))
        rows[f] = row
    pooled = {}
    for g, gs in GROUPS.items():
        fl = [f for f in order if f in gs]
        if len(fl) > 1:
            pooled[g] = {"fields": fl, "matches": sum(rows[f]["matches"] for f in fl), "A": ST.stratified_bootstrap_ci({f: series["A"][f] for f in fl}, 4000, 12345),
                         "B": ST.stratified_bootstrap_ci({f: series["B"][f] for f in fl}, 4000, 12345), "diff": ST.stratified_bootstrap_ci({f: series["D"][f] for f in fl}, 4000, 12345),
                         "broke_A": sum(rows[f]["broke_A"] for f in fl), "broke_B": sum(rows[f]["broke_B"] for f in fl)}
            for arm, tw in (("A", twinA), ("B", twinB)):
                if tw is not None:
                    c = sum(rows[f]["changed_" + arm][0] for f in fl); hands = sum(sum((A if arm == "A" else B)[m]["hands"] for m in present[f] if m in tw) for f in fl)
                    pooled[g]["changed_" + arm] = (c, None, 100.0 * c / hands if hands else float("nan"))
    lines = ["### %s  (B - A; %d paired matches; unpaired %d)" % (label or "A/B", len(ids), unpaired),
             "| field | seeds | matches | A BB/100 | B BB/100 | difference (B-A) | broke A | broke B |" + (" changed per 100 hero hands (A / B) |" if twinA is not None or twinB is not None else ""),
             "|---|---|---|---|---|---|---|---|" + ("---|" if twinA is not None or twinB is not None else "")]

    def tw(r):
        if twinA is None and twinB is None:
            return ""
        g = lambda k: ("%.2f" % r[k][2]) if k in r else "n/a"
        return " %s / %s |" % (g("changed_A"), g("changed_B"))
    for f in order:
        r = rows[f]
        lines.append("| %s | %d | %d | %s | %s | **%s** | %d | %d |%s" % (f, r["seeds"], r["matches"], fmt(r["A"]), fmt(r["B"]), fmt(r["diff"]), r["broke_A"], r["broke_B"], tw(r)))
    for g, r in pooled.items():
        lines.append("| pooled %s (equal weight per field) | | %d | %s | %s | **%s** | %d | %d |%s" % (g, r["matches"], fmt(r["A"]), fmt(r["B"]), fmt(r["diff"]), r["broke_A"], r["broke_B"], tw(r)))
    if rows:
        w = min(rows.values(), key=lambda r: r["diff"][0])
        lines.append("worst field: %s %s; hero errors in these records: %d (first runs that were re-run once: %d)" % (w["field"], fmt(w["diff"]), sum(r["hero_errors"] for r in rows.values()), sum(r["hero_errors_first_run"] for r in rows.values())))
    return "\n".join(lines), {"rows": rows, "pooled": pooled, "paired": len(ids), "unpaired": unpaired, "per_match_diff": {m: B[m]["final"] - A[m]["final"] for m in ids}}


# ---------------------------------------------------------------------------------------------- container mode (as v2/k/rerun_k.py + v2/v/gate_legB_v.sh)
BUSY_PATTERNS = ("run_lineups.sh", "rerun", "gate_legB", "legB_", "harness.cli compare", "bench.runner", "docker exec", "podman exec", "poolworker", "--pool-worker")


def busy_processes():
    me = {str(os.getpid()), str(os.getppid())}
    out = []
    for line in subprocess.run(["ps", "-eo", "pid,cmd"], capture_output=True, text=True).stdout.splitlines()[1:]:
        pid, _, cmd = line.strip().partition(" ")
        if pid in me or "grep" in cmd or "bench.ab" in cmd or ("--protocol ab" in cmd and "--container-ids" not in cmd):
            continue
        if any(p in cmd for p in BUSY_PATTERNS):
            out.append((pid, cmd[:110]))
    return out


def wait_free(dry=False):
    while True:
        b = busy_processes(); L = load1()
        if not b and L < CONTAINER_LOAD:
            return True
        print("container not free (load %.1f, %d busy processes: %s)" % (L, len(b), "; ".join(x[1][:50] for x in b[:3])), flush=True)
        if dry:
            return False
        time.sleep(60)


def container_specs(idfile, b_dir, stored_arm, root=None):
    root = Path(root) if root else EXP / "base2" / "runs"
    dirs, skip = [], set()
    for line in open(idfile):
        line = line.split("#")[0].strip()
        if not line:
            continue
        w = line.split()
        if w[0] == "skip":
            skip.add((w[1], w[2]))
        else:
            dirs.append(w[0])
    from bench.runner import MatchSpec
    from bench.runs import read_records
    specs = []
    for src in dirs:
        base = Path(src) if Path(src).is_absolute() else root / src
        seen = set()
        for d in read_records(base):
            sp = d["spec"]
            if sp["tag"].get("arm") != stored_arm or d["status"] != "ok" or sp["match_id"] in seen or (src, sp["match_id"]) in skip:
                continue
            seen.add(sp["match_id"]); hid = sp["tag"]["hero"]
            bots = [b_dir if Path(b).name == hid else b for b in sp["bots"]]
            assert bots.count(b_dir) == 1, (src, sp["match_id"])
            check_forbidden(bots)
            specs.append(MatchSpec(bots=bots, seed=sp["seed"], hands=sp["hands"], match_id=sp["match_id"], tag=dict(sp["tag"], src=Path(src).name, hero=hid), shim=sp["shim"], ids=sp["ids"],
                                   engine=sp["engine"], stable_decks=sp["stable_decks"], start_stacks=sp["start_stacks"]))
    return specs, root


def run_container(args, a_dir, b_dir, out):
    sys.path.insert(0, str(S2))
    specs, root = container_specs(args.container_ids, b_dir, args.stored_arm)
    print("container mode: %d stored matches (arm tag %s) would be re-run with the hero folder = %s" % (len(specs), args.stored_arm, b_dir))
    for sp in specs[:8]:
        print("  job %s/%s seed %d hands %d hero %s" % (sp.tag.get("src"), sp.match_id, sp.seed, sp.hands, sp.tag.get("hero")))
    if len(specs) > 8:
        print("  ... %d more" % (len(specs) - 8))
    free = wait_free(dry=True) if args.dry_run else True
    if args.dry_run:
        print("dry run: container free now = %s; chunks of %d, one container job at a time (workers=1), free-container wait before each chunk; nothing was run" % (free, args.container_chunk))
        return
    os.environ.update({"PYTHONHASHSEED": "0", "BOT_CPUS": "0.5", "BENCH_SLOTS": "4", "PYTHONDONTWRITEBYTECODE": "1"})
    os.environ["PATH"] = str(S2 / "bench/container") + os.pathsep + os.environ["PATH"]
    from bench import runner as R
    R.RUNS_ROOT = Path(out) / "container"
    rid = "B"
    for i in range(0, len(specs), args.container_chunk):
        wait_free()
        R.run_specs(specs[i:i + args.container_chunk], run_id=rid, workers=1, mode="docker-pool", progress=False)
    B = load_jsonl_records(Path(out) / "container" / rid / "matches.jsonl")
    report_container(args, specs, B, root, out)


def report_container(args, specs, B, root, out):
    from bench.runs import read_records
    stored = {}
    for src in {sp.tag["src"] for sp in specs}:
        for d in read_records(root / src):
            sp = d["spec"]
            if sp["tag"].get("arm") == args.stored_arm and d["status"] == "ok":
                hid = sp["tag"]["hero"]
                stored[sp["match_id"]] = {"final": d["final_stacks"].get(hid, 0), "hands": d["n_hands_played"], "errs": 0, "seed": sp["seed"]}
    txt, summ = analyse(stored, B, None, label="container: stored %s (A) vs bot B in the container" % args.stored_arm)
    print(txt)
    (Path(out) / "table.md").write_text(txt + "\n")


# ---------------------------------------------------------------------------------------------- front door
def cli_main(args):
    if getattr(args, "seeds_count", None):
        args.seeds = seeds_from_count(args.seeds_count, args.seed_start)
    # numpy is needed for the bootstrap; the system python3 has none, the season 2 venv has.
    try:
        import numpy  # noqa: F401
    except ImportError:
        env = dict(os.environ, PYTHONHASHSEED="0", PYTHONPATH=str(ROOT) + os.pathsep + os.environ.get("PYTHONPATH", ""))
        os.execve(PY, [PY, "-m", "harness.cli"] + sys.argv[1:], env)
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    if str(S2) not in sys.path:
        sys.path.insert(0, str(S2))
    hands = args.hands or 400
    subs = parse_fields(args.fields)
    if args.report_only:
        if not (args.runs_a and args.runs_b) and not args.out:
            raise SystemExit("REFUSED: --report-only needs --runs-a and --runs-b, or --out of an earlier run")
        ra = Path(args.runs_a) if args.runs_a else Path(args.out) / "runs" / "A"
        rb = Path(args.runs_b) if args.runs_b else Path(args.out) / "runs" / "B"
        A, B = load_folder(ra, args.hero_id), load_folder(rb, args.hero_id)
        if isinstance(args.seeds, str):                      # a seed window restricts the report (stored folders can hold later extensions)
            sm = parse_seeds(args.seeds, args.seed_start)
            keep = lambda m: seed_of(m) in set(sm.get(SUB_TO_GROUP.get(field_of(m), ""), None) or sm.get("*", []))
            A = {m: r for m, r in A.items() if keep(m)}; B = {m: r for m, r in B.items() if keep(m)}
        twA = twin_stats(Path(args.out) / "twinlog" / "A", A) if args.out and (Path(args.out) / "twinlog" / "A").is_dir() else None
        twB = twin_stats(Path(args.out) / "twinlog" / "B", B) if args.out and (Path(args.out) / "twinlog" / "B").is_dir() else None
        txt, summ = analyse(A, B, subs, twA, twB, label="report-only: %s vs %s" % (ra, rb))
        print(txt)
        if args.out:
            Path(args.out).mkdir(parents=True, exist_ok=True)
            (Path(args.out) / "table.md").write_text(txt + "\n")
            (Path(args.out) / "summary.json").write_text(json.dumps(summ, indent=1, default=str))
        return
    if not args.bot_a or not args.bot_b:
        raise SystemExit("REFUSED: give bot A and bot B (bot.py paths or folders)")
    if not args.out:
        raise SystemExit("REFUSED: --out <dir> is required (records, table, summary go there)")
    a_dir, b_dir = bot_dir(args.bot_a), bot_dir(args.bot_b)
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    if args.container_ids:
        return run_container(args, a_dir, b_dir, out)
    twin = [bot_dir(args.twin[0]), bot_dir(args.twin[1])] if args.twin else None
    seedmap = parse_seeds(args.seeds, args.seed_start)
    jobs = build_jobs(a_dir, b_dir, subs, seedmap, args.rotations, hands, out, args.hero_id, twin)
    if args.fast_twins:
        jobs = apply_twins(jobs)
    else:
        for j in jobs:
            j["orig_bots"] = list(j["bots"])
    (out / "jobs.json").write_text(json.dumps(jobs))
    print("A=%s\nB=%s%s\nfields %s; %d jobs (%d matches per arm); hands %d; out %s" % (a_dir, b_dir, ("\ntwins %s" % twin) if twin else "", subs, len(jobs), len(jobs) // 2, hands, out))
    if args.dry_run:
        for j in jobs[:6]:
            print("  job", j["arm"], j["match_id"], "seed", j["seed"], [Path(b).name for b in j["bots"]])
        print("  ... dry run, nothing run; %d already on disk" % sum(Path(j["out"] + ".json.gz").exists() for j in jobs))
        return
    failed = run_batch(jobs, args.workers, use_cache=not args.no_cache)
    A, B = load_folder(out / "runs" / "A", args.hero_id), load_folder(out / "runs" / "B", args.hero_id)
    twA = twin_stats(out / "twinlog" / "A", A) if twin else None
    twB = twin_stats(out / "twinlog" / "B", B) if twin else None
    txt, summ = analyse(A, B, subs, twA, twB, label="%s vs %s" % (Path(a_dir).name, Path(b_dir).name))
    summ["failed_jobs"] = failed
    print(txt)
    (out / "table.md").write_text(txt + "\n")
    (out / "summary.json").write_text(json.dumps(summ, indent=1, default=str))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="internal worker: --job JSON runs one match")
    ap.add_argument("--job")
    a = ap.parse_args()
    if a.job:
        one(json.loads(a.job))
