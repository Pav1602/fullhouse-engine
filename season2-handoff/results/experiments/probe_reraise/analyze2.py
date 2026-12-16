"""Second-stage analysis (coordinator additions). From the matches of one run directory build one row per probe attempt
(cards, positions and stacks rebuilt from the engine seed with bench/decks.py), then:
  attempts_<run>.csv, break_even_<run>.csv, summary2_<run>.json/.md
Usage (from season2-handoff/): .venv/bin/python results/experiments/probe_reraise/analyze2.py P1 [P2 ...] [R1]
Run dirs: P1,P2,P3 use table_names.json; R1 (reference bots) uses table_names_ref.json."""
import csv, gzip, json, random, re, statistics, sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from bench.decks import deal            # noqa: E402
from s9.features import _chen           # noqa: E402  (Chen score, only used to rank the 169 classes)

OUT = Path(__file__).resolve().parent
SEEDS_MAX = {"P2": 10, "P3": 10}      # P2/P3 were cut from 40 to 10 seeds mid-run; matches of seeds > 10 are ignored
RK = "23456789TJQKA"
POS = ["button", "cutoff", "earlier", "small_blind", "big_blind"]


def group_table():
    cls = []
    for r1 in range(13):
        for r2 in range(r1 + 1):
            if r1 == r2: cls.append((_chen(r1, r2, False), r1, r2, False, 6))
            else:
                cls.append((_chen(r1, r2, True), r1, r2, True, 4)); cls.append((_chen(r1, r2, False), r1, r2, False, 12))
    cls.sort(key=lambda c: (-c[0], -c[1], -c[2], not c[3]))
    g, acc = {}, 0
    for sc, r1, r2, s, n in cls:
        g[(r1, r2, s)] = min(9, int(acc / 132.6)) + 1; acc += n
    return g


GROUP = group_table()


def cname(c):
    a, b = RK.index(c[0][0]), RK.index(c[1][0])
    s = c[0][1] == c[1][1]
    if a < b: a, b = b, a
    return RK[a] + RK[b] + ("" if a == b else ("s" if s else "o")), GROUP[(a, b, s and a != b)]


def position(rel, n):
    if n == 2: return "small_blind" if rel == 0 else "big_blind"
    if rel == 0: return "button"
    if rel == 1: return "small_blind"
    if rel == 2: return "big_blind"
    return "cutoff" if rel == n - 1 else "earlier"


def otype(bid):
    m = re.match(r"nlhe6-(\w+)-(e\d)", bid)
    return m.group(1) + "-" + m.group(2) if m else re.sub(r"_\d+$", "", bid)


def bucket(x, edges):
    for i, e in enumerate(edges):
        if x < e: return i
    return len(edges)


def boot(vals, n=4000, seed=1):
    r = random.Random(seed); k = len(vals)
    if k < 2: return (statistics.fmean(vals) if vals else float("nan"),) * 3
    m = sorted(statistics.fmean(vals[r.randrange(k)] for _ in range(k)) for _ in range(n))
    return statistics.fmean(vals), m[int(.025 * n)], m[int(.975 * n) - 1]


def build(run):
    names = json.loads((OUT / ("table_names_ref.json" if run.startswith("R") else "table_names.json")).read_text())
    rows, hero_hands, traj = [], defaultdict(int), []
    for line in gzip.open(OUT / run / "matches.jsonl.gz", "rt"):
        r = json.loads(line)
        if r["status"] != "ok" or r["spec"]["seed"] > SEEDS_MAX.get(run, 10**9): continue
        t = r["spec"]["tag"]; ids, hero, seed = r["spec"]["ids"], t["hero"], r["spec"]["seed"]
        nh = r["n_hands_played"]; net = r["per_hand_net"]
        stacks = {b: 10000 for b in ids}
        # stack trajectory of the hero (both arms) and per-hand context for attempts
        att = {p["hand_num"]: p for p in r.get("probe", [])} if t["arm"] == "A" else {}
        st_hero = []
        for h in range(nh):
            alive = [b for b in ids if stacks[b] > 0]
            if len(alive) >= 2 and hero in alive:
                n = len(alive)
                if t["arm"] == "A" and "probe" in r: hero_hands[(t["table"], n)] += 1
                if h in att:
                    p = att[h]; d = deal(seed, h, n)["hole"]; dealer = h % n
                    hi, oi = alive.index(hero), alive.index(p["opener"])
                    cards = d[hi]; hc, grp = cname(cards)
                    hrel, orel = (hi - dealer) % n, (oi - dealer) % n
                    ip = ((hrel - 1) % n) > ((orel - 1) % n)
                    our = p["our"]; resp = p["opener_resp"] or "none"
                    folded = int(resp in ("raise", "all_in") and p["hero_acted_again"] and isinstance(our, int) and p["net"] == -our)
                    rows.append({"scenario": names[t["table"]], "table": t["table"], "seed": seed, "rotation": t["rot"], "hand_num": h,
                        "players": n, "hero_pos": position(hrel, n), "opener_pos": position(orel, n), "opener_id": p["opener"], "opener_type": otype(p["opener"]),
                        "open_to": p["open_to"], "reraise_to": our, "hero_cards": "".join(cards), "hand_class": hc, "group": grp,
                        "hero_stack_bb": round(stacks[hero] / 100, 1), "opener_stack_bb": round(stacks[p["opener"]] / 100, 1),
                        "hero_in_position_postflop": int(ip), "opener_response": resp, "hero_folded_to_reraise": folded,
                        "went_to_flop_or_showdown": int(p["saw_flop"] or p["showdown"]), "hero_net_chips": p["net"], "match": r["spec"]["match_id"]})
            for b in ids: stacks[b] += net[b][h]
        cum, s = [], 10000
        for h in range(400):
            s += net[hero][h] if h < len(net[hero]) else 0
            cum.append(s)
        traj.append((t["arm"], t["table"], cum, list(net[hero]), t["seed"], t["rot"]))
    return names, rows, hero_hands, traj


