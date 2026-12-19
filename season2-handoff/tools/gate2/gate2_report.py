"""Gate 2 analysis.  python -m tools.gate2.gate2_report BUILD_NAME [--plumbing]   ->  results/gate2/<name>/report.md and report.json  (plumbing: results/gate2/plumbing/)
One row per bar: result, interval, PASS / FAIL / PENDING.  Statistic: paired (same match id and seed, same six rotations), BB/100 = hero chips / hands (BB = 100 chips), unit of resampling = seed
(mean over rotations and tables), 95% percentile bootstrap, 4,000 resamples, RNG seed 20261216; overall = equal-weight mean of families, seeds resampled within each family.
G2-3, G2-4 (first part), G2-7 are read from the records/notes named in the row (nothing re-run).  Self-test: a run paired with itself must give exactly 0.0."""
import argparse, ast, json, random, re, statistics, subprocess, sys
from pathlib import Path
S2 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(S2))
from tools.gate2 import lib                                                  # noqa: E402

RUNS = S2 / "results/runs"
REF = lib.REF.name
SEED = 20261216


def load(rid):
    out = {}
    for suffix in ("", "_fmt"):
        p = RUNS / (rid + suffix) / "matches.jsonl"
        if not p.exists():
            continue
        for l in p.read_text().splitlines():
            r = json.loads(l)
            if r.get("status") != "ok" or any((r.get("bot_errors") or {}).values()):
                continue          # a match with an error or time-out is excluded (the driver re-runs it once)
            t = r["spec"]["tag"]
            out[(t.get("scenario"), t["seed"], t["rot"])] = r
    return out


def val(r):
    return r["chip_delta"]["hero"] / r["spec"]["hands"]


def boot(v, B=4000):
    v = list(v)
    if not v:
        return float("nan"), float("nan"), float("nan")
    m = statistics.fmean(v)
    if len(v) < 2:
        return m, float("nan"), float("nan")
    rng = random.Random(SEED)
    n = len(v)
    ms = sorted(statistics.fmean(v[rng.randrange(n)] for _ in range(n)) for _ in range(B))
    return m, ms[int(0.025 * B)], ms[int(0.975 * B) - 1]


def boot_overall(fams, B=4000):
    """fams: name -> list of seed values.  Overall = mean of family means; seeds resampled within each family."""
    fams = {k: v for k, v in fams.items() if v}
    if not fams:
        return float("nan"), float("nan"), float("nan")
    rng = random.Random(SEED)
    pt = statistics.fmean(statistics.fmean(v) for v in fams.values())
    ms = []
    for _ in range(B):
        ms.append(statistics.fmean(statistics.fmean(v[rng.randrange(len(v))] for _ in range(len(v))) for v in fams.values()))
    ms.sort()
    return pt, ms[int(0.025 * B)], ms[int(0.975 * B) - 1]


def paired(rc, rr, seats=6):
    """-> {scenario: {seed: mean over rotations of (cand - ref)}} for seeds whose rotations are all present in both arms; plus counts."""
    by = {}
    for (scn, seed, rot), r in rc.items():
        if (scn, seed, rot) in rr:
            by.setdefault(scn, {}).setdefault(seed, {})[rot] = val(r) - val(rr[(scn, seed, rot)])
    out = {}
    for scn, d in by.items():
        seats_n = {"S8": 8, "S10": 10}.get(scn.split("/")[0], 6)
        full = {s: statistics.fmean(x.values()) for s, x in d.items() if len(x) == seats_n}
        out[scn] = full
    return out


def fam_series(pairs):
    """equal-weight mean over scenarios, per seed present in every scenario"""
    if not pairs:
        return []
    seeds = set.intersection(*[set(d) for d in pairs.values()])
    return [statistics.fmean(d[s] for d in pairs.values()) for s in sorted(seeds)]


def f(t):
    return "%+.1f [%+.1f, %+.1f]" % t


def bust(recs):
    v = [r for r in recs.values()]
    return statistics.fmean(1.0 if (r.get("final_stacks") or {}).get("hero", 1) == 0 else 0.0 for r in v) if v else float("nan")


def errs(recs):
    n = len(recs)
    he = sum(1 for r in recs.values() if (r.get("bot_errors") or {}).get("hero"))
    oe = sum(1 for r in recs.values() if any(v for b, v in (r.get("bot_errors") or {}).items() if b != "hero"))
    return n, he, oe


