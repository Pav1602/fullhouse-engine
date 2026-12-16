#!/usr/bin/env python3
"""Population figures of the squeezed-pot rule (ev_rr4_sq=v2) -> s9/sq_pop.py.   Run: .venv/bin/python tools/oppmodel/make_sq_pop.py
Beside tools/oppmodel/make_lv_pop.py and by its definitions: the real FIT matches of the split the types file was fitted on (never the real TEST matches), pooled counts over every bot,
(count + 0.5) / (total + 0.5 * outcomes) for the per-regime means; the house fit tables and the reference tables are printed for comparison only.
Keys (recorded by s9/obs.py for every player, prefix lv_ = prediction only):
  lv_sqopp|<regime>          answer of a player facing ONE raise that one or more players have called, with no chips of its own in beyond a blind: fold, call, raise. The raise is a squeeze.
  lv_caller_vs_rr|<regime>   first answer of a player who called the first raise and then faces one or more raises over its call.
Constants:
  SQ_X0            squeezes / squeeze opportunities, every bot and regime pooled (the population squeeze share).
  SQ_C0            share of ALL hands held at a squeeze opportunity with which a player squeezes AND then continues (call or raise) against one raise over its squeeze:
                   SQ_X0 * (continues / answers), answers = a squeezer's first answer to exactly one raise over its squeeze (the pair lv_sqopp = raise, then lv_own2_vs_rr, same hand and bot).
  SQ_CALLER_FOLD0  fold share of lv_caller_vs_rr, regimes pooled.
  SQ_R             total of the Beta prior over players' squeeze shares: Kleinman's moment estimate over the bots with 3 or more squeeze opportunities, the estimator and the member rule of
                   tools/oppmodel/fit_types.moment_c. Read by ev_rr4_sq=v2m only (v2 uses the engine's weight for a frequency, ev_rr4.R_PRIOR_C).
Also printed: the prequential log-loss of the next squeeze (before each opportunity of a bot in a match, p = (squeezes + SQ_X0 * R) / (opportunities + R) from its earlier ones) for a few R."""
import json, math, os, sys
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *   # noqa
from s9.obs import FOLD, CALL, RAISE

KEYS = ("lv_sqopp", "lv_caller_vs_rr")
MIN_TOTAL = 20


def kleinman(members, pbar):
    """Total of the Beta prior from (successes, trials) per member; as fit_types.moment_c for one binary outcome."""
    mem = [(x, t) for x, t in members if t >= 3]
    km = len(mem)
    N = float(sum(t for _, t in mem))
    n0 = (N - sum(t * t for _, t in mem) / N) / (km - 1)
    msb = sum(t * (x / float(t) - pbar) ** 2 for x, t in mem) / (km - 1)
    msw = sum(t * (x / float(t)) * (1 - x / float(t)) for x, t in mem) / max(N - km, 1)
    rho = (msb - msw) / (msb + (n0 - 1) * msw)
    return (1 - rho) / rho, km


def by_bot(matches, per_match):
    """[(squeezes in order, as 0/1)] per bot (per_match: per bot and match)."""
    by = defaultdict(list)
    for mi, m in enumerate(matches):
        for h in m["hands"]:
            for b, base, o, _hu, _reg in observe_hand(h, raw=True):
                if base == "lv_sqopp":
                    by[(b, mi) if per_match else b].append(1 if o == RAISE else 0)
    return list(by.values())


def logloss(seqs, x0, R):
    ll = n = 0
    for s in seqs:
        k = 0
        for i, y in enumerate(s):
            p = x0 if R is None else (k + x0 * R) / (i + R)
            ll -= math.log(p if y else 1 - p)
            n += 1
            k += y
    return ll / n


def tally(matches):
    cnt = defaultdict(lambda: [0, 0, 0])
    ans = [0, 0]                                   # squeezers' answers to one raise over the squeeze: [folds, answers]
    hands = 0
    for m in matches:
        for h in m["hands"]:
            hands += 1
            squeezed = set()
            for b, base, o, _hu, reg in observe_hand(h, raw=True):
                if base in KEYS:
                    cnt[base + "|" + reg][o] += 1
                if base == "lv_sqopp" and o == RAISE:
                    squeezed.add(b)
                elif base == "lv_own2_vs_rr" and b in squeezed:
                    ans[1] += 1
                    ans[0] += o == FOLD
                    squeezed.discard(b)
    return cnt, ans, hands


def pooled(cnt, base):
    v = [sum(c[i] for k, c in cnt.items() if k.startswith(base + "|")) for i in range(3)]
    return v


