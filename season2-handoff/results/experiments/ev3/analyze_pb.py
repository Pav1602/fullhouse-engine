"""Bars P1-P5 of docs/season2/notes/ev-postflop-v1.md from the arms run by run_arm_pb.py. From season2-handoff/:
  .venv/bin/python results/experiments/ev3/analyze_pb.py [--part P2,P3,P4,P5]   -> stdout + results/experiments/ev3/pb_summary.json
BB/100 = hero chips / 400 hands; cluster = (table, seed), mean over the six rotations; 95% bootstrap (10,000) over clusters; bar points are the point estimates (as in the earlier ev3 bars).
Counters come from the hero's debug build (`dbg.hero.counts`); hero hands = hands in which the hero had chips (lib3.alive)."""
import json, sys
from collections import defaultdict
sys.path.insert(0, "results/experiments/ev3")
from lib3 import *            # noqa: F401,F403

BUILDS = ["ev3s", "ev3c", "ev3sc"]
GHOST4 = UNITS["ghost4"]
HOUSE = UNITS["house5ref"]
SH = SHIFTS
FAMILIES = {"ghost": GHOST4, "shifted ghost": set().union(*SH.values()), "house": HOUSE - {"reference_bots"}, "reference": {"reference_bots"}, "never_folds": {"develop_nfac"},
            "mirror ev3sc": {"develop_mirror_ev3sc_debug"}, "mirror ev3g": {"develop_mirror_ev3g_debug"}}
RULES = {"stab": ("ev3s", "ev3sc"), "cbet": ("ev3c", "ev3sc")}
out = {}
parts = set((sys.argv[sys.argv.index("--part") + 1] if "--part" in sys.argv else "P2,P3,P4,P5").split(","))


def arm(name):
    """records of arm `name` (one run), or of name_a + name_b (waves of seeds run separately: name_s601_605 ...); None when absent."""
    names = [name] + sorted(f.name[:-len(".jsonl.gz")] for f in R.glob(name + "_s*.jsonl.gz"))      # one run, or the waves name_s<lo>_<hi>
    parts = [load(n) for n in names]
    parts = [x for x in parts if x is not None]
    if not parts:
        return None
    r = [x for p in parts for x in p]
    assert check(r) == 0, name
    return r


def cl(recs, tables):
    d = defaultdict(list)
    for r in recs:
        t = r["spec"]["tag"]
        if tables is None or t["table"] in tables:
            d[(t["table"], t["seed"])].append(r["chip_delta"]["hero"])
    return {k: sum(v) / (6 * H) for k, v in d.items() if len(v) == 6}


def pdiff(A, B, tables=None):
    """A - B over the clusters (table, seed) both arms have complete (six rotations); [mean, lo, hi, n clusters]."""
    a, b = cl(A, tables), cl(B, tables)
    ks = sorted(set(a) & set(b))
    return boot([a[k] - b[k] for k in ks]) + [len(ks)]


def cid(t):
    return "%s [n=%d]" % (ci(t[:3]), t[3])


def counts(recs, tables, who="hero"):
    c = defaultdict(int)
    hh = 0
    for r in recs:
        if tables is not None and r["spec"]["tag"]["table"] not in tables:
            continue
        hh += sum(alive(r))
        for k, v in r["dbg"].get(who, {}).get("counts", {}).items():
            if k.startswith("pb.") or k == "live.obs.pb":
                c[k] += v
    return c, hh


if "P3" in parts:
    print("## P3 no harm: build minus ev3g (BB/100 [95%]); bar: point >= -2")
    base_main, base_shift = arm("pb_ev3g_main"), arm("pb_ev3g_shift")
    rows = {}
    for b in BUILDS:
        A, S = arm("pb_%s_main" % b), arm("pb_%s_shift" % b)
        res = {}
        if A is not None and base_main is not None:
            res["ghosts pooled"] = pdiff(A, base_main, GHOST4)
            res["house+reference pooled"] = pdiff(A, base_main, HOUSE)
        if S is not None and base_shift is not None:
            for k, t in SH.items():
                res["shifted " + k] = pdiff(S, base_shift, t)
        rows[b] = res
        print("| %s | %s |" % (b, " | ".join("%s %s %s" % (k, cid(v), "PASS" if v[0] >= -2 else "FAIL") for k, v in res.items())))
    out["P3"] = rows

if "P2" in parts or "P4" in parts:
    pass

