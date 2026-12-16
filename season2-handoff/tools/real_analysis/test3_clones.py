"""Test 3: clone groups (statistical indistinguishability of sizes and frequencies) and reference-bot lookalikes.
Run: .venv/bin/python -I tools/real_analysis/test3_clones.py
Writes t3_pairs.csv, t3_groups.csv, t3_reference_match.csv."""
from __future__ import annotations

import csv
import math
import os
import sys
from collections import Counter, defaultdict

import numpy as np
from scipy.stats import chi2

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from tools.real_analysis import data as D, features as F, stats as S  # noqa: E402

MIN_HANDS = 300
FREQ = ["vpip", "pfr", "rfi_open", "limp", "t3", "f3", "cb", "fcb", "steal_def_fold", "fold_pre_raise", "fold_post_bet",
        "raise_post_bet", "bet_post"]
MIN_OPP = 30          # opportunities each side for a stat to be compared
MAX_SE_DIFF = 0.07    # a stat is compared only if the SE of the difference is below this (power guard)
MIN_STATS = 7
SIZE_GROUPS = [("open_any", 20), ("reraise_pre", 10), ("bet_post", 20)]


def stat_counts(events, bots, match_filter=None):
    """cnt[bot][stat] = [succ, opp] (match_filter: set of match ids to keep)."""
    cnt = {b: {s: [0, 0] for s in FREQ} for b in bots}
    for e in events:
        stat, b, m = e[0], e[1], e[2]
        if b in cnt and stat in cnt[b] and (match_filter is None or m in match_filter.get(b, ())):
            cnt[b][stat][0] += e[4]
            cnt[b][stat][1] += 1
    return cnt


def compare(ca, cb, ha, hb):
    """Return (n_stats, chi2_total, p_freq, max_abs_diff, size_info) or None if not enough comparable stats."""
    tot, k, mx = 0.0, 0, 0.0
    for s in FREQ:
        a, n1 = ca[s]
        b, n2 = cb[s]
        if n1 < MIN_OPP or n2 < MIN_OPP:
            continue
        p1, p2 = a / n1, b / n2
        pp = (a + b) / (n1 + n2)
        se = math.sqrt(max(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2, 1e-12))
        if se > MAX_SE_DIFF:
            continue
        v = pp * (1 - pp) * (1 / n1 + 1 / n2)
        z2 = (p1 - p2) ** 2 / v if v > 0 else 0.0
        tot += z2
        k += 1
        mx = max(mx, abs(p1 - p2))
    if k < MIN_STATS:
        return None
    p = float(chi2.sf(tot, k))
    sz_p, sz_n = 1.0, 0
    szmin = 1.0
    tvmax = 0.0
    for g, mn in SIZE_GROUPS:
        c1, c2 = ha.get(g, {}), hb.get(g, {})
        n1, n2 = sum(c1.values()), sum(c2.values())
        if n1 < mn or n2 < mn:
            continue
        vals = sorted(set(c1) | set(c2))
        tvmax = max(tvmax, 0.5 * sum(abs(c1.get(v, 0) / n1 - c2.get(v, 0) / n2) for v in vals))
        t = np.array([[c1.get(v, 0) for v in vals], [c2.get(v, 0) for v in vals]], float)
        keep = t.sum(0) >= 5
        if keep.sum() == 0:
            continue
        other = t[:, ~keep].sum(1, keepdims=True)
        t = np.hstack([t[:, keep], other]) if other.sum() > 0 else t[:, keep]
        if t.shape[1] < 2:
            gp = 1.0
        else:
            e = t.sum(1, keepdims=True) * t.sum(0, keepdims=True) / t.sum()
            x2 = float(((t - e) ** 2 / np.where(e > 0, e, 1)).sum())
            gp = float(chi2.sf(x2, t.shape[1] - 1))
        szmin = min(szmin, gp)
        sz_n += 1
    return k, tot, p, mx, szmin, sz_n, tvmax


