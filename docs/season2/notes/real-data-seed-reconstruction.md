# Real S1 data: can seeds recover every player's hole cards?

Date: 2026-12-15. Answer: no. Offline analysis of released files only; nothing modified.

## Fields (126 files, 56,026 hands: 45 own incl. one duplicate, 36 Bouillie, 45 alikilic)
- `seed`: match level. Key present in 107/126 files (own 26/45, Bouillie 36/36, alikilic 45/45). Value is `null` in every file. Example: `"seed": null`.
- `my_decisions`: hand level, always a list. Key present in 50,237/56,026 hands (absent in own m15-m25). In every present case the list is EMPTY: 0 non-empty lists in 50,237 hands. So no hole cards, no game state, no replies, no timing exist in this data. (The earlier note's "present" count was key presence only.)
- Hand keys otherwise: hand_num, street_ended, pot, community_cards (empty if hand ended early), action_log, revealed_cards, winners.

## Reconstruction
No match has a seed, so the formula `seed*1000003 + hand_num` (bench/decks.py, sandbox/match.py:249) has no input. Match rate: 0 matches, 0 hands checkable by seed.
Bounded brute force (scratchpad `brute.py`): own m01 hand 0, board `9d 5d 7c 3s 8d`, 6 players. For seed 0..1,499,999 tried hand seed = formula and hand seed = seed directly, checking board at deck[12:17] and deck[0:5]. Result: 0 hits (50 s). The real event very likely used a random or large seed, or unseeded `random.shuffle`; a hit in a small range would have been required for further variants (hand number 0/1, dealer offset) to matter, so I stopped.

## Commands
```
.venv/bin/python scan3.py   # field counts
.venv/bin/python brute.py   # seed search
```
Raw: `seed` non-null files: []. Hands with `revealed_cards`: 5,961. Bot ids: 345 total, 292 with some showdown reveal.

## Consequences
Not produced: tools/real_decks.py, tests/test_real_decks.py, data/real_s1/full_cards/ (nothing to reconstruct).
Known hole cards are only the showdown reveals (`revealed_cards`, 5,961 hands, 292 bot ids), biased to hands that reach showdown. `my_decisions` gives nothing, for any bot.
To get full histories we would need the seed (or the deck) per hand from the organisers, or logs holding `my_decisions` content.
