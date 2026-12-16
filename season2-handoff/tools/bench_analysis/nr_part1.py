"""nr_part1: where do squeeze and stab (and value_big, float, cbet_big, cbet_small) earn on TOUGH (Batch C, seeds 1-12, 72 matches per probe).
Usage: .venv/bin/python tools/bench_analysis/nr_part1.py   -> results/experiments/next_rungs/part1.json and part1.md (also printed).
Definitions (all from the per-firing records, no new matches):
  outcome  = nr_common.outcome (opponents' replies in the same betting round until the hero acts again)
  net      = hero's whole-hand chips (sunk chips included)
  delta    = net in the probe arm minus net of the same (seed, rotation, hand_num) in the base arm (base_flags_off). Hands before the first firing of a
             match are identical in both arms (asserted: delta 0), later hands differ in stacks, so delta is a paired estimate, not an exact counterfactual.
  per 100  = chips / (72 matches x 400 nominal hands), the benchmark's BB/100 convention (chips per hand).
  fires/100 hero hands = firings / hero hands alive x 100 (the benchmark's fire-rate convention)."""
import json, sys, statistics
from collections import defaultdict, Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import nr_common as C
import numpy as np

PROBES = ["squeeze", "stab", "value_big", "float", "cbet_big", "cbet_small"]
H = 400


def enrich(probe, base_by):
    rows, ms = C.load_rows(probe)
    recs = {(r["spec"]["tag"]["seed"], r["spec"]["tag"]["rot"]): r for r in C.arc.load("c_" + probe, C.SCN) if r["status"] == "ok"}
    first = {}
    for r in rows:
        k = (r["seed"], r["rot"])
        first[k] = min(first.get(k, 10 ** 9), r["hand_num"])
    chk_pre_ok = chk_pre_n = 0
    for k, rec in recs.items():
        b = base_by[k]
        p_h, b_h = rec["per_hand_net"]["hero"] + [0] * H, b["per_hand_net"]["hero"] + [0] * H
        f0 = first.get(k, 400)
        chk_pre_n += 1
        chk_pre_ok += all(p_h[i] == b_h[i] for i in range(f0))
    for r in rows:
        k = (r["seed"], r["rot"])
        p_h, b_h = recs[k]["per_hand_net"]["hero"] + [0] * H, base_by[k]["per_hand_net"]["hero"] + [0] * H   # a busted hero's later hands count 0
        assert p_h[r["hand_num"]] == r["net"], (r["match"], r["hand_num"])
        r["delta"] = p_h[r["hand_num"]] - b_h[r["hand_num"]]
        r["out"] = C.outcome(r)
        r["opps"] = r["n_live"] - 1
        r["opp_bots"] = [C.short(x["bot"]) for x in r["live_others"]]
        ta = r.get("target_aggressor")
        r["target"] = C.short(ta["bot"]) if ta else None
        r["target_amount"] = ta["amount"] if ta else None
        r["target_seat"] = ta["seat"] if ta else None
        pot = r["pot"]
        r["size_pot"] = r["put_in"] / pot if pot else None           # chips put in this action / pot before
        r["band"] = C.band(r["hand_num"])
        # position, full tables only: dealer index = hand_num % n_players (bench/decks.py:66, sandbox/match.py:253) when nobody has busted
        r["rel"] = None
        if r["n_players"] == 6:
            d = r["hand_num"] % 6
            r["rel"] = (r["hero_seat"] - d) % 6                       # 0 button, 1 SB, 2 BB, 3 UTG, 4 HJ, 5 CO
            r["ip_all"] = all(((x["seat"] - d - 1) % 6) < ((r["hero_seat"] - d - 1) % 6) for x in r["live_others"])
    return rows, ms, recs, (chk_pre_ok, chk_pre_n)


def pct(x, n):
    return 100.0 * x / n if n else float("nan")


