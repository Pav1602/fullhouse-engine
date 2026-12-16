"""Bench cross-check: E and R (tables built from real FIT showdowns, constants from FIT) on the survival bench decisions
(results/experiments/survival/decisions.jsonl: our bot's calls/folds that commit the stack, terminal, one live opponent,
true equity vs the actual opponent cards).  R uses only the opponent's earlier hands in the same match.
  .venv/bin/python tools/real_analysis/bpr_bench.py   -> results/real_analysis/bpr_bench.json"""
import os, sys, json, gzip, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpr_lib as L
from bpr_lib import *       # noqa
import bpr_eq
from bpr_score import boot, boot_pair, f3
import ghosteval as GE

RAW = os.path.join(S2, "results", "experiments", "survival", "raw")
SN = {"preflop": 0, "flop": 1, "turn": 2, "river": 3}


def rec_of_hand(h, hn_players):
    ids = h["alive"]
    stacks = {i: h["start"][b] for i, b in enumerate(ids)}
    blinds, acts, pot = {}, [], 0
    commit = {}; street = 0; cur = 0
    for e in h["ev"]:
        if e[0] == "b":
            _, seat, st, act, amt = e
            blinds[ids[seat]] = amt; stacks[seat] -= amt; pot += amt
            commit[seat] = commit.get(seat, 0) + amt; cur = max(cur, commit[seat])
        elif e[0] == "s":
            street = SN[e[1]]
            if street > 0:
                commit = {}; cur = 0
        else:
            _, seat, st, act, amt, pot_after, stack_after = e
            sb = stacks[seat]; put = sb - stack_after
            acts.append({"bot_id": ids[seat], "street": SN[st], "action": act, "put_in": put, "pot_before": pot,
                         "to_call": max(0, cur - commit.get(seat, 0)), "stack_before": sb})
            stacks[seat] = stack_after; pot = pot_after
            commit[seat] = commit.get(seat, 0) + put; cur = max(cur, commit[seat])
    return {"match_id": "", "hand_num": h["n"], "players": list(ids), "blinds": blinds, "actions": acts}


