"""Gate 1 table: candidate (ev2g) minus skantbot8 in BB/100, bars G1-G5 exactly as written in EXPERIMENTS.md ("Gate 1, bars fixed before any validate match").
From season2-handoff/:
    .venv/bin/python -m tools.gate1.gate_table [--json results/gate1/gate_table.json] [--selftest-only]
Reads results/runs/<run id>/matches.jsonl.  Run ids:
  house  : g1_sub_skb8_house, g1_sub_ev2g_house (seeds 201-240), twin g1_sub_twin_house (201-202), G2 extension g1_sub_ext_{skb8,ev2g}_house (241-264)
  ghost  : g1_sub_skb8_ghost, g1_sub_ev2g_ghost (seeds 201-224), twin g1_sub_twin_ghost,           G2 extension g1_sub_ext_{skb8,ev2g}_ghost  (225-248)
  container (real code): g1_skb8_<scn>, g1_ev2g_<scn>, g1_twin_<scn> for scn in validate_field, validate_clones, validate_strong_partial (seeds 201-224)
Definitions.  hero = key "hero" in chip_delta.  Per match: BB/100 = chip_delta / spec.hands * 100 / 100 (BB = 100 chips).  Seed value = mean over the six
rotations; paired difference per (scenario, seed) = candidate - skantbot8; scenario difference = mean over seeds; family difference = mean over seeds of the
equal-weight mean over the family's scenarios; overall = equal-weight mean of the family differences.  95% bootstrap interval over seeds (seed = unit; 4,000
resamples, fixed RNG seed; for the overall the seeds are resampled within each family, independently), percentile method.  Bars use the design seeds only;
G2 extension seeds are used only for the pooled re-judgement of a scenario.  A bust = hero chip_delta == -10,000.  Hero hands = hands up to and including the
hero's bust hand (else the match's hands played).  A cluster (scenario, seed) with a missing rotation or failed match in either arm is excluded and counted."""
import argparse, glob, json, os, sys
from collections import defaultdict
import numpy as np

S2 = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RUNS = os.path.join(S2, "results", "runs")
NBOOT, BOOT_SEED, BB = 4000, 20261216, 100
CONT_SCN = ["validate_field", "validate_clones", "validate_strong_partial"]
DESIGN = {"house": range(201, 241), "ghost": range(201, 225), "container": range(201, 225)}
EXT = {"house": range(241, 265), "ghost": range(225, 249)}
FAMS = ["house", "ghost", "container"]


# ---------------------------------------------------------------- loading
def load_run(rid):
    """-> (ok records deduped by key, number of keys with no ok record) or None if the folder is absent."""
    p = os.path.join(RUNS, rid, "matches.jsonl")
    if not os.path.exists(p):
        p = os.path.join(S2, "results", "gate1", "backup", rid + ".jsonl")     # house/ghost runs are also copied here after every batch (results/runs/g1_* was deleted once by another job)
        if not os.path.exists(p):
            return None
    ok, seen = {}, set()
    for line in open(p):
        line = line.strip()
        if not line:
            continue
        r = json.loads(line)
        seen.add(r["key"])
        if r["status"] == "ok":
            ok[r["key"]] = r
    return list(ok.values()), len(seen - set(ok))


def hero_chips(r):
    cd = r["chip_delta"]
    assert "hero" in cd, "no hero key in chip_delta of %s" % r["spec"]["match_id"]
    assert sum(cd.values()) == 0, "seats do not sum to zero in %s: %s" % (r["spec"]["match_id"], sum(cd.values()))
    return cd["hero"]


def hero_hands(r):
    n = r["n_hands_played"]
    ph = r["per_hand_net"]["hero"]
    stack = 10000
    for i, x in enumerate(ph):
        stack += x
        if stack <= 0:
            return i + 1
    return n


