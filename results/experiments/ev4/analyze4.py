"""Bars C2 to C5 of the formula corrections and the bars of the squeezed-pot rule v2, from the arms in results/experiments/ev4/runs/. From season2-handoff/:
  .venv/bin/python results/experiments/ev4/analyze4.py            # prints the tables; writes results/experiments/ev4/ev4_table.txt and ev4_summary.json
Paired as results/experiments/ev3/lib3.py: hero chips A minus B per (table, seed, rotation) on the same decks, cluster = (table, seed) mean over its rotations, 10,000 bootstrap draws over
clusters (seed 7), chips per hand = BB/100. A pair is dropped when either match had a seat time-out or error (after the runner's re-runs); the count is printed. Arms not yet run print "pending"."""
import json, statistics, sys
from collections import defaultdict
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S2 / "results/experiments/ev3"))
import lib3                                                   # noqa: E402
lib3.R = S2 / "results/experiments/ev4/runs"
from lib3 import boot, key, alive, ci, H                      # noqa: E402

GHOST = lib3.UNITS["ghost4"]
HOUSE = lib3.UNITS["house5ref"] - {"reference_bots"}
REF = {"reference_bots"}
SHIFT = lib3.SHIFTS
MIR = ["develop_mirror_ev3g_debug", "develop_mirror_atlas_reraise", "develop_mirror_defender_call", "develop_mirror_defender_raise", "develop_mirror_sticky_reraiser"]
STEAL2 = ["develop_mirror_ev2g", "develop_mirror_atlas_reraise"]
OUT, SUM = [], {}


def say(*a):
    line = " ".join(str(x) for x in a)
    print(line)
    OUT.append(line)


def is_bad(r):
    return r.get("status") != "ok" or any(v for v in (r.get("bot_errors") or {}).values())


_CACHE = {}


def arm(*names):
    out = []
    for n in names:
        if n not in _CACHE:
            _CACHE[n] = lib3.load(n)
        if _CACHE[n] is None:
            return None
        out += _CACHE[n]
    return out


def expected(tables):
    return sum(10 if t.startswith("develop_shift") else 20 for t in tables)


def paired(A, B, tables, who_a="hero", who_b="hero", expect=None):
    """[mean, lo, hi, clusters, pairs dropped, complete clusters, expected clusters] of A - B over the tables; None when an arm is missing or has no pair yet."""
    if A is None or B is None:
        return None
    bb = {key(r): r for r in B if key(r)[0] in tables}
    d, dropped = defaultdict(list), 0
    for r in A:
        k = key(r)
        if k[0] not in tables or k not in bb:
            continue
        if is_bad(r) or is_bad(bb[k]):
            dropped += 1
            continue
        d[(k[0], k[1])].append(r["chip_delta"][who_a] - bb[k]["chip_delta"][who_b])
    d = {k: v for k, v in d.items() if len(v) + dropped >= 6 and v}
    if not d:
        return None
    full = sum(1 for v in d.values() if len(v) == 6)
    m = boot([sum(v) / (len(v) * H) for v in d.values()])
    return m + [len(d), dropped, full, expected(tables) if expect is None else expect]


def done(t):
    """the estimate rests on every cluster of the test, each with its six rotations (less dropped pairs)"""
    return t is not None and t[3] == t[6] and (t[5] == t[3] or t[4] > 0)


def fmt(t):
    if t is None:
        return "pending"
    s = ci(t[:3]) + " (%d clusters" % t[3]
    if t[4]:
        s += ", %d pairs dropped" % t[4]
    if t[5] != t[3]:
        s += ", %d complete" % t[5]
    if t[3] != t[6]:
        s += ", ARM NOT FINISHED: %d expected" % t[6]
    return s + ")"


def counts(recs, tables, names, who="hero"):
    c = defaultdict(int)
    hands = 0
    for r in recs or []:
        if r["spec"]["tag"]["table"] not in tables:
            continue
        hands += sum(alive(r, who)) if who in r["per_hand_net"] else 0
        cc = ((r.get("dbg") or {}).get(who) or {}).get("counts") or {}
        for k in names:
            c[k] += cc.get(k, 0)
    return dict(c), hands


