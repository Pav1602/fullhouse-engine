"""Write results/experiments/solver/shorthanded/SUMMARY.md from ev3g.json and base.json (probe_short.py output)."""
import json, sys
from pathlib import Path
D = Path(__file__).resolve().parents[2] / "results/experiments/solver/shorthanded"
SS = [20, 50, 100, 200, 300]; POS = {2: ["BTN", "BB"], 3: ["BTN", "SB", "BB"], 4: ["CO", "BTN", "SB", "BB"], 5: ["HJ", "CO", "BTN", "SB", "BB"]}
def pct(x): return "%d" % round(100 * x)
def get(d, bot, n, S, mode): return d.get("%s|n%d|S%d|%s" % (bot, n, S, mode))
out = ["# Short-handed and deep probe (no solving)", "",
       "Synthetic 2026-format preflop requests, 1326 hole-card combos per spot, every stack S big blinds, n players dealt in (seat 0 = dealer; n=2: dealer = SB).",
       "Open = first-in raise share (all-in counted as raise). Facing = share after ONE open to 2.01 BB: F=fold C=call R=re-raise below all-in A=all-in (percent). "
       "Re-raised = hero opened to 2.01 BB, the named seat re-raised to 6.5 BB, everyone else folded: F/C/R/A of hero. Cold = fresh bundle; warm = 300 scripted preflop hands first (opponents open 20%, vs open fold 65/call 30/re-raise 5, vs re-raise fold 80/call 20; opp obs counts in the JSON).", ""]
for bot in ("ev3g", "base"):
    d = json.load(open(D / ("%s.json" % bot))) if (D / ("%s.json" % bot)).exists() else {}
    for mode in ("cold", "warm"):
        out += ["## %s, %s model" % (bot, mode), ""]
        for n in (2, 3, 4, 5):
            if get(d, bot, n, 100, mode) is None: continue
            out += ["### n = %d" % n, "", "First-in raise %: columns = stack in BB", "", "| seat | " + " | ".join(str(s) for s in SS) + " |", "|---|" + "---|" * len(SS)]
            for pos in POS[n][:-1]:
                out.append("| %s | " % pos + " | ".join(pct(sum(v for k, v in get(d, bot, n, s, mode)["open"][pos].items() if k in ("raise", "allin"))) for s in SS) + " |")
            keys = list(get(d, bot, n, 100, mode)["facing"].keys())
            out += ["", "Facing one open: F/C/R/A %", "", "| opener>hero | " + " | ".join(str(s) for s in SS) + " |", "|---|" + "---|" * len(SS)]
            for k in keys:
                row = []
                for s in SS:
                    t = get(d, bot, n, s, mode)["facing"][k]; row.append("/".join(pct(t.get(a, 0)) for a in ("fold", "call", "raise", "allin")))
                out.append("| %s | " % k + " | ".join(row) + " |")
            keys = list(get(d, bot, n, 100, mode)["reraised"].keys())
            out += ["", "Opened and re-raised: F/C/R/A %", "", "| hero>raiser | " + " | ".join(str(s) for s in SS) + " |", "|---|" + "---|" * len(SS)]
            for k in keys:
                row = []
                for s in SS:
                    t = get(d, bot, n, s, mode)["reraised"][k]; row.append("/".join(pct(t.get(a, 0)) for a in ("fold", "call", "raise", "allin")))
                out.append("| %s | " % k + " | ".join(row) + " |")
            out.append("")
(D / "SUMMARY.md").write_text("\n".join(out) + "\n"); print(len(out), "lines")