class Arm:
    """Records of one arm in one family: by_scn[scenario][seed][rot] = record."""
    def __init__(self, rids):
        self.rids, self.by, self.failed, self.missing_runs = rids, defaultdict(lambda: defaultdict(dict)), 0, []
        for rid in rids:
            got = load_run(rid)
            if got is None:
                self.missing_runs.append(rid)
                continue
            recs, nf = got
            self.failed += nf
            for r in recs:
                t = r["spec"]["tag"]
                assert r["status"] == "ok"
                hero_chips(r)
                self.by[t["scenario"]][t["seed"]][t["rot"]] = r

    @property
    def present(self):
        return bool(self.by)

    def records(self, scn=None, seeds=None):
        for s, bys in self.by.items():
            if scn is not None and s != scn:
                continue
            for seed, rots in bys.items():
                if seeds is not None and seed not in seeds:
                    continue
                for r in rots.values():
                    yield r

    def seed_values(self, scn, seeds):
        """{seed: mean hero BB/100 over six rotations} for complete clusters inside `seeds`."""
        out = {}
        for seed in seeds:
            rots = self.by.get(scn, {}).get(seed, {})
            if len(rots) == 6:
                out[seed] = float(np.mean([hero_chips(rots[k]) / rots[k]["spec"]["hands"] * 100 / BB for k in range(6)]))
        return out


