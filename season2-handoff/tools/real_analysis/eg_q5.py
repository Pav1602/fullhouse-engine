"""Q5 dead seats, Q6 our bots by phase. Run: .venv/bin/python -m tools.real_analysis.eg_q5"""
import os, sys, csv, random, statistics as st, json
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from collections import Counter, defaultdict
from tools.real_analysis.eg_build import build
from tools.real_analysis.eg_acts import analyse
from tools.real_analysis.eg_common import is_ours
AN = os.path.join(ROOT, "data", "real_s1", "analysis")
MIN_RUN = 5


def dead_seats(M, dec, min_run=MIN_RUN):
    res = []
    for m in M:
        for b in m["fin"]:
            d = dec.get((m["mid"], b))
            if not d: continue
            k = len(d)
            while k > 0 and d[k - 1][1] == "fold": k -= 1
            run = d[k:]
            fi = next((i for i, x in enumerate(run) if x[2]), None)
            if fi is None: continue
            tail = run[fi:]
            if len(tail) < min_run: continue
            ffs = [x for x in tail if x[2]]
            last_act = d[k - 1][0] if k > 0 else None
            res.append(dict(mid=m["mid"], bot=b, src=m["src"], target=m["target"], onset=tail[0][0], n_tail=len(tail), n_free=len(ffs),
                            hands_1_to_10=(ffs[9][0] - ffs[0][0] if len(ffs) >= 10 else None), pre_decisions=len(d) - len(run), gap_hands=(tail[0][0] - last_act if last_act is not None else None),
                            pre_active=sum(1 for x in d[:len(d) - len(run)] if x[1] != "fold"), busted=m["fin"][b] == 0,
                            partial=not all(m["hands_ok"].values()), name=m["names"].get(b)))
    return res


