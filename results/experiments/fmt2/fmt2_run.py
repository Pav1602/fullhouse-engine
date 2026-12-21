"""Blinds-and-seats bench. From season2-handoff/:  nice -n 19 .venv/bin/python results/experiments/fmt2/fmt2_run.py [--hands 400] [--workers 3]
Hero builds: ev3h_debug (ev3g + fmt_from_game=on), ev3g_debug, base (base_flags_off).  Variants (engine_2027, hero seat = (seed-401) mod seats, seeds 401-410):
  a blinds 100/200, 10,000 chips, 6 seats | b 100/200, 20,000, 6 | c 50/100, 10,000, 8 seats | d 50/100, 10,000, 10 seats.
Tables: house = develop_mixed recipe (develop levels e0/e1, weights 0.4/.2/.2/.2) drawn for seats-1 opponents; ghost = develop_ghost_field bots drawn from the union of its lineups.
All opponents are our own pool bots; no validate_* or sealed_* scenario.  Records: results/experiments/fmt2/runs/matches.jsonl (resumable, keyed).  Load gate: 1-minute load < 24 before each start."""
import argparse, json, os, random, subprocess, sys, time, hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(S2))
from bench.scenarios import load_registry, candidates          # noqa: E402

BUILDS = {"ev3h": S2 / "results/experiments/ev3/frozen/ev3h_debug", "ev3g": S2 / "results/experiments/ev3/frozen/ev3g_debug", "base": S2 / "results/experiments/format/frozen/base_flags_off"}
VARIANTS = {"a": dict(sb=100, bb=200, stack=10000, n=6), "b": dict(sb=100, bb=200, stack=20000, n=6), "c": dict(sb=50, bb=100, stack=10000, n=8), "d": dict(sb=50, bb=100, stack=10000, n=10), "s": dict(sb=50, bb=100, stack=10000, n=6)}
_lo, _hi = map(int, os.environ.get("FMT2_SEEDS", "401-410").split("-"))
SEEDS = range(_lo, _hi + 1)


def rng_for(*a):
    return random.Random(int(hashlib.sha256("|".join(map(str, a)).encode()).hexdigest()[:16], 16))


def opponents(table, seed, k, reg, ghosts):
    r = rng_for(table, seed, k)
    if table == "house":
        archs, w = ["aggressive", "loose", "neutral", "tight"], [0.2, 0.2, 0.4, 0.2]
        pick = []
        for _ in range(k):
            for _t in range(20):
                a = r.choices(archs, weights=w)[0]
                c = r.choice(candidates(reg, [a], ["e0", "e1"]))
                if c not in pick:
                    break
            pick.append(c)
        return [c["path"] for c in pick]
    return r.sample(ghosts, k)


def specs():
    reg = load_registry()
    g = json.load(open(S2 / "pool/scenarios/ghost_v0.json"))["scenarios"][0]
    assert g["name"] == "develop_ghost_field"
    ghosts = sorted({p for l in g["lineups"].values() for p in l})
    out = []
    for var, v in VARIANTS.items():
        for table in ("house", "ghost"):
            for seed in SEEDS:
                opp = opponents(table, seed, v["n"] - 1, reg, ghosts)
                rot = (seed - 401) % v["n"]
                for b in BUILDS:
                    names = ["o%d_%s" % (i, Path(o).name) for i, o in enumerate(opp)]
                    bots = [str(S2 / o) for o in opp[:rot]] + [str(BUILDS[b])] + [str(S2 / o) for o in opp[rot:]]
                    ids = names[:rot] + ["hero"] + names[rot:]
                    mid = "fmt2_%s_%s_s%d" % (var, table, seed)
                    out.append({"var": var, "table": table, "seed": seed, "build": b, "rot": rot, "spec": {"bots": bots, "ids": ids, "seed": seed, "match_id": mid, "hero": "hero",
                                "small_blind": v["sb"], "big_blind": v["bb"], "stack": v["stack"]}})
    return out


def run_one(item, hands, wd):
    key = "%s_%s_s%d_%s" % (item["var"], item["table"], item["seed"], item["build"])
    d = wd / key
    d.mkdir(parents=True, exist_ok=True)
    spec = {**item["spec"], "hands": hands}
    (d / "spec.json").write_text(json.dumps(spec))
    while float(open("/proc/loadavg").read().split()[0]) >= float(os.environ.get("FMT2_GATE", "24")):
        time.sleep(2)
    env = {**os.environ, "PYTHONHASHSEED": "0", "PYTHONPATH": str(S2)}
    t0 = time.time()
    try:
        p = subprocess.run(["nice", "-n", "19", sys.executable, str(HERE / "fmt_match_worker.py"), str(d / "spec.json"), str(d / "out.json")], cwd=str(S2), env=env,
                           capture_output=True, text=True, timeout=3600)
        body = json.loads((d / "out.json").read_text()) if p.returncode == 0 else {"status": "failed", "stderr": p.stderr[-600:]}
    except Exception as e:
        body = {"status": "failed", "stderr": repr(e)}
    return {"key": key, "var": item["var"], "table": item["table"], "seed": item["seed"], "build": item["build"], "rot": item["rot"], "hands": hands, "wall_s": round(time.time() - t0, 1), **body}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--hands", type=int, default=400); ap.add_argument("--workers", type=int, default=3); ap.add_argument("--only", default="")
    a = ap.parse_args()
    rd = HERE / "runs"; rd.mkdir(exist_ok=True)
    jl = rd / "matches.jsonl"
    done = {json.loads(l)["key"] for l in jl.read_text().splitlines() if json.loads(l)["status"] == "ok"} if jl.exists() else set()
    todo = [s for s in specs() if "%s_%s_s%d_%s" % (s["var"], s["table"], s["seed"], s["build"]) not in done and (not a.only or s["var"] in a.only)]
    print("todo", len(todo), flush=True)
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        for r in ex.map(lambda s: run_one(s, a.hands, rd / "work"), todo):
            with open(jl, "a") as f:
                f.write(json.dumps(r) + "\n")
            print(r["key"], r["status"], r["wall_s"], flush=True)


if __name__ == "__main__":
    main()
