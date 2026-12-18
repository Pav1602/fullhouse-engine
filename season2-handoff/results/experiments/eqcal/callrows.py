"""Rows for the eq_cal=both call side: every hero decision facing a bet or raise after the flop, from the stored ev6 develop records.

  nice -n 19 .venv/bin/python results/experiments/eqcal/callrows.py      -> results/experiments/eqcal/callside_rows.json.gz

Walker: results/experiments/callside/price.py:walk (the analyst's), which skips any record containing t02, t04, t07 or t10. No sparring-bot
match is among these directories. Units: rival (seeds 421-516), ghost (421-460), houseref (house + reference, 421-460). Hero build ev6
(mode base). Each row gains inv0 = S0 - stack (hero's chips in the hand before the decision) for the stack-risk test.
"""
import gzip, json, sys, glob
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
S2 = HERE.parents[2]
sys.path.insert(0, str(S2 / "results/experiments/callside"))
import price as PR

DIRS = {"rival": ["q3_base", "x1_base", "fit_rival", "fit_rival2", "x3_base"], "ghost": ["q4_base_ghost", "q4x_base_ghost"],
        "houseref": ["q4_base_house", "q4_base_ref", "q4x_base_house", "q4x_base_ref"]}


def job(a):
    p, u, d = a
    r = PR.walk(p, u)
    if r is None:
        return None
    for sp in r["spots"]:
        if sp.get("hero"):
            sp["inv0"] = sp["S0"] - sp["stack"]
    return {"match": {"mid": r["mid"], "seed": r["seed"], "hands": r["hands"], "errs": r["errs"], "unit": u, "dir": d}, "spots": r["spots"]}


def main():
    jobs = [(p, u, d) for u, ds in DIRS.items() for d in ds for p in sorted(glob.glob(str(HERE / "runs" / d / "*.json.gz")))]
    matches, rows = [], []
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(job, jobs, chunksize=2):
            if r is None:
                continue
            matches.append(r["match"])
            rows.extend(r["spots"])
    with gzip.open(HERE / "callside_rows.json.gz", "wt") as f:
        json.dump({"matches": matches, "rows": rows}, f)
    print(len(jobs), "records", len(matches), "matches", len(rows), "facing rows", sum(1 for r in rows if r["hero"]), "hero")


if __name__ == "__main__":
    main()
