"""Builds field_sealed_v0.json: one scenario `sealed_field`, kind listed, seeds 301-324. The six bots of the registry's sealed split
(pool/registry.json, split == "sealed", exactly six asserted); at each seed one bot sits out (seed mod 6), so every bot is excluded
equally often (4 of 24 seeds) and appears at 20 tables; seat order shuffled by a sha256-seeded random.Random(("sealed_field", seed)).
Reads only the registry; runs no bot."""
import hashlib, json, random
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
reg = json.loads((S2 / "pool/registry.json").read_text())
sealed = sorted(e["id"] for e in reg if e["split"] == "sealed")
assert len(sealed) == 6, sealed
assert all(e["split"] == "sealed" and e["scenario_eligible"] for e in reg if e["id"] in sealed)
path = lambda i: "pool/staged/" + "".join(c if c.isalnum() or c in "._-" else "_" for c in i)
for i in sealed: assert (S2 / path(i) / "bot.py").exists(), i
L = {}
for s in range(301, 325):
    rng = random.Random(int(hashlib.sha256(("sealed_field|%d" % s).encode()).hexdigest()[:16], 16))
    t = [b for k, b in enumerate(sealed) if k != s % 6]
    rng.shuffle(t); L[str(s)] = [path(i) for i in t]
doc = {"version": "field_sealed_v0", "scenarios": [{"name": "sealed_field", "split": "sealed", "kind": "listed", "bots": [path(i) for i in sealed], "lineups": L}]}
(Path(__file__).parent / "field_sealed_v0.json").write_text(json.dumps(doc, indent=1))
from collections import Counter
print(Counter(b for t in L.values() for b in t))