def mean(xs): xs = list(xs); return statistics.fmean(xs) if xs else None


def strata(r):
    return (r["opener_type"], min(r["players"], 6), bucket(r["opener_stack_bb"], [20, 50, 100]), r["opener_pos"], bucket(r["hero_stack_bb"], [20, 50, 100]))


def std_diff(rows, in_a, in_b, nb=400):
    """Stratum-standardised fold-rate difference (b minus a), cluster bootstrap over (table, seed)."""
    cl = defaultdict(lambda: defaultdict(lambda: [0, 0, 0, 0]))
    for r in rows:
        a, b = in_a(r), in_b(r)
        if not (a or b): continue
        c = cl[(r["table"], r["seed"])][strata(r)]
        i = 0 if a else 2
        c[i] += 1; c[i + 1] += r["opener_response"] == "fold"
    keys = list(cl)
    def est(sel):
        tot = defaultdict(lambda: [0, 0, 0, 0])
        for k in sel:
            for s, c in cl[k].items():
                for j in range(4): tot[s][j] += c[j]
        num = den = 0
        for c in tot.values():
            if c[0] and c[2]:
                w = c[0] + c[2]; num += w * (c[3] / c[2] - c[1] / c[0]); den += w
        return num / den if den else float("nan")
    rr = random.Random(7); bs = sorted(est([keys[rr.randrange(len(keys))] for _ in keys]) for _ in range(nb))
    raw = lambda f: (lambda xs: (mean(xs), len(xs)))([r["opener_response"] == "fold" for r in rows if f(r)])
    return {"adjusted": est(keys), "ci": [bs[int(.025 * nb)], bs[int(.975 * nb) - 1]], "raw_a": raw(in_a), "raw_b": raw(in_b)}