def main():
    fit, _test = split_real(load_real())
    spec = json.load(open(os.path.join(S2, "s9data", "types_v0.json")))
    assert sorted(m["match_id"] for m in fit) == sorted(spec["split"]["fit"]), "not the split the types file was fitted on"
    cnt, ans, hands = tally(fit)
    sq, cl = pooled(cnt, "lv_sqopp"), pooled(cnt, "lv_caller_vs_rr")
    x0 = sq[2] / float(sum(sq))
    cont = (ans[1] - ans[0]) / float(ans[1])
    c0 = x0 * cont
    cf0 = cl[0] / float(sum(cl))
    pop = {k: [(c + 0.5) / (sum(v) + 1.5) for c in v] for k, v in sorted(cnt.items()) if sum(v) >= MIN_TOTAL}
    bots = by_bot(fit, False)
    r_meas, r_members = kleinman([(sum(q), len(q)) for q in bots], x0)
    lines = ['"""Population figures of the squeezed-pot rule (ev_rr4_sq=v2). GENERATED by tools/oppmodel/make_sq_pop.py (real FIT matches, %d hands; see that file).' % hands,
             'SQ_POP: key -> [fold, call, raise] share over every bot; observations behind it in the comment."""', "SQ_POP = {"]
    for k in sorted(pop):
        lines.append("    %r: [%.4f, %.4f, %.4f],        # n = %d" % (k, pop[k][0], pop[k][1], pop[k][2], sum(cnt[k])))
    lines.append("}")
    lines.append("SQ_X0 = %.4f              # %d squeezes at %d squeeze opportunities" % (x0, sq[2], sum(sq)))
    lines.append("SQ_C0 = %.4f              # SQ_X0 x %d continues of %d answers to one raise over the squeeze (%.3f)" % (c0, ans[1] - ans[0], ans[1], cont))
    lines.append("SQ_CALLER_FOLD0 = %.4f    # %d folds of %d answers of a caller of the first raise to raises over its call" % (cf0, cl[0], sum(cl)))
    lines.append("SQ_R = %.1f                 # total of the Beta prior over players' squeeze shares (Kleinman moment estimate, %d bots with 3 or more opportunities)" % (r_meas, r_members))
    open(os.path.join(S2, "s9", "sq_pop.py"), "w").write("\n".join(lines) + "\n")
    print("real FIT matches", len(fit), "hands", hands)
    for k in sorted(cnt):
        v = cnt[k]
        print("%-22s n %5d  fold %.3f call %.3f raise %.3f %s" % (k, sum(v), v[0] / float(sum(v)), v[1] / float(sum(v)), v[2] / float(sum(v)), "" if k in pop else "(dropped, under %d)" % MIN_TOTAL))
    se = (cont * (1 - cont) / ans[1]) ** 0.5
    print("SQ_X0 %.4f (%d / %d)   continue share %.3f (%d / %d, binomial SE %.3f)   SQ_C0 %.4f   one SE either way: %.4f to %.4f" % (
        x0, sq[2], sum(sq), cont, ans[1] - ans[0], ans[1], se, c0, x0 * max(0.0, cont - se), x0 * (cont + se)))
    print("SQ_CALLER_FOLD0 %.4f (%d / %d)" % (cf0, cl[0], sum(cl)))
    print("start of a squeezer at the population share: 1 - C0 / X0 = %.3f   (with rung three's C0 0.0121 it would be %.3f)" % (1 - c0 / x0, 1 - 0.0121 / x0))
    print("SQ_R %.1f (%d bots with 3 or more opportunities; with 20 or more: %.1f)" % (r_meas, r_members, kleinman([(sum(q), len(q)) for q in bots if len(q) >= 20], x0)[0]))
    seqs = by_bot(fit, True)
    print("prequential log-loss of the next squeeze, %d bot-matches:" % len(seqs), "  ".join("R %s: %.5f" % (R, logloss(seqs, x0, R)) for R in (2, 5, 10, 20, 30, 50, 100, None)), "(None = the population share for everybody)")
    for lab, ms in (("house fit tables (comparison only)", load_jsonl("fit")), ("reference tables (comparison only)", load_jsonl("ref"))):
        c2, a2, h2 = tally(ms)
        s2, l2 = pooled(c2, "lv_sqopp"), pooled(c2, "lv_caller_vs_rr")
        print("%s: hands %d  squeeze share %.4f (%d / %d)  squeezers' answers %d folds of %d  callers %d folds of %d" % (lab, h2, s2[2] / float(max(1, sum(s2))), s2[2], sum(s2), a2[0], a2[1], l2[0], sum(l2)))


main()
