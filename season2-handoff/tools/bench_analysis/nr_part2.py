"""nr_part2: what the live model already measures, in observations per opponent per 400-hand match.
 A  container run (stored debug counters): results/runs/rc_ev2_develop_strong/matches.jsonl, hero `dbg.counts` keys `live.obs.<family>`, `live.hands_tracked`
    (s9/live.py counts every observation of every player incl. the hero, so per-opponent rates divide by 6 players dealt in, not by 5; families are
    key prefixes; no per-key or per-opponent split is stored there).
 B  replay of real season-1 matches (data/real_s1, via tools/oppmodel/common.load_real -> s9.obs.observe_hand, the same function the live tracker feeds):
    per (match, bot) counts of each model key family, for matches of 350-449 hands, bot dealt in >= 300 hands, scaled to 400 hands, zeros included.
 C  situations the two rules need that no key separates, counted by replaying the same hand records (own small replay, below).
Output: results/experiments/next_rungs/part2.json and part2.md (printed)."""
import json, sys, statistics
from collections import defaultdict, Counter
from pathlib import Path
S2 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(S2)); sys.path.insert(0, str(S2 / "tools"))
import numpy as np
from tools.oppmodel import common as OC
from s9.obs import observe_hand, base_of

OUT = []
def say(s=""):
    OUT.append(s); print(s)


def part_a():
    tot = Counter(); hands = 0; n = 0
    for l in open(S2 / "results/runs/rc_ev2_develop_strong/matches.jsonl"):
        r = json.loads(l)
        if r["status"] != "ok":
            continue
        c = r["dbg"]["hero"]["counts"]
        n += 1; hands += c.get("live.hands_tracked", 0)
        for k, v in c.items():
            if k.startswith("live.obs.") or k.startswith("live.opp."):
                tot[k] += v
    say("## A container, rc_ev2_develop_strong: %d matches, %d tracked hands (hero's debug counters; all players incl. hero are observed)" % (n, hands))
    say("| family | obs per 100 tracked hands | per player per 400-hand match (divide by 6) |\n|---|---|---|")
    for k in sorted(tot):
        if k.startswith("live.obs.") and k not in ("live.obs_total",):
            per100 = 100.0 * tot[k] / hands
            say("| %s | %.2f | %.1f |" % (k[9:], per100, per100 * 4 / 6))
    say("observations by player group (prefix of bot id): " + ", ".join("%s %d" % (k[9:], v) for k, v in sorted(tot.items()) if k.startswith("live.opp.")))
    say()
    return {"matches": n, "hands": hands, "tot": dict(tot)}


def situations(h):
    """-> list of (bot, tag) for the situations no key separates. tags:
    sq_opener_callers / sq_opener_lone / sq_caller : answers to a re-raise (second preflop raise), by role;
    stab_resp_hu / stab_resp_mw : a player who checked answers a bet from the player who closes the action and was not the last aggressor;
    cbet_resp_hu / cbet_resp_mw : answers to a first bet by the previous aggressor."""
    out = []
    acts = h["actions"]
    # preflop
    nr = 0; opener = None; callers = []; rr_by = None
    for a in acts:
        if a["street"] != 0:
            break
        act = a["action"]; b = a["bot_id"]
        isr = act == "raise" or (act == "all_in" and a["put_in"] > a["to_call"])
        if nr == 2 and rr_by is not None and b != rr_by and a["to_call"] > 0 and nr == 2:
            if b == opener:
                out.append((b, "sq_opener_callers" if callers else "sq_opener_lone"))
            elif b in callers:
                out.append((b, "sq_caller"))
        if isr:
            nr += 1
            if nr == 1:
                opener = b
            elif nr == 2:
                rr_by = b
        elif act == "call" and nr == 1 and a["to_call"] > 0:
            callers.append(b)
    # postflop
    live = set(h["players"]); 
    for a in acts:
        pass
    folded = set(); last_agg = None
    street = 0; checked = set(); bettor = None; order = []
    pend = None
    cur = []
    by_street = defaultdict(list)
    for a in acts:
        by_street[a["street"]].append(a)
    # folds before postflop
    for a in by_street.get(0, []):
        if a["action"] == "fold":
            folded.add(a["bot_id"])
        elif a["action"] == "raise" or (a["action"] == "all_in" and a["put_in"] > a["to_call"]):
            last_agg = a["bot_id"]
    for st in (1, 2, 3):
        sa = by_street.get(st, [])
        if not sa:
            break
        alive = [p for p in h["players"] if p not in folded]
        checked = set(); first_bet = None; resp_from = None
        for i, a in enumerate(sa):
            b, act = a["bot_id"], a["action"]
            if first_bet is None and act == "check":
                checked.add(b)
            elif first_bet is None and (act == "raise" or (act == "all_in" and a["to_call"] == 0 and a["put_in"] > 0)) and a["to_call"] == 0:
                first_bet = (b, i)
                others = [p for p in alive if p != b]
                closing = all(p in checked for p in others)
                agg_prev = last_agg
                hu = len(alive) == 2
                if st in (1, 2) and closing and agg_prev != b:
                    kind = "stab_resp_"
                elif st == 1 and agg_prev == b:
                    kind = "cbet_resp_"
                else:
                    kind = None
                if kind:
                    resp_from = i + 1
                    for a2 in sa[i + 1:]:
                        if a2["bot_id"] == b:
                            break
                        if a2["to_call"] > 0:
                            out.append((a2["bot_id"], kind + ("hu" if hu else "mw")))
                last_agg = b
            elif act in ("raise",) or (act == "all_in" and a["put_in"] > a["to_call"]):
                last_agg = b
            if act == "fold":
                folded.add(b)
        if len(set(h["players"]) - folded) <= 1:
            break
    return out


