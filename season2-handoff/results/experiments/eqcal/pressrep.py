"""Re-play of the sparring operator's pressure-table matches for hero ev9b, adaptive x03 (results/experiments/mirror_x01/x03_pressure/x03p.py
run_one, same bots, order, seed and PYTHONHASHSEED=0), to read ev9b's added calls with full fields and the full hand records. Read-only
towards the operator: every output goes to results/experiments/eqcal/press/ (the hero's INSTR_LOG and x03's stderr included).
Identity: each match's per-hand final stacks are compared with the operator's records.jsonl.

  nice -n 19 .venv/bin/python results/experiments/eqcal/pressrep.py queue [--jobs 2] [--hero ev9b|ev9e|ev8b_dbg] [--arm adaptive|base|lines] [--seeds 1401-1420]
  (internal) pressrep.py run SEED ROT [HERO ARM]
Arm "lines" uses press/x03_lines_instr (variant_lines_only plus the stderr fire line of the adaptive copy; play unchanged), so the
lines' chips can be attributed as x03_pressure/item1.py does. Records: press/records_<hero>_<arm>.jsonl (ev9b adaptive: records.jsonl).
"""
import gzip, json, os, subprocess, sys, threading
from pathlib import Path

S2 = Path("/home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff")
H = S2 / "results/experiments/mirror_x01/x03_pressure"
OUT = S2 / "results/experiments/eqcal/press"


X03_LINES_INSTR = OUT / "x03_lines_instr"      # variant_lines_only with the adaptive copy's stderr fire line added (play unchanged)
HEROES = {"ev9b": None, "ev8b_dbg": None, "ev9e": S2 / "results/experiments/ev3/frozen/ev9e_debug/bot.py"}


def run(seed, rot, hero="ev9b", arm="adaptive"):
    os.environ["PYTHONHASHSEED"] = "0"; os.environ["USE_DOCKER"] = "false"
    sys.path.insert(0, str(S2)); sys.path.insert(0, str(S2 / "sandbox")); sys.path.insert(0, str(H)); os.chdir(S2)
    import x03p as XP
    import match as M
    OUT.mkdir(parents=True, exist_ok=True)
    tag = "%s_%s_s%d_r%d" % (hero, arm, seed, rot)
    os.environ["INSTR_LOG"] = str(OUT / (tag + ".instr.jsonl"))
    hp = HEROES[hero]
    hp = str(hp) if hp else XP.hero_path(hero)          # existing operator wrappers are only read (they exist; nothing is written)
    xp = X03_LINES_INSTR if arm == "lines" else XP.X03[arm]
    order = [("hero", hp), ("x03", str(xp))] + [(k, str(v)) for k, v in XP.RIV.items()]
    order = [order[(i - rot) % 6] for i in range(6)]
    paths = dict(order)
    errf = open(OUT / (tag + ".x03.err"), "w")
    orig_p = subprocess.Popen
    xdir = os.path.abspath(str(xp))

    def popen(cmd, **kw):
        bp = (kw.get("env") or {}).get("BOT_PATH", "")
        if os.path.abspath(os.path.dirname(bp)) == xdir:
            kw["stderr"] = errf
        return orig_p(cmd, **kw)
    M.subprocess.Popen = popen
    cap, kk = [], {}
    orig = M.BotProcess.act

    def act(self, gs):
        reply = orig(self, gs)
        if self.bot_id == "hero" and isinstance(gs, dict) and gs.get("type") != "hand_complete" and gs.get("street"):
            kk[gs.get("hand_id")] = kk.get(gs.get("hand_id"), -1) + 1
        if isinstance(reply, dict) and "_dbg" in reply:
            d = reply.pop("_dbg") or {}
            reply.pop("_dbg_timing", None)
            if self.bot_id == "hero" and any(k.startswith("eqc3.call.") for k in d):
                cap.append({"hand_id": gs.get("hand_id"), "street": gs.get("street"), "owed": gs.get("amount_owed"), "stack": gs.get("your_stack"),
                            "pot": gs.get("pot"), "fv": d.get("eqc3.fv_milli"), "e": d.get("eqc3.e_milli"), "price_m": d.get("eqc3.price_milli"),
                            "raw": d.get("eqc3.raw_milli"), "cards": gs.get("your_cards"), "board": gs.get("community_cards"), "k": kk.get(gs.get("hand_id")),
                            "n_live": sum(1 for q in (gs.get("players") or []) if q.get("seat") != gs.get("seat_to_act") and not q.get("is_folded")
                                          and q.get("state") not in ("busted", "folded")), "action": reply.get("action")})
        return reply
    M.BotProcess.act = act
    r = M.run_match("x03p_s%d" % seed, paths, n_hands=400, seed=seed)
    errf.close()
    hands = {h["hand_id"]: h for h in r["hands"]}
    for c in cap:
        h = hands.get(c["hand_id"])
        c["hand"] = int(c["hand_id"].rsplit("_h", 1)[1])
        c["net"] = (h["final_stacks"].get("hero") - c["stack"]) if h else None
    with gzip.open(OUT / (tag + ".hands.json.gz"), "wt") as fh:
        json.dump({"ids": [b for b, _ in order], "seed": seed, "hands": r["hands"]}, fh)
    return {"hero": hero, "arm": arm, "seed": seed, "rot": rot, "fs": [h["final_stacks"] for h in r["hands"]], "errors": {b: len(e) for b, e in r["bot_errors"].items()}, "added": cap}


def queue(jobs, hero="ev9b", arm="adaptive", seeds=(1401, 1420)):
    OUT.mkdir(parents=True, exist_ok=True)
    f = OUT / ("records.jsonl" if (hero, arm) == ("ev9b", "adaptive") else "records_%s_%s.jsonl" % (hero, arm))
    done = set()
    if f.exists():
        done = {(json.loads(l)["seed"], json.loads(l)["rot"]) for l in f.read_text().splitlines()}
    todo = [(s, r) for s in range(seeds[0], seeds[1] + 1) for r in range(6) if (s, r) not in done]
    it, lock = iter(todo), threading.Lock()

    def w():
        while True:
            with lock:
                j = next(it, None)
            if j is None:
                return
            p = subprocess.run(["nice", "-n", "19", str(S2 / ".venv/bin/python"), __file__, "run", str(j[0]), str(j[1]), hero, arm], capture_output=True, text=True,
                               env={**os.environ, "PYTHONHASHSEED": "0"}, cwd=str(S2))
            line = p.stdout.strip().splitlines()[-1] if p.stdout.strip() else json.dumps({"seed": j[0], "rot": j[1], "error": p.stderr[-500:]})
            with lock:
                with open(f, "a") as fh:
                    fh.write(line + "\n")
    ts = [threading.Thread(target=w) for _ in range(jobs)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    print("DONE", len(todo))


if __name__ == "__main__":
    if sys.argv[1] == "run":
        print(json.dumps(run(int(sys.argv[2]), int(sys.argv[3]), *(sys.argv[4:6]))))
    else:
        g = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
        queue(int(g("--jobs", 2)), g("--hero", "ev9b"), g("--arm", "adaptive"), tuple(map(int, g("--seeds", "1401-1420").split("-"))))
