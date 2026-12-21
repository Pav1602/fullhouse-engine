# Pool families, splits and field scenarios (15 Dec 2026)

Files: `pool/registry.json` (adds `family`, `split`, `scenario_eligible`, `behaviour`; old file `pool/registry.v0.json`), `pool/behaviour_stats.json`, `pool/scenarios/field_v0.json` (+ `field_v0_realism.json`), scripts in `pool/qual/` and `pool/scenarios/`. No sealed bot was run for this work.

## 1. Families
Method (`pool/qual/families.py`, tokenize only): comments dropped, numbers become `N`, strings `S`, names kept, siblings appended; Jaccard of 8-token shingles; single linkage at **0.8**. Parameter variants collapse into one family and chains merge.
The 213 clean bots fall into **94 families**: 89 third-party plus 5 organiser-bot copies. Largest: `hellopockerFH#01` 54 (53 linxkon, 1 rdimitrescu copy), `hellopockerFH#02` 6, `tumbleweed#01` to `#04` 5 each. Eight authors (nine with Husky). Husky families are the 12 models, not code similarity.

## 2. Splits (by repository, as decided)
| Split | Eligible bots | Families | Measured (>= 300 hands) |
|---|---|---|---|
| DEVELOP | 154 | 58 | 124 (30 need hands) |
| VALIDATE | 28 | 27 | 21 (7 need hands) |
| SEALED | 6 | 4 | not computed |
Excluded everywhere: 20 organiser copies, 9 failed loads, 3 broken, 11 tools, 5 direct copies of a bot in a more protected split (rdimitrescu copies of sealed bots and of a linxkon bot). Husky: 62, DEVELOP only, see 6. Guard: `--unseal "<reason>"`, logged to `SEALED_LOG.md`.

## 3. Behaviour statistics
`pool/qual/behav.py` uses the `tools/real_stats.py` definitions and adds steal, fold to steal, limp, all-in rate and aggression (raises over calls). Check: the same code on the real hands reproduces `data/real_s1/bot_stats.csv` (690 of 690 values, 6 statistics, 115 bots).
The qualification records held only counters, so I reran the identical two matches per bot (seeds 1 and 2, 200 hands, five organiser bots, container mode, 4 parallel; 364 matches, 3.3 match-hours, about 20 container-hours, no errors). **37 bots have under 300 hands (they bust early) and are listed as "needs hands"**: `behaviour.needs_hands` in the registry. Real targets: 99 real bots with at least 300 hands.
Limit: the table is five organiser bots, so opportunities for fold to 3-bet (63 of 124 DEVELOP bots have at least 5), c-bet (16), fold to c-bet (4) and fold to steal (0) are too few.

## 4. Scenarios (`field_v0.json`, kind `listed`, 120 seeds, lineups a pure function of (name, seed))
- `*_field`: tables drawn family first (five distinct families, weights w), then a bot uniformly in the family. w minimises squared distance of weighted mean and spread to the real field on the fitted statistics (those measurable for at least 30% of the split), plus 1.0 times sum w squared, each w between 0.2/n and 0.12, one repository at most 0.55 (SLSQP, 12 starts). Effective families: 11.3 (DEVELOP), 11.0 (VALIDATE).
- `*_clones`: three distinct bots of one family plus two field seats (VALIDATE: only two-bot families exist, so two clones).
- `develop_strong`: five identified finishers, in 3 families: `v16_squeeze_C_metacap` (byte-identical to the 5th place International entry), `v16_ship` (the qualifier entry), tumbleweed Gunslinger (4th International, 5.53 BB/100), Dutch (Qualifier 2, 14th), `tumbleweed_q1` (Qualifier 1, 28th). `validate_strong_partial`: only goku (UK 3rd, 7.57) and its sibling are identified; the other three seats are `gen_upper_*`, the author's own tier label, not a result. advitrocks9's 15th-place bot is `bot/` and does not load.

