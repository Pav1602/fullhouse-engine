"""Clock study.  part 'mc': replay our bot (tools/replay_s1, regime A) on the TEST big-pot call decisions where our bot is the
player; capture the range call (hole, board, range dict, n_sims); re-run the bot's own equity_vs_range 40 times at the same n_sims
(Monte Carlo sd) and 3 times at 20000 sims (reference = the bot's own range solved without noise).
part 'speed': throughput of eval7 on one pinned core.   .venv/bin/python tools/real_analysis/bpr_clock.py mc
taskset -c 7 .venv/bin/python tools/real_analysis/bpr_clock.py speed"""
import os, sys, json, time, random, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from bpr_common import *     # noqa
sys.path.insert(0, os.path.join(S2, "tools", "replay_s1"))


def mc():
    import recon, replay
    rows = pickle.load(open(os.path.join(OUT, "bpr_rows_test.pkl"), "rb"))
    ms = load_split()
    ev = {(e["mid"], e["hn"], e["t"]): e for e in build_events(ms) if e["split"] == "test" and e["big"]}
    want = {}
    for r in rows:
        if r["side"] == "f" and "B" in r:
            e = ev[r["key"]]; want[(e["mid"], e["hn"], e["p"], e["pot_before"])] = r
    out = []
    for mid, (f, d) in recon.load_matches().items():
        r = recon.reconstruct_match(mid, d, "H1")
        for bot in r["ours"]:
            mod = replay.load_bot(os.path.join(S2, "tools", "replay_s1", "bot_03c3db6.py")); mod.decide({"type": "warmup"})
            cap = []
            o = mod.equity_vs_range
            def wr(hole, board, vr, n_sims=300, rng=None, _o=o):
                x = _o(hole, board, vr, n_sims=n_sims, rng=rng); cap.append((list(hole), list(board), dict(vr), n_sims, x)); return x
            mod.equity_vs_range = wr
            for h in r["hands"]:
                for dec in h["decisions"]:
                    if dec["our_bot"] != bot or not dec["known_cards"]:
                        continue
                    st = dec["state"]; cap.clear(); mod.decide(json.loads(json.dumps(st)))
                    key = (mid, h["hand_num"], bot, st["pot"])
                    if key in want and cap:
                        hole, board, vr, ns, x = cap[-1]
                        rr = want[key]
                        sims = [mod.equity_vs_range(hole, board, vr, n_sims=ns, rng=random.Random(1000 + i)) for i in range(40)]
                        ref = float(np.mean([mod.equity_vs_range(hole, board, vr, n_sims=20000, rng=random.Random(5 + i)) for i in range(3)]))
                        out.append(dict(key=key, st=rr["st"], n_sims=ns, B=x, mc_sd=float(np.std(sims)), ref=ref, true=rr["true"], E=rr["E"], U=rr["U"], R=rr["R"],
                                        n_range_classes=len(vr)))
    json.dump(out, open(os.path.join(OUT, "bpr_clock_mc.json"), "w"))
    a = lambda k: np.array([d[k] for d in out])
    print("decisions", len(out), "n_sims", {n: int((a("n_sims") == n).sum()) for n in (300, 400, 600)})
    print("mean MC sd of the bot's estimate: %.4f   (by n: %s)" % (a("mc_sd").mean(), {n: round(float(a("mc_sd")[a("n_sims") == n].mean()), 4) for n in (300, 400, 600)}))
    print("RMS(B - ref) = noise part: %.4f ; MAE(B - ref) %.4f" % (np.sqrt(((a("B") - a("ref")) ** 2).mean()), np.abs(a("B") - a("ref")).mean()))
    print("MAE(B - true) %.3f ; MAE(ref - true) [bot's range, zero noise] %.3f ; MAE(E - true) %.3f ; MAE(U - true) %.3f" % (
        np.abs(a("B") - a("true")).mean(), np.abs(a("ref") - a("true")).mean(), np.abs(a("E") - a("true")).mean(), np.abs(a("U") - a("true")).mean()))
    print("MSE split of B: noise %.4f  range %.4f" % (((a("B") - a("ref")) ** 2).mean(), ((a("ref") - a("true")) ** 2).mean()))


def speed():
    import eval7
    cards = [eval7.Card(r + s) for r in "23456789TJQKA" for s in "shdc"]
    rnd = random.Random(1)
    def bare(n):
        t = time.process_time(); w = time.perf_counter()
        for _ in range(n):
            s = rnd.sample(cards, 9)
            a = eval7.evaluate(s[:2] + s[4:]); b = eval7.evaluate(s[2:4] + s[4:])
        return n / (time.process_time() - t), n / (time.perf_counter() - w)
    res = {"load_avg": os.getloadavg(), "affinity": sorted(os.sched_getaffinity(0))}
    res["bare_runouts_per_s_cpu_wall"] = max((bare(30000) for _ in range(4)), key=lambda x: x[0])
    import s9.legacy_base as lb
    rng_ = random.Random(2)
    vr = lb._expand_to_freq_dict("99-22,AQs-A8s,KQs-KTs,QJs-Q9s,JTs-J9s,T9s-T8s,98s,87s,76s,AJo,KQo")
    def basef(n, hole, board):
        t = time.process_time(); w = time.perf_counter()
        lb._EQUITY_CACHE.clear() if hasattr(lb, "_EQUITY_CACHE") else None
        lb.equity_vs_range(hole, board, vr, n_sims=n, rng=rng_)
        return n / (time.process_time() - t), n / (time.perf_counter() - w)
    res["base_equity_vs_range_samples_per_s_cpu_wall"] = {st: max((basef(6000, ["Ah", "Kd"], b) for _ in range(4)), key=lambda x: x[0])
                                                          for st, b in (("flop", ["Qs", "7c", "2d"]), ("turn", ["Qs", "7c", "2d", "9h"]), ("river", ["Qs", "7c", "2d", "9h", "Jc"]))}
    res["one_second_half_core"] = {"bare": res["bare_runouts_per_s_cpu_wall"][0] / 2, **{k: v[0] / 2 for k, v in res["base_equity_vs_range_samples_per_s_cpu_wall"].items()}}
    json.dump(res, open(os.path.join(OUT, "bpr_clock_speed.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    {"mc": mc, "speed": speed}[sys.argv[1]]()