def main():
    d = D.load()
    ev = S.load()["events"]
    hands = d["hands"]
    names = d["names"]
    bot_hands = D.bot_hand_counts(hands)
    bots = sorted([b for b, n in bot_hands.items() if n >= MIN_HANDS], key=lambda b: -bot_hands[b])
    evs, hn = F.build_events(hands)
    Hm = {k: F.hist_of(v) for k, v in evs.items()}
    tot = defaultdict(lambda: defaultdict(lambda: defaultdict(int)))
    bot_matches = defaultdict(list)
    for (m, b), h in Hm.items():
        bot_matches[b].append(m)
        for g, c in h.items():
            for v, k in c.items():
                tot[b][g][v] += k
    cnt = stat_counts(ev, bots)
    nm = {b: "|".join(str(x) for x in names.get(b, {}) if x) for b in bots}

    # ---- self-split calibration: the same program in two disjoint sets of matches
    def split_stats():
        out = []
        for b in bots:
            ms = sorted(set(bot_matches[b]))
            if len(ms) < 2:
                continue
            A, B = {b: set(ms[0::2])}, {b: set(ms[1::2])}
            ca, cb = stat_counts(ev, [b], A)[b], stat_counts(ev, [b], B)[b]
            ha, hb = defaultdict(dict), defaultdict(dict)
            for m in A[b]:
                for g, c in Hm[(m, b)].items():
                    for v, k in c.items():
                        ha[g][v] = ha[g].get(v, 0) + k
            for m in B[b]:
                for g, c in Hm[(m, b)].items():
                    for v, k in c.items():
                        hb[g][v] = hb[g].get(v, 0) + k
            r = compare(ca, cb, ha, hb)
            if r:
                out.append(r)
        return out
    selfs = split_stats()
    def feat(r):
        return (r[1] / r[0], r[3], r[6] if r[5] > 0 else None)   # chi2 per stat, max abs freq diff, size TV
    sf = [feat(r) for r in selfs]
    Q = {}
    for lvl in (0.75, 0.9):
        Q[lvl] = (float(np.quantile([x[0] for x in sf], lvl)), float(np.quantile([x[1] for x in sf], lvl)),
                  float(np.quantile([x[2] for x in sf if x[2] is not None], lvl)))
    print(f"self-split (same program, disjoint matches) n={len(selfs)}; chi2/stat quantiles 50/75/90 =", [round(float(np.quantile([x[0] for x in sf], q)), 2) for q in (.5, .75, .9)])
    print("  calibrated thresholds (chi2/stat, max freq diff, size TV):", {k: tuple(round(v, 3) for v in t) for k, t in Q.items()})
    # ---- pairwise
    pairs = {}
    for i, a in enumerate(bots):
        for b in bots[i + 1:]:
            r = compare(cnt[a], cnt[b], tot[a], tot[b])
            if r is not None:
                pairs[(a, b)] = r
    n_pairs_total = len(bots) * (len(bots) - 1) // 2
    print(f"bots {len(bots)}; pairs {n_pairs_total}; pairs with >= {MIN_STATS} comparable stats: {len(pairs)}")
    naive = [k for k, r in pairs.items() if r[2] > 0.05 and r[4] > 0.05]
    print(f"naive chi-square indistinguishable (p>.05 on frequencies and sizes): {len(naive)} pairs")
    def passes(r, lvl):
        f = feat(r)
        q = Q[lvl]
        if f[0] > q[0] or f[1] > q[1]:
            return False
        if f[2] is not None and f[2] > q[2]:
            return False
        return True
    # same-name positive controls
    byname = defaultdict(list)
    for b in bots:
        for n in names.get(b, {}):
            if n:
                byname[n].append(b)
    same = [(a, b) for n, L in byname.items() for i, a in enumerate(L) for b in L[i + 1:]]
    def adjacency(edges):
        adj = defaultdict(set)
        for a, b in edges:
            adj[a].add(b); adj[b].add(a)
        return adj
    def cliques(adj):
        remaining = set(adj)
        out = []
        while remaining:
            seed = max(sorted(remaining), key=lambda x: len(adj[x] & remaining))
            grp, cand = {seed}, adj[seed] & remaining
            while cand:
                nxt = max(sorted(cand), key=lambda x: len(adj[x] & cand))
                grp.add(nxt)
                cand &= adj[nxt]
            out.append(sorted(grp))
            remaining -= grp
        return out
    def comps(adj):
        seen, out = set(), []
        for s0 in adj:
            if s0 in seen:
                continue
            st_, comp = [s0], set()
            while st_:
                x = st_.pop()
                if x in comp:
                    continue
                comp.add(x)
                st_.extend(adj[x] - comp)
            seen |= comp
            out.append(sorted(comp))
        return out
    def inert(b):
        c = cnt[b]
        return c["vpip"][0] / max(c["vpip"][1], 1) < 0.05
    summary = {}
    for lvl in (0.75, 0.9):
        edges = [k for k, r in pairs.items() if passes(r, lvl)]
        adj = adjacency(edges)
        G = cliques(adj)
        C = comps(adj)
        Gnt = [g for g in G if not all(inert(b) for b in g)]
        hit = sum(1 for a, b in same if (a, b) in pairs and passes(pairs[(a, b)], lvl) or (b, a) in pairs and passes(pairs[(b, a)], lvl))
        testable = sum(1 for a, b in same if (a, b) in pairs or (b, a) in pairs)
        summary[lvl] = dict(pairs=len(edges), cliques=len(G), largest_clique=max((len(g) for g in G), default=0),
                            bots_in_cliques=sum(len(g) for g in G), comps=len(C), largest_comp=max((len(g) for g in C), default=0),
                            cliques_noninert=len(Gnt), largest_noninert=max((len(g) for g in Gnt), default=0), same_name_hits=f"{hit}/{testable}")
        print(f"level {int(lvl*100)}% (a true same-program split passes {int(lvl*100)}% of the time):", summary[lvl])
        if lvl == 0.9:
            Gkeep = G
            for g in sorted(Gnt, key=lambda g: -len(g))[:6]:
                print("   group:", [(nm[b][:12], bot_hands[b], round(cnt[b]['vpip'][0] / cnt[b]['vpip'][1], 2), round(cnt[b]['pfr'][0] / cnt[b]['pfr'][1], 2)) for b in g])
        else:
            G75 = G
    # ---- tighter: identical exact modal sizes (each mode share >= 0.8, >= 10 events, >= 2 fields compared) + frequencies within the 75% tolerance
    def modal(b):
        out = {}
        for g in ("open_any", "reraise_pre", "bet_post"):
            c = tot[b].get(g)
            if not c:
                continue
            n = sum(c.values())
            v, k = max(c.items(), key=lambda t: t[1])
            if n >= 10 and k / n >= 0.8:
                out[g] = v
        return out
    mod = {b: modal(b) for b in bots}
    edges = []
    for (a, b), r in pairs.items():
        f = feat(r)
        if f[0] > Q[0.75][0] or f[1] > Q[0.75][1]:
            continue
        common = [g for g in mod[a] if g in mod[b]]
        if len(common) >= 2 and all(mod[a][g] == mod[b][g] for g in common):
            edges.append((a, b))
    adj = adjacency(edges)
    G2 = cliques(adj)
    print(f"tight twins (same exact modal sizes on >=2 fields, frequencies within the 75% tolerance): {len(edges)} pairs, {len(G2)} groups, largest {max((len(g) for g in G2), default=0)}, bots {sum(len(g) for g in G2)}")
    for g in sorted(G2, key=lambda g: -len(g))[:5]:
        print("   twins:", [(nm[b][:12], bot_hands[b]) for b in g], {k: v for k, v in mod[g[0]].items()})
    # expected spurious: a random pair of different programs passes at rate?  pass rate among all testable pairs:
    for lvl in (0.75, 0.9):
        print(f"  pass rate over all testable pairs at level {int(lvl*100)}: {summary[lvl]['pairs']}/{len(pairs)} = {100*summary[lvl]['pairs']/len(pairs):.2f}%")
    gid = {}
    for i, g in enumerate(sorted(Gkeep, key=lambda g: -len(g))):
        for b in g:
            gid[b] = i
    with open(os.path.join(D.AN, "t3_groups.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["level", "group", "size", "bot_id", "name", "hands", "vpip", "pfr", "inert"])
        for lvl, GG in ((75, G75), (90, Gkeep)):
            for i, g in enumerate(sorted(GG, key=lambda g: -len(g))):
                for b in g:
                    c = cnt[b]
                    w.writerow([lvl, i, len(g), b, nm[b], bot_hands[b], round(c['vpip'][0] / c['vpip'][1], 3), round(c['pfr'][0] / c['pfr'][1], 3), int(inert(b))])
    reference_match(d, bots, bot_hands, names, cnt)



def clamp(v, a):
    return min(max(v, a["min_raise_to"]), a["stack"] + a["have"])


def best_threshold(xs, call):
    """Best single threshold on x (call iff x <= t): returns (accuracy, t_low, t_high) with the t interval of ties."""
    order = np.argsort(xs)
    x = np.asarray(xs)[order]
    c = np.asarray(call)[order].astype(int)
    n = len(x)
    # predict call for the first k (smallest x); correct = calls in first k + folds after
    cum_call = np.concatenate([[0], np.cumsum(c)])
    cum_fold_after = (n - c.sum()) - np.concatenate([[0], np.cumsum(1 - c)])
    acc = (cum_call + cum_fold_after) / n
    k = int(np.argmax(acc))
    lo = x[k - 1] if k > 0 else 0.0
    hi = x[k] if k < n else 1.0
    return float(acc[k]), float(lo), float(hi)


def reference_match(d, bots, bot_hands, names, cnt):
    hands = d["hands"]
    A = defaultdict(list)
    for h in hands:
        for a in h["acts"]:
            if a["action"] not in ("small_blind", "big_blind"):
                A[a["bot"]].append(a)
    rows = []
    for b in bots:
        L = A[b]
        faced = [a for a in L if a["to_call"] > 0 and a["action"] in ("fold", "call")]
        rs = [a for a in L if a["action"] in ("raise", "all_in") and a["aggr"]]
        free_fold = sum(1 for a in L if a["to_call"] == 0 and a["action"] == "fold")
        folds = sum(1 for a in L if a["action"] == "fold")
        r = dict(bot_id=b, name="|".join(str(x) for x in names.get(b, {}) if x), hands=bot_hands[b], decisions=len(L),
                 faced=len(faced), raises=len(rs), free_fold=free_fold, folds=folds, family="", verdict="")
        if len(faced) >= 100:
            x = [a["to_call"] / a["pot"] for a in faced]
            call = [a["action"] == "call" for a in faced]
            acc, lo, hi = best_threshold(x, call)
            r["thr_acc"], r["thr_lo"], r["thr_hi"] = round(acc, 4), round(lo, 4), round(hi, 4)
            r["acc_third"] = round(float(np.mean([(a["action"] == "call") == (3 * a["to_call"] <= a["pot"]) for a in faced])), 4)
            r["acc_quarter"] = round(float(np.mean([(a["action"] == "call") == (a["to_call"] < 0.25 * a["pot"]) for a in faced])), 4)
        pre = [a for a in rs if a["street"] == 0 and a["action"] == "raise"]
        post = [a for a in rs if a["street"] > 0 and a["to_call"] == 0 and a["action"] == "raise"]
        r["n_pre_raise"], r["n_post_bet"] = len(pre), len(post)
        r["shark_pre_3mr"] = round(sum(clamp(3 * a["min_raise_to"], a) == a["raise_to"] for a in pre) / len(pre), 3) if pre else ""
        r["shark_post_06pot"] = round(sum(clamp(int(a["pot"] * 0.6), a) == a["raise_to"] for a in post) / len(post), 3) if post else ""
        r["template_3pot"] = round(sum(clamp(3 * a["pot"], a) == a["raise_to"] for a in rs) / len(rs), 3) if rs else ""
        fp = [a for a in faced if a["street"] > 0]
        r["shark_postcall_viol"] = round(float(np.mean([(a["action"] == "call" and a["to_call"] / a["pot"] > 0.25) or
                                                         (a["action"] == "fold" and a["to_call"] / a["pot"] <= 0.15) for a in fp])), 4) if len(fp) >= 30 else ""
        r["aggr_234"] = round(sum(any(clamp(k * a["min_raise_to"], a) == a["raise_to"] for k in (2, 3, 4)) for a in rs if a["action"] == "raise") / max(1, sum(1 for a in rs if a["action"] == "raise")), 3) if rs else ""
        # classification
        fam, ver = "", ""
        if "thr_acc" in r and len(rs) == 0 and free_fold == 0:
            if r["acc_third"] >= 0.995:
                fam, ver = "pot_odds_1/3 (mathematician = ref_bot_2)", "exact"
            elif r["acc_quarter"] >= 0.995:
                fam, ver = "template skeleton (call iff owed<0.25 pot), no raises", "edited"
            elif r["thr_acc"] >= 0.97:
                fam, ver = f"threshold caller, t~{(r['thr_lo']+r['thr_hi'])/2:.2f}", "edited"
        if r["shark_pre_3mr"] != "" and r["shark_post_06pot"] != "" and len(pre) >= 5 and len(post) >= 5 and r["shark_pre_3mr"] >= 0.97 and r["shark_post_06pot"] >= 0.97:
            fam = "shark"
            ver = "exact" if (r["shark_postcall_viol"] != "" and r["shark_postcall_viol"] <= 0.01) else "edited"
        elif (len(pre) >= 5 and r["shark_pre_3mr"] != "" and r["shark_pre_3mr"] >= 0.97) or (len(post) >= 20 and r["shark_post_06pot"] != "" and r["shark_post_06pot"] >= 0.97):
            fam, ver = "shark (one of its two sizes)", "edited"
        if r["template_3pot"] != "" and len(rs) >= 3 and r["template_3pot"] >= 0.97 and "acc_quarter" in r and r["acc_quarter"] >= 0.97:
            fam, ver = "template", "exact" if r["acc_quarter"] >= 0.995 else "edited"
        if folds == 0 and len(L) >= 100:
            fam, ver = "aggressor-like (never folds)", "edited" if (r["aggr_234"] != "" and r["aggr_234"] >= 0.5) else "never-folds only"
        r["family"], r["verdict"] = fam, ver
        rows.append(r)
    cols = sorted({k for r in rows for k in r}, key=lambda k: list(rows[0]).index(k) if k in rows[0] else 99)
    with open(os.path.join(D.AN, "t3_reference_match.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    ex = [r for r in rows if r["verdict"] == "exact"]
    ed = [r for r in rows if r["verdict"] == "edited"]
    print(f"\nreference-bot lookalikes among {len(bots)} bots with >= {MIN_HANDS} hands: exact {len(ex)}, lightly edited / same skeleton {len(ed)}")
    for r in ex + ed:
        print("  ", r["verdict"], "|", r["family"], "|", r["name"], r["hands"], "hands; raises", r["raises"], "faced", r["faced"],
              "acc1/3", r.get("acc_third"), "acc.25", r.get("acc_quarter"), "thr", r.get("thr_acc"))
    print("never-fold bots:", sum(1 for r in rows if r["folds"] == 0 and r["decisions"] >= 100))


if __name__ == "__main__":
    main()
