"""Append the seated_count before/after tables to shorthanded/SUMMARY.md."""
import json
from pathlib import Path
D = Path(__file__).resolve().parents[2] / "results/experiments/solver/shorthanded"
POS = {6: ["LJ", "HJ", "CO", "BTN", "SB", "BB"], 5: ["HJ", "CO", "BTN", "SB", "BB"], 4: ["CO", "BTN", "SB", "BB"], 3: ["BTN", "SB", "BB"], 2: ["BTN", "BB"]}
def L(f): return json.load(open(D / f))
def sh(t): return round(100 * sum(v for k, v in t.items() if k in ("raise", "allin")))
fa = lambda t: "/".join(str(round(100 * t.get(a, 0))) for a in ("fold", "call", "raise", "allin"))
out = ["", "## seated_count=on, before and after (16 Dec)", "",
       "Flag `seated_count` (default off): the heads-up branch is taken only when two were dealt in, `field_widening` gets the dealt-in count, and a small blind acting first with 3+ dealt in goes through the normal first-in path (SB chart). Stack 100 BB. Bundles in `results/experiments/solver/bundles/{base_seated_on,ev6_seated_on}`; before = `base_noev`, frozen `ev6`. Identity and the request-change estimate: `seated_identity.json`.", ""]
for bot, off, on in (("base", "seated_base_off.json", "seated_base_on.json"), ("ev6", "seated_ev6_off.json", "seated_ev6_on.json")):
    A, B = L(off), L(on)
    for mode in ("cold", "warm") if bot == "ev6" else ("cold",):
        out += ["### %s, %s model: first-in raise %% by seat, before > after" % (bot, mode), "", "| players | " + " | ".join(POS[6]) + " |", "|---|" + "---|" * 6]
        for n in (6, 5, 4, 3, 2):
            a = A["%s_off|n%d|S100|%s" % (bot, n, mode)]["open"]; b = B["%s_on|n%d|S100|%s" % (bot, n, mode)]["open"]
            out.append("| %d | " % n + " | ".join(("%d > %d" % (sh(a[p]), sh(b[p]))) if p in a else "-" for p in POS[6]) + " |")
        out += ["", "### %s, %s model: six players, big blind facing one open to 2.01 BB, F/C/R/A %%, before > after" % (bot, mode), "", "| opener>BB | before | after |", "|---|---|---|"]
        a = A["%s_off|n6|S100|%s" % (bot, mode)]["facing"]; b = B["%s_on|n6|S100|%s" % (bot, mode)]["facing"]
        for k in a:
            if k.endswith(">BB"): out.append("| %s | %s | %s |" % (k, fa(a[k]), fa(b[k])))
        out.append("")
(D / "SUMMARY.md").open("a").write("\n".join(out) + "\n")
