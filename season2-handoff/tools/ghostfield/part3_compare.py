"""Part 3: ghost field behaviour figures (pool/qual/behav.py counters, same definitions as the real figures) beside the real field's.
  .venv/bin/python -m tools.ghostfield.part3_compare     -> results/experiments/ghostfield/builds/part3_result.json
Ghost side: 80 ghost-only 400-hand tables (develop_ghost_* lineups of seeds 1-20 + one more FIT ghost), counters summed over all ghost seats.
Real side: pool/qual/real_field_stats.json (every real bot with >= 300 hands, counts summed) and the same restricted to the FIT bots that appear as ghosts; plus
data/real_s1/bot_stats.csv (fold_to_3bet, fold_to_cbet, cbet counts) where it has the column.  Bootstrap over bots (real) / tables (ghost)."""
import csv, glob, json, random, statistics, sys
from collections import defaultdict
from pathlib import Path
S2 = Path(__file__).resolve().parents[2]
OUT = S2 / "results/experiments/ghostfield/builds"
ST = [("fold to re-raise (opener's fold to a 3-bet)", "f3", "f3_opp"), ("fold to steal (blinds vs CO/BTN/SB open)", "fsteal", "fsteal_opp"),
      ("flop bet as the raiser (c-bet)", "cb", "cb_opp"), ("fold to flop bet (vs c-bet)", "fcb", "fcb_opp")]


def rate(c, a, b):
    return c[a] / c[b] if c[b] else None


def boot(units, a, b, n=4000, seed=3):
    r = random.Random(seed); k = len(units); v = []
    for _ in range(n):
        s = [units[r.randrange(k)] for _ in range(k)]
        num = sum(u[a] for u in s); den = sum(u[b] for u in s)
        if den:
            v.append(num / den)
    v.sort()
    return v[int(.025 * len(v))], v[int(.975 * len(v)) - 1]


def main():
    idx = {r["dir"].split("/")[-1]: r for r in json.load(open(S2 / "pool/virtual/ghosts/profiles/index.json"))}
    tables = []
    for f in sorted(glob.glob(str(OUT / "part3_out/*.json"))):
        d = json.load(open(f))
        t = defaultdict(int)
        for b, c in d["behav"].items():
            for k, v in c.items():
                t[k] += v
        tables.append(dict(t)); tables[-1]["_bots"] = list(d["behav"])
    used = {b for t in tables for b in t["_bots"]}
    assert all(idx[b]["group"] == "fit" for b in used)
    real = json.load(open(S2 / "pool/qual/real_field_stats.json"))
    allr = [v["counts"] for v in real.values() if v["counts"]["hands"] >= 300]
    fit_real = [real[idx[b]["bot_id"]]["counts"] for b in used if idx[b]["bot_id"] in real]
    csvrows = list(csv.DictReader(open(S2 / "data/real_s1/bot_stats.csv")))
    out = {"ghost_tables": len(tables), "ghost_bots": len(used), "real_bots_all": len(allr), "real_bots_as_ghosts": len(fit_real), "rows": []}
    tot = lambda L, k: sum(u[k] for u in L)
    for name, a, b in ST:
        g = rate(defaultdict(int, {a: tot(tables, a), b: tot(tables, b)}), a, b)
        gl, gh = boot(tables, a, b)
        r1 = tot(allr, a) / tot(allr, b); r1l, r1h = boot(allr, a, b)
        r2 = tot(fit_real, a) / tot(fit_real, b); r2l, r2h = boot(fit_real, a, b)
        row = {"stat": name, "ghost": [g, gl, gh, tot(tables, b)], "real_all": [r1, r1l, r1h, tot(allr, b)], "real_ghost_bots": [r2, r2l, r2h, tot(fit_real, b)]}
        col = {"f3": ("fold_to_3bet_n", "fold_to_3bet_opp"), "fcb": ("fold_to_cbet_n", "fold_to_cbet_opp"), "cb": ("cbet_n", "cbet_opp")}.get(a)
        if col:
            n = sum(float(r[col[0]] or 0) for r in csvrows if float(r["hands"]) >= 300); d = sum(float(r[col[1]] or 0) for r in csvrows if float(r["hands"]) >= 300)
            row["csv_all"] = [n / d if d else None, d]
        out["rows"].append(row)
    (OUT / "part3_result.json").write_text(json.dumps(out, indent=1))
    for r in out["rows"]:
        print("%-45s ghost %.3f [%.3f, %.3f] (n %d) | real all %.3f [%.3f, %.3f] (n %d) | real, ghost bots %.3f [%.3f, %.3f] (n %d) | csv %s" % (
            r["stat"], *r["ghost"][:3], r["ghost"][3], *r["real_all"][:3], r["real_all"][3], *r["real_ghost_bots"][:3], r["real_ghost_bots"][3],
            ("%.3f (n %d)" % tuple(r["csv_all"])) if r.get("csv_all") and r["csv_all"][0] is not None else "-"))


main()
