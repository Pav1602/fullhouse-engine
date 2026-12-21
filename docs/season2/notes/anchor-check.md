# Anchor check

Commands as run (from S2, with `export PATH=$PWD/pool/qual/bin:$PWD/sandbox_local:$PATH`, detached):

```
.venv/bin/python -m bench.scorecard --bot bots/skantbot8 --scenarios pool/scenarios/field_v0.json --only develop_field --seeds 64 --hands 400 --workers 5 --mode docker --run-id anchor_skb8
.venv/bin/python -m bench.scorecard --bot pool/staged/clarkechong_fullhouse-2026-goku_bots_bot --scenarios pool/scenarios/field_v0.json --only develop_field --seeds 64 --hands 400 --workers 5 --mode docker --run-id anchor_goku
```

Lineup check: `python3 -I pool/scenarios/check_field_v0.py fullhouse-2026-goku#01` printed `violations 250`, all in validate scenarios, with zero in the develop scenarios.

Start: 2026-12-15 21:51:09Z. End: about 23:25Z (wall 5626 s and 5631 s; both reached 384/384).

**skantbot8 (`anchor_skb8`)**
Integrity: 384 matches, 0 failed, 0 with bot errors (0 errors, 0 timeouts), 0 with a hero decision over 1 s (hero slowest not recorded in container mode).
Headline: average over scenarios 41.9 [35.5, 48.8] BB/100; worst scenario `develop_field` 41.9 [35.5, 48.8] BB/100.
| develop_field | develop | 64 | 41.9 [35.5, 48.8] | 16765 [14183, 19513] | 50.3% [44.5, 56.2] | 13.5% [9.4, 18.2] | 28.4% [23.4, 33.1] | 2.20 [2.07, 2.33] | 136 | 0.704 |

**goku (`anchor_goku`)**
Integrity: 384 matches, 0 failed, 0 with bot errors (0 errors, 0 timeouts), 0 with a hero decision over 1 s (hero slowest not recorded in container mode).
Headline: average over scenarios 36.8 [31.1, 42.6] BB/100; worst scenario `develop_field` 36.8 [31.1, 42.6] BB/100.
| develop_field | develop | 64 | 36.8 [31.1, 42.6] | 14726 [12432, 17038] | 45.3% [41.1, 49.7] | 18.5% [14.3, 22.9] | 41.4% [36.7, 46.1] | 2.01 [1.87, 2.15] | 122 | 0.716 |

Match records (`results/runs/anchor_*/matches.jsonl`): all 384 per hero have `status` ok and empty `bot_errors` for every bot. No errors or timeouts to report.

Reference: last season's real event gave skantbot8 about +4 BB/100 and goku about +7.6. These develop_field numbers are not comparable to that: they are against this repo's develop pool, not the real event field.