if "P2" in parts:
    print("\n## P2 counters per 100 hero hands, hero = the build, by table family (fired / triggers / geometry; opponent answers to our bet: fold/call/raise/none; mean Q at firing, mean observations behind Q)")
    res = {}
    for b in BUILDS:
        for tag, fam in (("pb_%s_main" % b, ("ghost", "house", "reference")), ("pb_%s_shift" % b, ("shifted ghost",)), ("pbn_%s" % b, ("never_folds",)), ("pbm_%s_sc" % b, ("mirror ev3sc",)), ("pbm_%s_g" % b, ("mirror ev3g",))):
            recs = arm(tag)
            if recs is None:
                continue
            for f in fam:
                c, hh = counts(recs, FAMILIES[f])
                for rule in ("stab", "cbet"):
                    if b not in RULES[rule]:
                        continue
                    p = "pb.%s." % rule
                    fired = c[p + "fired"]
                    ans = {a: c[p + "ans." + a] for a in ("fold", "call", "raise", "none")}
                    res["%s|%s|%s" % (b, rule, f)] = dict(hands=hh, geo=c[p + "geo"], trig=c[p + "trig"], fired=fired, per100=100.0 * fired / hh if hh else None, ans=ans,
                                                         q_at_fire=c[p + "fired.q_milli"] / 1000.0 / fired if fired else None, n_obs_at_fire=c[p + "fired.n_obs"] / fired if fired else None,
                                                         obs_keys=c["live.obs.pb"])
                    r = res["%s|%s|%s" % (b, rule, f)]
                    print("| %s | %s | %s | hands %d | geo %d trig %d fired %d (%.2f/100) | ans %s | Q %.2f nobs %.1f |" % (b, rule, f, hh, r["geo"], r["trig"], fired, r["per100"] or 0, ans, r["q_at_fire"] or 0, r["n_obs_at_fire"] or 0))
    out["P2"] = res

if "P4" in parts:
    print("\n## P4 it stops: five never_folds_after_check; firings per 100 hero hands, hands 0-49 vs 150-399; bar: after < before / 4 and build minus ev3g >= -3")
    base = arm("pbn_ev3g")
    res = {}
    for b in BUILDS:
        A = arm("pbn_%s" % b)
        if A is None:
            continue
        d = pdiff(A, base) if base is not None else None
        for rule in ("stab", "cbet"):
            if b not in RULES[rule]:
                continue
            n_b = n_a = hb = ha = 0
            for r in A:
                c = r["dbg"].get("hero", {}).get("counts", {})
                al = alive(r)
                n_b += c.get("pb.%s.fired.band.h1_50" % rule, 0)
                n_a += c.get("pb.%s.fired.band.h151_300" % rule, 0) + c.get("pb.%s.fired.band.h301p" % rule, 0)
                hb += sum(al[0:50]); ha += sum(al[150:400])
            rb, ra = (100.0 * n_b / hb if hb else float("nan")), (100.0 * n_a / ha if ha else float("nan"))
            ok = ra < rb / 4
            res["%s|%s" % (b, rule)] = dict(before=rb, after=ra, n_before=n_b, n_after=n_a, stops=bool(ok), diff_vs_ev3g=d)
            print("| %s | %s | before %.2f (%d/%d) | after %.2f (%d/%d) | stops %s | minus ev3g %s %s |" % (b, rule, rb, n_b, hb, ra, n_a, ha, "PASS" if ok else "FAIL", cid(d) if d else "-", "PASS" if d and d[0] >= -3 else "FAIL"))
    out["P4"] = res

if "P5" in parts:
    print("\n## P5 mirror: hero minus base hero (ev3g) at five ev3sc copies, at five ev3g copies; bar: (gain at ev3sc) - (gain at ev3g) <= 5 for every crude habit")
    heroes = ["ev3sc", "atlas_fourbet", "atlas_squeeze", "atlas_reraise", "atlas_steal_all", "defender_raise", "checkraise_any"]
    res = {}
    bsc, bg = arm("pbm_ev3g_sc"), arm("pbm_ev3g_g")
    for h in heroes:
        hsc, hg = arm("pbm_%s_sc" % h), arm("pbm_%s_g" % h)
        if None in (bsc, bg, hsc, hg):
            continue
        sk = lambda d: {k[1]: v for k, v in d.items()}          # one table per arm: key by seed
        a, b_, c_, d_ = sk(cl(hsc, None)), sk(cl(bsc, None)), sk(cl(hg, None)), sk(cl(bg, None))
        seeds = sorted(set(a) & set(b_) & set(c_) & set(d_))
        g_sc = [a[s] - b_[s] for s in seeds]
        g_g = [c_[s] - d_[s] for s in seeds]
        dd = [x - y for x, y in zip(g_sc, g_g)]
        res[h] = dict(gain_at_ev3sc=boot(g_sc) + [len(seeds)], gain_at_ev3g=boot(g_g) + [len(seeds)], excess=boot(dd) + [len(seeds)], ok=bool(boot(dd)[0] <= 5))
        r = res[h]
        print("| %s | at ev3sc %s | at ev3g %s | excess %s | %s |" % (h, cid(r["gain_at_ev3sc"]), cid(r["gain_at_ev3g"]), cid(r["excess"]), "PASS" if r["ok"] or h == "ev3sc" else "FAIL"))
    out["P5"] = res

json.dump(out, open("results/experiments/ev3/pb_summary.json", "w"), indent=1, default=str)