def want(mode, unit):
    return {"g21h": 7 * 40 * 6, "g21g": 4 * 24 * 6, "g21c": 3 * 24 * 6, "g22": 48 * 6, "g22x": 48 * 6}.get(unit)


# --- bars --------------------------------------------------------------------------------------------------------------------------------------------------
def g21(name, pre=None, mode="real"):
    pre = pre or lib.PRE
    rows, fams, sc_rows, errl = [], {}, [], []
    for unit, fam in lib.FAMILY.items():
        rc, rr = load("%s_%s_%s" % (pre, name, unit)), load(("%s_%%s_%%s" % lib.PRE_REF if pre == lib.PRE else "g2p_ref_%s_%s") % (REF, unit))
        P = paired(rc, rr)
        ser = fam_series(P)
        exp = want(mode, unit)
        fams[fam] = ser
        for scn, d in sorted(P.items()):
            sc_rows.append((fam, scn, boot(d.values()), len(d)))
        errl.append((fam, errs(rc), errs(rr), exp))
    ov = boot_overall(fams)
    return ov, {k: boot(v) for k, v in fams.items()}, sc_rows, errl


def g22_stats(name, pre=None):
    pre = pre or lib.PRE
    out = {}
    for unit in ("g22", "g22x"):
        rc, rr = load("%s_%s_%s" % (pre, name, unit)), load(("%s_%%s_%%s" % lib.PRE_REF if pre == lib.PRE else "g2p_ref_%s_%s") % (REF, unit))
        out[unit] = (rc, rr, paired(rc, rr))
    rc = {**out["g22"][0], **out["g22x"][0]}
    rr = {**out["g22"][1], **out["g22x"][1]}
    P = {}
    for u in ("g22", "g22x"):
        for scn, d in out[u][2].items():
            P.setdefault(scn, {}).update(d)
    return rc, rr, P, len(out["g22"][2].get("forecast_val_v1", {})), len(out["g22x"][2].get("forecast_val_v1", {}))


def g22_needs_extension(name):
    """Fixed rule: after 48 seeds, extend once iff the bar is not passed and the interval's upper end is at least +5 (the bar cannot be ruled out)."""
    rc, rr, P, n1, n2 = g22_stats(name)
    if n1 < 48 or n2 > 0:
        return False
    m, lo, hi = boot(fam_series(P))
    passed = m >= 5 and lo > 0 and bust(rc) <= bust(rr)
    return (not passed) and hi >= 5


def flags_of(folder):
    t = (Path(folder) / "bot.py").read_text()
    m = re.search(r"^FLAGS\s*=\s*(\{.*?\})\s*#", t, re.S | re.M) or re.search(r"FLAGS\s*=\s*(\{[^}]*\})", t)
    return ast.literal_eval(m.group(1))


DETAIL = {"eq_cal": "eqc.changed", "ev_def3": "def3.fired", "ev_hold": "hold.fired", "ev_steal": "evs.fired", "ev_reraise": "ev.fired", "ev_rr4": "ev4.fired", "ev_rr4_sq": "ev4sq.fired"}


def counters(name):
    new = {k: v for k, v in flags_of(lib.FROZEN / name).items() if flags_of(lib.REF).get(k) != v}
    tot, n = {}, 0
    per_unit = {}
    for unit in ("g21c", "g22"):
        rc = load("%s_%s_%s" % (lib.PRE, name, unit))
        u = {}
        for r in rc.values():
            c = (((r.get("dbg") or {}).get("hero") or {}).get("counts")) or {}
            for k, v in c.items():
                if isinstance(v, (int, float)):
                    u[k] = u.get(k, 0) + v
        per_unit[unit] = (u, len(rc))
        for k, v in u.items():
            tot[k] = tot.get(k, 0) + v
        n += len(rc)
    rows = []
    lv = [None]
    for k, v in sorted(new.items()):
        if k in ("guard_can_raise", "stack_from_game"):
            continue
        if k == "ev_lvkeys":
            rp = S2 / "results/gate2" / name / "lvkeys_replay.json"      # ruling 2: stored decisions that differ, candidate vs the same flags with ev_lvkeys off; bar: more than zero
            dif = json.loads(rp.read_text()).get("differ") if rp.exists() else None
            rows.append((k, v, None, None, "no counter; identity-replay differing decisions: %s (bar: > 0)" % ("not supplied (results/gate2/%s/lvkeys_replay.json, {\"differ\": n})" % name if dif is None else dif)))
            lv[0] = dif
            continue
        a = tot.get(k, 0) / n if n else float("nan")
        d = DETAIL.get(k)
        rows.append((k, v, a, (tot.get(d, 0) / n if (d and n) else None), d))
    counters.lv = lv[0]
    return rows, n, per_unit