def main():
    fitj = json.load(open(os.path.join(OUT, "bpr_fit.json")))
    kE, kR = fitj["kE"], fitj["kR"]
    ms = load_split(); GE.install_ctx()
    fit = [m for m in ms if m["split"] == "fit"]
    fr = field_rates(fit)
    table = Table(build_obs(fit))
    rows = [json.loads(l) for l in open(os.path.join(S2, "results/experiments/survival/decisions.jsonl"))]
    rows = [r for r in rows if "p" in r and r.get("terminal") and r.get("n_opp") == 1 and "kind" in r]
    byfile = defaultdict(list)
    for r in rows:
        byfile[(r["arm"], r["mid"], r["table"])].append(r)
    out, skipped = [], defaultdict(int)
    for (arm, mid, tb), rs in sorted(byfile.items()):
        raw = json.load(gzip.open(os.path.join(RAW, "%s__%s__t%d.json.gz" % (arm, mid, tb)), "rt"))
        cnt = defaultdict(lambda: np.zeros((4, 4)))
        hands = {h["n"]: h for h in raw["hands"]}
        need = {r["hand"] for r in rs}
        for hn in sorted(hands):
            h = hands[hn]
            rec = rec_of_hand(h, None)
            if hn in need:
                for r in [x for x in rs if x["hand"] == hn]:
                    acts = rec["actions"]
                    st = SN[r["street"]]
                    cand = [t for t, a in enumerate(acts) if a["bot_id"] == raw["hero"] and a["street"] == st and a["to_call"] > 0 and a["pot_before"] == r["P_raw"]]
                    if len(cand) != 1:
                        skipped["no_unique_act_%d" % len(cand)] += 1; continue
                    t = cand[0]
                    Lf = line_of(rec, t, None, "B")
                    if Lf is None:
                        skipped["no_line"] += 1; continue
                    o = acts[Lf["j"]]["bot_id"]
                    if o == raw["hero"]:
                        skipped["self"] += 1; continue
                    board = r["board"]
                    L2 = line_of(rec, t, o, "B")
                    if r["street"] == "preflop":
                        board = []
                    seed = zlib.crc32(("%s|%d|%d" % (mid, hn, t)).encode())
                    Wf = bpr_eq.wvec(r["hole"], board, bpr_eq.NS.get(st, 0), seed).astype(float)
                    bk = bk_of(board).astype(int)
                    p = table.predict(L2, kE)
                    cn = cnt[o]
                    rh = rho(cn, st, "B", fr, kR)
                    price = r["c"] / (r["P_eff"] + r["c"])
                    be = (r.get("bot_est") or {}).get("eq")
                    d = dict(seed=r["seed"], tb=tb, mid=mid, arm=arm, grp=r["grp"], kind=r["kind"], st=st, true=r["p"], price=price, pot=r["P_eff"], call=r["c"],
                             U=eq_uniform(Wf), E=eq_from(Wf, weights_from_p(p, bk)), R=eq_from(Wf, weights_from_p(adjust_p(p, rh), bk)),
                             rho=rh, o=o, n_o_dec=float(cn[st, 1]))
                    if be is not None:
                        d["B"] = float(be)
                    out.append(d)
            tally_hand(cnt, rec)
    print("bench decisions scored", len(out), "skipped", dict(skipped))
    json.dump(out, open(os.path.join(OUT, "bpr_bench_rows.json"), "w"))
    R = {"n": len(out), "skipped": dict(skipped), "kE": kE, "kR": kR}

    def maes(rs, title):
        o = {}
        print("\n== MAE vs true equity,", title)
        for k in ("U", "E", "R", "B"):
            ok = [r for r in rs if k in r and np.isfinite(r[k])]
            if not ok:
                continue
            o[k] = dict(n=len(ok), mae=boot([r["mid"] for r in ok], [abs(r[k] - r["true"]) for r in ok]), me=boot([r["mid"] for r in ok], [r[k] - r["true"] for r in ok]))
            print("  %-2s n=%-4d MAE %s  ME %s" % (k, len(ok), f3(o[k]["mae"]), f3(o[k]["me"])))
        return o
    R["mae_all"] = maes(out, "all bench decisions")
    bs = [r for r in out if "B" in r]
    R["mae_Bsub"] = maes(bs, "decisions with the bot's own eq")
    for g in ("house", "ref"):
        R["mae_Bsub_" + g] = maes([r for r in bs if r["grp"] == g], "B subset, group " + g)
    for k in ("E", "R"):
        d = boot_pair([r["mid"] for r in bs], [abs(r[k] - r["true"]) for r in bs], [abs(r["B"] - r["true"]) for r in bs])
        R["diff_%s_minus_B" % k] = d
        print("  MAE(%s) - MAE(B) on B subset: %.3f [%.3f, %.3f]   cut %.3f [%.3f, %.3f]" % ((k,) + d))
    for k in ("E", "R"):
        d = boot_pair([r["mid"] for r in out], [abs(r[k] - r["true"]) for r in out], [abs(r["U"] - r["true"]) for r in out])
        R["diff_%s_minus_U" % k] = d
        print("  MAE(%s) - MAE(U) all: %.3f [%.3f, %.3f]   cut %.3f [%.3f, %.3f]" % ((k,) + d))

    def dq(rs, title, ests):
        mids = [r["mid"] for r in rs]
        val = [r["true"] * (r["pot"] + r["call"]) - r["call"] for r in rs]
        o = {"actual": [100 * x for x in boot(mids, [v if r["kind"] == "call" else 0.0 for v, r in zip(val, rs)])],
             "oracle": [100 * x for x in boot(mids, [max(v, 0.0) for v in val])]}
        for k in ests:
            g = [v if r[k] > r["price"] else 0.0 for v, r in zip(val, rs)]
            o[k] = [100 * x for x in boot(mids, g)]
        print("\n== decision quality (chips per 100 decisions), %s n=%d" % (title, len(rs)))
        for k, v in o.items():
            print("  %-8s %9.0f [%9.0f, %9.0f]" % ((k,) + tuple(v)))
        return o
    R["dq_all"] = dq(out, "all", ["U", "E", "R"])
    R["dq_Bsub"] = dq(bs, "B subset", ["U", "E", "R", "B"])
    json.dump(R, open(os.path.join(OUT, "bpr_bench.json"), "w"), indent=1, default=lambda o: float(o) if hasattr(o, "item") else str(o))
    # rho spread
    rh = np.array([r["rho"] for r in out]); print("\nrho (bench opponent vs real field) quantiles", np.percentile(rh, [5, 25, 50, 75, 95]).round(2))


if __name__ == "__main__":
    main()
