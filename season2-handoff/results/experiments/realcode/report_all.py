"""Batch A and B tables -> report_ab.md / report_ab.json   (run: ../../../.venv/bin/python report_all.py)"""
import json, statistics, calendar, time
from collections import Counter
from arc import *
from report_b import rung_rows
REB = calendar.timegm((2026, 12, 16, 0, 18, 41))
def rr(f): return "%.1f" % f if f is not None else "-"
def pct(f): return "%.0f%%" % (100 * f) if f is not None else "-"
def starts(name, scn):
    """estimated start time of every match: run start + wall of the earlier matches of the same pool slot (matches.jsonl is in completion order)"""
    out = {}
    for nm in (name, name + "_retry", name + "_ext"):
        d = S2 / "results/runs" / ("rc_%s_%s" % (nm, scn))
        if not (d / "matches.jsonl").exists(): continue
        t0 = json.loads((d / "run_meta.json").read_text())["started"]
        acc = {}
        for l in (d / "matches.jsonl").read_text().splitlines():
            r = json.loads(l); sl = r.get("slot")
            s = t0 + acc.get(sl, 0.0); acc[sl] = acc.get(sl, 0.0) + r["wall_s"]
            out[r["key"]] = (s, r)
    return out
L = []; J = {}
# ---------------- Batch A
L += ["## Batch A: anchors on develop_strong (seeds 1-24, 6 rotations, 400 hands, docker-pool)", "",
      "| hero | BB/100 [95% over 24 seeds] | bust rate | matches (failed) | matches with any bot error | third-party timeouts | hero slowest decision (host round trip) |", "|---|---|---|---|---|---|---|"]
for nm, lab in (("A_skb8", "skantbot8"), ("A_goku", "goku (clarkechong)")):
    r = load(nm, "develop_strong"); g = integrity(r); b = bb(r)
    L.append("| %s | %s | %.3f | %d (%d) | %d | %d | %.3f s |" % (lab, fmt(b[0]), bust(r), g["matches"], g["failed"], g["with_error"], sum(v for k, v in g["timeouts"].items() if k != "hero"), g["hero_max_s"]))
L += ["", "Opponents' own mean result, BB/100 (mean over matches; interval over seeds):", "", "| opponent | vs skantbot8 | vs goku |", "|---|---|---|"]
def oppint(nm):
    d = by_seed(load(nm, "develop_strong")); acc = {}
    for s, v in d.items():
        for k in v.values():
            for b, c in k["chip_delta"].items():
                if b != "hero": acc.setdefault(b, {}).setdefault(s, []).append(c / H)
    return {b: boot([statistics.fmean(x) for x in v.values()]) for b, v in acc.items()}