def copies_counts(recs, names):
    """counters summed over every debug copy at the table that is not the hero, and those copies' hands."""
    c, hands = defaultdict(int), 0
    for r in recs or []:
        for b, v in (r.get("dbg") or {}).items():
            if b == "hero":
                continue
            hands += sum(alive(r, b))
            for k in names:
                c[k] += (v.get("counts") or {}).get(k, 0)
    return dict(c), hands


def steal_rate(recs, tables, lo=300, hi=400):
    if recs is None:
        return None
    rate, n, hh = lib3.band_rate(recs, "steal", lo, hi, tables)
    return rate, n, hh


def verdict(ok):
    return "pending" if ok is None else ("PASS" if ok else "FAIL")


def main():
    k3 = {"shift": arm("k_ev3g_shift"), "ghost": arm("k_ev3g_ghost"), "house": arm("k_ev3g_house"), "mir": arm("k_ev3g_mir")}
    # ---------------------------------------------------------------- the runs
    n_ex = 0
    ex = S2 / "results/experiments/ev4/excluded.jsonl"
    if ex.exists():
        n_ex = sum(1 for _ in open(ex))
    left = sum(1 for n, v in _CACHE.items() if v for r in v if is_bad(r))
    say("matches excluded for a seat time-out or error and re-run: %d (results/experiments/ev4/excluded.jsonl); still bad after the re-runs: %d" % (n_ex, left))
    SUM["excluded_and_rerun"], SUM["still_bad"] = n_ex, left

    # ---------------------------------------------------------------- C2
    say("\nC2  shifted ghost tables, seeds 701-710, build minus ev3g, BB/100 [95%]   (bar: step 1 at least +3 with the interval above zero)")
    c2 = {}
    for b in ("ev4", "ev4p"):
        A = arm("k_%s_shift" % b)
        row = {s: paired(A, k3["shift"], SHIFT["shift%d" % s]) for s in (1, 2, 3)}
        row[0] = paired(arm("k_%s_ghost" % b), k3["ghost"], GHOST)
        c2[b] = row
        say("  %-5s step 0 (ghost tables, seeds 701-720) %s | step 1 %s | step 2 %s | step 3 %s" % (b, fmt(row[0]), fmt(row[1]), fmt(row[2]), fmt(row[3])))
        ok = None if not done(row[1]) else (row[1][0] >= 3.0 and row[1][1] > 0.0)
        say("        C2 %s" % verdict(ok))
        SUM["C2_" + b] = {"steps": {str(s): row[s] for s in row}, "verdict": verdict(ok)}
    both = paired(arm("k_ev4p_shift"), arm("k_ev4_shift"), SHIFT["shift1"] | SHIFT["shift2"] | SHIFT["shift3"])
    say("  ev4p minus ev4, shifted tables pooled: %s" % fmt(both))
    # the choice between the two builds (results/experiments/ev4/choice_rule.txt): pooled over the shifted, ghost and reference tables
    P, Q = (arm("k_ev4p_shift") or []) + (arm("k_ev4p_ghost") or []) + (arm("k_ev4p_house") or []), (arm("k_ev4_shift") or []) + (arm("k_ev4_ghost") or []) + (arm("k_ev4_house") or [])
    ch = paired(P, Q, SHIFT["shift1"] | SHIFT["shift2"] | SHIFT["shift3"] | GHOST | REF) if P and Q else None
    say("  choice statistic, ev4p minus ev4 over the shifted, ghost and reference tables: %s -> candidate %s" % (
        fmt(ch), "pending" if not done(ch) else ("ev4p" if ch[0] > 0 else "ev4")))
    say("        by family: ghost %s | reference %s" % (fmt(paired(P, Q, GHOST) if P and Q else None), fmt(paired(P, Q, REF) if P and Q else None)))
    SUM["choice"] = ch

    # ---------------------------------------------------------------- C3
    say("\nC3  no harm, build minus ev3g, seeds 701-720   (bars: ghost pooled, house + reference pooled, each mirror table not below -2; reference alone not below -4)")
    for b in ("ev4", "ev4p"):
        g = paired(arm("k_%s_ghost" % b), k3["ghost"], GHOST)
        hr = paired(arm("k_%s_house" % b), k3["house"], HOUSE | REF)
        ho = paired(arm("k_%s_house" % b), k3["house"], HOUSE)
        rf = paired(arm("k_%s_house" % b), k3["house"], REF)
        say("  %-5s ghost pooled %s | house + reference %s | house alone %s | reference alone %s" % (b, fmt(g), fmt(hr), fmt(ho), fmt(rf)))
        mir = {t: paired(arm("k_%s_mir" % b), k3["mir"], {t}) for t in MIR}
        for t in MIR:
            say("        %-34s %s" % (t.replace("develop_mirror_", "mirror "), fmt(mir[t])))
        parts = [(g, -2.0), (hr, -2.0), (rf, -4.0)] + [(mir[t], -2.0) for t in MIR]
        ok = None if any(not done(p) for p, _ in parts) else all(p[0] >= bar for p, bar in parts)
        fails = [i for i, (p, bar) in enumerate(parts) if p is not None and p[0] < bar]
        say("        C3 %s%s" % (verdict(ok), (" (already below a bar: %s)" % fails) if fails and ok is None else ""))
        SUM["C3_" + b] = {"ghost": g, "house_ref": hr, "house": ho, "reference": rf, "mirrors": mir, "verdict": verdict(ok)}

    # the final pick (results/experiments/ev4/choice_rule.txt): pooled over every cluster of C2 (steps 0 to 3) and C3
    ALL = SHIFT["shift1"] | SHIFT["shift2"] | SHIFT["shift3"] | GHOST | HOUSE | REF | set(MIR)
    ctrl = [r for v in k3.values() for r in (v or [])]
    full = {}
    for b in ("ev4", "ev4p"):
        full[b] = [r for n in ("shift", "ghost", "house", "mir") for r in (arm("k_%s_%s" % (b, n)) or [])]
        pa = paired(full[b], ctrl, ALL)
        say("  %-5s pooled over every cluster of C2 and C3: %s" % (b, fmt(pa)))
        SUM["pooled_" + b] = pa
    pd = paired(full["ev4p"], full["ev4"], ALL)
    say("  ev4p minus ev4 over the same clusters: %s; mirror tables alone %s; house alone %s" % (fmt(pd), fmt(paired(full["ev4p"], full["ev4"], set(MIR))), fmt(paired(full["ev4p"], full["ev4"], HOUSE))))
    SUM["pooled_ev4p_minus_ev4"] = pd

    # ---------------------------------------------------------------- C4
    say("\nC4  steals per 100 hands in hands 301-400 at the two mirror tables of finding 3   (bars: ev4b at most half of ev3g's; ev4b minus ev3g not below -1)")
    A = arm("k_ev4b_steal")
    c4ok = []
    for t in STEAL2:
        s3, s4 = steal_rate(k3["mir"], {t}), steal_rate(A, {t})
        d = paired(A, k3["mir"], {t})
        if s3 is None or s4 is None or not done(d):
            say("  %-34s pending" % t.replace("develop_mirror_", "mirror "))
            c4ok.append(None)
            continue
        ok = s4[0] <= 0.5 * s3[0] and d[0] >= -1.0
        c4ok.append(ok)
        say("  %-34s ev3g %.2f (%d steals) | ev4b %.2f (%d steals) | ratio %.2f | ev4b minus ev3g %s | %s" % (
            t.replace("develop_mirror_", "mirror "), s3[0], s3[1], s4[0], s4[1], s4[0] / s3[0] if s3[0] else float("nan"), fmt(d), verdict(ok)))
        SUM["C4_" + t] = {"ev3g": s3, "ev4b": s4, "diff": d, "verdict": verdict(ok)}
        for lo, hi in lib3.BAND:
            b3, b4 = steal_rate(k3["mir"], {t}, lo, hi), steal_rate(A, {t}, lo, hi)
            say("        hands %3d-%3d: ev3g %.2f, ev4b %.2f" % (lo + 1, hi, b3[0], b4[0]))
    say("  C4 %s" % verdict(None if any(x is None for x in c4ok) else all(c4ok)))

    # ---------------------------------------------------------------- C5
    say("\nC5  counters of the corrected rules, hero, per 100 hero hands (count)   and each correction alone")
    names = ["ev.v13", "ev.v13.newfire", "ev.v13.newhold", "ev.lv", "ev.pool", "ev.pool.obs", "evs.v3", "evs.v3.newfire", "evs.v3.newhold", "evs.v3.split", "ev4.c", "ev4.c.allin", "ev4.c.capped",
             "ev4.c.newfire", "ev4.c.newhold", "ev.fired", "evs.fired", "ev4.fired"]
    need = {"ev4": ["ev.v13", "ev.lv", "evs.v3", "evs.v3.split", "ev4.c"], "ev4p": ["ev.v13", "ev.lv", "ev.pool", "evs.v3", "evs.v3.split", "ev4.c"]}
    fams = [("shifted", "shift", SHIFT["shift1"] | SHIFT["shift2"] | SHIFT["shift3"]), ("ghost", "ghost", GHOST), ("house", "house", HOUSE), ("reference", "house", REF), ("mirrors", "mir", set(MIR))]
    for b in ("ev4", "ev4p"):
        allok = True
        for lab, suffix, tabs in fams:
            recs = arm("k_%s_%s" % (b, suffix))
            if recs is None:
                say("  %-5s %-9s pending" % (b, lab))
                allok = None if allok is not False else False
                continue
            c, hh = counts(recs, tabs, names)
            zero = [k for k in need[b] if not c.get(k)]
            if zero:
                allok = False
            say("  %-5s %-9s %s%s" % (b, lab, "  ".join("%s %.2f (%d)" % (k.replace("ev.", "rr.").replace("evs.", "st.").replace("ev4.", "r4."), 100.0 * c[k] / hh, c[k]) for k in names if c.get(k)),
                                     ("   ZERO: %s" % zero) if zero else ""))
            SUM.setdefault("C5_" + b, {})[lab] = {"counts": c, "hands": hh, "zero": zero}
        say("        C5 counters %s" % verdict(allok))
    say("  each correction alone, minus ev3g (house and ghost tables seeds 701-710, reference table seeds 701-720):")
    for b, what in (("ev4a", "ev_reraise=v13"), ("ev4b", "ev_steal=v3"), ("ev4c", "ev_rr4=min:ind:c")):
        A, AR = arm("a_" + b), arm("ar_" + b)                   # house and ghost tables on seeds 701-710 (half the seeds, to fit the machine), the reference table on 701-720
        ho, rf, g = paired(A, k3["house"], HOUSE, expect=50), paired(AR, k3["house"], REF), paired(A, k3["ghost"], GHOST, expect=40)
        say("  %-5s %-18s house %s | reference %s | ghost %s" % (b, what, fmt(ho), fmt(rf), fmt(g)))
        SUM["attr_" + b] = {"house": ho, "reference": rf, "ghost": g}

    # ---------------------------------------------------------------- the squeezed-pot rule v2
    say("\nSqueezed-pot rule (ev_rr4_sq): ev5a2 = v2 (the engine's weight), ev5a2m = v2m (the measured prior total); seeds 701-720, shifted tables 701-710")
    sqn = ["ev4sq.trig", "ev4sq.v2", "ev4sq.fired", "ev4sq.held_rule", "ev4sq.v2.held_x", "ev4sq.no_model"]
    v1 = arm("q_ev5a_ghost")
    v1c = counts(v1, GHOST, sqn) if v1 is not None else None
    if v1c is None:                                             # stored arm of the earlier test, same tables, seeds 101-120 (its own directory)
        lib3.R = S2 / "results/experiments/ev3/runs"
        old = lib3.load("d_ev5a")
        lib3.R = S2 / "results/experiments/ev4/runs"
        v1c = counts(old, GHOST, sqn) if old is not None else None
        v1lab = "ev5a, stored arm d_ev5a, seeds 101-120"
    else:
        v1lab = "ev5a, seeds 701-720"
    for b in ("ev5a2", "ev5a2m"):
        base_t, sq_t = "develop_mirror_%s_debug" % b, "develop_mirror_ev3g_debug"
        h_new = paired(arm("h_sq_" + b), arm("h_base_" + b), {base_t})
        h_ref = paired(arm("h_sq_ev3g"), arm("h_base_ev3g"), {sq_t})
        ok1 = None if not done(h_new) else h_new[0] <= 10.0
        say("  %-6s H1 crude squeezer minus base hero: against five ev3g %s -> against five %s %s   (bar: at most +10)  %s" % (b, fmt(h_ref), b, fmt(h_new), verdict(ok1)))
        cc, ch = copies_counts(arm("h_sq_" + b), sqn)
        if ch:
            say("         the five copies against the crude squeezer, per 100 of their hands: %s" % "  ".join("%s %.2f (%d)" % (k, 100.0 * cc[k] / ch, cc[k]) for k in sqn if cc.get(k)))
        g = paired(arm("q_%s_ghost" % b), k3["ghost"], GHOST)
        hr = paired(arm("q_%s_house" % b), k3["house"], HOUSE | REF)
        sh = paired(arm("q_%s_shift" % b), k3["shift"], SHIFT["shift1"] | SHIFT["shift2"] | SHIFT["shift3"])
        say("         minus ev3g: ghost pooled %s | house + reference %s | shifted pooled %s   (bars: none below -2)" % (fmt(g), fmt(hr), fmt(sh)))
        ok2 = None if any(not done(x) for x in (g, hr, sh)) else all(x[0] >= -2.0 for x in (g, hr, sh))
        say("         no harm %s" % verdict(ok2))
        new = arm("q_%s_ghost" % b)
        ok3 = None
        if new is not None and v1c is not None:
            c, hh = counts(new, GHOST, sqn)
            r_new, r_old = 100.0 * c.get("ev4sq.fired", 0) / hh, 100.0 * v1c[0].get("ev4sq.fired", 0) / v1c[1]
            ok3 = r_new <= 0.25 * r_old
            say("         ghost tables, hero fires per 100 hands: %s %.3f (%d of %d triggers; %d held because x <= C0) | v1 (%s) %.3f (%d of %d triggers) | ratio %.2f   (bar: at most 0.25)  %s" % (
                b, r_new, c.get("ev4sq.fired", 0), c.get("ev4sq.trig", 0), c.get("ev4sq.v2.held_x", 0), v1lab, r_old, v1c[0].get("ev4sq.fired", 0), v1c[0].get("ev4sq.trig", 0),
                r_new / r_old if r_old else float("nan"), verdict(ok3)))
        else:
            say("         ghost tables, fires: pending")
        for lab, a_name, tabs in (("house", "q_%s_house" % b, HOUSE), ("reference", "q_%s_house" % b, REF), ("shifted", "q_%s_shift" % b, SHIFT["shift1"] | SHIFT["shift2"] | SHIFT["shift3"])):
            recs = arm(a_name)
            if recs is not None:
                c, hh = counts(recs, tabs, sqn)
                say("         %-9s hero per 100 hands: %s" % (lab, "  ".join("%s %.3f (%d)" % (k, 100.0 * c[k] / hh, c[k]) for k in sqn if c.get(k)) or "no trigger"))
        SUM["sq_" + b] = {"H1_ref": h_ref, "H1": h_new, "ghost": g, "house_ref": hr, "shift": sh, "verdicts": [verdict(ok1), verdict(ok2), verdict(ok3)]}

    (S2 / "results/experiments/ev4/ev4_table.txt").write_text("\n".join(OUT) + "\n")
    (S2 / "results/experiments/ev4/ev4_summary.json").write_text(json.dumps(SUM, indent=1, default=str))


main()
