"""F1: value of a stack, V = mean final stack (BB) by (hand band, stack band [, players-left band]); first entry per match (and seat) per cell;
bootstrap over matches. e* = V(s)/V(2s) (all-in for the stack against a cover) and (V(s)-V(s/2))/(V(2s)-V(s/2)) (lose half vs double).
nice -n 19 .venv/bin/python results/experiments/forecast/autopsy/f1_value.py  (from season2-handoff). Writes out_f1.md. No new matches."""
import gzip, json, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; R = HERE.parent; S2 = R.parents[2]
HB = [("0-49", 0, 49), ("50-99", 50, 99), ("100-149", 100, 149), ("150-249", 150, 249), ("250+", 250, 10**6)]
SB = [("<=25", 0, 25), ("25-60", 25, 60), ("60-90", 60, 90), ("90-110", 90, 110), ("110-160", 110, 160), ("160-250", 160, 250), ("250-400", 250, 400), (">400", 400, 1e9)]
PB = [("6-5", 5, 6), ("4", 4, 4), ("3-2", 2, 3)]
MINN = 15; NB = 400
def hband(h): return next(n for n, lo, hi in HB if lo <= h <= hi)
def sband(bb): return next(n for n, lo, hi in SB if (lo < bb <= hi) or (lo == 0 and bb <= hi))
def pband(k): return next(n for n, lo, hi in PB if lo <= k <= hi)

def load_matches(path):
    out = []
    sys.path.insert(0, str(S2))
    from bench.runs import read_records
    for r in read_records(path, ok_only=True):
        ids = r["spec"]["ids"]; H = r["n_hands_played"]; st = {}
        for b in ids:
            s, v = 10000, []
            for x in r["per_hand_net"][b][:H]: v.append(s); s += x
            assert s == r["final_stacks"][b]; st[b] = v
        out.append(dict(ids=ids, H=H, st=st, final=r["final_stacks"], dealt=[sum(1 for b in ids if st[b][h] > 0) for h in range(H)]))
    return out

def observe(M, who):
    """cells: key -> (match idx array, value array). who(b, m) -> bool for subject seats"""
    cells = defaultdict(lambda: ([], []))
    for i, m in enumerate(M):
        for b in m["ids"]:
            if not who(b): continue
            seen = set(); fin = m["final"][b] / 100.0
            for h in range(m["H"]):
                s = m["st"][b][h]
                if s <= 0: continue
                k1 = (hband(h), sband(s / 100.0), None); k2 = (hband(h), sband(s / 100.0), pband(m["dealt"][h]))
                for k in (k1, k2):
                    if k not in seen:
                        seen.add(k); cells[k][0].append(i); cells[k][1].append(fin)
    return {k: (np.array(a), np.array(v)) for k, (a, v) in cells.items()}

class Val:
    def __init__(self, M, who, seed=11):
        self.n = len(M); self.cells = observe(M, who); rng = np.random.default_rng(seed)
        self.W = [np.bincount(rng.integers(0, self.n, self.n), minlength=self.n) for _ in range(NB)]
    def cnt(self, k): return len(self.cells[k][0]) if k in self.cells else 0
    def v(self, k, w=None):
        if self.cnt(k) < MINN: return np.nan
        i, x = self.cells[k]; ww = np.ones(self.n) if w is None else w
        d = ww[i].sum(); return (ww[i] * x).sum() / d if d > 0 else np.nan
    def boot(self, f):
        pt = f(None); bs = np.array([f(w) for w in self.W])
        if np.isnan(pt): return None
        lo, hi = np.nanpercentile(bs, [2.5, 97.5]); return pt, lo, hi
    def estar(self, hb, s, s2, s0=None, pb=None):
        k = lambda sb: (hb, sb, pb)
        if s0 is None: return self.boot(lambda w: self.v(k(s), w) / self.v(k(s2), w))
        return self.boot(lambda w: (self.v(k(s), w) - self.v(k(s0), w)) / (self.v(k(s2), w) - self.v(k(s0), w)))