def external_g23(name):
    out = []
    for scn, label in (("develop_strong", "tough table"), ("develop_field", "soft field")):
        rc, rr = load("rc2_%s_dbg_%s" % (name, scn)), load("rc2_%s_dbg_%s" % (REF, scn))
        P = paired(rc, rr)
        d = P.get(scn, {})
        out.append((label, scn, boot(d.values()), len(d)))
    return out


def external_g24a(name):
    t = (S2 / "docs/season2/notes/mirror-x01.md").read_text()
    sec = t.split("## 5.", 1)[1] if "## 5." in t else ""
    for l in sec.splitlines():
        c = [x.strip() for x in l.split("|")]
        if len(c) > 6 and c[1] == name:
            m = re.match(r"([+-]?[\d.]+) ± ([\d.]+)", c[5])
            if m:
                return float(m.group(1)), float(m.group(2)), l
    return None


def external_g27(name):
    p = subprocess.run([sys.executable, str(S2 / "results/experiments/fmt2/endgame_wide.py"), name, REF], cwd=str(S2), capture_output=True, text=True)
    m = re.search(r"ALL \((\d+) opp\)\s+diff ([+-][\d.]+) \[([+-]\d+),([+-]\d+)\]\s+busts \[(\d+),(\d+)\]", p.stdout)
    if not m:
        return None, (p.stderr or p.stdout)[-200:]
    return (int(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(4)), int(m.group(5)), int(m.group(6))), ""


def a2_g3_g4(name, L, bars):
    import importlib.util
    xp = S2 / "results/gate2" / name / "g23_external.json"
    if xp.exists():       # entered as reported by the coordinator (container operator's run), with its source
        x = json.loads(xp.read_text())
        L.append("\n## G2-3 Last season's real entries\n\nSource: " + x["source"])
        st, parts = [], []
        for label, k in (("tough table", "tough"), ("soft field", "soft")):
            e = x[k]
            L.append("- %s: %+.1f [%+.1f, %+.1f]; bust rate candidate %.3f vs reference %.3f; %d seeds; excluded after re-run %d" % (label, e["diff"], e["lo"], e["hi"], e["bust_cand"], e["bust_ref"], e["seeds"], e["excluded_after_rerun"]))
            st.append("PASS" if e["diff"] >= -3 else "FAIL")
            parts.append("%s %+.1f [%+.1f, %+.1f]" % (label, e["diff"], e["lo"], e["hi"]))
        bars["G2-3"] = ("PASS" if all(v == "PASS" for v in st) else "FAIL", "; ".join(parts) + " (coordinator-reported)")
    else:
        L.append("\n## G2-3 Last season's real entries\n\n- PENDING: run by the container operator on fresh seeds; to be filled by the coordinator.")
        bars["G2-3"] = ("PENDING", "container operator, fresh seeds")
    L.append("\n## G2-4 Mirror (second attempt)\n")
    sp = importlib.util.spec_from_file_location("x01_analyze", S2 / "results/experiments/mirror_x01/analyze.py")
    A = importlib.util.module_from_spec(sp); sp.loader.exec_module(A)
    d1, d0 = A.load("g2b_%s_h0" % name, "a"), A.load("g2b_%s_h0" % REF, "a")
    seeds = sorted(set(d1) & set(d0))
    if len(seeds) < 20:
        L.append("- sparring half: PENDING (%d of 20 seeds complete)" % len(seeds))
        p1 = None
        sp_txt = "PENDING"
    else:
        m1, h1 = A.ci([A.hero(d1[s]) for s in seeds]); m0, h0 = A.ci([A.hero(d0[s]) for s in seeds])
        pm, ph = A.ci([A.hero(d1[s]) - A.hero(d0[s]) for s in seeds])
        L.append("- sparring bot x01, table a, 20 fresh seeds 101-120, `PYTHONHASHSEED=0`, scripts `results/experiments/mirror_x01/mirror.py` (records `mirror_x01/records/g2b_*`; the operator's t-interval half-widths): against five %s %+.1f +- %.1f; against five %s %+.1f +- %.1f; paired difference %+.1f +- %.1f (bar: at least 30 lower and interval above zero); excluded attempts %d / %d" %
                 (name, m1, h1, REF, m0, h0, pm, ph, sum(d1[s]["excluded"] for s in seeds), sum(d0[s]["excluded"] for s in seeds)))
        p1 = (-pm >= 30) and (-pm - ph > 0)
        sp_txt = "sparring %+.1f vs %+.1f, diff %+.1f +- %.1f" % (m1, m0, pm, ph)
    base = load("%s_%s_g24b_base_flags_off" % (lib.PRE, name))
    own_b = boot(fam_series({"x": {s: statistics.fmean(val(base[(sc, s, r)]) for r in range(6)) for (sc, s, _) in base if all((sc, s, r) in base for r in range(6))}}))
    L.append("- control hero (base_flags_off) own level against five copies of %s_debug: %s over %d seeds" % (name, f(own_b), len(fam_series({"x": {s: 0 for (sc, s, _) in base if all((sc, s, r) in base for r in range(6))}}))))
    ok_h, parts, nmin = [], [], 99
    for h in lib.HABITS[1:]:
        rh = load("%s_%s_g24b_%s" % (lib.PRE, name, h))
        sd = {s: statistics.fmean(val(rh[(sc, s, r)]) for r in range(6)) for (sc, s, _) in rh if all((sc, s, r) in rh for r in range(6))}
        own = boot(sd.values())
        gain = boot(fam_series(paired(rh, base)))
        nmin = min(nmin, len(sd))
        L.append("- %s: OWN level %s (amended bar: point not above +5); original measure, gain over the control hero %s; %d seeds, hero errors/time-outs excluded and re-run, matches ok %d" % (h, f(own), f(gain), len(sd), len(rh)))
        ok_h.append(own[0] <= 5); parts.append("%s own %s (gain %s)" % (h, f(own), f(gain)))
    p2 = None if nmin < 20 else all(ok_h)
    L.append("- second sparring bot: reported, not a bar (not run here)")
    bars["G2-4"] = ("PENDING" if (p1 is None or p2 is None) else ("PASS" if (p1 and p2) else "FAIL"), sp_txt + "; " + "; ".join(parts))


