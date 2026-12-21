Reading (i): CONFIRMED on the point estimate. `ev8b` against the rival develop field in reset mode is +1.5 BB/100 [-19.0, +22.1] over 24 seeds (below +5; the interval is wide). Reading (ii) FAILS: reset SD per hand is 1.13 times standard's (12.2 vs 10.8 BB), not 0.6. Ghost and house units are still running (see the end).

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

## Results (rival field, 24 seeds 1501-1524; standard = stored arms, first 24 seeds 501-524; BB/100, t interval over seeds)
| hero | reset | standard |
|---|---|---|
| ev3g | -21.6 [-44.8, +1.7] | +12.7 [+4.7, +20.7] |
| ev8b | +1.5 [-19.0, +22.1] | +27.6 [+16.9, +38.2] |
| ev8b - ev3g, paired | +23.1 [+15.8, +30.4] | +14.9 [+3.9, +25.9] |
SD per hand 13.8/12.2 BB (reset) vs 11.0/10.8 (standard). SE per 100,000 hero hands, empirical across seeds: reset 8.5/7.5, standard 2.3/3.2 (iid: 4.4/3.9 vs 3.5/3.4). No match excluded in the rival arms (see `exclusions_rival_*.json`).
Checks: six copies of ev3g, 2 seeds, per-seat results within noise, sum exactly 0 (`copies6.txt`). Position, VPIP and PFR in reset match standard at six players and 80-120 BB (`interim_rival8.txt`): reset mode is telling the truth about that phase.

## Tracker artefact
In reset mode the tracker's chained start stacks disagree with the request, so about 386 of 400 hands are skipped (`live.hand_skip.self_check`) in both ev8b and ev3g (`dbg_reset_vs_std*.txt`). Opponent models run on priors only. Reset levels understate adaptive play until the tracker is fixed (`ev8t`, separate builder).

## Phase split of the stored standard-mode arms (`phase_split.py`, `phase_split.txt`)
Rival seeds 501-620 (720 matches per build), ghost 501-520 (480). ev8b, rival, six dealt in and 80-120 BB: +9.3 BB/100 [-10.4, +28.9] over 13,984 hands (ev3g -12.7 [-33.3, +7.6]). Its profit comes from big stacks with few players: four largest cells below.
| ev8b rival cell (dealt in, BB) | hands | BB/100 | share of total |
|---|---|---|---|
| 3, over 200 | 26,142 | +56.2 | 24% |
| 2, over 200 | 28,761 | +46.6 | 22% |
| 4, over 200 | 12,551 | +44.8 | 9% |
| 4, 120-200 | 11,922 | +40.6 | 8% |
By hand number (ev8b rival): 1-50 +18.6, 51-150 +33.0, 151-400 +38.6. Six dealt in, all stacks: +8.3 [-5.6, +21.8]. For ev3g, six dealt in is -11.5 and hands 1-50 are -9.4. Ghost: ev8b is +60.9 at six in, 80-120 BB; ghost profit is spread over all phases.

## Seeds needed (`halfwidth.py`; paired ev8b - ev3g per seed)
| unit | mode | seeds | SD per seed | half-width at n | seeds for +-5 | seeds for 80% power at +5 |
|---|---|---|---|---|---|---|
| rival | reset | 24 | 17.3 | 6.9 | 46 | 93 |
| rival | standard | 120 | 27.5 | 4.9 | 116 | 237 |
Ghost and house rows: see the end of the file when the queue has finished. Reset needs about 0.4 times the seeds of standard on the rival field for a paired comparison, though per-hand noise is higher, and it carries the tracker artefact.