def split(rows):
    n = len(rows)
    c = Counter(r["out"] for r in rows)
    d = {}
    for o in ("fold", "called", "raised", "none"):
        rs = [r for r in rows if r["out"] == o]
        d[o] = {"n": len(rs), "pct": pct(len(rs), n), "net": statistics.fmean(r["net"] for r in rs) if rs else None,
                "delta": statistics.fmean(r["delta"] for r in rs) if rs else None}
    return d


def group_table(rows, keyf, nmatch, label, minn=15):
    g = defaultdict(list)
    for r in rows:
        k = keyf(r)
        if k is not None:
            g[k].append(r)
    out = []
    for k in sorted(g, key=lambda x: (str(type(x)), x)):
        rs = g[k]
        n = len(rs)
        s = split(rs)
        out.append({label: k, "n": n, "fold%": round(s["fold"]["pct"], 1), "called%": round(s["called"]["pct"], 1), "raised%": round(s["raised"]["pct"], 1),
                    "net/att": round(statistics.fmean(r["net"] for r in rs), 0), "delta/att": round(statistics.fmean(r["delta"] for r in rs), 0),
                    "delta per100": round(sum(r["delta"] for r in rs) / (nmatch * H), 2), "small": n < minn})
    return out


def md(tab, cols=None):
    if not tab:
        return "(empty)\n"
    cols = cols or [c for c in tab[0] if c != "small"]
    s = "| " + " | ".join(cols) + " |\n|" + "---|" * len(cols) + "\n"
    for r in tab:
        s += "| " + " | ".join(str(r[c]) + ("*" if (c == cols[0] and r.get("small")) else "") for c in cols) + " |\n"
    return s