# ---------------------------------------------------------------- statistics
def boot_mean_ci(x, rng):
    x = np.asarray(x, float)
    n = len(x)
    if n == 0:
        return float("nan"), float("nan"), float("nan")
    idx = rng.integers(0, n, size=(NBOOT, n))
    m = x[idx].mean(axis=1)
    return float(x.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def paired(base, cand, scn, seeds):
    b, c = base.seed_values(scn, seeds), cand.seed_values(scn, seeds)
    common = sorted(set(b) & set(c))
    return common, {s: c[s] - b[s] for s in common}, b, c


def family_stats(fam, base, cand, scns, seeds, rng):
    """Per scenario rows and family row.  Returns dict (None parts when the family has no data in both arms)."""
    rows, seedsets = {}, []
    for s in scns:
        common, d, b, c = paired(base, cand, s, seeds)
        if not common:
            rows[s] = None
            continue
        m, lo, hi = boot_mean_ci([d[k] for k in common], rng)
        rows[s] = {"n_seeds": len(common), "diff": m, "lo": lo, "hi": hi, "base": float(np.mean([b[k] for k in common])),
                   "cand": float(np.mean([c[k] for k in common])), "seeds": common, "d": d}
        seedsets.append(set(common))
    have = [s for s in scns if rows[s]]
    out = {"scenarios": rows, "complete": len(have) == len(scns) and bool(have)}
    if have:
        common = sorted(set.intersection(*seedsets))
        dv = [float(np.mean([rows[s]["d"][k] for s in have])) for k in common]
        out["seed_diffs"] = dv
        out["family"] = dict(zip(("diff", "lo", "hi"), boot_mean_ci(dv, rng)), n_seeds=len(common), n_scenarios=len(have))
        out["base_level"] = float(np.mean([rows[s]["base"] for s in have]))
        out["cand_level"] = float(np.mean([rows[s]["cand"] for s in have]))
    return out


def overall(fam_stats, rng):
    """Equal-weight mean of the three family differences; seeds resampled within each family."""
    arrs = []
    for f in FAMS:
        st = fam_stats.get(f)
        if not st or "seed_diffs" not in st or not st["complete"]:
            return None
        arrs.append(np.asarray(st["seed_diffs"], float))
    boots = np.zeros(NBOOT)
    for a in arrs:
        idx = rng.integers(0, len(a), size=(NBOOT, len(a)))
        boots += a[idx].mean(axis=1)
    boots /= len(arrs)
    return {"diff": float(np.mean([a.mean() for a in arrs])), "lo": float(np.percentile(boots, 2.5)), "hi": float(np.percentile(boots, 97.5))}


# ---------------------------------------------------------------- per-arm descriptives
def arm_desc(arm, seedmap):
    """bust rate, hero errors, timing, counters over design-seed records.  seedmap: scenario -> seeds (or None = all)."""
    recs = [r for s in arm.by for r in arm.records(s, seedmap(s))]
    d = {"matches": len(recs), "busts": 0, "errors": 0, "timeouts": 0, "err_types": defaultdict(int), "err_matches": 0, "maxes": [], "worst": None,
         "hands": 0, "ctr": defaultdict(int), "dbg_missing": 0, "time_src": set(), "decisions": 0}
    for r in recs:
        d["busts"] += int(hero_chips(r) == -10000)
        errs = r["bot_errors"].get("hero", [])
        d["errors"] += len(errs)
        d["err_matches"] += int(bool(errs))
        for e in errs:
            d["err_types"][str(e)[:40]] += 1
            d["timeouts"] += int(e == "timeout")
        dt = r.get("decision_time", {}).get("hero") or {}
        mx = dt.get("max_s")
        if dt.get("n"):
            d["time_src"].add("shim")
            d["decisions"] += dt["n"]
        else:
            hd = r.get("host_decision", {}).get("hero")
            hm = r.get("hero_dec_ms")
            if hm:                       # container pipeline: host-side round trip per hero decision (ms, integer), includes the pipe: an upper bound
                mx = max(hm) / 1000.0
                d["time_src"].add("hero_dec_ms (host round trip)")
                d["decisions"] += len(hm)
                d.setdefault("decs", []).extend(hm)
                d["host_max"] = max(d.get("host_max", 0.0), hd["max_s"] if hd else 0.0)
            elif hd and hd.get("n"):
                mx = hd["max_s"]
                d["time_src"].add("host")
                d["decisions"] += hd["n"]
        if mx is not None:
            d["maxes"].append(mx)
        d["hands"] += hero_hands(r)
        dbg = (r.get("dbg") or {}).get("hero")
        if dbg and dbg.get("dbg_replies"):
            for k in ("ev.fired", "evs.fired", "guard.free_check", "ev_reraise", "ev_steal"):
                d["ctr"][k] += dbg["counts"].get(k, 0)
        else:
            d["dbg_missing"] += 1
    mx = np.asarray(d["maxes"]) if d["maxes"] else None
    d["worst"] = float(mx.max()) if mx is not None else None
    d["p99max"] = float(np.percentile(mx, 99)) if mx is not None else None
    if d.get("decs"):
        d["p99max"] = float(np.percentile(d["decs"], 99)) / 1000.0      # per-decision p99 where per-decision times exist
    return d


# ---------------------------------------------------------------- twin check
def twin_check(twin, cand):
    tot = same = 0
    diffs = []
    for s in twin.by:
        for seed in twin.by[s]:
            for rot, rt in twin.by[s][seed].items():
                rc = cand.by.get(s, {}).get(seed, {}).get(rot)
                if rc is None:
                    continue
                tot += 1
                ok = rt["per_hand_net"] == rc["per_hand_net"] and rt["chip_delta"] == rc["chip_delta"]
                same += int(ok)
                if not ok:
                    diffs.append("%s s%d r%d" % (s, seed, rot))
    return same, tot, diffs


# ---------------------------------------------------------------- arms per family
def arms_for(fam, role, ext=False):
    """role: skb8 | ev2g | twin"""
    if fam == "container":
        if ext:
            return None
        return Arm(["g1_%s_%s" % (role, s) for s in CONT_SCN])
    return Arm(["g1_sub_%s%s_%s" % ("ext_" if ext else "", role, fam)])


def scn_names(fam):
    if fam == "container":
        return CONT_SCN
    f = "house_v0.json" if fam == "house" else "ghost_validate_v0.json"
    pre = "validate_" if fam == "house" else "validate_ghost_"
    return [s["name"] for s in json.load(open(os.path.join(S2, "pool", "scenarios", f)))["scenarios"] if s["name"].startswith(pre)]


def fmt(m, lo=None, hi=None):
    return "%+.1f [%+.1f, %+.1f]" % (m, lo, hi) if lo is not None else "%+.1f" % m


def selftest():
    """Feeding one run as both arms must give a difference of exactly 0 for every scenario (and the family)."""
    for fam, rid in (("house", "g1_sub_skb8_house"), ("ghost", "g1_sub_skb8_ghost"), ("container", None)):
        if fam == "container":
            cand = [r for r in CONT_SCN if load_run("g1_skb8_%s" % r)]
            if not cand:
                continue
            a = Arm(["g1_skb8_%s" % s for s in cand]); scns = cand
        else:
            if not load_run(rid):
                continue
            a = Arm([rid]); scns = scn_names(fam)
        st = family_stats(fam, a, a, scns, range(0, 10 ** 6), np.random.default_rng(1))
        for s, r in st["scenarios"].items():
            if r:
                assert r["diff"] == 0.0 and r["lo"] == 0.0 and r["hi"] == 0.0, (s, r["diff"])
        if "family" in st:
            assert st["family"]["diff"] == 0.0 and st["family"]["lo"] == 0.0 and st["family"]["hi"] == 0.0
        print("selftest %s: same run as both arms, %d scenarios, every difference exactly 0.0" % (fam, sum(1 for r in st["scenarios"].values() if r)))
    # synthetic: the interval of a known shift
    rng = np.random.default_rng(2)
    m, lo, hi = boot_mean_ci([1.0] * 20, rng)
    assert (m, lo, hi) == (1.0, 1.0, 1.0)
    print("selftest bootstrap: constant input gives a degenerate interval")


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default=os.path.join(S2, "results", "gate1", "gate_table.json"))
    ap.add_argument("--selftest-only", action="store_true")
    a = ap.parse_args()
    selftest()
    if a.selftest_only:
        return
    rng = np.random.default_rng(BOOT_SEED)
    out = {"families": {}, "bars": {}}
    arms, stats, desc = {}, {}, {}
    for fam in FAMS:
        arms[fam] = {r: arms_for(fam, r) for r in ("skb8", "ev2g", "twin")}
        scns = scn_names(fam)
        st = family_stats(fam, arms[fam]["skb8"], arms[fam]["ev2g"], scns, set(DESIGN[fam]), rng)
        stats[fam] = st
        desc[fam] = {r: arm_desc(arms[fam][r], lambda s, fam=fam: set(DESIGN[fam])) for r in ("skb8", "ev2g")}
    ov = overall(stats, rng)
    L = []
    P = L.append
    P("## Per scenario, candidate (ev2g) minus skantbot8, BB/100 [95% bootstrap over seeds]")
    P("| family | scenario | seeds | skantbot8 | ev2g | difference [95%] |")
    P("|---|---|---|---|---|---|")
    for fam in FAMS:
        for s in scn_names(fam):
            r = stats[fam]["scenarios"].get(s)
            if r:
                P("| %s | %s | %d | %+.1f | %+.1f | %s |" % (fam, s, r["n_seeds"], r["base"], r["cand"], fmt(r["diff"], r["lo"], r["hi"])))
            else:
                P("| %s | %s | 0 | - | - | PENDING (no complete paired seeds) |" % (fam, s))
    P("")
    P("## Families and overall")
    P("| row | seeds | skantbot8 level | ev2g level | difference [95%] | bust skantbot8 | bust ev2g | failed matches (both arms) |")
    P("|---|---|---|---|---|---|---|---|")
    for fam in FAMS:
        st, d = stats[fam], desc[fam]
        nf = arms[fam]["skb8"].failed + arms[fam]["ev2g"].failed
        if "family" in st:
            f = st["family"]
            P("| %s%s | %d | %+.1f | %+.1f | %s | %.3f (%d/%d) | %.3f (%d/%d) | %d |" % (
                fam, "" if st["complete"] else " (INCOMPLETE: %d of %d scenarios)" % (f["n_scenarios"], len(scn_names(fam))), f["n_seeds"], st["base_level"], st["cand_level"],
                fmt(f["diff"], f["lo"], f["hi"]), d["skb8"]["busts"] / max(d["skb8"]["matches"], 1), d["skb8"]["busts"], d["skb8"]["matches"],
                d["ev2g"]["busts"] / max(d["ev2g"]["matches"], 1), d["ev2g"]["busts"], d["ev2g"]["matches"], nf))
        else:
            P("| %s | 0 | - | - | PENDING (run folders absent) | - | - | - |" % fam)
    if ov:
        P("| overall (equal-weight mean of the three families) | - | - | - | %s | | | |" % fmt(ov["diff"], ov["lo"], ov["hi"]))
    else:
        done = [f for f in FAMS if "family" in stats[f] and stats[f]["complete"]]
        part = np.mean([stats[f]["family"]["diff"] for f in done]) if done else float("nan")
        P("| overall | - | - | - | PENDING (container family absent; mean of the %d available families %+.1f, information only) | | | |" % (len(done), part))
    pm = {r: (sum(desc[f][r]["busts"] for f in FAMS), sum(desc[f][r]["matches"] for f in FAMS)) for r in ("skb8", "ev2g")}
    P("")
    P("Pooled bust rate over all matches present: skantbot8 %.3f (%d/%d), ev2g %.3f (%d/%d)." % (
        pm["skb8"][0] / max(pm["skb8"][1], 1), pm["skb8"][0], pm["skb8"][1], pm["ev2g"][0] / max(pm["ev2g"][1], 1), pm["ev2g"][0], pm["ev2g"][1]))
    # counters / errors / time
    P("")
    P("## ev2g counters per 100 hero hands (hero hands = hands until the hero's bust, else played), errors, decision time")
    P("| family | hero hands | re-raise rung (ev.fired) | steal rung (evs.fired) | free-check guard | matches w/o counters | hero errors (matches) | timeouts | worst decision s | p99 of per-match max s | time source |")
    P("|---|---|---|---|---|---|---|---|---|---|---|")
    for fam in FAMS:
        d = desc[fam]["ev2g"]
        if not d["matches"]:
            P("| %s | - | PENDING | PENDING | PENDING | - | - | - | - | - | - |" % fam)
            continue
        h = max(d["hands"], 1)
        P("| %s | %d | %.2f | %.2f | %.3f | %d | %d (%d) | %d | %s | %s | %s |" % (fam, d["hands"], 100.0 * d["ctr"]["ev.fired"] / h, 100.0 * d["ctr"]["evs.fired"] / h,
          100.0 * d["ctr"]["guard.free_check"] / h, d["dbg_missing"], d["errors"], d["err_matches"], d["timeouts"],
          "-" if d["worst"] is None else "%.4f" % d["worst"], "-" if d["p99max"] is None else "%.4f" % d["p99max"], "/".join(sorted(d["time_src"])) or "-"))
    P("")
    P("skantbot8 hero errors / timeouts / worst decision s: " + "; ".join("%s %d / %d / %s" % (f, desc[f]["skb8"]["errors"], desc[f]["skb8"]["timeouts"],
      "-" if desc[f]["skb8"]["worst"] is None else "%.4f" % desc[f]["skb8"]["worst"]) for f in FAMS if desc[f]["skb8"]["matches"]))
    for fam in FAMS:
        for r in ("skb8", "ev2g"):
            if desc[fam][r]["err_types"]:
                P("Error types, %s %s: %s" % (fam, r, dict(desc[fam][r]["err_types"])))
    ctr_ev = {f: arms[f]["ev2g"] for f in FAMS}
    mism = sum(1 for f in FAMS for r in ctr_ev[f].records() if (r.get("dbg") or {}).get("hero", {}).get("counts", {}).get("ev_reraise", 0) != (r.get("dbg") or {}).get("hero", {}).get("counts", {}).get("ev.fired", 0)
               or (r.get("dbg") or {}).get("hero", {}).get("counts", {}).get("ev_steal", 0) != (r.get("dbg") or {}).get("hero", {}).get("counts", {}).get("evs.fired", 0))
    P("Cross-check: matches where the feature-level counts (ev_reraise, ev_steal) differ from ev.fired / evs.fired: %d." % mism)
    P("Illegal actions: the engine coerces them silently (engine/game.py:_validate) and the match record does not carry them, so they are not counted; `bot_errors` only holds process-level errors.")
    # container per-scenario counters
    cont_ctr = {}
    for s in CONT_SCN:
        recs = list(arms["container"]["ev2g"].records(s, set(DESIGN["container"])))
        c = defaultdict(int)
        n = 0
        for r in recs:
            dbg = (r.get("dbg") or {}).get("hero")
            if dbg and dbg.get("dbg_replies"):
                for k in ("ev.fired", "evs.fired"):
                    c[k] += dbg["counts"].get(k, 0)
            else:
                n += 1
        hh = sum(hero_hands(r) for r in recs)
        cont_ctr[s] = {"matches": len(recs), "no_counters": n, "ev.fired": c["ev.fired"], "evs.fired": c["evs.fired"], "hero_hands": hh,
                       "ev_per100": 100.0 * c["ev.fired"] / max(hh, 1), "evs_per100": 100.0 * c["evs.fired"] / max(hh, 1)}
    # twin
    P("")
    P("## Twin check: release ev2g vs ev2g_debug, per-hand net of every seat equal")
    twin_out = {}
    for fam in FAMS:
        tw, cd = arms[fam]["twin"], arms[fam]["ev2g"]
        if not tw.present:
            P("- %s: PENDING (no twin run)" % fam)
            continue
        same, tot, diffs = twin_check(tw, cd)
        twin_out[fam] = [same, tot, diffs]
        P("- %s: %d of %d matches identical%s" % (fam, same, tot, "" if not diffs else " (differ: %s)" % ", ".join(diffs[:6])))
    # bars
    P("")
    P("## Bars (EXPERIMENTS.md, Gate 1)")
    bars = {}
    if ov:
        bars["G1"] = ("PASS" if ov["lo"] > 0 else "FAIL", "overall %s" % fmt(ov["diff"], ov["lo"], ov["hi"]))
    else:
        bars["G1"] = ("PENDING", "needs the container family")
    # G2
    g2_fail, g2_pend, g2_note = [], [], []
    ext_out = {}
    for fam in FAMS:
        for s in scn_names(fam):
            r = stats[fam]["scenarios"].get(s)
            if not r:
                g2_pend.append(s + " (no data)")
                continue
            if r["diff"] < -5 and r["hi"] < 0:
                g2_fail.append("%s %s" % (s, fmt(r["diff"], r["lo"], r["hi"])))
            elif r["diff"] < -5:
                if fam == "container":
                    g2_pend.append("%s %s (extension on 24 further seeds required; container family)" % (s, fmt(r["diff"], r["lo"], r["hi"])))
                    continue
                be, ce = arms_for(fam, "skb8", True), arms_for(fam, "ev2g", True)
                if not (be.present and ce.present):
                    g2_pend.append("%s %s (extension on seeds %d-%d not yet run)" % (s, fmt(r["diff"], r["lo"], r["hi"]), EXT[fam][0], EXT[fam][-1]))
                    continue
                seeds = set(DESIGN[fam]) | set(EXT[fam])
                pb = Arm(be.rids + arms[fam]["skb8"].rids)
                pc = Arm(ce.rids + arms[fam]["ev2g"].rids)
                _, d, _, _ = paired(pb, pc, s, seeds)
                m, lo, hi = boot_mean_ci([d[k] for k in sorted(d)], np.random.default_rng(BOOT_SEED + 1))
                _, d2, _, _ = paired(be, ce, s, set(EXT[fam]))
                ext_out[s] = {"first": [r["diff"], r["lo"], r["hi"], r["n_seeds"]], "pooled": [m, lo, hi, len(d)], "ext_only_seeds": len(d2)}
                g2_note.append("%s: first %s (%d seeds), pooled %s (%d seeds)" % (s, fmt(r["diff"], r["lo"], r["hi"]), r["n_seeds"], fmt(m, lo, hi), len(d)))
                if m < -5 and hi < 0:
                    g2_fail.append("%s pooled %s" % (s, fmt(m, lo, hi)))
    worst = min(((stats[f]["scenarios"][s]["diff"], f, s, stats[f]["scenarios"][s]) for f in FAMS for s in scn_names(f) if stats[f]["scenarios"].get(s)), default=None)
    if g2_fail:
        bars["G2"] = ("FAIL", "; ".join(g2_fail))
    elif g2_pend:
        bars["G2"] = ("PENDING", "; ".join(g2_pend))
    else:
        bars["G2"] = ("PASS", "no scenario below -5 with its whole interval below zero" + ("; " + "; ".join(g2_note) if g2_note else ""))
    # G3
    if all(cont_ctr[s]["matches"] for s in CONT_SCN):
        bad = [s for s in CONT_SCN if cont_ctr[s]["ev.fired"] <= 0 or cont_ctr[s]["evs.fired"] <= 0]
        nocnt = [s for s in CONT_SCN if cont_ctr[s]["no_counters"]]
        det = "; ".join("%s: re-raise %d (%.2f per 100 hero hands), steal %d (%.2f), %d matches, %d without counters" % (s, cont_ctr[s]["ev.fired"], cont_ctr[s]["ev_per100"], cont_ctr[s]["evs.fired"], cont_ctr[s]["evs_per100"], cont_ctr[s]["matches"], cont_ctr[s]["no_counters"]) for s in CONT_SCN)
        bars["G3"] = ("FAIL" if bad else "PASS", det + ("; counters absent in some matches (is g1_ev2g_* the debug build?)" if nocnt else ""))
    else:
        bars["G3"] = ("PENDING", "container run folders absent: " + ", ".join(s for s in CONT_SCN if not cont_ctr[s]["matches"]))
    # G4
    dc = desc["container"]["ev2g"]
    if dc["matches"] and all(arms["container"]["ev2g"].by.get(s) for s in CONT_SCN):
        slow = dc["worst"]
        ok = dc["errors"] == 0 and dc["timeouts"] == 0 and slow is not None and slow < 1.0
        bars["G4"] = ("PASS" if ok else "FAIL", "container: %d matches, hero errors %d, timeouts %d, worst hero decision %s s (%s, host-side round trip incl. pipe: upper bound); illegal actions not recorded" % (
            dc["matches"], dc["errors"], dc["timeouts"], "n/a" if slow is None else "%.3f" % slow, "/".join(sorted(dc["time_src"])) or "no timing"))
    else:
        bars["G4"] = ("PENDING", "container run folders absent (house/ghost for information: hero errors %d, timeouts %d, worst %s s)" % (
            desc["house"]["ev2g"]["errors"] + desc["ghost"]["ev2g"]["errors"], desc["house"]["ev2g"]["timeouts"] + desc["ghost"]["ev2g"]["timeouts"],
            max([x for x in (desc["house"]["ev2g"]["worst"], desc["ghost"]["ev2g"]["worst"]) if x is not None], default=None)))
    # G5
    full = all(desc[f]["ev2g"]["matches"] and desc[f]["skb8"]["matches"] for f in FAMS) and all(arms["container"]["ev2g"].by.get(s) for s in CONT_SCN)
    br = {r: pm[r][0] / max(pm[r][1], 1) for r in pm}
    det = "pooled bust rate ev2g %.3f vs skantbot8 %.3f, difference %+.1f points (all matches present)" % (br["ev2g"], br["skb8"], 100 * (br["ev2g"] - br["skb8"]))
    bars["G5"] = (("PASS" if br["ev2g"] - br["skb8"] <= 0.05 else "FAIL") if full else "PENDING", det + ("" if full else "; container family absent"))
    for k in ("G1", "G2", "G3", "G4", "G5"):
        P("- %s: **%s** (%s)" % (k, bars[k][0], bars[k][1]))
    if worst:
        P("")
        P("Worst single scenario: %s (%s) %s" % (worst[2], worst[1], fmt(worst[0], worst[3]["lo"], worst[3]["hi"])))
    if ext_out:
        P("G2 extensions run: " + "; ".join(g2_note))
    print("\n".join(L))
    out = {"bars": bars, "overall": ov, "scenarios": {f: {s: ({k: v for k, v in r.items() if k not in ("d", "seeds")} if r else None) for s, r in stats[f]["scenarios"].items()} for f in FAMS},
           "families": {f: stats[f].get("family") for f in FAMS}, "levels": {f: [stats[f].get("base_level"), stats[f].get("cand_level")] for f in FAMS},
           "pooled_bust": pm, "twin": twin_out, "g2_extension": ext_out, "container_counters": cont_ctr,
           "desc": {f: {r: {k: (dict(v) if isinstance(v, defaultdict) else (sorted(v) if isinstance(v, set) else v)) for k, v in desc[f][r].items() if k != "maxes"} for r in desc[f]} for f in FAMS}}
    os.makedirs(os.path.dirname(a.json), exist_ok=True)
    json.dump(out, open(a.json, "w"), indent=1, default=str)
    open(a.json.replace(".json", ".md"), "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
