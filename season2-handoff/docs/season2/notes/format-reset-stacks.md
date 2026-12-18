Reading (i): NOT YET ANSWERED. The measurement queue was still running when this note was written (about 2.4 matches a minute under the shared load, 864 matches per hero). Re-run the analysis when `results/experiments/reset/queue.log` shows three DONE lines for ev3g/ev8b.

# Format test: stacks reset to 100 BB before every hand

## What the notes say about the organisers' format
`docs/season2/notes/organiser-protocol-and-engine-2027.md:41`: "Stacks reset every hand (docs/assumptions.md:3). A block replays one deal with candidate A, then B, in every seat ... No match or round exists; the block is the unit." That is the organisers' research code (`R:main` matched blocks), not a competition mode. Line 82 quotes their own disclaimer ("Nothing here describes FullHouse 2027 competition modes", README.md:71) and line 54 says the Nit Game also resets stacks each hand. Their Swiss protocol (line 41, `R:swiss`) carries stacks over in 400-hand matches. `research.md:13` lists duplicate play and short-stack rounds only as inference. Nothing says the real contest scores fresh stacks.

## Runner
`bench/reset_runner.py` (new; engine, sandbox, bench/runner.py untouched). Same loop as `sandbox/match.py:run_match` (225-283); with reset on, `stacks` is set to 10,000 for every seat before each hand and nobody is dropped. Same warm-up, hand ids, hand seeds, dealer rotation, seeded shims, messages (`match_action_log`, own stack).
Tests, `tests/test_reset_runner.py` (3 passed, 7 s):
1. Reset off vs `bench.runner.run_specs`, 6 rotations, 120 hands: final stacks and per-hand results identical.
2. Reset on, 2 matches of 400 hands: every hand starts with 10,000 in all six seats; every hand sums to zero; chip deltas sum to zero.
3. One reset match with the recorder bot: all its action requests (more than 500) fit `bench/contract/schema.json` (paths, types, enums); `match_action_log` reaches 200 entries and spans earlier hands.

## Measurement (`results/experiments/reset/`)
`run_reset.py` (line-ups and rotations as `ev8/run_ev8.py`), `queue.sh`, `analyze_reset.py`. Seeds 1501+ (rival 1501-1524, ghost and house 1501-1512; ghost line-ups use index seed-1480 because the listed tables stop at 160). Standard-mode comparison: stored arms `results/runs/ev8_<field>_<build>*` (seeds 501+, first n seeds, same units). `PYTHONHASHSEED=0`, 2 matches at once, nice 19. A match with a non-ok status or any bot error is re-run once; counts in `exclusions_*.json`.

## Results
Pending. Preliminary only (2-4 seeds, not usable for the readings): ev3g in the rival field, reset -60 BB/100 vs standard +9 on the same number of seeds; per-hand SD 13.2 BB in reset against 9.9 in standard, which points to reset being noisier per hand, so reading (ii) looks likely to fail.

Readings fixed beforehand: (i) worry confirmed if ev8b rival level in reset mode is under +5 BB/100. (ii) reset qualifies as a screening bench if its SE per hand is at most 60% of standard's. `analyze_reset.py` prints both (SE per 100,000 hero hands, iid and empirical across seeds, and the reset/standard ratios).