def main():
    base_by = {(r["spec"]["tag"]["seed"], r["spec"]["tag"]["rot"]): r for r in C.base_arm() if r["status"] == "ok"}
    res, text = {}, []
    for pr in PROBES:
        rows, ms, recs, chk = enrich(pr, base_by)
        nm = len(ms)
        alive = sum(m["alive"] for m in ms)
        diff, nseeds = C.diff_vs_base(pr)
        tot_delta_chips = sum(recs[k]["chip_delta"]["hero"] - base_by[k]["chip_delta"]["hero"] for k in recs)
        fire_delta = sum(r["delta"] for r in rows)
        s = split(rows)
        P = {"probe": pr, "matches": nm, "attempts": len(rows), "hero_alive_hands": alive, "fires_per100_alive": round(100.0 * len(rows) / alive, 2),
             "diff_bb100": [round(x, 2) for x in diff], "seeds": nseeds, "identical_before_first_firing": "%d of %d matches" % chk,
             "all_hands_diff_per100_(72 matches)": round(tot_delta_chips / (nm * H), 2), "sum_delta_firing_hands_per100": round(fire_delta / (nm * H), 2),
             "sum_net_firing_hands_per100": round(sum(r["net"] for r in rows) / (nm * H), 2), "split": s,
             "by_base_action": {b: {"n": len(rs), "net": round(statistics.fmean(r["net"] for r in rs), 0), "delta": round(statistics.fmean(r["delta"] for r in rs), 0)}
                                for b in sorted({r["base_act"] for r in rows}) for rs in [[r for r in rows if r["base_act"] == b]]}}
        L = ["## %s: %d attempts, %.2f per 100 alive hero hands; diff vs base %+.1f [%+.1f, %+.1f] (%d seeds); paired delta over firing hands %+.1f per 100, over all hands %+.1f; whole-hand net of firing hands %+.1f per 100" %
             (pr, len(rows), P["fires_per100_alive"], diff[0], diff[1], diff[2], nseeds, P["sum_delta_firing_hands_per100"], P["all_hands_diff_per100_(72 matches)"], P["sum_net_firing_hands_per100"])]
        L.append("hands before first firing identical to base: %s" % P["identical_before_first_firing"])
        L.append(md([{"outcome": o, "n": s[o]["n"], "%": round(s[o]["pct"], 1), "mean net": None if s[o]["net"] is None else round(s[o]["net"]), "mean delta": None if s[o]["delta"] is None else round(s[o]["delta"])} for o in s]))
        L.append("by base action: " + json.dumps(P["by_base_action"]))
        # by opponent bot: the target (aggressor faced) and all live others
        byopp = []
        for o in C.OPPS:
            rs = [r for r in rows if r["target"] == o]
            if rs:
                ss = split(rs)
                byopp.append({"target": o, "n": len(rs), "fold%": round(ss["fold"]["pct"], 1), "called%": round(ss["called"]["pct"], 1), "raised%": round(ss["raised"]["pct"], 1),
                              "net fold": None if ss["fold"]["net"] is None else round(ss["fold"]["net"]), "net called": None if ss["called"]["net"] is None else round(ss["called"]["net"]),
                              "net raised": None if ss["raised"]["net"] is None else round(ss["raised"]["net"]), "delta/att": round(statistics.fmean(r["delta"] for r in rs)),
                              "delta per100": round(sum(r["delta"] for r in rs) / (nm * H), 2)})
        P["by_target"] = byopp
        L.append("by target (the player whose raise or earlier bet is being faced; for stab and cbet probes target_bot is None unless a raise exists, so the table may be empty or partial)")
        L.append(md(byopp))
        # per bot, any live other: fold rate in own reply
        rep = defaultdict(lambda: Counter())
        for r in rows:
            for b, a in r["resp"]:
                rep[C.short(b)][a] += 1
        P["reply_by_bot"] = {b: dict(c) for b, c in rep.items()}
        L.append("replies by bot (every reply recorded after a firing): " + "; ".join("%s n=%d fold %.0f%%" % (b, sum(c.values()), pct(c["fold"], sum(c.values()))) for b, c in sorted(rep.items())))
        # conditioning
        cond = {}
        cond["opponents_in"] = group_table(rows, lambda r: r["opps"], nm, "opps")
        cond["street"] = group_table(rows, lambda r: r["street"], nm, "street")
        cond["band"] = group_table(rows, lambda r: r["band"], nm, "band")
        sz = lambda r: None if r["size_pot"] is None else ("<0.4" if r["size_pot"] < 0.4 else "0.4-0.6" if r["size_pot"] < 0.6 else "0.6-0.8" if r["size_pot"] < 0.8 else "0.8-1.3" if r["size_pot"] < 1.3 else ">=1.3")
        cond["put_in/pot"] = group_table(rows, sz, nm, "put_in/pot")
        full = [r for r in rows if r["rel"] is not None]
        cond["position_full_table"] = group_table(full, lambda r: ["BTN", "SB", "BB", "UTG", "HJ", "CO"][r["rel"]], nm, "hero pos (n_players=6)")
        if pr != "squeeze":
            cond["in_position_vs_all_live_full_table"] = group_table(full, lambda r: "IP vs all" if r["ip_all"] else "OOP vs some", nm, "ip (n_players=6)")
        if pr == "squeeze":
            # callers = live others other than the target whose bet equals the target's bet (they called); others behind have the blind or 0
            def ncall(r):
                tb = r["target_amount"]
                return sum(1 for x in r["live_others"] if x["seat"] != r["target_seat"] and x["bet"] == tb)
            cond["callers_in"] = group_table(rows, ncall, nm, "callers")
            cond["size_vs_open"] = group_table(rows, lambda r: round(r["our_amount"] / r["target_amount"], 1) if (r["target_amount"] and r["our_amount"]) else "all-in", nm, "raise_to/open")
        cond["base_action"] = group_table(rows, lambda r: r["base_act"], nm, "base")
        P["cond"] = cond
        L.append("fires per 100 alive hero hands by hand band: " + ", ".join("%s: %.1f" % (b["band"], 0) for b in []))
        # fire rate per band (alive hands per band)
        alive_b = Counter()
        for m in ms:
            for h in range(m["alive"]):
                alive_b[C.band(h)] += 1
        fb = Counter(r["band"] for r in rows)
        P["fires_per100_by_band"] = {b: round(100.0 * fb[b] / alive_b[b], 2) for b in sorted(alive_b)}
        L.append("fires per 100 alive hands by band (0-99,100-199,200-299,300+): %s; alive hands %s" % (P["fires_per100_by_band"], dict(alive_b)))
        for k, t in cond.items():
            L.append("### %s / by %s" % (pr, k))
            L.append(md(t))
        # learning speed (squeeze and stab)
        if pr in ("squeeze", "stab"):
            cnt_t = Counter((r["match"], r["target"]) for r in rows if r["target"])
            cnt_any = Counter((r["match"], b) for r in rows for b in r["opp_bots"] if b in C.OPPS)
            cnt_rep = Counter((r["match"], C.short(b)) for r in rows for b, a in r["resp"] if C.short(b) in C.OPPS)
            allm = [m["match"] for m in ms]
            def qs(cnt):
                v = [cnt.get((m, o), 0) for m in allm for o in C.OPPS]
                a = np.array(v)
                return {"pairs": len(v), "median": float(np.median(a)), "p10": float(np.percentile(a, 10)), "mean": round(float(a.mean()), 2), "share_zero": round(float((a == 0).mean()), 2)}
            P["learn"] = {"as_target": qs(cnt_t), "as_live_other_in_hand": qs(cnt_any), "own_replies_recorded": qs(cnt_rep)}
            L.append("attempts per (match, opponent), zeros included (72 matches x 5 opponents): " + json.dumps(P["learn"]))
            # heterogeneity of per-bot fold rate in own reply
            from scipy.stats import chi2_contingency
            tab = [[rep[b]["fold"], sum(rep[b].values()) - rep[b]["fold"]] for b in C.OPPS if sum(rep[b].values()) > 0]
            chi, p, dof, _ = chi2_contingency(tab)
            P["hetero_between_bots"] = {"fold_rate": {b: round(rep[b]["fold"] / max(1, sum(rep[b].values())), 3) for b in C.OPPS}, "n": {b: sum(rep[b].values()) for b in C.OPPS}, "chi2": round(float(chi), 1), "dof": dof, "p": float(p)}
            L.append("between-bot fold rate in own reply: " + json.dumps(P["hetero_between_bots"]))
            # match-level spread within a bot: pairs with >= 8 replies; observed SD of fold rate vs binomial SD at the bot's pooled rate
            sp = {}
            for b in C.OPPS:
                v = []
                for m in allm:
                    n_ = sum(1 for r in rows if r["match"] == m for bb, a in r["resp"] if C.short(bb) == b)
                    if n_ >= 8:
                        f_ = sum(1 for r in rows if r["match"] == m for bb, a in r["resp"] if C.short(bb) == b and a == "fold")
                        v.append((n_, f_ / n_))
                if len(v) >= 5:
                    p_ = rep[b]["fold"] / max(1, sum(rep[b].values()))
                    obs = float(np.std([x[1] for x in v], ddof=1))
                    exp = float(np.sqrt(np.mean([p_ * (1 - p_) / x[0] for x in v])))
                    sp[b] = {"matches_with_8+": len(v), "pooled": round(p_, 2), "sd_obs": round(obs, 3), "sd_binomial": round(exp, 3)}
            P["within_bot_match_spread"] = sp
            L.append("within-bot spread across matches: " + json.dumps(sp))
        res[pr] = P
        text.append("\n".join(L))
    C.OUT.mkdir(parents=True, exist_ok=True)
    json.dump(res, open(C.OUT / "part1.json", "w"), indent=1, default=str)
    open(C.OUT / "part1.md", "w").write("\n\n".join(text))
    print("\n\n".join(text))


if __name__ == "__main__":
    main()
