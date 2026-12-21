"""Measure how well paired A/B matches share cards.

engine/game.py deals hole cards to the alive players first and the board after
(deck[2n:2n+5], n = number alive), so once two paired matches differ in who has busted
their boards, and the hole cards of players after the first difference, diverge.
For each (table, seed, rotation) pair this compares, hand by hand (nominal hands,
a hand missing from either match counts as different):
  board  : same board       (needs the same alive count n)
  hero   : same hero hole cards (needs the same hero seat index in the alive list)
  both   : board and hero hole cards identical
  all    : the whole deal identical (same alive list length and every seat's cards)
"""
import json
from collections import defaultdict
from . import decks


def _deals(rec, stable=False):
    s = rec["spec"]
    ids = s["ids"]
    hero = s["tag"]["hero"]
    out = {}
    for r in decks.reconstruct_match(ids, rec["per_hand_net"], s["seed"], rec["n_hands_played"], stable=stable):
        n = len(r["alive"])
        out[r["hand_num"]] = (n, r["alive"].index(hero) if hero in r["alive"] else None, r["board"],
                              [r["hole"][b] for b in r["alive"]])
    return out


def pairing(recs, hands, bin_size=50, stable=False):
    by = {}
    for r in recs:
        if r["status"] != "ok":
            continue
        t = r["spec"]["tag"]
        by.setdefault((t["table"], t["seed"], t["rot"]), {})[t["arm"]] = r
    nb = (hands + bin_size - 1) // bin_size
    cnt = {k: [0] * nb for k in ("board", "hero", "both", "all", "total")}
    both_played = both_same = 0     # over hands present in BOTH matches: board and hero cards identical
    for pair in by.values():
        if "A" not in pair or "B" not in pair:
            continue
        da, db = _deals(pair["A"], stable), _deals(pair["B"], stable)
        for h in range(hands):
            i = h // bin_size
            cnt["total"][i] += 1
            a, b = da.get(h), db.get(h)
            if not a or not b:
                continue
            sb = a[0] == b[0] and a[2] == b[2]
            sh = a[1] is not None and a[1] == b[1] and a[3][a[1]] == b[3][b[1]]
            if stable:       # alive count may differ: compare board and hero cards only (hero seat identical by construction)
                sb = a[2] == b[2]
                sh = a[1] is not None and b[1] is not None and a[3][a[1]] == b[3][b[1]]
            if a[1] is not None and b[1] is not None:
                both_played += 1
                both_same += sb and sh
            cnt["board"][i] += sb
            cnt["hero"][i] += sh
            cnt["both"][i] += sb and sh
            cnt["all"][i] += a[0] == b[0] and a[3] == b[3]
    tot = sum(cnt["total"])
    rep = {"stable": stable, "hands_played_by_both_with_hero": both_played,
           "same_board_and_hero_cards_among_hands_both_played": both_same / both_played if both_played else None,
           "bin_size": bin_size, "overall": {k: sum(cnt[k]) / tot for k in ("board", "hero", "both", "all")},
           "by_hand_bin": [{"hands": "%d-%d" % (i * bin_size, min(hands, (i + 1) * bin_size) - 1),
                            **{k: cnt[k][i] / cnt["total"][i] for k in ("board", "hero", "both", "all")}} for i in range(nb)]}
    return rep


def to_markdown(rep):
    L = ["| hands | board same | hero cards same | both | whole deal same |", "|---|---|---|---|---|"]
    for b in rep["by_hand_bin"]:
        L.append("| %s | %.3f | %.3f | %.3f | %.3f |" % (b["hands"], b["board"], b["hero"], b["both"], b["all"]))
    o = rep["overall"]
    L.append("| all | %.3f | %.3f | %.3f | %.3f |" % (o["board"], o["hero"], o["both"], o["all"]))
    return "\n".join(L) + "\n"


def load(path):
    return [json.loads(l) for l in open(path)]
