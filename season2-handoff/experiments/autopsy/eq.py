"""Exact equity at the moment of the hero's last chips for every hero hand with need_eq (fatal, big win, all-in showdown).
Output results/autopsy/eq.pkl {(mid, hand): equity}. Usage: eq.py [procs=10]"""
import pickle, sys
from multiprocessing import Pool
sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
from lib import *

def work(job):
    key, hole, opps, board = job
    return key, exact_equity(hole, opps, board)

if __name__ == "__main__":
    P = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    rows = pickle.load(open(S2 / "results/autopsy/rows.pkl", "rb"))["hero"]
    out_p = S2 / "results/autopsy/eq.pkl"
    done = pickle.load(open(out_p, "rb")) if out_p.exists() else {}
    jobs = [((r["mid"], r["hand"]), r["hole"], r["opp_hole"], r["mo_board"]) for r in rows
            if r["need_eq"] and (r["mid"], r["hand"]) not in done and r["opp_hole"]]
    jobs.sort(key=lambda j: -len(j[3]))      # cheap (late-street) first
    print(len(jobs), "to compute", file=sys.stderr)
    with Pool(P) as pool:
        for i, (k, e) in enumerate(pool.imap_unordered(work, jobs, chunksize=4)):
            done[k] = e
            if i % 200 == 0:
                pickle.dump(done, open(out_p, "wb")); print(i, file=sys.stderr)
    pickle.dump(done, open(out_p, "wb"))