def tbl(V, title, pb=None):
    L = ["", "**%s** V = mean final stack in BB (n matches); blank under %d" % (title, MINN), "", "| stack BB | " + " | ".join(h[0] for h in HB) + " |", "|---|" + "---|" * len(HB)]
    for sb in SB:
        row = []
        for hb in HB:
            k = (hb[0], sb[0], pb); v = V.v(k); row.append("" if np.isnan(v) else "%.0f (%d)" % (v, V.cnt(k)))
        L.append("| %s | %s |" % (sb[0], " | ".join(row)))
    return L
def fe(t): return "" if t is None else "%.2f [%.2f, %.2f]" % t
def estar_rows(V, name):
    L = ["", "e* %s" % name, "", "| hand band | all-in s=50 (V25-60/V90-110) | all-in s=100 (V90-110/V160-250) | lose half vs double s=50 | lose half vs double s=100 |", "|---|---|---|---|---|"]
    for hb in HB[:3]:
        h = hb[0]
        L.append("| %s | %s | %s | %s | %s |" % (h, fe(V.estar(h, "25-60", "90-110")), fe(V.estar(h, "90-110", "160-250")), fe(V.estar(h, "25-60", "90-110", "<=25")), fe(V.estar(h, "90-110", "160-250", "25-60"))))
    return L

if __name__ == "__main__":
    P = {k: load_matches(R / ("%s/matches.jsonl.gz" % d)) for k, d in (("fp2", "fp2_ev3g"), ("fp4", "fp4_ev3g"), ("fp2b", "fp2_base"), ("fp4b", "fp4_base"))}
    P["real"] = load_matches(S2 / "results/experiments/realcode2/ev3g_dbg_develop_strong/matches.jsonl.gz")
    hero = lambda b: b == "hero"
    sets = [("hero ev3g fp2", P["fp2"], hero), ("hero ev3g fp4", P["fp4"], hero), ("hero ev3g pooled fp2+fp4", P["fp2"] + P["fp4"], hero),
            ("rival seats pooled (ev3g fp2+fp4)", P["fp2"] + P["fp4"], lambda b: b != "hero"), ("t01_theory (ev3g fp2+fp4)", P["fp2"] + P["fp4"], lambda b: b == "t01_theory"),
            ("hero ev2g (base) pooled fp2+fp4", P["fp2b"] + P["fp4b"], hero), ("hero ev3g, real-entry TOUGH table (seeds 73-96)", P["real"], hero)]
    L = ["# F1 outputs (f1_value.py)"]
    for name, M, who in sets:
        V = Val(M, who); L += ["", "## %s (%d matches)" % (name, len(M))] + tbl(V, name) + estar_rows(V, name)
        for pb in PB: L += tbl(V, name + ", players left " + pb[0], pb[0])
        if name.startswith("hero ev3g pooled"):
            for pb in PB: L += estar_rows(V, name + " players left " + pb[0])[:0]
    # chance of largest stack, hero ev3g, by stack at hand 50/100/150
    L += ["", "## P(hero ends largest stack) by hero stack at the start of hand 50 / 100 / 150 (ev3g, fp2+fp4 pooled, 288 matches; 'out' = busted before the hand)", ""]
    M = P["fp2"] + P["fp4"]
    L += ["| stack BB | hand 50 | hand 100 | hand 150 |", "|---|---|---|---|"]
    res = defaultdict(lambda: [0, 0])
    for m in M:
        big = m["final"]["hero"] > 0 and m["final"]["hero"] >= max(m["final"].values())
        for h in (50, 100, 150):
            if h >= m["H"]:
                k = ("end", h)  # match already over (everyone else busted or hero)
                s = m["final"]["hero"] / 100.0; band = "match over" if True else None
                band = "out" if m["final"]["hero"] == 0 else "match over, hero alive"
            else:
                s = m["st"]["hero"][h] / 100.0; band = "out" if s <= 0 else sband(s)
            res[(band, h)][0] += 1; res[(band, h)][1] += big
    for band in ["out"] + [x[0] for x in SB] + ["match over, hero alive"]:
        c = []
        for h in (50, 100, 150):
            n, k = res[(band, h)]
            c.append("" if n < MINN else "%.0f%% (%d/%d)" % (100.0 * k / n, k, n))
        L.append("| %s | %s |" % (band, " | ".join(c)))
    (HERE / "out_f1.md").write_text("\n".join(L) + "\n"); print("ok")
