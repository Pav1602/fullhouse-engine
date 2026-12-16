"""Analysis of the mirror runs. From season2-handoff/:  .venv/bin/python results/experiments/mirror/analyze.py   -> results/experiments/mirror/summary.json + markdown to stdout.
Difference = paired per (seed, rotation) hero chips, arm minus control, /400 nominal hands (= BB/100, BB=100); cluster = seed (mean over 6 rotations); bootstrap 10,000 over seeds.
Hero alive hands: hands up to and including the one in which its stack reaches 0 (cumulative per_hand_net). Hand numbers are 0-based (band 1-100 = hand_num 0..99)."""
import gzip, json, random, statistics, sys
from collections import defaultdict
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
R = S2 / "results/experiments/mirror/runs"
H = 400
BAND = [(0, 100), (100, 200), (200, 300), (300, 400)]


def load(name):
    p = R / (name + ".jsonl.gz")
    return [json.loads(l) for l in gzip.open(p, "rt")] if p.exists() else None


def boot(v, n=10000, seed=7):
    v = list(v); k = len(v)
    if k < 2: return [statistics.fmean(v) if v else float("nan"), float("nan"), float("nan")]
    r = random.Random(seed)
    m = sorted(statistics.fmean(v[r.randrange(k)] for _ in range(k)) for _ in range(n))
    return [statistics.fmean(v), m[int(.025 * n)], m[int(.975 * n) - 1]]


def check(recs, exp=120):
    assert len(recs) == exp, len(recs)
    for r in recs:
        assert r["status"] == "ok", r["spec"]["match_id"]
        assert sum(r["chip_delta"].values()) == 0, r["spec"]["match_id"]
    return sum(len(v) for r in recs for v in r["bot_errors"].values())


def hero_of(r): return r["spec"]["tag"]["hero"]
def key(r): t = r["spec"]["tag"]; return (t["seed"], t["rot"])


def alive(r, who):
    """list of booleans per hand: player had chips at the start of the hand"""
    c, out = 10000, []
    for x in r["per_hand_net"][who]:
        out.append(c > 0); c += x
    return out


def level(recs):
    cl = defaultdict(list)
    for r in recs: cl[r["spec"]["tag"]["seed"]].append(r["chip_delta"][hero_of(r)])
    return boot([sum(v) / (len(v) * H) for v in cl.values()])


def bust(recs): return statistics.fmean(1.0 if r["final_stacks"][hero_of(r)] == 0 else 0.0 for r in recs)


def paired(A, B):
    bb = {key(r): r["chip_delta"][hero_of(r)] for r in B}
    d = defaultdict(list)
    for r in A: d[r["spec"]["tag"]["seed"]].append(r["chip_delta"][hero_of(r)] - bb[key(r)])
    assert all(len(v) == 6 for v in d.values())
    return boot([sum(v) / (6 * H) for v in d.values()])


def hero_hands(recs, lo=0, hi=H):
    return sum(sum(alive(r, hero_of(r))[lo:hi]) for r in recs)


def f1(x): return "%.1f" % x
def ci(t): return "%s [%s, %s]" % tuple(f1(x) for x in t)


def ev_rows(recs, who=None):
    for r in recs:
        for p in r.get("probe", []):
            if "bot" in p and (who is None or who(p["bot"], r)): yield r, p


def band_rate(recs, kind, lo, hi, who):
    """fired rows per 100 alive hands in [lo, hi) for the bots selected by who(bot_id, rec); kind 'rr' (rung one) or 'steal'"""
    n = 0
    for r, p in ev_rows(recs, who):
        if p.get("kind") == "steal" if kind == "steal" else p.get("kind") != "steal":
            if p["fired"] and lo <= p["hand_num"] < hi: n += 1
    hh = 0
    for r in recs:
        for b in r["per_hand_net"]:
            if who(b, r): hh += sum(alive(r, b)[lo:hi])
    return 100.0 * n / hh if hh else float("nan"), n, hh


def fold_rates(recs, who):
    rr = [p for _, p in ev_rows(recs, who) if p.get("kind") != "steal" and p["fired"] and p.get("opener_resp") is not None]
    st = [p for _, p in ev_rows(recs, who) if p.get("kind") == "steal" and p["fired"] and p.get("resp")]
    sr = [a for p in st for _, a in p["resp"] if a is not None]
    return {"rr_n": len(rr), "rr_opener_fold": statistics.fmean(p["opener_resp"] == "fold" for p in rr) if rr else None,
            "steal_n": len(st), "steal_all_fold": statistics.fmean(bool(p["all_fold"]) for p in st) if st else None,
            "steal_resp_fold": statistics.fmean(a == "fold" for a in sr) if sr else None}


