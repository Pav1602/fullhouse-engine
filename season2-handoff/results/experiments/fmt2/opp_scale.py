"""Opponent scale check. Each opponent bot (own process, shim-seeded like the benches) is fed the first two recorded 2026 hero streams (results/s9_equiv/records.jsonl.gz)
as recorded and with every chip amount x2; share of replies with the same action and a raise size equal in big blinds (to 2 chips).  Families: ref (bots/*), house (pool/house, develop levels),
ghost (pool/virtual/ghosts/bots/g_*).  Usage: opp_scale.py            (driver, prints per-family table, writes opp_scale.json)   |   opp_scale.py --one BOTDIR  (worker)"""
import copy, gzip, importlib.util, json, os, subprocess, sys, tempfile, time
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S2))
REC = S2 / "results/s9_equiv/records.jsonl.gz"


def streams(n=2):
    by = {}
    with gzip.open(REC, "rt") as f:
        for l in f:
            d = json.loads(l); by.setdefault(d["m"], []).append(d["state"])
    return [by[m] for m in sorted(by)[:n]]


def scale(s, k):
    s = copy.deepcopy(s)
    for key in ("pot", "current_bet", "min_raise_to", "amount_owed", "your_stack", "your_bet_this_street"):
        if isinstance(s.get(key), int): s[key] *= k
    for p in s["players"]:
        for key in ("stack", "bet_this_street"):
            if isinstance(p.get(key), int): p[key] *= k
    for e in (s.get("action_log") or []) + (s.get("match_action_log") or []):
        if isinstance(e.get("amount"), int): e["amount"] *= k
    return s


def worker(botdir):
    from bench.seedshim import make_shim
    tmp = Path(tempfile.mkdtemp())
    d = make_shim(str(Path(botdir).resolve()), "x", 1, tmp, copy_real=False)
    res = {"n": 0, "same": 0, "exact": 0, "diff": []}
    for si, st in enumerate(streams()):
        out = {}
        for k in (1, 2):
            spec = importlib.util.spec_from_file_location("b%d_%d" % (si, k), str(d / "bot.py")); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
            try:
                m.decide({"type": "warmup"})
            except Exception:
                pass        # the organisers' reference bots do not handle warmup
            out[k] = [m.decide(scale(s, k) if k != 1 else copy.deepcopy(s)) for s in st]
        for i, (a, b) in enumerate(zip(out[1], out[2])):
            res["n"] += 1
            aa, ba = a.get("amount") or 0, b.get("amount") or 0
            same = a.get("action") == b.get("action") and abs(2 * aa - ba) <= 2
            res["same"] += same
            res["exact"] += a.get("action") == b.get("action") and 2 * aa == ba
            if not same and len(res["diff"]) < 2:
                res["diff"].append({"i": i, "k1": a, "k2": b})
    print(json.dumps(res))


def driver():
    fam = {"ref": [str(S2 / "bots" / n) for n in ("aggressor", "mathematician", "ref_bot_2", "shark", "template")],
           "house": [str(S2 / "pool/house" / n) for n in ("nlhe6-neutral-e0", "nlhe6-neutral-e1-s0", "nlhe6-tight-e0", "nlhe6-tight-e1-s0", "nlhe6-loose-e0", "nlhe6-loose-e1-s0", "nlhe6-aggressive-e0", "nlhe6-aggressive-e1-s0")],
           "ghost": sorted(str(p) for p in (S2 / "pool/virtual/ghosts/bots").glob("g_*"))[:8]}
    out = {}
    for f, bots in fam.items():
        for b in bots:
            while float(open("/proc/loadavg").read().split()[0]) >= 24:
                time.sleep(2)
            p = subprocess.run(["nice", "-n", "19", sys.executable, "-I", str(Path(__file__)), "--one", b], capture_output=True, text=True, cwd=str(S2), env={**os.environ, "PYTHONHASHSEED": "0", "PYTHONPATH": str(S2)}, timeout=1200)
            try:
                out.setdefault(f, {})[Path(b).name] = json.loads(p.stdout.strip().splitlines()[-1])
            except Exception:
                out.setdefault(f, {})[Path(b).name] = {"error": p.stderr[-300:]}
    for f, d in out.items():
        n = sum(r.get("n", 0) for r in d.values()); s = sum(r.get("same", 0) for r in d.values())
        print(f, "bots", len(d), "requests", n, "same in bb %.1f%%" % (100.0 * s / max(1, n)), {k: (round(100.0 * v["same"] / v["n"], 1) if v.get("n") else "ERR") for k, v in d.items()})
    json.dump(out, open(Path(__file__).with_name("opp_scale.json"), "w"), indent=1)


if __name__ == "__main__":
    worker(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[1] == "--one" else driver()
