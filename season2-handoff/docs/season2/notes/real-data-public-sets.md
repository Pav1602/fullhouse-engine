# Public match sets: ingest, format check, overlap and totals

Date: 2026-12-15. Scope: two public candidate folders from `pool/candidates/`, compared with our own `data/real_s1/matches/`. Source files were read and copied only. Nothing was executed from the source repos and nothing in the source folders was modified or deleted.

## Commands

```bash
cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff
python3 -I /tmp/claude-1000/s/607335823378/scratchpad/ingest/ingest.py \
  > /tmp/claude-1000/s/607335823378/scratchpad/ingest/ingest_out.txt 2>&1
```

Script: `/tmp/claude-1000/s/607335823378/scratchpad/ingest/ingest.py`. Full output: `/tmp/claude-1000/s/607335823378/scratchpad/ingest/ingest_out.txt`.
Outputs: `data/real_s1/public/<source>/<match_id>.json` (81 files) and `data/real_s1/public/MANIFEST.csv` (81 rows).

Source folder names used as `<source>`:
- `BouillieAnonymous__4fullhousehackathon` (round1data, recursive; 36 unique)
- `alikilic1631__Fullhouse-Poker-Tournament-GrandSlam-` (prevmatches; 45 unique)

## Step 1 summary (script output)

```
JSON files scanned: 106
Skipped (not a match file or unreadable): 23
Duplicate match_id skipped: 2
Unique matches copied: 81
  BouillieAnonymous__4fullhousehackathon: 36
  alikilic1631__Fullhouse-Poker-Tournament-GrandSlam-: 45
match_ids seen with differing content across files: 0
```

- The 23 skipped files are all `round1data/other players/bot-*-stats.json`. They lack `match_id`, `status`, `bots` and `hands`, so they are per-bot stats summaries, not matches.
- The 2 duplicates are `... (1).json` copies. Both are byte-identical (same sha256) to the kept file. One pair is in Bouillie (`8bce00a3-90f2-4b30-915e-9265459c6726`), one in alikilic (`2e661931-6849-4bfc-b7ad-1be172e9b508`).
- No cross-source duplicate match_id exists among the public sets.
- Own set: 45 files, 44 unique match_ids. `data/real_s1/matches/m03_3e5185f6.json` and `m19_3e5185f6.json` are the same match (420 hands, identical).

## Step 3: format check (top level, bot entry, hand, action_log entry)

Counts are records containing the key / records of that level. Own counts are over the 44 unique matches (script output). Per-file checks on all 45 own files are noted below.

| Level | Key | Own (`real_s1`) | BouillieAnonymous | alikilic |
|---|---|---|---|---|
| top | match_id, tournament, round, status, started_at, completed_at, n_hands_target, bots, hands | 44/44 each | 36/36 each | 45/45 each |
| top | seed | 25/44 (19 of 45 files lack the key) | 36/36 (value null) | 45/45 (value null) |
| bot | bot_id, bot_name, seat, final_stack, chip_delta | all | all | all |
| bot | bot_errors | 25/264 | 36/228 | 45/308 |
| hand | hand_num, street_ended, pot, community_cards, action_log, revealed_cards, winners | all | all | all |
| hand | my_decisions | 18748/24537 (11 files have it in 0 hands) | 9382/9382 | 21687/21687 |
| action_log entry | seat, action, amount | all | all | all |

Answer to "key present in one source and absent in another":
- No key is absent from a whole source. Every key in any source appears in all three.
- `my_decisions` is entirely missing from 11 own files (`m15`–`m25`) and present in every hand of both public sets. This is a real schema difference between our copy and the public copies.
- `seed` is present but null in both public sets. Our files lack the key in 19 of 45 files. Value is null in all 45 own files, so no information is lost.
- `bot_errors` is optional in all three sources, so it is not a difference.

## Step 4: overlap

