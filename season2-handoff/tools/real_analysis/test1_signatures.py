"""Test 1: sizing signatures and recognition from the first N hands.
Run: .venv/bin/python -I tools/real_analysis/test1_signatures.py
Writes data/real_s1/analysis/signatures.csv, t1_recognition.csv, t1_signature_groups.csv."""
from __future__ import annotations

import csv
import math
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from tools.real_analysis import data as D, features as F  # noqa: E402

NS = [10, 20, 40, 80]
MIN_HANDS = 300


def add_hist(a, b, sign=1):
    for g, c in b.items():
        for v, k in c.items():
            a[g][v] += sign * k


def sig_key(M, fields):
    return tuple((M[g][0] if g in M else None) for g in fields)


def main():
    d = D.load()
    hands = d["hands"]
    names = d["names"]
    ev, hn = F.build_events(hands)
    bot_hands = D.bot_hand_counts(hands)
    # per (match, bot) hist
    H = {k: F.hist_of(v) for k, v in ev.items()}
    for k in hn:
        H.setdefault(k, defaultdict(Counter))
    tot = defaultdict(lambda: defaultdict(Counter))
    bot_matches = defaultdict(set)
    for (m, b), h in H.items():
        add_hist(tot[b], h)
        bot_matches[b].add(m)
    bots = sorted([b for b, n in bot_hands.items() if n >= MIN_HANDS], key=lambda b: -bot_hands[b])

    # ---------- signatures
    fields_strict = ["open_any"] + [f"open_{p}" for p in F.POS5] + ["reraise_pre", "reraise_post", "bet_post"]
    fields_coarse = ["open_any", "reraise_pre", "bet_post"]
    sig, keys, keyc = {}, {}, {}
    for b in bots:
        M = F.modes(tot[b])
        sig[b] = M
        keys[b] = sig_key(M, fields_strict)
        keyc[b] = sig_key(M, fields_coarse)
    def informative(k):
        return sum(1 for x in k if x is not None)
    def analyse(keyf, minfields, label):
        inf = [b for b in bots if informative(keyf[b]) >= minfields]
        cnt = Counter(keyf[b] for b in inf)
        uniq = [b for b in inf if cnt[keyf[b]] == 1]
        return label, len(inf), len(cnt), len(uniq), cnt
    res = {}
    for keyf, mf, label in [(keys, 3, "strict: 9 fields, >=3 defined"), (keyc, 2, "coarse: open/reraise/bet, >=2 defined"),
                            (keyc, 3, "coarse: all three defined")]:
        res[label] = analyse(keyf, mf, label)
    # compatibility-based sharing: some other bot agrees on every field defined in both, with >=3 fields compared
    def compat_shared(b):
        for o in bots:
            if o == b:
                continue
            cmp_ = [(x, y) for x, y in zip(keys[b], keys[o]) if x is not None and y is not None]
            if len(cmp_) >= 3 and all(x == y for x, y in cmp_):
                return o
        return None
    comp = {b: compat_shared(b) for b in bots if informative(keys[b]) >= 3}
    n_comp_unique = sum(1 for v in comp.values() if v is None)

    print(f"bots with >= {MIN_HANDS} hands: {len(bots)}")
    for label, (_, ninf, ndist, nuniq, cnt) in res.items():
        print(f"[{label}] informative bots {ninf}; distinct signatures {ndist}; bots whose signature no other shares {nuniq} ({100*nuniq/max(ninf,1):.0f}%); largest shared group {max(cnt.values())}")
    print(f"[compatibility, >=3 shared fields] bots compared {len(comp)}; no compatible other bot {n_comp_unique} ({100*n_comp_unique/len(comp):.0f}%)")

    # concentration stats
    conc = [sig[b]["open_any"][1] for b in bots if "open_any" in sig[b]]
    print(f"open_any mode share: median {sorted(conc)[len(conc)//2]:.2f}, share of bots >=0.9: {sum(1 for c in conc if c>=0.9)/len(conc):.2f} (n={len(conc)})")

    # ---------- signatures.csv
    gid = {k: i for i, k in enumerate(sorted({keys[b] for b in bots if informative(keys[b]) >= 3}, key=str))}
    cnt_strict = Counter(keys[b] for b in bots if informative(keys[b]) >= 3)
    rows = []
    for b in bots:
        r = dict(bot_id=b, name="|".join(str(n) for n in names.get(b, {}) if n) or "", hands=bot_hands[b], matches=len(bot_matches[b]))
        for g in fields_strict:
            M = sig[b].get(g)
            r[f"{g}_n"] = sum(tot[b][g].values()) if g in tot[b] else 0
            r[f"{g}_mode"] = M[0] if M else ""
            r[f"{g}_share"] = round(M[1], 3) if M else ""
            r[f"{g}_mode2"] = M[3] if M and M[3] is not None else ""
        r["informative_fields"] = informative(keys[b])
        r["sig_key_strict"] = "|".join("" if x is None else str(x) for x in keys[b])
        r["sig_group_strict"] = gid.get(keys[b], "") if informative(keys[b]) >= 3 else ""
        r["n_bots_same_strict_sig"] = cnt_strict[keys[b]] if informative(keys[b]) >= 3 else ""
        r["sig_unique_strict"] = int(cnt_strict[keys[b]] == 1) if informative(keys[b]) >= 3 else ""
        r["compatible_other"] = (comp.get(b) or "")[:8] if b in comp else ""
        rows.append(r)
    path = os.path.join(D.AN, "signatures.csv")
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("wrote", path, len(rows))

    # ---------- recognition simulation (leave-one-match-out gallery)
    name_of = {b: (next((n for n in names.get(b, {}) if n), None)) for b in names}
    matches = sorted({m for (m, _) in H})
    # global background for smoothing per group
    glob = defaultdict(Counter)
    for b in tot:
        for g, c in tot[b].items():
            glob[g].update(c)
    gtot = {g: sum(c.values()) for g, c in glob.items()}
    results = {N: dict(sig=[], lik=[], sig3=[], lik3=[], liknm=[], cover=[]) for N in NS}
    gallery_bots = set(bots)
    ALPHA = 2.0

    def lik_score(qh, ref_h, ref_n_by_g):
        s = 0.0
        for g, c in qh.items():
            rc = ref_h.get(g, {})
            rn = ref_n_by_g.get(g, 0)
            for v, k in c.items():
                bg = (glob[g].get(v, 0) + 0.5) / (gtot[g] + 0.5 * (len(glob[g]) + 1))
                p = (rc.get(v, 0) + ALPHA * bg) / (rn + ALPHA)
                s += k * math.log(p)
        return s

    def sig_dist(qM, cM):
        mism, tot_f = 0.0, 0
        for g, qv in qM.items():
            tot_f += 1
            cv = cM.get(g)
            if cv is None or cv[0] != qv[0]:
                mism += 1
        return mism / tot_f if tot_f else None

    per_query = []
    for M in matches:
        # gallery excluding match M
        gal = {}
        for b in gallery_bots | {b for (m, b) in H if m == M}:
            g_h = defaultdict(Counter)
            add_hist(g_h, tot[b])
            if (M, b) in H:
                add_hist(g_h, H[(M, b)], sign=-1)
            nh = bot_hands[b] - hn.get((M, b), 0)
            if nh < 150:
                continue
            gal[b] = (g_h, F.modes(g_h), {g: sum(c.values()) for g, c in g_h.items()}, nh)
        for (m, b), nh_m in list(hn.items()):
            if m != M or b not in gal:
                continue
            for N in NS:
                if nh_m < N:
                    continue
                qh = F.hist_of(ev.get((m, b), []), upto=N)
                nq = sum(sum(c.values()) for c in qh.values())
                qM = F.modes(qh, min_n=1)
                res_ = results[N]
                res_["cover"].append((b, nq > 0))
                if nq == 0:
                    res_["sig"].append((b, 0.0)); res_["lik"].append((b, 0.0)); res_["sig3"].append((b, 0.0)); res_["lik3"].append((b, 0.0)); res_["liknm"].append((b, 0.0))
                    continue
                dist = {c: sig_dist(qM, gal[c][1]) for c in gal}
                best = min(v for v in dist.values())
                tied = [c for c, v in dist.items() if abs(v - best) < 1e-12]
                res_["sig"].append((b, (1 / len(tied)) if b in tied else 0.0))
                order = sorted(dist, key=lambda c: dist[c])
                # top-3 with ties expected: rank = number strictly better +1.. approximate by sorting with deterministic ties
                better = sum(1 for v in dist.values() if v < dist[b] - 1e-12)
                tie_n = sum(1 for v in dist.values() if abs(v - dist[b]) < 1e-12)
                res_["sig3"].append((b, max(0.0, min(1.0, (3 - better) / tie_n)) if better < 3 else 0.0))
                sc = {c: lik_score(qh, gal[c][0], gal[c][2]) for c in gal}
                best = max(sc.values())
                tied = [c for c, v in sc.items() if abs(v - best) < 1e-9]
                res_["lik"].append((b, (1 / len(tied)) if b in tied else 0.0))
                better = sum(1 for v in sc.values() if v > sc[b] + 1e-9)
                tie_n = sum(1 for v in sc.values() if abs(v - sc[b]) < 1e-9)
                res_["lik3"].append((b, max(0.0, min(1.0, (3 - better) / tie_n)) if better < 3 else 0.0))
                # name-level credit: any bot id carrying the same name
                nm = name_of.get(b)
                bestc = [c for c, v in sc.items() if abs(v - best) < 1e-9]
                okname = sum(1 for c in bestc if c == b or (nm and name_of.get(c) == nm)) / len(bestc)
                res_["liknm"].append((b, okname))
    out = []
    print("\nRecognition (leave-one-match-out gallery; queries = bot-in-held-out-match with >=N hands and >=150 hands elsewhere)")
    print("N, queries, bots, coverage(>=1 size event), sig-mode top1, sig top3, likelihood top1, lik top3, lik top1 name-level, per-bot mean lik top1")
    for N in NS:
        r = results[N]
        nq = len(r["sig"])
        def mean(x):
            return sum(v for _, v in x) / len(x) if x else float("nan")
        perbot = defaultdict(list)
        for b, v in r["lik"]:
            perbot[b].append(v)
        pb = sum(sum(v) / len(v) for v in perbot.values()) / len(perbot)
        cov = sum(1 for _, c in r["cover"] if c) / len(r["cover"])
        row = dict(N=N, queries=nq, bots=len(perbot), coverage=round(cov, 3), sig_top1=round(mean(r["sig"]), 3),
                   sig_top3=round(mean(r["sig3"]), 3), lik_top1=round(mean(r["lik"]), 3), lik_top3=round(mean(r["lik3"]), 3),
                   lik_top1_name=round(mean(r["liknm"]), 3), lik_top1_perbot=round(pb, 3), gallery=len(gal))
        # binomial half-width for lik_top1
        p = row["lik_top1"]; row["lik_top1_se"] = round(math.sqrt(p * (1 - p) / nq), 3)
        out.append(row)
        print(row)
    with open(os.path.join(D.AN, "t1_recognition.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)


if __name__ == "__main__":
    main()
