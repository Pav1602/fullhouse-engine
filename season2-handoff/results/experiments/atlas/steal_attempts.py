"""Per-attempt tables for the steal probes. Analysis only (no matches). Run from season2-handoff/:
   .venv/bin/python results/experiments/atlas/steal_attempts.py steal [steal_all]
Rebuilds table size, positions, stacks and hole cards for every firing from the stored match records with
bench/decks.py:reconstruct_match (alive list, dealer = hand_num mod alive, stacks from per_hand_net).
Not recoverable from stored records (no hand events were saved): the hero's later actions in the hand, and any
opponent response in the B arm. Writes attempts_<arm>.csv, break_even_<arm>.csv, steal_summary_<arm>.json."""
import csv, gzip, json, re, statistics, sys
from collections import defaultdict
from pathlib import Path
OUT = Path(__file__).resolve().parent
S2 = OUT.parents[2]; sys.path.insert(0, str(S2))
from bench.decks import reconstruct_match
from s9.features import _chen

RK = "23456789TJQKA"
POS = {0: "BB", 1: "SB", 2: "BTN", 3: "CO", 4: "HJ", 5: "UTG"}
TABLES = json.loads((OUT / "table_names.json").read_text())


def cls169(c):
    a, b = sorted(c, key=lambda x: -RK.index(x[0]))
    if a[0] == b[0]:
        return a[0] + b[0]
    return a[0] + b[0] + ("s" if a[1] == b[1] else "o")


def groups():
    rows = []
    for i in range(13):
        for j in range(i + 1):
            if i == j:
                rows.append((_chen(i, j, False), i, j, RK[i] * 2, 6))
            else:
                rows.append((_chen(i, j, True), i, j, RK[i] + RK[j] + "s", 4))
                rows.append((_chen(i, j, False), i, j, RK[i] + RK[j] + "o", 12))
    rows.sort(key=lambda r: (-r[0], -r[1], -r[2], r[3][-1] != "s"))
    g, acc = {}, 0
    for sc, i, j, name, n in rows:
        g[name] = min(10, 1 + int(10 * acc / 1326)); acc += n
    return g


GRP = groups()


def typ(b):
    m = re.match(r"nlhe6-([a-z]+)-", b)
    return m.group(1) if m else re.sub(r"_\d+$", "", b)


def positions(n, dealer):
    sb, bb = (dealer, (dealer + 1) % n) if n == 2 else ((dealer + 1) % n, (dealer + 2) % n)
    order = [(bb + 1 + i) % n for i in range(n)]
    return {seat: n - 1 - k for k, seat in enumerate(order)}      # seat -> rank from the end (BB 0, SB 1, BTN 2 ...)