def main():
    M, *_ = build()
    ent, busts, ff, dec = analyse(M)
    byid = {m["mid"]: m for m in M}
    # ---- per-bot free-check fold table ----
    per = defaultdict(Counter); names = {}
    for (mid, b), c in ent.items():
        per[b]["decisions"] += c["decisions"]; per[b]["free_chances"] += c["free_chances"]; per[b]["free_folds"] += c["free_folds"]; per[b]["hands"] += c["hands"]
        per[b]["matches"] += 1
        if c["free_folds"]: per[b]["matches_with_ff"] += 1
        names[b] = byid[mid]["names"].get(b) or names.get(b)
    evs = defaultdict(list)
    for e in ff: evs[e["bot"]].append(e)
    rows = []
    for b, c in per.items():
        E = evs.get(b, [])
        rows.append([b[:8], names.get(b), "OURS" if is_ours(b) else "", c["matches"], c["hands"], c["decisions"], c["free_chances"], c["free_folds"],
                     round(c["free_folds"] / c["free_chances"], 4) if c["free_chances"] else "", c["matches_with_ff"],
                     Counter(e["street"] for e in E).get(0, 0), Counter(e["street"] for e in E).get(1, 0), Counter(e["street"] for e in E).get(2, 0), Counter(e["street"] for e in E).get(3, 0),
                     round(st.mean(e["in_hand"] for e in E), 2) if E else "", round(sum(e["prior_allin"] for e in E) / len(E), 3) if E else "", st.median(e["hand"] for e in E) if E else ""])
    rows.sort(key=lambda r: -r[7])
    with open(os.path.join(AN, "eg_free_check_folds_by_bot.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["bot_id8", "name", "ours", "matches", "hands", "decisions", "free_check_chances", "free_check_folds", "rate", "matches_with_a_free_fold", "preflop", "flop", "turn", "river", "mean_players_in_hand", "share_after_prior_allin", "median_hand_num"]); w.writerows(rows)
    with open(os.path.join(AN, "eg_free_check_fold_events.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["source", "match", "bot_id8", "name", "hand_num", "street", "players_alive_at_table", "players_in_hand", "prior_allin_in_hand", "pot_before", "stack_before", "position"])
        for e in ff: w.writerow([e["src"], e["mid"][:8], e["bot"][:8], byid[e["mid"]]["names"].get(e["bot"]), e["hand"], e["street"], e["n_alive"], e["in_hand"], e["prior_allin"], e["pot"], e["stack"], e["pos"]])
    nb = len(per); withff = [b for b in per if per[b]["free_folds"]]
    print("bots seen (ok hands)", nb, "with >=1 free-check fold", len(withff), "total events", len(ff), "of free chances", sum(c["free_chances"] for c in per.values()), "decisions", sum(c["decisions"] for c in per.values()))
    print("  events by street", dict(sorted(Counter(e["street"] for e in ff).items())), " share with a prior all-in this hand %.3f" % (sum(e["prior_allin"] for e in ff) / len(ff)), " median hand", st.median(e["hand"] for e in ff), " in-hand mean %.2f" % st.mean(e["in_hand"] for e in ff))
    for r in rows[:14]: print("  ", r[:10])
    # ---- dead seats ----
    for mr in (5, 10):
        D = dead_seats(M, dec, mr)
        print("== dead seats with trailing all-fold run >= %d decisions incl. a free-check fold: %d of %d bot entries" % (mr, len(D), 6 * len(M)))
        if mr == MIN_RUN: DD = D
    D = DD
    for name, f in (("400", lambda d: d["target"] == 400), ("800", lambda d: d["target"] == 800), ("all", lambda d: True)):
        S = [d for d in D if f(d)]
        nent = 6 * sum(1 for m in M if f({"target": m["target"]}))
        if not S: continue
        on = sorted(d["onset"] for d in S)
        print(name, "dead", len(S), "of", nent, "= %.3f" % (len(S) / nent), "onset hand median", st.median(on), "quartiles", [round(v) for v in st.quantiles(on, n=4)] if len(on) > 3 else on, "busted later", sum(d["busted"] for d in S))
    print("distinct bots among dead seats", len({d["bot"] for d in D}), "; entries per bot", Counter(Counter(d["bot"] for d in D).values()))
    print("dead entries by match:", Counter(Counter(d["mid"] for d in D).values()), " dead entries in matches by source", Counter(d["src"] for d in D))
    ab = [d["hands_1_to_10"] for d in D if d["hands_1_to_10"] is not None]
    print("abruptness: dead seats with >=10 free folds", len(ab), "hands from 1st to 10th free-check fold: median", st.median(ab) if ab else None, "quartiles", st.quantiles(ab, n=4) if len(ab) > 3 else ab, "max", max(ab) if ab else None)
    print("  active before onset: share of pre-onset decisions that were non-folds: %.3f ; dead from the very first decision (pre_decisions==0): %d" % (
        sum(d["pre_active"] for d in D) / max(1, sum(d["pre_decisions"] for d in D)), sum(d["pre_decisions"] == 0 for d in D)))
    gp = [d["gap_hands"] for d in D if d["gap_hands"] is not None]
    print("  seats active before dying: %d; hands from last non-fold decision to first free-check fold: %s" % (len(gp), sorted(gp)))
    # chips given away
    out = []
    for d in D:
        m = byid[d["mid"]]; b = d["bot"]
        H = [h for h in m["hands"] if m["hands_ok"].get(h.hand_num) and any(s["bot_id"] == b for s in h.seats) and h.hand_num >= d["onset"]]
        if not H: continue
        s0 = next(s["stack"] for s in H[0].seats if s["bot_id"] == b)
        s1 = H[-1].stack_end[b]
        gain = Counter()
        for h in H:
            dl = {s["bot_id"]: h.stack_end[s["bot_id"]] - s["stack"] for s in h.seats}
            loss = -dl[b]
            if loss > 0:
                pos = {k: v for k, v in dl.items() if k != b and v > 0}
                t = sum(pos.values())
                for k, v in pos.items(): gain[k] += loss * v / t if t else 0
        lost = s0 - s1
        top = gain.most_common(1)[0] if gain else (None, 0)
        tot = sum(gain.values())
        # opponents' behaviour in the post-onset hands
        beh = defaultdict(Counter)
        for h in H:
            nr = 0
            for a in h.acts:
                if a.action in ("small_blind", "big_blind") or a.stack_before <= 0: continue
                if a.bot_id == b: continue
                if a.street == 0:
                    isr = a.action in ("raise", "all_in") and a.raise_to > a.cur_bet_before
                    beh[a.bot_id]["pre_dec"] += 1
                    if isr: beh[a.bot_id]["pre_raise"] += 1
                    if a.action in ("call", "raise", "all_in") and a.put > 0: beh[a.bot_id]["pre_vol"] += 1
            for s in h.seats: beh[s["bot_id"]]["hands"] += 1
        dd = dict(d); dd.update(stack_at_onset=s0, stack_end=s1, chips_lost=lost, top=top[0], top_share=(top[1] / tot if tot else None), tot=tot, beh=beh, n_hands=len(H), gain=gain)
        out.append(dd)
    print("dead seats with chip trace:", len(out), " total chips given away %d (mean %.0f, median %.0f)" % (sum(o["chips_lost"] for o in out), st.mean(o["chips_lost"] for o in out), st.median(o["chips_lost"] for o in out)))
    ts = [o["top_share"] for o in out if o["top_share"] is not None]
    print("top collector share of the dead seat's lost chips: median %.2f mean %.2f; >50%% in %d of %d; hands after onset median %d" % (st.median(ts), st.mean(ts), sum(t > .5 for t in ts), len(ts), st.median(o["n_hands"] for o in out)))
    # equal-share benchmark: number of live opponents ~ 4 => 0.25; compute avg 1/n_opponents
    print("  benchmark for even split among opponents present: mean 1/(opponents) %.2f" % st.mean(1 / max(1, len(o["gain"])) for o in out))
    diffs = {"vpip": [], "pfr": []}
    for o in out:
        if not o["top"]: continue
        beh = o["beh"]; t = beh[o["top"]]
        others = [k for k in beh if k != o["top"] and beh[k]["hands"] >= 10]
        if beh[o["top"]]["hands"] < 10 or not others: continue
        for key, lab in (("pre_vol", "vpip"), ("pre_raise", "pfr")):
            a = t[key] / t["hands"]
            bs = st.mean(beh[k][key] / beh[k]["hands"] for k in others)
            diffs[lab].append((a, bs))
    for lab, v in diffs.items():
        if v:
            dd = [a - b for a, b in v]
            print("  collector vs other live opponents, same hands, %s: collector %.3f others %.3f; collector higher in %d of %d dead seats; mean diff %.3f (se %.3f)" % (lab, st.mean(a for a, _ in v), st.mean(b for _, b in v), sum(x > 0 for x in dd), len(dd), st.mean(dd), st.stdev(dd) / len(dd) ** .5))
    with open(os.path.join(AN, "eg_dead_seats.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["source", "match", "target", "bot_id8", "name", "onset_hand", "decisions_from_onset", "free_check_folds_from_onset", "hands_first_to_tenth_free_fold", "decisions_before_onset", "nonfold_before", "busted", "stack_at_onset", "chips_given_away", "hands_after_onset", "top_collector8", "top_collector_share", "match_log_partial"])
        oi = {(o["mid"], o["bot"]): o for o in out}
        for d in D:
            o = oi.get((d["mid"], d["bot"]), {})
            w.writerow([d["src"], d["mid"][:8], d["target"], d["bot"][:8], d["name"], d["onset"], d["n_tail"], d["n_free"], d["hands_1_to_10"], d["pre_decisions"], d["pre_active"], d["busted"],
                        o.get("stack_at_onset"), o.get("chips_lost"), o.get("n_hands"), (o.get("top") or "")[:8], o.get("top_share") and round(o["top_share"], 3), d["partial"]])
    for o in sorted(out, key=lambda o: -o["chips_lost"])[:8]:
        print("   ", o["src"][:5], o["mid"][:8], o["name"], "onset", o["onset"], "free folds", o["n_free"], "lost", o["chips_lost"], "top share", o["top_share"] and round(o["top_share"], 2), "hands", o["n_hands"], "busted", o["busted"])
    # ---- Q6 ----
    print("\n== Q6 our bots")
    ALLOURS = [(m, b) for m in M for b in m["fin"] if is_ours(b)]
    OURS = [(m, b) for m, b in ALLOURS if m["chip_tracked"]]
    print("our entries", len(ALLOURS), "; with chips fully tracked (used for Q6 chip tables):", len(OURS), "excluded:", [(m["mid"][:8], b[:8]) for m, b in ALLOURS if not m["chip_tracked"]])
    per_n = defaultdict(lambda: [0, 0])   # n -> hands, chips
    per_n_m = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    runs = []
    for m, b in OURS:
        hs = [h for h in m["hands"] if h.seats]
        okh = [h for h in hs if m["hands_ok"].get(h.hand_num)]
        for h in okh:
            for s in h.seats:
                if s["bot_id"] == b:
                    n = m["ra"][h.hand_num]
                    dl = h.stack_end[b] - s["stack"]
                    per_n[n][0] += 1; per_n[n][1] += dl
                    per_n_m[n][m["mid"]][0] += 1; per_n_m[n][m["mid"]][1] += dl
        # runs at n=2 and n=3 using ok hands in order
        cur = None
        for i, h in enumerate(okh):
            me = next((s for s in h.seats if s["bot_id"] == b), None)
            n = m["ra"][h.hand_num]
            if me is None:
                cur = None; continue
            if n in (2, 3):
                if cur is None or cur["n"] != n:
                    cur = dict(n=n, mid=m["mid"], bot=b, start=h.hand_num, hands=0, chips=0, stack0=me["stack"], target=m["target"], src=m["src"])
                    runs.append(cur)
                cur["hands"] += 1; cur["chips"] += h.stack_end[b] - me["stack"]; cur["end_hand"] = h.hand_num; cur["stack1"] = h.stack_end[b]
                nxt = okh[i + 1] if i + 1 < len(okh) else None
                if h.stack_end[b] == 0: cur["end"] = "we busted"
                elif nxt is None:
                    cur["end"] = ("we won the match (opponent busted)" if (m["single_end"] and n == 2) else "hand limit / log end")
                elif m["ra"][nxt.hand_num] < n: cur["end"] = "an opponent busted" if m["ra"][nxt.hand_num] >= 2 or n == 3 else "?"
                else: cur["end"] = "continuing"
            else:
                cur = None
    tot_h = sum(v[0] for v in per_n.values())
    print(" phase | hands | chips | BB/100 | SE(by match) | hands share")
    rows6 = []
    random.seed(5)
    for n in (6, 5, 4, 3, 2):
        h, c = per_n[n]
        ms = list(per_n_m[n].values())
        bs = []
        for _ in range(2000):
            smp = [random.choice(ms) for _ in ms]
            hh = sum(x[0] for x in smp); bs.append(sum(x[1] for x in smp) / hh if hh else 0)
        bs.sort()
        bb = c / h if h else float("nan")
        print("  %d | %d | %d | %.1f | CI %.1f to %.1f | %.3f" % (n, h, c, bb, bs[50], bs[1949], h / tot_h))
        rows6.append([n, h, c, round(bb, 1), round(bs[50], 1), round(bs[1949], 1), len(ms)])
    for bid in sorted({b[:8] for m, b in OURS}):
        print("   by bot", bid, {n: (sum(1 for m, b in OURS if b[:8] == bid for h in m["hands"] if m["hands_ok"].get(h.hand_num) and m["ra"][h.hand_num] == n and any(s["bot_id"] == b for s in h.seats)),) for n in (2, 3)})
    with open(os.path.join(AN, "eg_our_bots_by_phase.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["players_remaining", "hands", "chips", "bb_per_100", "ci95_lo(match bootstrap)", "ci95_hi", "entries_with_hands"]); w.writerows(rows6)
    with open(os.path.join(AN, "eg_our_bots_hu_3handed_phases.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["source", "match", "bot_id8", "players", "start_hand", "hands", "chips", "stack_at_start", "stack_at_end", "ended_by"])
        for r in runs: w.writerow([r["src"], r["mid"][:8], r["bot"][:8], r["n"], r["start"], r["hands"], r["chips"], r["stack0"], r["stack1"], r["end"]])
    for n in (3, 2):
        R = [r for r in runs if r["n"] == n]
        print("  n=%d phases %d: hands %d chips %d; ended by %s; phase chips>0 in %d" % (n, len(R), sum(r["hands"] for r in R), sum(r["chips"] for r in R), dict(Counter(r["end"] for r in R)), sum(r["chips"] > 0 for r in R)))
        for e in sorted({r["end"] for r in R}):
            S = [r for r in R if r["end"] == e]; print("     %-38s n=%d chips %d hands %d" % (e, len(S), sum(r["chips"] for r in S), sum(r["hands"] for r in S)))
    # HU results: our final vs match
    print("  our final stacks: mean %.0f; busts %d/%d; matches positive %d/%d" % (st.mean(m["fin"][b] - 10000 for m, b in OURS), sum(m["fin"][b] == 0 for m, b in OURS), len(OURS), sum(m["fin"][b] > 10000 for m, b in OURS), len(OURS)))
    # our free-check folds
    print("  our free-check folds:")
    for e in ff:
        if is_ours(e["bot"]):
            m = byid[e["mid"]]
            nb = {0: 0, 1: 3, 2: 4, 3: 5}[e["street"]]
            h = next(h for h in m["hands"] if h.hand_num == e["hand"])
            print("   ", e["bot"][:8], "match", e["mid"][:8], "hand", e["hand"], "street", e["street"], "pot", e["pot"], "stack", e["stack"], "players at table", e["n_alive"], "in hand", e["in_hand"], "prior all-in", e["prior_allin"], "pos", e["pos"], "board", h.board[:nb])
    for m, b in OURS:
        errs = next(x for x in m["meta"]["bots"] if x["bot_id"] == b).get("bot_errors")
        if errs: print("   bot_errors", m["mid"][:8], b[:8], len(errs), errs[:3])


if __name__ == "__main__":
    main()
