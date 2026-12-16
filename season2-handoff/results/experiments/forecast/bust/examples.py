"""examples.md: two bust hands for each of the top-3 bust patterns (top3.json), compact."""
import json, gzip
from pathlib import Path
D = Path(__file__).resolve().parent
rows = [json.loads(l) for l in open(D / "rows_c.jsonl")]; top3 = [tuple(p) for p in json.load(open(D / "top3.json"))]
out = []
def pat(r): return (r["street"], r["typ"], r["made_c"], r["facing_c"]) if r.get("cls") else None
for p in top3:
    c = sorted([r for r in rows if r["bust"] and pat(r) == p], key=lambda r: r["mid"])
    out.append("### Pattern: %s\n" % " | ".join(p))
    picked = c[0:1] + c[len(c) // 2: len(c) // 2 + 1] if len(c) > 1 else c
    for r in picked:
        m = json.load(gzip.open(D / "raw" / (r["mid"] + ".json.gz"))); h = next(x for x in m["hands"] if x["hid"] == r["hid"])
        seat = h["seat"]; inv = {v: k for k, v in seat.items()}; hero = m["hero"]; hs = seat[hero]
        # replay events up to the hero's (k+1)th action
        folded = set(); hn = 0; line = []; cur = ""
        for e in h["ev"]:
            if e[0] == "s": cur = e[1]; line.append("[%s %s]" % (e[1], " ".join(e[2]) if e[2] else "")); continue
            if e[0] == "b": continue
            who = "H" if e[1] == hs else inv[e[1]][:3]
            if e[1] == hs:
                if hn == r["k"]: line.append("**%s %s %d**" % (who, e[3], e[4])); break
                hn += 1
            if e[3] == "fold": folded.add(e[1])
            line.append("%s %s%s" % (who, e[3], (" %d" % e[4]) if e[4] else ""))
        live = [b for b in h["alive"] if b != hero and seat[b] not in folded]
        out.append("- %s hand %d (hero seat %d, %d alive). Stacks BB: %s. Hero %s, board %s, vs %s. Own eq %s, true eq %.2f (needed %.2f). Hand result %+d BB; pot won by %s.  \n  %s\n" % (
            r["mid"], r["hand"], hs, len(h["alive"]), ", ".join("%s %d" % ("H" if b == hero else b[:3], h["start"][b] // 100) for b in h["alive"]), " ".join(r["hole"]), " ".join(r["board"]) or "-",
            "; ".join("%s %s" % (b[:3], " ".join(h["hole"][b])) for b in live), r["bot_eq"] if r["bot_eq"] is not None else "n/a (preflop: no eq logged)", r["p_true"], r["need"], r["net"] // 100, ",".join(dict.fromkeys(r["opp_winner"])), " ".join(line)))
(D / "examples.md").write_text("\n".join(out)); print("\n".join(out))