def summarize(run):
    names, rows, hh, traj = build(run)
    with open(OUT / ("attempts_%s.csv" % run), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    S = {"run": run, "attempts": len(rows)}
    S["mean_net_all"] = boot([r["hero_net_chips"] for r in rows], 1000)
    S["by_response"] = {a: [sum(r["opener_response"] == a for r in rows), mean(r["hero_net_chips"] for r in rows if r["opener_response"] == a)] for a in ("fold", "call", "raise", "all_in")}
    called = [r for r in rows if r["opener_response"] == "call"]
    S["called_by_group"] = {g: [len([r for r in called if r["group"] == g]), mean(r["hero_net_chips"] for r in called if r["group"] == g)] for g in range(1, 11)}
    S["called_by_ip"] = {k: [len([r for r in called if r["hero_in_position_postflop"] == k]), mean(r["hero_net_chips"] for r in called if r["hero_in_position_postflop"] == k)] for k in (1, 0)}
    S["called_group_ip"] = {"%d/%s" % (g, "IP" if k else "OOP"): [len(x), mean(r["hero_net_chips"] for r in x)] for g in range(1, 11) for k in (1, 0)
                            for x in [[r for r in called if r["group"] == g and r["hero_in_position_postflop"] == k]]}
    rer = [r for r in rows if r["opener_response"] in ("raise", "all_in")]
    S["reraised"] = {"rate": len(rer) / len(rows), "n": len(rer), "mean_net": mean(r["hero_net_chips"] for r in rer),
                     "hero_folded_share": mean(r["hero_folded_to_reraise"] for r in rer),
                     "mean_net_when_hero_folded": mean(r["hero_net_chips"] for r in rer if r["hero_folded_to_reraise"]),
                     "mean_net_when_hero_continued": mean(r["hero_net_chips"] for r in rer if not r["hero_folded_to_reraise"]),
                     "chips_lost_total_share_of_gross_gain": None}
    gross_gain = sum(r["hero_net_chips"] for r in rows if r["hero_net_chips"] > 0)
    S["reraised"]["chips_lost_total_share_of_gross_gain"] = -sum(r["hero_net_chips"] for r in rer) / gross_gain if gross_gain else None
    S["post_flop_play"] = {"went_to_flop_or_showdown": [sum(r["went_to_flop_or_showdown"] for r in rows), mean(r["hero_net_chips"] for r in rows if r["went_to_flop_or_showdown"])],
                           "of_which_lost_share": mean(r["hero_net_chips"] < 0 for r in rows if r["went_to_flop_or_showdown"])}
    S["per100_by_players"] = {}
    for n in range(2, 7):
        hands = sum(v for (t, nn), v in hh.items() if nn == n); a = sum(r["players"] == n for r in rows)
        S["per100_by_players"][n] = [a, hands, 100 * a / hands if hands else None, mean(r["hero_net_chips"] for r in rows if r["players"] == n)]
    # break-even table
    be = []
    def cell(x):
        fo = [r["hero_net_chips"] for r in x if r["opener_response"] == "fold"]; co = [r["hero_net_chips"] for r in x if r["opener_response"] != "fold"]
        if not x: return None
        vf, vc = mean(fo), mean(co); f = len(fo) / len(x)
        if vf is None or vc is None: bef = None
        elif vc >= 0: bef = 0.0
        elif vf <= 0: bef = None
        else: bef = -vc / (vf - vc)
        return {"n": len(x), "fold_rate": f, "V_fold": vf, "V_continue": vc, "ev": mean(r["hero_net_chips"] for r in x), "break_even_fold_rate": bef}
    for g in range(1, 11):
        for p in POS + ["ALL", "IP", "OOP"]:
            x = [r for r in rows if r["group"] == g and (p == "ALL" or (p == "IP" and r["hero_in_position_postflop"]) or (p == "OOP" and not r["hero_in_position_postflop"]) or r["hero_pos"] == p)]
            c = cell(x)
            if c: be.append({"group": g, "position": p, **c})
    with open(OUT / ("break_even_%s.csv" % run), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(be[0])); w.writeheader(); w.writerows(be)
    S["break_even_overall"] = cell(rows)
    S["break_even_pivot"] = {p: {g: next((round(c["break_even_fold_rate"], 3) if c["break_even_fold_rate"] is not None else None for c in be if c["group"] == g and c["position"] == p and c["n"] >= 100), "n<100") for g in range(1, 11)} for p in POS}
    # confound: early vs late and exposure
    early, late = (lambda r: r["hand_num"] < 100), (lambda r: r["hand_num"] >= 300)
    S["early_vs_late"] = std_diff(rows, early, late)
    cnt = defaultdict(int)
    for r in sorted(rows, key=lambda r: (r["match"], r["hand_num"])):
        k = (r["match"], r["opener_id"]); r["exposure"] = cnt[k]; cnt[k] += 1
    S["exposure_bins_vs_first"] = {}
    for lo, hi in ((5, 15), (15, 30), (30, 10**9)):
        S["exposure_bins_vs_first"]["%d-%s" % (lo, hi if hi < 10**9 else "+")] = std_diff(rows, lambda r: r["exposure"] < 5, lambda r, lo=lo, hi=hi: lo <= r["exposure"] < hi)
    S["exposure_stats"] = {"max_exposure_per_opener": max(r["exposure"] for r in rows) + 1}
    # also drift among the SAME opener identity set: early vs late restricted to matches where the hero still alive (hero_stack>=? covered by strata)
    # bust sources
    T = {}
    for arm in "AB":
        ms = [x for x in traj if x[0] == arm]
        o = {"matches": len(ms)}
        for h in (50, 100, 200):
            o["stack_at_%d" % h] = mean(x[2][h - 1] for x in ms)
            o["alive_share_at_%d" % h] = mean(x[2][h - 1] > 0 for x in ms)
        played = sum(sum(1 for v in x[2] if v > 0) + len(x[2][:0]) for x in ms)
        for th in (2000, 5000):
            o["big_wins_ge%dbb_per100_hands_alive" % (th // 100)] = 100 * sum(sum(1 for v in x[3] if v >= th) for x in ms) / played
            o["big_losses_ge%dbb_per100_hands_alive" % (th // 100)] = 100 * sum(sum(1 for v in x[3] if v <= -th) for x in ms) / played
        o["bust_rate"] = mean(x[2][-1] == 0 for x in ms)
        o["final_stack_mean"] = mean(x[2][-1] for x in ms)
        T[arm] = o
    S["bust_sources"] = T
    (OUT / ("summary2_%s.json" % run)).write_text(json.dumps(S, indent=1, default=str))
    return S


if __name__ == "__main__":
    for run in sys.argv[1:]:
        S = summarize(run)
        print(run, json.dumps({k: S[k] for k in ("attempts", "mean_net_all", "by_response", "reraised", "early_vs_late", "bust_sources")}, indent=1, default=str))