oa, og = oppint("A_skb8"), oppint("A_goku")
for b in sorted(oa): L.append("| %s | %s | %s |" % (b, fmt(oa[b]), fmt(og[b])))
a = by_seed(load("A_skb8", "develop_strong")); bs = by_seed(load("base", "develop_strong"))
same = sum(1 for s in a for k in a[s] if s in bs and hero_chips(a[s][k]) == hero_chips(bs[s][k])); ph = sum(1 for s in a for k in a[s] if s in bs and a[s][k]["per_hand_net"]["hero"] == bs[s][k]["per_hand_net"]["hero"])
tot = sum(1 for s in a for k in a[s] if s in bs)
L += ["", "skantbot8 vs base_flags_off on the same 144 matches (develop_strong): identical final chips in %d of %d, identical per-hand results in %d of %d." % (same, tot, ph, tot)]
J["A"] = {"identical_chips": same, "identical_perhand": ph, "of": tot}
# ---------------- Batch B
arms = (("ev2", "ev2 (both rungs)"), ("ev2_steal", "ev2_steal (steal only)"), ("ev2_r12", "ev2_r12 (re-raise only)"))
L += ["", "## Batch B: arm minus base_flags_off (seeds 1-24; extension to 1-48 for base and ev2 where noted)", "",
      "| arm | table | seeds | diff BB/100 [95%] | A / base BB/100 | bust A / base | rung-one fires /100 | opener fold rate when fired | re-raises after hand 100 per match | steal fires /100 | steal responder fold / all-fold | matches failed (A, base) |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
for scn, tn in (("develop_field", "SOFT"), ("develop_strong", "TOUGH")):
    base = load("base", scn)
    for arm, lab in arms:
        ar = load(arm, scn)
        for ext in ((False, True) if arm == "ev2" else (False,)):
            seeds = set(range(1, 49)) if ext else set(range(1, 25))
            d, n, cm = diff(ar, base, seeds); s = set(cm); w = (d[2] - d[1]) / 2
            x = rung_rows(ar, s); ga, gb = integrity(ar), integrity(base)
            L.append("| %s | %s | %s | %s (half-width %.1f) | %.1f / %.1f | %.3f / %.3f | %s | %s | %s | %s | %s / %s | %d, %d |" % (
                lab, tn, "1-48 (%d)" % n if ext else "1-24 (%d)" % n, fmt(d), w, bb(ar, s)[0][0], bb(base, s)[0][0], bust(ar, s), bust(base, s),
                rr(x["rung1_fired_per100"]), pct(x["rung1_opener_fold_rate"]), rr(x["reraises_after_hand100_per_match"]), rr(x["steal_fired_per100"]),
                pct(x["steal_responder_fold_rate"]), pct(x["steal_all_fold_rate"]), ga["failed"], gb["failed"]))
            J["%s|%s|%s" % (arm, scn, "48" if ext else "24")] = {"diff": d, "n": n, "half": w, "rows": x}
# ---------------- bars
def dd(arm, scn, k): return J["%s|%s|%s" % (arm, scn, k)]["diff"]
ext = {s: J["ev2|%s|24" % s]["half"] > 10 for s in ("develop_field", "develop_strong")}
k = lambda s: "48" if ext[s] else "24"
b1, b2 = dd("ev2", "develop_field", k("develop_field")), dd("ev2", "develop_strong", k("develop_strong"))
L += ["", "Extension rule (ev2 half-width above 10): fired SOFT=%s TOUGH=%s (24-seed half-widths %.1f, %.1f); the verdicts use the 48-seed rows where it fired." % (ext["develop_field"], ext["develop_strong"], J["ev2|develop_field|24"]["half"], J["ev2|develop_strong|24"]["half"]),
      "- B1 (ev2 minus base on SOFT >= +5, lower end > 0): %s -> **%s**" % (fmt(b1), "PASS" if b1[0] >= 5 and b1[1] > 0 else "FAIL"),
      "- B2 (ev2 minus base on TOUGH >= -3): %s -> **%s**" % (fmt(b2), "PASS" if b2[0] >= -3 else "FAIL")]
b3 = [(arm, s, dd(arm, s, "24")) for arm in ("ev2_steal", "ev2_r12") for s in ("develop_field", "develop_strong")]
L.append("- B3 (each single rung, each table >= -5, point estimates): " + "; ".join("%s %s %s" % (a_, "SOFT" if s == "develop_field" else "TOUGH", fmt(d)) for a_, s, d in b3) + " -> **%s**" % ("PASS" if all(d[0] >= -5 for _, _, d in b3) else "FAIL"))
# ---------------- steal field before/after rebuild
st = starts("ev2_steal", "develop_field"); bsd = {(r["spec"]["tag"]["seed"], r["spec"]["tag"]["rot"]): r for r in load("base", "develop_field") if r["status"] == "ok"}
grp = {"before": {}, "after": {}}
for key, (t, r) in st.items():
    if r["status"] != "ok": continue
    tg = r["spec"]["tag"]; kk = (tg["seed"], tg["rot"])
    if kk in bsd: grp["before" if t < REB else "after"].setdefault(tg["seed"], []).append(hero_chips(r) - hero_chips(bsd[kk]))
L += ["", "ev2_steal SOFT split by estimated match start vs 00:18:41 (start = run start + wall of earlier matches in the same slot; retry run excluded from 'before/after' only if absent): " +
      "; ".join("%s: %d matches, diff %s" % (g, sum(len(v) for v in d_.values()), fmt(boot([statistics.fmean(v) / H for v in d_.values()]))) for g, d_ in grp.items())]
# ---------------- rebuild census
cen = {}
for arm, scn in [(a_, s) for a_, _ in arms for s in ("develop_field", "develop_strong")] + [("base", "develop_field"), ("base", "develop_strong"), ("A_skb8", "develop_strong"), ("A_goku", "develop_strong")]:
    st = starts(arm, scn); n_after = sum(1 for t, r in st.values() if t >= REB); win = [r for t, r in st.values() if r["status"] == "ok" and REB - 300 <= t <= REB + 300]
    cen["%s/%s" % (arm, scn)] = (len(st), n_after, len(win), sum(1 for r in win if any(r.get("bot_errors", {}).get("hero", []))))
L += ["", "Rebuild census (estimated starts): " + "; ".join("%s: %d matches, %d started after, %d in the +-5 min window (hero error/timeout in %d)" % ((k_,) + v) for k_, v in cen.items() if v[1] or v[2])]
open("report_ab.md", "w").write("\n".join(L) + "\n"); json.dump(J, open("report_ab.json", "w"), default=str, indent=1)
print("\n".join(L))
