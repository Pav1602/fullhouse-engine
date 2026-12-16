"""One match in its own process, with the same seeding shim as bench/runner.py, and compact statistics out.

  .venv/bin/python -m tools.ghostfield.worker SPEC.json OUT.json

SPEC: {bots:[dirs in seat order], ids:[bot ids], seed, hands, match_id, stats:true}.  Subprocess mode (USE_DOCKER=false).
OUT: chip_delta, final_stacks, n_hands, bot_errors, timing, hands:[{n, alive, net, cpot, allin, big}], counts (per bot, per key),
crash, sizes, showdowns:[{hand, bot, hole, board, line}], busts: {bot: hand number at which its stack reached 0}.
"""
import json, os, shutil, sys, tempfile
from collections import defaultdict
from pathlib import Path
S2 = str(Path(__file__).resolve().parents[2])
os.environ["USE_DOCKER"] = "false"
sys.path.insert(0, S2)


def main(spec_path, out_path):
    spec = json.loads(Path(spec_path).read_text())
    import sandbox.match as match_mod
    from sandbox.match import run_match
    from bench.seedshim import make_shim, read_timing
    from s9.obs import from_engine_events
    from tools.ghostfield.common import hand_tape, hand_metrics, line_of
    tmp = Path(tempfile.mkdtemp(prefix="gf_" + spec["match_id"] + "_"))
    try:
        paths, shims = {}, {}
        for bid, bdir in zip(spec["ids"], spec["bots"]):
            d = make_shim(bdir, bid, spec["seed"], tmp)
            paths[bid], shims[bid] = str(d), d
        res = run_match(spec["match_id"], paths, n_hands=spec["hands"], seed=spec["seed"])
        timing = {b: read_timing(d) for b, d in shims.items()}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    ids = spec["ids"]
    prev = {b: 10000 for b in ids}
    hands, counts, crash, sizes, showdowns, busts = [], defaultdict(lambda: defaultdict(lambda: [0, 0, 0])), defaultdict(lambda: [0, 0]), \
        defaultdict(lambda: defaultdict(lambda: defaultdict(int))), [], {}
    behav, behav_err = None, 0
    if os.environ.get("GHOST_BEHAV"):          # opt-in: pool/qual/behav.py counters (same definitions as the real-field figures)
        from pool.qual import behav as BV
        behav = defaultdict(BV.new)
    for hd in res["hands"]:
        if behav is not None:
            try:
                BV.add_hand(behav, BV.from_engine(hd))
            except Exception:
                behav_err += 1
        fs = hd["final_stacks"]
        alive = [b for b in ids if prev[b] > 0]
        net = {b: fs.get(b, prev[b]) - prev[b] for b in alive}
        rec = None
        try:
            rec = from_engine_events(hd, spec["match_id"], big_blind=100)
        except Exception:
            rec = None
        row = {"n": hd["hand_num"], "alive": alive, "net": net}
        if rec is not None:
            m = hand_metrics(rec)
            row.update({"cpot": m["cpot"], "allin": m["allin"], "big": m["big"]})
            for e in hand_tape(rec):
                if e["key"] is not None:
                    counts[e["bot"]][e["key"]][e["o"]] += 1
                if e["owed0"]:
                    crash[e["bot"]][1] += 1
                    crash[e["bot"]][0] += 1 if e["fold"] else 0
                if e["size"]:
                    sizes[e["bot"]][e["size"][0]][e["size"][1]] += 1
            if hd.get("showdown") and hd.get("revealed_cards"):
                for b, cards in hd["revealed_cards"].items():
                    showdowns.append({"hand": hd["hand_num"], "bot": b, "hole": list(cards), "board": hd["community_cards"],
                                      "line": line_of(rec, b)})
        hands.append(row)
        for b in alive:
            if fs.get(b, prev[b]) == 0 and b not in busts:
                busts[b] = hd["hand_num"]
        for b in alive:
            prev[b] = fs.get(b, prev[b])
    out = {"match_id": spec["match_id"], "ids": ids, "seed": spec["seed"], "n_hands": res["n_hands"], "duration_s": res["duration_s"],
           "final_stacks": res["final_stacks"], "chip_delta": res["chip_delta"], "bot_errors": res["bot_errors"], "timing": timing,
           "hands": hands, "counts": {b: dict(v) for b, v in counts.items()}, "crash": dict(crash),
           "sizes": {b: {f: dict(c) for f, c in v.items()} for b, v in sizes.items()}, "showdowns": showdowns, "busts": busts,
           "tag": spec.get("tag", {})}
    if behav is not None:
        out["behav"] = dict(behav)
        out["behav_errors"] = behav_err
    Path(out_path).write_text(json.dumps(out))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
