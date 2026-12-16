"""Endgame bench. From season2-handoff/:  nice -n 19 .venv/bin/python results/experiments/fmt2/endgame_run.py [--workers 2]
Heroes: ev3g_debug (frozen ev3g) and skantbot8 (results/gate1/frozen/skantbot8), same seeds, same match ids, same seats, engine_2027.
 hu300: 2 seats, 30,000 chips, 50/100, 200 hands, orders 0/1, seeds 801-810 | hu100: 10,000 chips, seeds 801-805 | t3: 3 seats, 20,000 chips, 200 hands, orders 0/1/2, seeds 801-806.
Opponents: forecast develop bots t01 t03 t05 t06 t08 t09 t11 t12 (never t02 t04 t07 t10), seven top-finisher ghosts, five reference bots, four house bots; t3 pairs below.
A match with a time-out or error at any seat is excluded from the records and re-run (up to 2 more times); the count is kept in endgame/excluded.jsonl.  No load gate (coordinator's instruction); nice 19."""
import argparse, json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
OUT = HERE / "endgame"
HEROES = {"ev3g": S2 / "results/experiments/ev3/frozen/ev3g_debug", "skb8": S2 / "results/gate1/frozen/skantbot8"}
FC = ["t01_theory", "t03_rebuild", "t05_antiaggro", "t06_equity", "t08_tables", "t09_pressure", "t11_weekend_a", "t12_weekend_b"]
GH = ["g_2ce77231", "g_047bba10", "g_2f5c5096", "g_9943fed9", "g_d6097760", "g_c313e7a1", "g_0c24979a"]
REF = ["aggressor", "mathematician", "ref_bot_2", "shark", "template"]
HOUSE = ["nlhe6-neutral-e0", "nlhe6-tight-e0", "nlhe6-loose-e0", "nlhe6-aggressive-e0"]
PATH = {**{n: "pool/forecast/" + n for n in FC}, **{n: "pool/virtual/ghosts/bots/" + n for n in GH}, **{n: "bots/" + n for n in REF}, **{n: "pool/house/" + n for n in HOUSE}}
FAMILY = {**{n: "forecast" for n in FC}, **{n: "ghost" for n in GH}, **{n: "reference" for n in REF}, **{n: "house" for n in HOUSE}}
T3 = [("t01_theory", "t03_rebuild"), ("t06_equity", "t09_pressure"), ("g_0c24979a", "g_c313e7a1"), ("aggressor", "shark")]
FORMATS = {"hu300": dict(stack=30000, n=2, seeds=range(801, 811)), "hu100": dict(stack=10000, n=2, seeds=range(801, 806)), "t3": dict(stack=20000, n=3, seeds=range(801, 807))}


def jobs(heroes=None, forecast_only=False):
    heroes = heroes or list(HEROES)
    out = []
    for fmt, f in FORMATS.items():
        tabs = [(o,) for o in (FC if forecast_only else FC + GH + REF + HOUSE)] if f["n"] == 2 else (T3[:2] if forecast_only else T3)
        if fmt == "hu100":
            pass
        for opp in tabs:
            for order in range(f["n"]):
                for seed in f["seeds"]:
                    for hero in heroes:
                        out.append({"fmt": fmt, "opp": "+".join(opp), "order": order, "seed": seed, "hero": hero, "stack": f["stack"]})
    return out


def key(j):
    return "%s|%s|o%d|s%d|%s" % (j["fmt"], j["opp"], j["order"], j["seed"], j["hero"])


def run_one(j):
    opp = j["opp"].split("+")
    bots = [str(S2 / PATH[o]) for o in opp]
    ids = list(opp)
    bots.insert(j["order"], str(HEROES[j["hero"]])); ids.insert(j["order"], "hero")
    d = OUT / "work" / key(j).replace("|", "_")
    d.mkdir(parents=True, exist_ok=True)
    spec = {"bots": bots, "ids": ids, "seed": j["seed"], "hands": 200, "small_blind": 50, "big_blind": 100, "stack": j["stack"], "hero": "hero",
            "match_id": "eg_%s_%s_o%d_s%d" % (j["fmt"], j["opp"], j["order"], j["seed"])}
    (d / "spec.json").write_text(json.dumps(spec))
    env = {**os.environ, "PYTHONHASHSEED": "0", "PYTHONPATH": str(S2)}
    for attempt in range(3):
        t0 = time.time()
        try:
            p = subprocess.run(["nice", "-n", "19", sys.executable, str(HERE / "fmt_match_worker.py"), str(d / "spec.json"), str(d / "out.json")], cwd=str(S2), env=env, capture_output=True, text=True, timeout=1800)
            body = json.loads((d / "out.json").read_text()) if p.returncode == 0 else {"status": "failed", "stderr": p.stderr[-500:]}
        except Exception as e:
            body = {"status": "failed", "stderr": repr(e)}
        errs = {b: e for b, e in (body.get("bot_errors") or {}).items() if e}
        if body.get("status") == "ok" and not errs:
            return {"key": key(j), **j, "attempts": attempt + 1, "wall_s": round(time.time() - t0, 1), **{k: body[k] for k in ("n_hands_played", "final_stacks", "chip_delta", "decision_time")}, "ok": True}
        with open(OUT / "excluded.jsonl", "a") as f:
            f.write(json.dumps({"key": key(j), "attempt": attempt + 1, "status": body.get("status"), "errors": errs, "stderr": body.get("stderr")}) + "\n")
    return {"key": key(j), **j, "ok": False}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--build", default=None, help="folder with bot.py: runs this build (name = folder name) on the forecast bots only, same match ids and seeds as ev3g")
    ap.add_argument("--wide", action="store_true", help="with --build: also HU 300 BB against ghosts, reference and house bots")
    a = ap.parse_args()
    if a.build:
        HEROES[Path(a.build).name] = Path(a.build).resolve()
    OUT.mkdir(exist_ok=True)
    jl = OUT / "matches.jsonl"
    done = {json.loads(l)["key"] for l in jl.read_text().splitlines()} if jl.exists() else set()
    js = jobs([Path(a.build).name], True) if a.build else jobs()
    if a.build and a.wide:
        js = [j for j in jobs([Path(a.build).name]) if j["fmt"] == "hu300"]
    todo = [j for j in js if key(j) not in done]
    print("todo", len(todo), "of", len(js), flush=True)
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        for r in ex.map(run_one, todo):
            with open(jl, "a") as f:
                f.write(json.dumps(r) + "\n")
            print(r["key"], r["ok"], flush=True)


if __name__ == "__main__":
    main()