def main(arm):
    recs = [json.loads(l) for l in gzip.open(OUT / arm / "matches.jsonl.gz", "rt")]
    feat = arm
    rows, hands_by = [], defaultdict(int)          # (population, n) -> hero hands
    for r in recs:
        t = r["spec"]["tag"]
        if r["status"] != "ok" or t["arm"] != "A":
            continue
        ids, hero, seed = r["spec"]["ids"], t["hero"], r["spec"]["seed"]
        pop = "reference" if t["table"] == 5 else "house"
        nh = len(r["per_hand_net"][hero])
        rec = reconstruct_match(ids, r["per_hand_net"], seed, nh)
        stacks, st_before = {b: 10000 for b in ids}, []
        for h in range(nh):
            st_before.append(dict(stacks))
            for b in ids:
                stacks[b] += r["per_hand_net"][b][h]
        for h in rec:
            if hero in h["alive"]:
                hands_by[(pop, len(h["alive"]))] += 1
        for p in r.get("probe", []):
            if feat not in p.get("feats", []):
                continue
            h = rec[p["hand_num"]]
            alive, n = h["alive"], len(h["alive"])
            assert r["per_hand_net"][hero][p["hand_num"]] == p["net"], "net mismatch"
            rk = positions(n, h["dealer_seat"])
            me = alive.index(hero); rank = rk[me]
            behind = sorted((b for b in alive if b != hero and rk[alive.index(b)] < rank), key=lambda b: -rk[alive.index(b)])
            sb4 = st_before[p["hand_num"]]
            first, raised, resp_txt = {}, False, []
            for b, a in p["resp"]:
                if b in first:
                    continue
                a = "reraise" if a in ("raise", "all_in") else a
                first[b] = ("after_raise_" + a) if raised else a
                if a == "reraise":
                    raised = True
            for b in behind:
                resp_txt.append("%s:%s:%s" % (POS[rk[alive.index(b)]], typ(b), first.get(b, "none")))
            acts = [first.get(b) for b in behind]
            if "reraise" in acts:
                kind = "reraised"
            elif acts and all(a == "fold" for a in acts):
                kind = "all_fold"
            else:
                nc = sum(a == "call" for a in acts)
                kind = "called_one" if nc == 1 else ("called_many" if nc > 1 else "no_response")
            cards = h["hole"][hero]
            cl = cls169(cards)
            rows.append({"scenario": TABLES[t["table"]], "population": pop, "seed": seed, "rot": t["rot"], "hand_num": p["hand_num"],
                         "players": n, "position": POS[rank], "behind": len(behind), "cards": "".join(cards), "class": cl, "group": GRP[cl],
                         "hero_stack_bb": round(sb4[hero] / 100, 1),
                         "min_behind_bb": round(min(sb4[b] for b in behind) / 100, 1) if behind else "",
                         "max_behind_bb": round(max(sb4[b] for b in behind) / 100, 1) if behind else "",
                         "behind_resp": ";".join(resp_txt), "kind": kind, "base_action": p["base"], "our_to": p["our"],
                         "hero_later_actions": "not recorded", "net": p["net"], "showdown": int(p["showdown"])})
    cols = list(rows[0])
    with open(OUT / ("attempts_%s.csv" % arm), "w", newline="") as f:
        w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(rows)
    S = {}
    BLIND = {"SB": 50}
    for pop in ("house", "reference"):
        R = [x for x in rows if x["population"] == pop]
        hh = sum(v for (p, n), v in hands_by.items() if p == pop)
        d = {"attempts": len(R), "hero_hands": hh, "net_mean": statistics.fmean(x["net"] for x in R) if R else None}
        d["by_kind"] = {k: [sum(x["kind"] == k for x in R), statistics.fmean([x["net"] for x in R if x["kind"] == k] or [float("nan")])] for k in ("all_fold", "called_one", "called_many", "reraised", "no_response")}
        d["called_by_group"] = {g: [len(q), statistics.fmean(x["net"] for x in q)] for g in range(1, 11) if (q := [x for x in R if x["kind"].startswith("called") and x["group"] == g])}
        d["called_by_position"] = {p: [len(q), statistics.fmean(x["net"] for x in q)] for p in POS.values() if (q := [x for x in R if x["kind"].startswith("called") and x["position"] == p])}
        rr = [x for x in R if x["kind"] == "reraised"]
        d["reraised"] = {"share": len(rr) / len(R) if R else None, "mean_net": statistics.fmean(x["net"] for x in rr) if rr else None, "cost_per_100_hands_bb": sum(x["net"] for x in rr) / 100 / hh * 100 if hh else None}
        d["per100_by_table_size"] = {n: [sum(1 for x in R if x["players"] == n), hands_by[(pop, n)], 100 * sum(1 for x in R if x["players"] == n) / hands_by[(pop, n)] if hands_by[(pop, n)] else None] for n in range(6, 1, -1)}
        # gain from base-fold hands: counterfactual of a base fold is exactly the posted blind
        bf = {}
        for b in ("fold", "raise", "call", "check", "all_in"):
            q = [x for x in R if x["base_action"] == b]
            if q:
                blind = [(-50 if x["position"] == "SB" else 0) for x in q]
                bf[b] = {"n": len(q), "net_sum_bb": sum(x["net"] for x in q) / 100, "per100h_bb": sum(x["net"] for x in q) / 100 / hh * 100,
                         "gain_vs_fold_per100h_bb": (sum(x["net"] - bl for x, bl in zip(q, blind)) / 100 / hh * 100) if b == "fold" else None}
        d["by_base_action"] = bf
        # break-even per (group, position): p(all fold) at which stealing equals folding
        be = []
        for g in range(1, 11):
            for pos in ("CO", "BTN", "SB") if arm == "steal" else POS.values():
                q = [x for x in R if x["group"] == g and x["position"] == pos]
                nf = [x["net"] for x in q if x["kind"] != "all_fold"]
                af = [x["net"] for x in q if x["kind"] == "all_fold"]
                if len(q) < 5:
                    continue
                base = -50 if pos == "SB" else 0
                W = statistics.fmean(af) if af else float("nan")
                m = statistics.fmean(nf) if nf else float("nan")
                pstar = (base - m) / (W - m) if af and nf and W > m else float("nan")
                be.append({"population": pop, "group": g, "position": pos, "n": len(q), "p_all_fold_obs": round(len(af) / len(q), 3),
                           "net_if_all_fold": round(W, 1) if af else "", "net_if_not": round(m, 1) if nf else "", "break_even_p_fold": round(pstar, 3) if pstar == pstar else ""})
        S[pop] = d; S[pop]["_be"] = be
        d["by_type_pos"] = {}
        agg = defaultdict(lambda: defaultdict(int))
        for x in R:
            for s in x["behind_resp"].split(";"):
                if not s:
                    continue
                pos, ty, a = s.split(":")
                if a.startswith("after_raise") or a == "none":
                    continue
                agg[(ty, pos)][a] += 1
        for (ty, pos), c in sorted(agg.items()):
            tot = sum(c.values())
            d["by_type_pos"]["%s/%s" % (ty, pos)] = {"n": tot, "fold": c["fold"] / tot, "call": c["call"] / tot, "reraise": c["reraise"] / tot}
    be_all = [b for pop in S for b in S[pop].pop("_be")]
    with open(OUT / ("break_even_%s.csv" % arm), "w", newline="") as f:
        w = csv.DictWriter(f, list(be_all[0])); w.writeheader(); w.writerows(be_all)
    (OUT / ("steal_summary_%s.json" % arm)).write_text(json.dumps(S, indent=1, default=str))
    print(json.dumps(S, indent=1, default=str)[:6000])


for a in sys.argv[1:]:
    main(a)