def part_b():
    ms = [m for m in OC.load_real() if 350 <= len(m["hands"]) < 450]
    ms.sort(key=lambda m: m["match_id"])
    say("## B real season-1 replay: %d matches of 350-449 hands (all such matches in data/real_s1; the first 20 by id give the same medians within 1)" % len(ms))
    fam_keys = {"pf_own_vs_rr1 (opener answers a re-raise; any regime)": lambda k: k.startswith("pf_own_vs_rr1"),
                "pf_vs_multi_notown (answer to 2+ raises, not own)": lambda k: k.startswith("pf_vs_multi_notown"),
                "pf_vs_raise_* (answer to a lone open: steal key)": lambda k: k.startswith("pf_vs_raise"),
                "fb_flop_* hu (answer to a flop bet, heads-up)": lambda k: k.startswith("fb_flop") and k.endswith("|hu"),
                "fb_flop_* mw (answer to a flop bet, multiway)": lambda k: k.startswith("fb_flop") and k.endswith("|mw"),
                "fb_flop_p1 hu (bet 0.4-0.8 pot)": lambda k: k == "fb_flop_p1|hu",
                "fb_late_* hu (turn+river)": lambda k: k.startswith("fb_late") and k.endswith("|hu")}
    cnt = {f: defaultdict(int) for f in fam_keys}
    sit = defaultdict(lambda: defaultdict(int))
    dealt = defaultdict(int)
    for m in ms:
        for h in m["hands"]:
            for b in h["players"]:
                dealt[(m["match_id"], b)] += 1
            for b, k, o in observe_hand(h):
                for f, fn in fam_keys.items():
                    if fn(k):
                        cnt[f][(m["match_id"], b)] += 1
            for b, tag in situations(h):
                sit[tag][(m["match_id"], b)] += 1
    pairs = [k for k, v in dealt.items() if v >= 300]
    say("(match, bot) pairs dealt in >= 300 hands: %d" % len(pairs))
    say("| family / situation | mean | median | p10 | share of pairs with 0 | total over all pairs |\n|---|---|---|---|---|---|")
    res = {}
    for name, d in list(cnt.items()) + [("[situation] " + t, v) for t, v in sorted(sit.items())]:
        v = np.array([d.get(k, 0) * 400.0 / dealt[k] for k in pairs])
        res[name] = {"mean": round(float(v.mean()), 2), "median": float(np.median(v)), "p10": float(np.percentile(v, 10)), "zero": round(float((v == 0).mean()), 2), "total": int(sum(d.get(k, 0) for k in pairs))}
        say("| %s | %.1f | %.1f | %.1f | %.2f | %d |" % (name, v.mean(), np.median(v), np.percentile(v, 10), (v == 0).mean(), res[name]["total"]))
    say()
    return {"matches": len(ms), "pairs": len(pairs), "res": res}


if __name__ == "__main__":
    A = part_a(); B = part_b()
    d = S2 / "results/experiments/next_rungs"; d.mkdir(parents=True, exist_ok=True)
    json.dump({"A": A, "B": B}, open(d / "part2.json", "w"), indent=1)
    open(d / "part2.md", "w").write("\n".join(OUT))