EARN = {"eq_cal": "eqc.changed", "ev_reraise": "ev.fired", "ev_steal": "evs.fired"}
DEFN = ["hold.fired", "def3.fired", "ev4.fired", "ev4sq.fired"]


def a2_g6_g7(name, L, bars):
    # G2-6 amended
    L.append("\n## G2-6 Counters (amended bar, second attempt)\n")
    n, tot = 0, {}
    for unit in ("g21c", "g22"):
        for r in load("%s_%s_%s" % (lib.PRE, name, unit)).values():
            n += 1
            for k, v in ((((r.get("dbg") or {}).get("hero") or {}).get("counts")) or {}).items():
                if isinstance(v, (int, float)):
                    tot[k] = tot.get(k, 0) + v
    L.append("Earners, per match on the container units g21c + g22 (%d matches, hero debug counters):\n\n| module | counter | per match | bar >= 1 |\n|---|---|---|---|" % n)
    ok_e = []
    for k, c in EARN.items():
        v = tot.get(c, 0) / n if n else float("nan")
        L.append("| %s | %s | %.2f | %s |" % (k, c, v, "yes" if v >= 1 else "NO"))
        ok_e.append(v >= 1)
    rp = S2 / "results/gate2" / name / "lvkeys_replay.json"
    lv = json.loads(rp.read_text()).get("differ") if rp.exists() else None
    L.append("| ev_lvkeys | replay decisions that differ from the same flags with ev_lvkeys off | %s | %s |" % (lv, "yes" if (lv or 0) > 0 else ("PENDING" if lv is None else "NO")))
    tb = load("%s_%s_g24b_atlas_reraise" % (lib.PRE, name))
    dt, m_ = {}, len(tb)
    for r in tb.values():
        for b, dd in (r.get("dbg") or {}).items():
            if b == "hero":
                continue
            for k, v in ((dd or {}).get("counts") or {}).items():
                if isinstance(v, (int, float)):
                    dt[k] = dt.get(k, 0) + v
    L.append("\nDefences, detail counters per copy per match on the table of the hero that re-raises every open (atlas_reraise hero, five copies of %s_debug; %d matches):\n\n| counter | per copy per match | bar >= 1 |\n|---|---|---|" % (name, m_))
    ok_d = []
    for c in DEFN:
        v = dt.get(c, 0) / (5 * m_) if m_ else float("nan")
        L.append("| %s | %.2f | %s |" % (c, v, "yes" if v >= 1 else "NO"))
        ok_d.append(v >= 1)
    L.append("\n`reanchor=on` is a correctness fix with no counter (identical play in the standard format, see the plan addendum); the `ev_rr4` flag counter reads 0.00 by booking (s9/features.py:208, s9/ev_rr4.py:173), so the detail counter `ev4.fired` is read.")
    L.append("\nOriginal reading (first-attempt rule, flag counters per match on g21c + g22, for comparison):\n")
    rows, n0, _ = counters(name)
    L.append("| flag | value | flag counter per match | detail counter per match |\n|---|---|---|---|")
    for k, v, a_, d_, dn in rows:
        L.append("| %s | %s | %s | %s |" % (k, v, "n/a" if a_ is None else "%.2f" % a_, "n/a" if d_ is None else "%.2f" % d_))
    pend = n == 0 or lv is None or m_ == 0
    bars["G2-6"] = ("PENDING" if pend else ("PASS" if (all(ok_e) and lv > 0 and all(ok_d)) else "FAIL"),
                    "earners " + ", ".join("%s %.2f" % (c, tot.get(c, 0) / n if n else float("nan")) for c in EARN.values()) + "; lvkeys replay %s; defences " % lv +
                    ", ".join("%s %.2f" % (c, dt.get(c, 0) / (5 * m_) if m_ else float("nan")) for c in DEFN))
    # G2-7 fresh seeds
    L.append("\n## G2-7 Endgame (heads-up 300 BB, 24 opponents), RE-RUN on fresh seeds 811-820 with the endgame bench's functions (`tools/gate2/endgame_g2.py`); records `results/gate2/%s/endgame/matches.jsonl`\n" % name)
    jl = S2 / "results/gate2" / name / "endgame/matches.jsonl"
    ok = {}
    if jl.exists():
        for l in jl.read_text().splitlines():
            r = json.loads(l)
            if r.get("ok"):
                ok[r["key"]] = r
    sys.path.insert(0, str(S2 / "results/experiments/fmt2"))
    import endgame_run as E
    opps = list(E.FAMILY)
    ser, bc, br = [], 0, 0
    for s in range(811, 821):
        vals = []
        for o in opps:
            try:
                vals.append(statistics.fmean(ok["hu300|%s|o%d|s%d|%s" % (o, od, s, name)]["chip_delta"]["hero"] / 200.0 - ok["hu300|%s|o%d|s%d|ev3g" % (o, od, s)]["chip_delta"]["hero"] / 200.0 for od in range(2)))
            except KeyError:
                vals = None
                break
        if vals:
            ser.append(statistics.fmean(vals))
    for k, r in ok.items():
        if k.endswith("|" + name):
            bc += r["final_stacks"]["hero"] == 0
        elif k.endswith("|ev3g"):
            br += r["final_stacks"]["hero"] == 0
    t7 = boot(ser)
    ex = S2 / "results/gate2" / name / "endgame/excluded.jsonl"
    L.append("- %d opponents, %d of 10 seeds complete: difference %s BB/100 per nominal hand; busts candidate %d vs reference %d; matches ok %d of 960; excluded attempts %d" % (len(opps), len(ser), f(t7), bc, br, len(ok), len(ex.read_text().splitlines()) if ex.exists() else 0))
    bars["G2-7"] = ("PENDING (%d of 10 seeds)" % len(ser) if len(ser) < 10 else ("PASS" if t7[0] >= -3 else "FAIL"), f(t7))


