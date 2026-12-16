"""Collect solved strategies into the compact table, the embedded module data and the readable summary.
  .venv/bin/python tools/solver/make_module.py [--embed]      (--embed rewrites the _PF_DATA line of s9/pushfold.py)
Layout of the table (bytes = round(255 * probability)): SHOVE[n=2..6][S=2..12][169] then CALL[n=2..6][j=1..n-1][S=2..12][169].
SHOVE[n][S] = seat 0 (first to act, everyone ahead folded; n-1 players behind it) of the n-player game;
CALL[n][j][S] = seat j facing a shove by seat 0 with seats 1..j-1 folded.  HU uses tools/solver/hu.py output (matrix model)."""
import argparse, base64, re, struct, sys
from pathlib import Path
import numpy as np
S2 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(S2 / "tools/solver"))
from hu import class_combos
W = S2 / "results/experiments/solver/work"
OUT = S2 / "results/experiments/solver/pushfold"
R = "23456789TJQKA"

def offsets(n):
    off, i = {}, n - 1
    for s in range(n - 1):
        for j in range(s + 1, n):
            off[(s, j)] = i; i += 1 << (j - s - 1)
    return off, i

def load_strat(path):
    with open(path, "rb") as f:
        n, nid, nc = struct.unpack("3i", f.read(12)); a = np.frombuffer(f.read(), dtype=np.float32).reshape(nid, nc)
    return n, a

def collect(tag=""):
    shove, call, full = {}, {}, {}
    hu = np.load(W / "hueq_A_hu_strat.npz")
    for S in range(2, 13):
        shove[(2, S)] = hu["x%d" % S]; call[(2, 1, S)] = hu["y%d" % S]
        full[(2, S)] = {"open": [hu["x%d" % S]], "call": {(0, 1, 0): hu["y%d" % S]}}
    for n in range(3, 7):
        off, nid = offsets(n)
        for S in range(2, 13):
            p = W / ("strat_n%d_S%d%s.strat" % (n, S, tag))
            if not p.exists():
                continue
            nn, a = load_strat(p); assert nn == n and a.shape[0] == nid
            shove[(n, S)] = a[0].astype(float)
            for j in range(1, n):
                call[(n, j, S)] = a[off[(0, j)]].astype(float)
            full[(n, S)] = {"open": [a[k].astype(float) for k in range(n - 1)], "call": {(s, j, 0): a[off[(s, j)]].astype(float) for s in range(n - 1) for j in range(s + 1, n)}}
    return shove, call, full

def to_bytes(shove, call):
    out = bytearray()
    for n in range(2, 7):
        for S in range(2, 13):
            out += bytes(np.round(255 * np.clip(shove.get((n, S), np.zeros(169)), 0, 1)).astype(np.uint8))
    for n in range(2, 7):
        for j in range(1, n):
            for S in range(2, 13):
                out += bytes(np.round(255 * np.clip(call.get((n, j, S), np.zeros(169)), 0, 1)).astype(np.uint8))
    return bytes(out)

def pct(v, nc): return 100.0 * float((np.asarray(v) * nc).sum()) / 1326.0

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--embed", action="store_true"); ap.add_argument("--tag", default=""); a = ap.parse_args()
    nc = class_combos(); shove, call, full = collect(a.tag)
    blob = to_bytes(shove, call); b64 = base64.b64encode(blob).decode()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "pushfold_tables.b64").write_text(b64)
    L = ["# Push-or-fold tables (chip EV, equal stacks S in big blinds; blinds 0.5 / 1, no antes)", "",
         "Shove % = share of the 1326 starting hands (class frequencies, mixed strategies counted fractionally). Rows: S. Missing cells were not solved.", "",
         "## Shove % by players behind us (first in; k = 1 is the small blind)", "", "| S | " + " | ".join("k=%d (n=%d)" % (n - 1, n) for n in range(2, 7)) + " |", "|---|" + "---|" * 5]
    for S in range(2, 13):
        L.append("| %d | " % S + " | ".join(("%.1f" % pct(shove[(n, S)], nc)) if (n, S) in shove else "-" for n in range(2, 7)) + " |")
    L += ["", "## Four players, S = 8: shove % by seat (first in, everyone ahead folded; the big blind never acts first)", ""]
    if (4, 8) in full:
        o = full[(4, 8)]["open"]; names = ["first to act, cutoff (3 behind)", "button (2 behind)", "small blind (1 behind)"]
        L += ["| seat | shove % |", "|---|---|"] + ["| %s | %.1f |" % (names[i], pct(o[i], nc)) for i in range(3)]
    L += ["", "## Call % of the first caller facing a shove from seat 0 (all seats between folded). Rows S; columns j = caller's place after the shover, per game size n", ""]
    for n in range(2, 7):
        L += ["", "n = %d players (shover = seat 0; the big blind is seat %d)" % (n, n - 1), "", "| S | " + " | ".join("j=%d" % j for j in range(1, n)) + " |", "|---|" + "---|" * (n - 1)]
        for S in range(2, 13):
            L.append("| %d | " % S + " | ".join(("%.1f" % pct(call[(n, j, S)], nc)) if (n, j, S) in call else "-" for j in range(1, n)) + " |")
    (OUT / "SUMMARY.md").write_text("\n".join(L) + "\n")
    print("wrote", OUT / "pushfold_tables.b64", len(b64), "chars;", OUT / "SUMMARY.md")
    if a.embed:
        p = S2 / "s9/pushfold.py"; s = p.read_text()
        s2, k = re.subn(r'(?m)^_PF_DATA = ".*"$', lambda m: '_PF_DATA = "%s"' % b64, s); assert k == 1
        p.write_text(s2); print("embedded into", p)
main()