- Distinct `bot_id` in `bots` lists: own 146, BouillieAnonymous 139, alikilic 169.
- bot_ids in more than one source: 92 (75 in exactly two, 17 in all three). Pairwise shared: own & Bouillie 59, own & alikilic 36, Bouillie & alikilic 31.
- match_id overlap: own vs public = 1 (`05b3eb47-fdeb-40c9-9110-5c6489e4e299`, 189 hands in both, found in alikilic). Bouillie vs alikilic = 0. No public-set duplicate across folders.
- Our bots in the public sets:
  - IveyBot `9fa3d814-e6de-455f-ba9b-3ac87b2e185c`: 15 matches in own, 2 matches in alikilic, 0 in Bouillie. The alikilic match overlaps with our own set.
  - skantbot8 `695ec11e-4f7a-4bdd-b9d5-6b4987927f48`: 13 matches in own, 2 matches in Bouillie, 0 in alikilic.

## Step 5: totals across all three sources (unique matches)

- Unique matches: 124 (own 44 + public 81 − 1 overlap).
- Hands: 55,417 (sum of `len(hands)` over unique matches; failed matches included).
- Distinct bot_ids: 345.
- Bots with at least 300 hands dealt in: 175. With at least 1,000: 43. Any hand dealt in: 309.
- Our bots, hands dealt in across all unique matches: IveyBot 4,585; skantbot8 4,777.

Method: a hand counts for a bot when the bot's seat (from its `bots` entry) appears in that hand's `action_log`. Blinds and any action count. The seat-to-bot map is not verified against a seating record. 36 bot_ids appear in `bots` lists but never in any action_log seat. Those are unverified and probably never dealt in.

## Step 6: tournament/round names and date range

Date range uses `completed_at` (`started_at` is null in all 126 files). Round values are as stored.

- Own (`data/real_s1/matches`, 44 unique): tournament names `INTERNAL-Qualifier-Final`, `-Final2`, `-Final3`, `-Final4`, `INTERNAL-Fullhouse-2026-Qualifier-v2`, `-v3`, `-v4`, `-v5`, `INTERNAL-Q1Extra-1780398339`, `INTERNAL-Q1Extra800-1780402832`, `INTERNAL-Extra-B-1780396372`. Round values 1–5. completed_at 2026-06-01 to 2026-06-02.
- BouillieAnonymous (36): `INTERNAL-Extra-A-1780396368`, `INTERNAL-Fullhouse-2026-Qualifier-v2`, `-v3`, `-v4`, `-v5`, `INTERNAL-Q1Extra-1780398339`, `INTERNAL-Q1Extra800-1780402832`, `INTERNAL-Qualifier-Final-1780340697`, `-Final2-1780342706`, `-Final3-1780344653`, `-Final4-1780350666`, plus 1 match with an empty tournament field. Round values 1–5. Status: 30 complete, 6 failed. Completed 2026-05-30 to 2026-06-02.
- alikilic1631 (45): `Fullhouse 2026 Qualifier II`, `Fullhouse 2026 — Day 1`, `INTERNAL-Q1Extra-1780398339`, `INTERNAL-Q1Extra800-1780402832`. Round values 1–61 (many distinct values). Status: 42 complete, 3 failed. Completed 2026-06-02 to 2026-06-04.

## Caveats

- Failed matches are copied as-is: 6 in Bouillie and 3 in alikilic (9 total). They are included in the hand and bot totals above. Filter on `status` before using them as training data.
- Bot counts per match: Bouillie has two 12-bot matches; alikilic has two 18-bot matches, one 17-bot and one 9-bot match. Six-bot matches are the rest. Check whether multi-table matches are being flattened before using the bot-level counts.
- Manifest `file_mtime` is 2026-12-15 18:55 for all public files, the clone time. It is not the original match time. `completed_at` in the JSON is the usable timestamp.
- The own-vs-public overlap (05b3eb47) is the same match in both sets, with identical hand counts. The own duplicate (3e5185f6) is within our own folder.

## Manifest columns

`source, new_path, original_path, sha256, match_id, tournament, round, status, n_hands, n_bots, file_mtime, started_at, completed_at`
Written to `data/real_s1/public/MANIFEST.csv`.
