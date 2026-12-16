"""Shift check: intended against measured field-wide frequencies, and s=0 == unshifted.  From season2-handoff/ after results/experiments/shift/run_chk.sh:
  .venv/bin/python -m tools.ghostfield.shift_check      -> results/experiments/shift/shift_check.json
Measured = decision counts [fold, call, raise] per (ghost, key) summed over 60 ghost-only 400-hand matches per s (GHOST_BEHAV run, worker counts).
Intended = the s-th shifted profile vector of each (ghost, key), weighted by the s=0 measured decision counts of that (ghost, key) (same situation mix)."""
import glob, json
from collections import defaultdict
from pathlib import Path
S2 = Path(__file__).resolve().parents[2]
OUT = S2 / "results/experiments/shift"
FAM = {"raise_of_open": ("pf_vs_raise_", 2), "fold_to_first_in_raise": ("pf_vs_raise_", 0), "fold_own_open_reraised": ("pf_own_vs_rr1", 0)}


def load(tag):
    return {Path(f).stem: json.load(open(f)) for f in sorted(glob.glob(str(OUT / ("chk_out_%s/*.json" % tag))))}


def counts(M):
    c = defaultdict(lambda: [0, 0, 0])
    for m in M.values():
        for b, ks in m["counts"].items():
            for k, v in ks.items():
                for i in range(3):
                    c[(b, k)][i] += v[i]
    return c


def share(c, prefix, j):
    n = sum(sum(v) for (b, k), v in c.items() if k.startswith(prefix))
    return sum(v[j] for (b, k), v in c.items() if k.startswith(prefix)) / n if n else None, n


def main():
    runs = {t: load(t) for t in ["u", "s0", "s1", "s2", "s3"]}
    cnt = {t: counts(m) for t, m in runs.items()}
    same = {"matches": len(runs["u"]), "chip_delta_equal": 0, "counts_equal": 0, "hands_equal": 0, "showdowns_equal": 0}
    for n, a in runs["u"].items():
        b = runs["s0"].get("s0" + n[1:]) if False else runs["s0"].get("s0" + n[len("u"):])
        if b is None:
            continue
        same["chip_delta_equal"] += a["chip_delta"] == b["chip_delta"]
        same["counts_equal"] += a["counts"] == b["counts"]
        same["hands_equal"] += [h["net"] for h in a["hands"]] == [h["net"] for h in b["hands"]]
        same["showdowns_equal"] += a["showdowns"] == b["showdowns"]
    prof = {}
    for s in range(4):
        prof[s] = {}
        for f in glob.glob(str(S2 / ("pool/virtual/ghosts_shifted/s%d/profiles/*.json" % s))):
            p = json.load(open(f)); prof[s]["g_" + p["bot_id"][:8]] = p["freq"]
    res = {"s0_equals_unshifted": same, "rows": {}}
    for fam, (prefix, j) in FAM.items():
        rows = []
        for s in range(4):
            meas, n = share(cnt["s%d" % s], prefix, j)
            w = cnt["s0"]
            tot = sum(sum(v) for (b, k), v in w.items() if k.startswith(prefix))
            inten = sum(sum(v) * prof[s][b][k][j] for (b, k), v in w.items() if k.startswith(prefix) and k in prof[s].get(b, {})) / tot
            fit = sum(sum(v) * prof[0][b][k][j] for (b, k), v in w.items() if k.startswith(prefix) and k in prof[0].get(b, {})) / tot
            rows.append({"s": s, "fitted": fit, "intended": inten, "measured": meas, "n": n})
        res["rows"][fam] = rows
    (OUT / "shift_check.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(same))
    for fam, rows in res["rows"].items():
        print(fam, " | ".join("s%d fit %.3f intended %.3f measured %.3f (n %d)" % (r["s"], r["fitted"], r["intended"], r["measured"], r["n"]) for r in rows))


if __name__ == "__main__":
    main()
