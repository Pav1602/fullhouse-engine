"""B estimator: our bot's own equity at each real decision, by replay (tools/replay_s1, regime A = what really happened,
bot file bot_03c3db6.py = skantbot8 at 03c3db6, 2841/2841 real decisions reproduced).  The module's equity_vs_range /
equity_vs_random are wrapped to record every call (kind, n_sims, board size, result); the eq the bot used at a postflop
decision is the last call made inside decide().   Output results/real_analysis/bpr_B.json
  .venv/bin/python -I? no: .venv/bin/python tools/real_analysis/bpr_b.py     (single process)"""
import os, sys, json, time
S2 = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(S2, "tools", "replay_s1"))
import recon, replay   # noqa

BOT = os.path.join(S2, "tools", "replay_s1", "bot_03c3db6.py")


def main():
    ms = recon.load_matches()
    out, meta = [], dict(matches=0, decisions=0, known=0, postflop_known=0, mismatch_real=0)
    t0 = time.time()
    for mid, (f, d) in ms.items():
        r = recon.reconstruct_match(mid, d, "H1")
        for bot in r["ours"]:
            mod = replay.load_bot(BOT)
            mod.decide({"type": "warmup"})
            calls = []
            ovr, ovn = mod.equity_vs_range, mod.equity_vs_random
            def wr(hole, board, vr, n_sims=300, rng=None, _o=ovr):
                x = _o(hole, board, vr, n_sims=n_sims, rng=rng)
                calls.append(("range", len(board), n_sims, x, len(vr) if vr else 0)); return x
            def wn(hole, board, n_sims=300, n_opp=1, rng=None, _o=ovn):
                x = _o(hole, board, n_sims=n_sims, n_opp=n_opp, rng=rng)
                calls.append(("random", len(board), n_sims, x, n_opp)); return x
            mod.equity_vs_range, mod.equity_vs_random = wr, wn
            meta["matches"] += 1
            for h in r["hands"]:
                for dec in h["decisions"]:
                    if dec["our_bot"] != bot or not dec["known_cards"]:
                        continue
                    st = dec["state"]
                    calls.clear()
                    t = time.perf_counter()
                    raw = mod.decide(json.loads(json.dumps(st)))
                    dt = time.perf_counter() - t
                    meta["known"] += 1
                    post = [c for c in calls if c[1] >= 3]
                    rec = dict(mid=mid, hn=h["hand_num"], bot=bot, street=st["street"], owed=st["amount_owed"], pot=st["pot"],
                               real=list(dec["real"]), A=raw, dt=round(dt, 4), calls=[list(c) for c in calls])
                    if post:
                        meta["postflop_known"] += 1
                        rec["B"] = post[-1][3]; rec["B_kind"] = post[-1][0]; rec["B_nsims"] = post[-1][2]
                    out.append(rec)
    json.dump(dict(meta=meta, decisions=out), open(os.path.join(S2, "results", "real_analysis", "bpr_B.json"), "w"))
    print(meta, "%.0fs" % (time.time() - t0))


if __name__ == "__main__":
    main()
