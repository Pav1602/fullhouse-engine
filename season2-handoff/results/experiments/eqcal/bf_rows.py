"""Bettor frequency for every facing row of the calibration records (joins rows/*.jsonl.gz on (hand, k)).
  nice -n 19 .venv/bin/python results/experiments/eqcal/bf_rows.py   -> bf_rows.jsonl.gz (outside rows/: fit.load reads every rows/*.jsonl.gz)  {hand, k, bettor, b_n, b_freq}
b_freq = the bettor's post-flop bets+raises / post-flop actions in the match's earlier hands (diag_bettor.walk)."""
import glob, gzip, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import diag_bettor as D


def main():
    jobs = [(p, s, False) for s, g in D.CALIB for p in sorted(glob.glob(g))]
    n = 0
    with gzip.open(HERE / "bf_rows.jsonl.gz", "wt") as f, ProcessPoolExecutor(4) as ex:
        for rows in ex.map(D.job, jobs, chunksize=4):
            for r in rows:
                f.write(json.dumps({"hand": r["hand"], "k": r["k"], "bettor": r["bettor"], "b_n": r["b_n"], "b_freq": r["b_freq"]}) + "\n")
                n += 1
    print(len(jobs), "records", n, "facing rows")


if __name__ == "__main__":
    main()