def main():
    out = {}
    ctl = load("A_ctl")
    out["A_ctl_errors"] = check(ctl)
    # ---------------- Part A
    arms = [("reraise", "probe_reraise"), ("fourbet", "fourbet"), ("steal", "steal"), ("steal_all", "steal_all"), ("squeeze", "squeeze"), ("isolate", "isolate"),
            ("float", "float"), ("cbet_small", "cbet_small"), ("cbet_big", "cbet_big"), ("stab", "stab"), ("barrel", "barrel"), ("raise_bet", "raise_bet"),
            ("value_big", "value_big"), ("bb_defend", "bb_defend"), ("defender_call", None), ("defender_raise", None), ("skantbot8", None), ("ev2g_debug", None)]
    rows = {}
    print("## Part A: hero at five-ev2g table, minus control hero base_flags_off (BB/100)\n")
    print("| hero | diff [95%] | level [95%] | bust | fires/100 hero hands | hole |\n|---|---|---|---|---|---|")
    print("| control base_flags_off | - | %s | %.3f | - | - |" % (ci(level(ctl)), bust(ctl)))
    out["A_ctl"] = {"level": level(ctl), "bust": bust(ctl)}
    for name, feat in arms:
        recs = load("A_" + name)
        if recs is None: print("| %s | not run |" % name); continue
        err = check(recs); d = paired(recs, ctl); hh = hero_hands(recs)
        if feat:
            nf = sum(1 for r in recs for p in r.get("probe", []) if feat in p.get("feats", []))
            fires = "%.1f (%d)" % (100.0 * nf / hh, nf)
        elif name == "ev2g_debug":
            c = sum(r["dbg"][hero_of(r)]["counts"].get("ev.fired", 0) for r in recs); s = sum(r["dbg"][hero_of(r)]["counts"].get("evs.fired", 0) for r in recs)
            fires = "rr %.1f, steal %.1f" % (100.0 * c / hh, 100.0 * s / hh)
        else: fires = "n/a (no counters)"
        hole = d[0] >= 10 and d[1] > 0
        rows[name] = {"diff": d, "level": level(recs), "bust": bust(recs), "fires": fires, "hole": hole, "errors": err, "hero_hands": hh}
        print("| %s | %s | %s | %.3f | %s | %s |" % (name, ci(d), ci(level(recs)), bust(recs), fires, "HOLE" if hole else "no"))
    out["A"] = rows
    # opponent-side responses to a habit (atlas records, ev2g release opponents)
    print("\n### Responses of the five ev2g to each probe's firings (first response of each opponent until the hero acts again, same street)\n")
    print("| habit | firings | opponent fold share | firings where every responder folded | street preflop share |\n|---|---|---|---|---|")
    resp = {}
    for name, feat in arms:
        if not feat or name not in rows: continue
        recs = load("A_" + name)
        fl = [p for r in recs for p in r.get("probe", []) if feat in p.get("feats", []) and not p.get("bad_align")]
        acts, allf, pre = [], [], 0
        for p in fl:
            first = {}
            for b, a in p["resp"]: first.setdefault(b, a)
            acts += list(first.values())
            if first: allf.append(all(a == "fold" for a in first.values()))
            pre += p["street"] == "preflop"
        resp[name] = {"n": len(fl), "fold": statistics.fmean(a == "fold" for a in acts) if acts else None, "all_fold": statistics.fmean(allf) if allf else None}
        print("| %s | %d | %s | %s | %.2f |" % (name, len(fl), "%.3f" % resp[name]["fold"] if acts else "-", "%.3f" % resp[name]["all_fold"] if allf else "-", pre / len(fl) if fl else float("nan")))
    out["A_resp"] = resp
    # ---------------- Part B
    print("\n## Part B: ev2g_debug minus base_flags_off, five copies of x (BB/100)\n")
    print("| table | ev2g - base [95%] | ev2g level | base level | bust ev2g / base | rr fires/100 h 1-100 / 301-400 | steal fires/100 h 1-100 / 301-400 | opp fold when rung one fired (opener) | steal: all-fold / responder fold | holds up |\n|---|---|---|---|---|---|---|---|---|---|")
    Bt = {}
    for x in ["ev2g", "atlas_reraise", "atlas_steal_all", "atlas_fourbet", "defender_call", "defender_raise", "base_flags_off"]:
        A = load("A_ev2g_debug") if x == "ev2g" else load("B_%s_ev2g" % x)
        B = ctl if x == "ev2g" else load("B_%s_ctl" % x)
        if A is None or B is None: print("| %s | not run |" % x); continue
        errs = check(A) + check(B); d = paired(A, B)
        who = lambda b, r: b == hero_of(r)
        rr1, rr4 = band_rate(A, "rr", 0, 100, who), band_rate(A, "rr", 300, 400, who)
        s1, s4 = band_rate(A, "steal", 0, 100, who), band_rate(A, "steal", 300, 400, who)
        fr = fold_rates(A, who)
        hold = not (d[2] < -5)
        Bt[x] = {"diff": d, "lvlA": level(A), "lvlB": level(B), "bustA": bust(A), "bustB": bust(B), "rr": [rr1, rr4], "steal": [s1, s4], "fold": fr, "holds": hold, "errors": errs}
        fmt = lambda v: "-" if v is None else "%.3f" % v
        print("| %s | %s | %s | %s | %.3f / %.3f | %.1f (%d/%d) / %.1f (%d/%d) | %.1f (%d/%d) / %.1f (%d/%d) | %s (n=%d) | %s / %s (n=%d) | %s |" % (
            x, ci(d), ci(Bt[x]["lvlA"]), ci(Bt[x]["lvlB"]), bust(A), bust(B), rr1[0], rr1[1], rr1[2], rr4[0], rr4[1], rr4[2], s1[0], s1[1], s1[2], s4[0], s4[1], s4[2],
            fmt(fr["rr_opener_fold"]), fr["rr_n"], fmt(fr["steal_all_fold"]), fmt(fr["steal_resp_fold"]), fr["steal_n"], "yes" if hold else "NO"))
    out["B"] = Bt
    # ---------------- Part C
    print("\n## Part C: six of us (hero ev2g_debug + five ev2g) vs control (hero + five base_flags_off)\n")
    six, con = load("A_ev2g_debug"), load("B_base_flags_off_ctl")
    sixev = load("B_base_flags_off_ev2g")
    C = {}
    def players_left(recs):
        o = []
        for k in (100, 200, 300, 400):
            o.append(statistics.fmean(sum(1 for b in r["per_hand_net"] if 10000 + sum(r["per_hand_net"][b][:k]) > 0) for r in recs))
        return o
    def big_share(recs):
        tot = big = 0
        for r in recs:
            L = max(len(v) for v in r["per_hand_net"].values())
            for i in range(L):
                moved = sum(max(0, v[i]) for v in r["per_hand_net"].values() if i < len(v))
                tot += moved
                if moved >= 5000: big += moved
        return big / tot if tot else float("nan")
    def allbust(recs): return statistics.fmean(1.0 if v == 0 else 0.0 for r in recs for v in r["final_stacks"].values())
    for lab, recs in (("six of us", six), ("control", con)):
        C[lab] = {"players_left_100_200_300_400": players_left(recs), "hero_bust": bust(recs), "all_seat_bust": allbust(recs), "big_pot_share": big_share(recs)}
        print("%s: players left at 100/200/300/400 = %s; hero bust %.3f; all-seat bust %.3f; share of chips moved in hands with >= 5000 chips net transfer %.3f" % (
            lab, " / ".join("%.2f" % x for x in C[lab]["players_left_100_200_300_400"]), bust(recs), allbust(recs), C[lab]["big_pot_share"]))
    print("\nhero re-raises (rung one) and steals fired per 100 hero hands by band (hero ev2g_debug):\n")
    print("| table | rung | 1-100 | 101-200 | 201-300 | 301-400 |\n|---|---|---|---|---|---|")
    who = lambda b, r: b == hero_of(r)
    for lab, recs in (("six of us (A_ev2g_debug)", six), ("control table, hero ev2g_debug (stand-in)", sixev)):
        if recs is None: continue
        for kind in ("rr", "steal"):
            vals = [band_rate(recs, kind, lo, hi, who)[0] for lo, hi in BAND]
            C.setdefault(lab, {})[kind] = vals
            print("| %s | %s | %s |" % (lab, kind, " | ".join(f1(v) for v in vals)))
    out["C"] = C
    json.dump(out, open(S2 / "results/experiments/mirror/summary.json", "w"), indent=1, default=str)


main()