Realism (seat statistics over 3,000 simulated tables per split):
| statistic | real mean ± sd | DEVELOP seats | VALIDATE seats | flag |
|---|---|---|---|---|
| vpip | 0.229 ± 0.162 | 0.219 ± 0.201 | 0.288 ± 0.120 | |
| pfr | 0.126 ± 0.104 | 0.133 ± 0.143 | 0.174 ± 0.137 | V +0.45 sd |
| 3-bet | 0.043 ± 0.034 | 0.019 ± 0.034 | 0.028 ± 0.040 | **D -0.69 sd** |
| fold to 3-bet | 0.742 ± 0.267 | 0.680 ± 0.230 | 0.774 ± 0.255 | |
| c-bet | 0.473 ± 0.264 | 0.855 (16 bots, unfitted) | 0.662 ± 0.146 | **V +0.72 sd, spread x0.55** |
| fold to c-bet | 0.526 ± 0.331 | unmeasurable (4) | unmeasurable (0) | cannot match |
| steal | 0.199 ± 0.178 | 0.164 ± 0.183 | 0.240 ± 0.216 | |
| fold to steal | 0.764 ± 0.234 | unmeasurable (0) | unmeasurable (0) | cannot match |
| limp | 0.103 ± 0.196 | 0.108 ± 0.188 | 0.145 ± 0.156 | |
| all-in rate | 0.006 ± 0.006 | 0.003 ± 0.003 | 0.005 ± 0.005 | D -0.50 sd, spread x0.50 |
| aggression | 2.62 ± 2.34 | 4.08 ± 3.25 | 3.48 ± 2.83 | **D +0.62 sd, spread x1.39** |
Pool bots 3-bet and shove less than the real field and are more aggressive postflop; weights cannot fix that.

## 5. Anchor check (prepared, not run)
```
export PATH=$PWD/pool/qual/bin:$PWD/sandbox_local:$PATH      # docker shim first
.venv/bin/python -m bench.scorecard --bot bots/skantbot8 --scenarios pool/scenarios/field_v0.json --only develop_field --seeds 64 --hands 400 --workers 4 --mode docker --run-id anchor_skb8
.venv/bin/python -m bench.scorecard --bot pool/staged/clarkechong_fullhouse-2026-goku_bots_bot --scenarios pool/scenarios/field_v0.json --only develop_field --seeds 64 --hands 400 --workers 4 --mode docker --run-id anchor_goku
python3 -I pool/scenarios/check_field_v0.py fullhouse-2026-goku#01   # develop lineups hold no goku-family bot
```
64 seeds x 6 rotations = 384 matches per hero (house scorecard: 60 seeds gave about plus or minus 4.4; real-field variance is unknown, so read the interval at 32 seeds and extend; runs resume). Time at 4 parallel: measured today 32 s per 200-hand match, so about 55 s per 400 hands: 768 matches = 11.7 match-hours = 70 container-hours, **about 3 hours wall**. At the profiled 142 s per match under load 50: 182 container-hours, 7.6 hours. `docker-pool` should cut this. The scorecard has no `docker-pool` flag yet.

## 6. Husky adapter
`pool/adapters/husky_bot.py` (staged as `bot.py` beside a byte-identical `husky_player.py`; 3 staged in `pool/staged_husky/`, the other 59 parseable bots are staged the same way when needed): shims `bot.Bot`, `type.poker_action`, `type.round_state`. Tested in the container, 50 hands each, opus 4.1, GPT-5, Grok 4: no errors or timeouts; VPIP 0.48 to 0.79. **It works on those three.** Caveats: the Husky engine and client are absent, so field meanings are guessed. Assumed: `RAISE` amount is an increment over the current bet; `min_raise`/`max_raise` derived; card strings unchanged; one `on_start` per hand; `player_actions` empty; and `on_end_*` never fires. Bots using those would behave differently. Rules differ too (6 players, 1000 rounds, other blinds).