# --- report ------------------------------------------------------------------------------------------------------------------------------------------------
def report(name):
    L, bars = [], {}
    L.append("# Gate 2 report: %s minus %s\n" % (name, REF))
    ov, fam, scs, errl = g21(name)
    n_ok = all(e[1][0] == e[3] for e in errl)
    rg = lambda u: "%d-%d" % (lib.seeds("real", u)[0], lib.seeds("real", u)[-1])
    L.append("## G2-1 Validate set (house, ghost, container), seeds %s / %s / %s, BB/100 candidate minus reference\n" % (rg("g21h"), rg("g21g"), rg("g21c")))
    L.append("| family | difference [95%] |\n|---|---|")
    for k, v in fam.items():
        L.append("| %s | %s |" % (k, f(v)))
    L.append("| **overall (equal weight)** | **%s** |\n" % f(ov))
    L.append("| family | scenario | difference [95%] | seeds |\n|---|---|---|---|")
    for fm, scn, t, n in scs:
        L.append("| %s | %s | %s | %d |" % (fm, scn, f(t), n))
    worst = min(scs, key=lambda x: x[2][0]) if scs else None
    L.append("\nWorst unit: %s" % ("%s %s %s" % (worst[0], worst[1], f(worst[2])) if worst else "n/a"))
    L.append("\n| family | cand matches ok / expected | hero errors | matches with an opponent error | ref matches ok |\n|---|---|---|---|---|")
    for fm, ec, er, exp in errl:
        L.append("| %s | %d / %s | %d | %d | %d |" % (fm, ec[0], exp, ec[1], ec[2], er[0]))
    if not n_ok:
        bars["G2-1"] = ("PENDING (incomplete runs)", f(ov))
    else:
        ok = ov[0] >= 0 and ov[1] >= -3
        bars["G2-1"] = ("PASS" if ok else "FAIL", f(ov))
    rc, rr, P, n1, n2 = g22_stats(name)
    ser = fam_series(P)
    t = boot(ser)
    bc, br = bust(rc), bust(rr)
    L.append("\n## G2-2 Validation rival bots (container), seeds %s%s\n" % (rg("g22"), (" + extension " + rg("g22x")) if n2 else ""))
    L.append("difference %s over %d seeds; bust rate candidate %.3f, reference %.3f; matches ok %d (expected %d); hero errors %d, matches with opponent errors %d" % (f(t), len(ser), bc, br, len(rc), (n1 + n2) * 6, errs(rc)[1], errs(rc)[2]))
    if len(ser) < 48 or len(rc) < len(ser) * 6:
        bars["G2-2"] = ("PENDING (%d seeds)" % len(ser), f(t))
    else:
        ok = t[0] >= 5 and t[1] > 0 and bc <= br
        bars["G2-2"] = ("PASS" if ok else "FAIL", f(t) + ", bust %.3f vs %.3f" % (bc, br))
    if lib.ATTEMPT == 1:
        L.append("\n## G2-3 Last season's real entries (container bench rc2, seeds 49-72, read from results/runs/rc2_*_dbg_*; not re-run)\n")
        xp = S2 / "results/gate2" / name / "g23_external.json"
        if xp.exists():       # entered as reported by the coordinator (container operator's run), with its source
            x = json.loads(xp.read_text())
            L.append("Source: " + x["source"])
            st, parts = [], []
            for label, k in (("tough table", "tough"), ("soft field", "soft")):
                e = x[k]
                L.append("- %s: %+.1f [%+.1f, %+.1f]; bust rate candidate %.3f vs reference %.3f" % (label, e["diff"], e["lo"], e["hi"], e["bust_cand"], e["bust_ref"]))
                st.append("PASS" if e["diff"] >= -3 else "FAIL")
                parts.append("%s %+.1f [%+.1f, %+.1f]" % (label, e["diff"], e["lo"], e["hi"]))
            bars["G2-3"] = ("PASS" if all(s == "PASS" for s in st) else "FAIL", "; ".join(parts) + " (coordinator-reported)")
        else:
            g3 = external_g23(name)
            st = []
            for label, scn, t3, n in g3:
                L.append("- %s (%s): %s over %d seeds" % (label, scn, f(t3), n))
                st.append("PENDING" if n < 24 else ("PASS" if t3[0] >= -3 else "FAIL"))
            bars["G2-3"] = ("PENDING" if "PENDING" in st else ("PASS" if all(s == "PASS" for s in st) else "FAIL"), "; ".join("%s %s" % (g[0], f(g[2])) for g in g3))
        L.append("\n## G2-4 Mirror\n")
        a = external_g24a(name)
        if a:
            L.append("- sparring bot, five copies vs five ev3g (docs/season2/notes/mirror-x01.md section 5, row `%s`): paired diff %+.1f +- %.1f (the note's +- is the interval half-width; row: `%s`)" % (name, a[0], a[1], a[2]))
            p1 = (-a[0] >= 30 and -a[0] - a[1] > 0)
        else:
            L.append("- sparring part: no row for %s in mirror-x01.md section 5 (PENDING)" % name)
            p1 = None
        base = load("%s_%s_g24b_%s" % (lib.PRE, name, "base_flags_off"))
        hab = []
        for h in lib.HABITS[1:]:
            rh = load("%s_%s_g24b_%s" % (lib.PRE, name, h))
            d = fam_series(paired(rh, base))
            hab.append((h, boot(d), len(d)))
            L.append("- crude-habit hero %s minus base hero at five copies of %s: %s over %d seeds (bar: not above +10)" % (h, name, f(boot(d)), len(d)))
        p2 = None if any(n < 20 for _, _, n in hab) else all(t_[0] <= 10 for _, t_, _ in hab)
        L.append("- second sparring bot: reported, not a bar (mirror-x01.md section 5, column (b) sparring BB/100)")
        bars["G2-4"] = ("PENDING" if (p1 is None or p2 is None) else ("PASS" if (p1 and p2) else "FAIL"),
                        "sparring gap %s; habit gains %s" % (("%+.1f" % a[0]) if a else "n/a", ", ".join("%s %s" % (h, f(t_)) for h, t_, _ in hab)))
    else:
        a2_g3_g4(name, L, bars)
    L.append("\n## G2-5 Formats (g25): H800, D50, D25, S8, S10, pooled (seeds %s, ghost and house tables)\n" % (str(lib.seeds("real", "g25"))))
    rc5, rr5 = load("%s_%s_g25" % (lib.PRE, name)), load("%s_%s_g25" % (lib.PRE_REF, REF))
    P5 = paired(rc5, rr5)
    units = {}
    for scn, d in P5.items():
        units.setdefault(scn.split("/")[0], []).append(d)
    ser_u, rows5 = {}, []
    for u in lib.G25_UNITS:
        ds = units.get(u, [])
        if len(ds) == 2:
            s = fam_series({str(i): d for i, d in enumerate(ds)})
            ser_u[u] = s
            rows5.append((u, boot(s), len(s)))
    L.append("| unit | difference [95%] | seeds |\n|---|---|---|")
    for u, t5, n in rows5:
        L.append("| %s | %s | %d |" % (u, f(t5), n))
    pooled = boot_overall({u: s for u, s in ser_u.items()}) if len(ser_u) == 5 else (float("nan"),) * 3
    # pooled over units: mean of the five unit means, seeds resampled together within a unit
    L.append("| **pooled (equal weight)** | **%s** | |" % f(pooled))
    full = len(rc5) == 10 * 2 * 36 and all(len(ser_u.get(u, [])) == 10 for u in lib.G25_UNITS)
    bars["G2-5"] = ("PENDING (%d of 720 matches)" % len(rc5) if not full else ("PASS" if pooled[0] >= -3 else "FAIL"), f(pooled))
    if lib.ATTEMPT == 1:
        L.append("\n## G2-6 Counters (debug twin, container: g21c + g22 candidate matches)\n")
        rows, n, pu = counters(name)
        L.append("matches %d (%s)\n\n| flag | value | flag counter per match | detail counter per match | detail counter |\n|---|---|---|---|---|" % (n, ", ".join("%s %d" % (k, v[1]) for k, v in pu.items())))
        meas = []
        for k, v, a_, d_, dn in rows:
            L.append("| %s | %s | %s | %s | %s |" % (k, v, "n/a" if a_ is None else "%.2f" % a_, "n/a" if d_ is None else "%.2f" % d_, dn))
            if a_ is not None:
                meas.append(a_ >= 1.0)
        need_lv = any(r[0] == "ev_lvkeys" for r in rows)
        lvok = (not need_lv) or (counters.lv is not None and counters.lv > 0)
        bars["G2-6"] = ("PENDING" if (n == 0 or (need_lv and counters.lv is None)) else ("PASS" if (all(meas) and lvok) else "FAIL"), ", ".join("%s %s" % (k, "n/a" if a_ is None else "%.2f" % a_) for k, v, a_, d_, dn in rows))
        L.append("\n## G2-7 Endgame (heads-up 300 BB, 24 opponents; results/experiments/fmt2/endgame_wide.py reads endgame/matches.jsonl; not re-run)\n")
        g7, why = external_g27(name)
        if g7:
            L.append("- %d opponents: difference %+.1f [%+.0f, %+.0f] BB/100 per nominal hand, busts candidate %d vs reference %d" % g7)
            bars["G2-7"] = ("PASS" if g7[1] >= -3 else "FAIL", "%+.1f [%+.0f, %+.0f]" % g7[1:4])
        else:
            L.append("- no complete rows for %s (%s)" % (name, why.strip()))
            bars["G2-7"] = ("PENDING", "no endgame rows")
    else:
        a2_g6_g7(name, L, bars)
    tw = load("%s_%s_twin_g21h" % (lib.PRE, name))
    cd = load("%s_%s_g21h" % (lib.PRE, name))
    same = [(tw[k]["chip_delta"] == cd[k]["chip_delta"] and tw[k].get("per_hand_net") == cd[k].get("per_hand_net")) for k in tw if k in cd]
    L.append("\n## Release/debug twin check (house validate, seeds 101-102)\n- %s" % ("%d of %d matches identical (chip results and per-hand nets)" % (sum(same), len(same)) if same else "not run"))
    L.insert(1, "\n| bar | result | pass / fail |\n|---|---|---|\n" + "\n".join("| %s | %s | %s |" % (k, v[1], v[0]) for k, v in sorted(bars.items())) +
             "\n\nGate 2 verdict: **%s**\n" % (("PASS" + (" (second attempt, bars as amended)" if lib.ATTEMPT == 2 else "")) if all(v[0] == "PASS" for v in bars.values()) and len(bars) == 7 else ("FAIL" if any(v[0] == "FAIL" for v in bars.values()) else "PENDING")))
    d = S2 / "results/gate2" / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "report.md").write_text("\n".join(L) + "\n")
    (d / "report.json").write_text(json.dumps({k: list(v) for k, v in bars.items()}, indent=1))
    print("\n".join(L[:2]))


