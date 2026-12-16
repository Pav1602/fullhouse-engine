"""Equivalence of subprocess mode and container mode on identical specs.

python -m bench.equiv run --mode subprocess|docker --n 200 --hands 100 --run-id eq_sub --workers 14
python -m bench.equiv diff eq_sub eq_docker
Tables: skantbot8 in a random seat among five bots drawn (without replacement) from the five reference bots and
the DEVELOP/VALIDATE house bots (never sealed ones); engine seed 1000+i. Specs are a pure function of i.
"""
import argparse
import json
import random
import sys
import time
from pathlib import Path

from . import S2_ROOT
from .runner import MatchSpec, run_specs, dedupe_ids, RUNS_ROOT
from .scenarios import load_registry, split_of


def make_specs(n, hands):
    reg = [r for r in load_registry() if split_of(r["archetype"], r["perturbation_level"]) != "sealed"]
    house = sorted(str(S2_ROOT / r["path"]) for r in reg)
    refs = [str(S2_ROOT / "bots" / b) for b in ("aggressor", "mathematician", "ref_bot_2", "shark", "template")]
    hero = str(S2_ROOT / "bots" / "skantbot8")
    specs = []
    for i in range(n):
        rng = random.Random(777000 + i)
        k_ref = rng.choice([0, 1, 2, 3, 5])                     # varied mix of reference and house bots
        opp = rng.sample(refs, k_ref) + rng.sample(house, 5 - k_ref)
        rng.shuffle(opp)
        seat = rng.randrange(6)
        bots = opp[:seat] + [hero] + opp[seat:]
        specs.append(MatchSpec(bots=bots, ids=dedupe_ids([Path(b).name for b in bots]), seed=1000 + i, hands=hands,
                               match_id="eq_%03d" % i, tag={"i": i, "hero_seat": seat}))
    return specs


def diff(a, b):
    load = lambda rid: {json.loads(l)["spec"]["match_id"]: json.loads(l) for l in (RUNS_ROOT / rid / "matches.jsonl").read_text().splitlines()}
    A, B = load(a), load(b)
    ident, diffs = 0, []
    for mid in sorted(set(A) | set(B)):
        x, y = A.get(mid), B.get(mid)
        if not x or not y or x["status"] != "ok" or y["status"] != "ok":
            diffs.append({"match": mid, "why": "missing/failed", "a": x and x["status"], "b": y and y["status"]})
            continue
        same = x["per_hand_net"] == y["per_hand_net"] and x["chip_delta"] == y["chip_delta"] and x["bot_errors"] == y["bot_errors"] \
            and x["n_hands_played"] == y["n_hands_played"]
        if same:
            ident += 1
            continue
        d = {"match": mid, "bots": x["spec"]["ids"], "errors_a": x["bot_errors"], "errors_b": y["bot_errors"]}
        for bid in x["spec"]["ids"]:
            pa, pb = x["per_hand_net"][bid], y["per_hand_net"][bid]
            if pa != pb:
                d["first_diff_hand"] = next((h + 1 for h in range(min(len(pa), len(pb))) if pa[h] != pb[h]), None)
                break
        diffs.append(d)
    return {"matches": len(A), "identical": ident, "different": diffs}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "diff"])
    ap.add_argument("rest", nargs="*")
    ap.add_argument("--mode", default="subprocess")
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--hands", type=int, default=100)
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    if a.cmd == "run":
        assert a.workers <= (14 if a.mode == "subprocess" else 6)
        t0 = time.time()
        recs = run_specs(make_specs(a.n, a.hands), run_id=a.run_id, workers=a.workers, mode=a.mode)
        print("done", len(recs), "wall %.0fs" % (time.time() - t0), "hands", sum(r.get("n_hands_played", 0) for r in recs))
    else:
        print(json.dumps(diff(*a.rest), indent=1))
