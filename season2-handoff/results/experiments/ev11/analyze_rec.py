"""T6 (information only) from the rec/probe runs (results/experiments/ev11/rec_dev, rec_ref).  Usage: analyze_rec.py [dev_path ref_path]
Writes results/experiments/ev11/t6.json and prints tables. Units: BB per 100 hero hands (hero alive) unless stated; BB = 100 chips.
Arm A = base plays (ev11_rec_debug), arm B = crude probe P1 (ev11_probe_debug), both recording the base decision at every lone open.
Eligible = trigger geometry of ev_reraise except the base decision (hero can re-raise, opener not all-in, opener started with >= 6 BB)."""
import sys, json
from collections import defaultdict
from common import *

names = json.loads((EXP / "probe_reraise" / "table_names.json").read_text()) + ["reference_bots"]
dev = sys.argv[1] if len(sys.argv) > 2 else str(OUT / "rec_dev" / "matches.jsonl.gz")
ref = sys.argv[2] if len(sys.argv) > 2 else str(OUT / "rec_ref" / "matches.jsonl.gz")


def sizebin(r):
    x = r["open_to"] / 100.0
    # 2.634 bb = Config.small_open_threshold_bb of the base (s9/legacy_base.py:163): below it the base's small-open call rule applies
    return "<2.5bb" if x < 2.5 else ("2.5-2.634bb" if x < 2.634 else ("2.634-3.5bb" if x < 3.5 else ("3.5-5bb" if x < 5 else "5bb+")))


def load(path, tname_off):
    rows, hands = rec_rows(path)
    out = []
    for t, arm, seed, rot, r in rows:
        r = dict(r)
        r.update({"tab": names[t + tname_off] if tname_off == 0 else "reference_bots", "arm": arm, "seed": seed, "rot": rot})
        out.append(r)
    return out, hands