# --- plumbing ----------------------------------------------------------------------------------------------------------------------------------------------
def plumbing():
    L = ["# Gate 2 plumbing check: ev3g_debug against itself (two separate runs, different run ids), develop units, one seed, 50 hands\n",
         "| unit | run ids | matches (cand / ref) | max abs paired diff (BB/100) | chip_delta identical | per_hand_net identical | any hero error |", "|---|---|---|---|---|---|---|"]
    allok = True
    units = [("g21h", "g2p_ev3g_g21h", "g2p_ref_ev3g_g21h"), ("g21g", "g2p_ev3g_g21g", "g2p_ref_ev3g_g21g"), ("g21c", "g2p_ev3g_g21c", "g2p_ref_ev3g_g21c"),
             ("g22", "g2p_ev3g_g22", "g2p_ref_ev3g_g22"), ("g25", "g2p_ev3g_g25", "g2p_ref_ev3g_g25"), ("g24b", "g2p_ev3g_g24b_base_flags_off", "g2p_ev3g_g24b_ctlcopy")]
    for u, rc_id, rr_id in units:
        rc, rr = load(rc_id), load(rr_id)
        keys = [k for k in rc if k in rr]
        diffs = [abs(val(rc[k]) - val(rr[k])) for k in keys]
        ident = all(rc[k]["chip_delta"] == rr[k]["chip_delta"] for k in keys)
        ph = all(rc[k].get("per_hand_net") == rr[k].get("per_hand_net") for k in keys)
        he = sum(1 for r in list(rc.values()) + list(rr.values()) if (r.get("bot_errors") or {}).get("hero"))
        exp = {"g21h": 6, "g21g": 6, "g21c": 6, "g22": 6, "g24b": 6, "g25": 36}[u]
        ok = len(keys) == exp and max(diffs or [1]) == 0.0 and ident and ph
        allok &= ok
        L.append("| %s | %s / %s | %d / %d (expected %d) | %.1f | %s | %s | %d |" % (u, rc_id, rr_id, len(rc), len(rr), exp, max(diffs or [float("nan")]), ident, ph, he))
        if u != "g24b":
            P = paired(rc, rr, 6)
            L.append("|  | analysis path: %s | | %s | | | |" % (f(boot(fam_series(P))) if P else "n/a", ", ".join("%s %s" % (s, sorted(d.values())[:1]) for s, d in list(P.items())[:1])))
    d = S2 / "results/gate2/plumbing"
    d.mkdir(parents=True, exist_ok=True)
    L.append("\nPLUMBING: %s" % ("PASS, every paired difference is exactly 0.0" if allok else "NOT clean"))
    (d / "report.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("name", nargs="?", default="ev3g"); ap.add_argument("--plumbing", action="store_true")
    a = ap.parse_args()
    plumbing() if a.plumbing else report(a.name)