def main():
    rd, hd = load(dev, 0)
    rr, hr = load(ref, 5)
    rows = rd + rr
    H = {"dev": hd, "ref": hr}
    res = {"hero_hands": H}
    # (c) base shares facing a lone open, by table x position and table x open size (arm A, all lone opens, base decision recorded)
    def shares(sel, key):
        acc = defaultdict(lambda: defaultdict(int))
        for r in sel:
            acc[key(r)][r["base"]] += 1
        return {k: {"n": sum(v.values()), **{a: round(v.get(a, 0) / sum(v.values()), 3) for a in ("fold", "call", "raise")}} for k, v in sorted(acc.items())}
    A = [r for r in rows if r["arm"] == "A"]
    res["shares_by_table_pos"] = {t: shares([r for r in A if r["tab"] == t], lambda r: r["pos"]) for t in names}
    res["shares_by_table_size"] = {t: shares([r for r in A if r["tab"] == t], sizebin) for t in names}
    res["shares_by_pos_all_house"] = shares([r for r in A if r["tab"] != "reference_bots"], lambda r: r["pos"])
    res["shares_by_size_all_house"] = shares([r for r in A if r["tab"] != "reference_bots"], sizebin)
    def bygroup(sel):
        acc = defaultdict(lambda: defaultdict(int))
        for r in sel:
            acc[(r["open_to"] < 263.4, r["group"])][r["base"]] += 1
        return {("small_open_lt_2.634bb" if k[0] else "open_ge_2.634bb") + "|group%02d" % k[1]: {"n": sum(v.values()), "call": round(v.get("call", 0) / sum(v.values()), 3), "fold": round(v.get("fold", 0) / sum(v.values()), 3), "raise": round(v.get("raise", 0) / sum(v.values()), 3)} for k, v in sorted(acc.items())}
    res["shares_by_group_and_small_open_house"] = bygroup([r for r in A if r["tab"] != "reference_bots"])
    res["shares_by_pos_small_vs_large_open_house"] = {("small" if small else "large"): shares([r for r in A if r["tab"] != "reference_bots" and (r["open_to"] < 263.4) == small], lambda r: r["pos"]) for small in (True, False)}
    res["share_of_lone_opens_that_are_small_house"] = sum(1 for r in A if r["tab"] != "reference_bots" and r["open_to"] < 263.4) / max(1, sum(1 for r in A if r["tab"] != "reference_bots"))
    res["lone_opens_per_100_hands"] = {"house": 100 * sum(1 for r in A if r["tab"] != "reference_bots") / hd["A"], "ref": 100 * len([r for r in A if r["tab"] == "reference_bots"]) / hr["A"]}
    # cells
    def cell_stats(sel):
        c = defaultdict(lambda: defaultdict(list))
        for r in sel:
            c[(r["group"], r["pos"])][r["base"]].append(r["net"])
        return c
    out = {}
    for popname, sel, hands in (("house", [r for r in rows if r["tab"] != "reference_bots"], hd), ("ref", [r for r in rows if r["tab"] == "reference_bots"], hr)):
        a = cell_stats([r for r in sel if r["arm"] == "A" and eligible(r)])
        b = cell_stats([r for r in sel if r["arm"] == "B" and eligible(r)])
        HA, HB = hands["A"], hands["B"]
        # (b) value of folding the calls made at a loss, by position. V_call cell mean; loss cells: V_call < 0 (brief) and V_call < -blind (blind-adjusted)
        bypos = defaultdict(lambda: {"calls_per100": 0.0, "gain_vs0_bb100": 0.0, "gain_blind_adj_bb100": 0.0, "n_neg_cells": 0, "n_cells": 0})
        halves = defaultdict(lambda: {"sel_gain_bb100": 0.0, "eval_gain_bb100": 0.0})
        for (g, p), d in a.items():
            v = d.get("call", [])
            if not v:
                continue
            m = sum(v) / len(v)
            bl = BLIND.get(p, 0)
            o = bypos[p]
            o["calls_per100"] += 100 * len(v) / HA
            o["n_cells"] += 1
            if m < 0:
                o["gain_vs0_bb100"] += 100 * len(v) / HA * (-m) / 100
                o["n_neg_cells"] += 1
            if m < -bl:
                o["gain_blind_adj_bb100"] += 100 * len(v) / HA * (-m - bl) / 100
        for p, o in bypos.items():
            o["calls_per100"] = round(o["calls_per100"], 3)
            for k in ("gain_vs0_bb100", "gain_blind_adj_bb100"):
                o[k] = round(o[k], 3)
        tot_neg = sum(o["gain_vs0_bb100"] for o in bypos.values())
        tot_adj = sum(o["gain_blind_adj_bb100"] for o in bypos.values())
        # split-half check: choose cells on seeds 1-5, evaluate (blind-adjusted) on seeds 6-10
        sh = {"chosen_seeds_1_5_eval_6_10_bb100": 0.0, "chosen_seeds_6_10_eval_1_5_bb100": 0.0}
        for lo_sel, name in (((1, 5), "chosen_seeds_1_5_eval_6_10_bb100"), ((6, 10), "chosen_seeds_6_10_eval_1_5_bb100")):
            tr = cell_stats([r for r in sel if r["arm"] == "A" and eligible(r) and lo_sel[0] <= r["seed"] <= lo_sel[1]])
            ev = cell_stats([r for r in sel if r["arm"] == "A" and eligible(r) and not (lo_sel[0] <= r["seed"] <= lo_sel[1])])
            val = 0.0
            for k, d in tr.items():
                v = d.get("call", [])
                if len(v) < 5:
                    continue
                m = sum(v) / len(v)
                bl = BLIND.get(k[1], 0)
                if m < -bl:
                    e = ev[k].get("call", []) if k in ev else []
                    val += 100 * len(e) / (HA / 2) * (-(sum(e) / len(e)) - bl) / 100 if e else 0.0
            sh[name] = round(val, 3)
        # (a) converting base RAISES: cell means of the probe (arm B, base=raise) vs the base's own raises (arm A), weighted by A's raise counts
        conv = 0.0
        ncells = 0
        for (g, p), d in a.items():
            va, vb = d.get("raise", []), b[(g, p)].get("raise", []) if (g, p) in b else []
            if va and len(vb) >= 3:
                conv += 100 * len(va) / HA * (sum(vb) / len(vb) - sum(va) / len(va)) / 100
                ncells += 1
        n_rz = sum(len(d.get("raise", [])) for d in a.values())
        raise_cov = sum(len(d.get("raise", [])) for k, d in a.items() if k in b and len(b[k].get("raise", [])) >= 3 and d.get("raise"))
        mean_base_raise = sum(sum(d.get("raise", [])) for d in a.values()) / max(1, n_rz)
        mean_probe_on_raise = sum(sum(d.get("raise", [])) for d in b.values()) / max(1, sum(len(d.get("raise", [])) for d in b.values()))
        out[popname] = {"V_call_by_pos": dict(bypos), "gain_fold_losing_calls_vs0_bb100": round(tot_neg, 3), "gain_fold_losing_calls_blind_adjusted_bb100": round(tot_adj, 3),
                        "split_half_blind_adjusted": sh,
                        "convert_base_raise_to_min_reraise_bb100": round(conv, 3), "convert_cells": ncells, "base_raises_per100": round(100 * n_rz / HA, 3),
                        "base_raises_in_cells_with_probe_data_share": round(raise_cov / max(1, n_rz), 3),
                        "mean_net_base_raise": round(mean_base_raise, 1), "mean_net_probe_on_base_raise_hands": round(mean_probe_on_raise, 1),
                        "eligible_per100": {k: round(100 * sum(len(d.get(k, [])) for d in a.values()) / HA, 3) for k in ("fold", "call", "raise")},
                        "mean_net_by_base_action_A": {k: round(sum(sum(d.get(k, [])) for d in a.values()) / max(1, sum(len(d.get(k, [])) for d in a.values())), 1) for k in ("fold", "call", "raise")}}
    res["pop"] = out
    (OUT / "t6.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res, indent=1, default=str)[:6000])


if __name__ == "__main__":
    main()
