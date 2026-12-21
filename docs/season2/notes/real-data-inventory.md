# Real match data inventory (read-only search)

Date of search: 2026-12-15. Nothing was moved, modified or deleted. Zips were listed with `unzip -l`, not extracted.

## 1. Commands and scan summary

Scratch work lives in `/tmp/claude-1000/s/607335823378/scratchpad/datahunt/` (candidate lists, `scan.py`, `scan_out.txt`).

```
# Project tree (JSON, JSONL, zip)
find /home/gsgill/Projects/Poker-bot -type f \( -iname '*.json' -o -iname '*.jsonl' -o -iname '*.zip' \) -size +5k
# Home tree, skipping the pruned dirs (.cache node_modules .venv venv site-packages .git .npm .local/lib)
find /home/gsgill -path '*/.cache' -prune -o -path '*/node_modules' -prune -o -path '*/.venv' -prune -o -path '*/venv' -prune -o -path '*/site-packages' -prune -o -path '*/.git' -prune -o -path '*/.npm' -prune -o -path '*/.local/lib' -prune -o -type f \( -iname '*.json' -o -iname '*.jsonl' -o -iname '*.zip' -o -iname '*.csv' -o -iname '*.png' \) -size +5k -print
# JSONL with no size floor (decision logs can be small)
find /home/gsgill -path ... (same prunes) -type f \( -iname '*.jsonl' -o -iname 'decision_log*' \) -print
# Windows side: only /mnt/c/Users/gunee exists as a real user; other users are system profiles
for u in /mnt/c/Users/gunee/{Downloads,Desktop,Documents,OneDrive*}; do find "$u" -maxdepth 6 -path '*/AppData' -prune -o -type f \( -iname '*.json' -o -iname '*.jsonl' -o -iname '*.zip' \) -size +5k -print; done
```

Candidate counts: project 3,272 JSON/JSONL/zip files over 5 KB; home 23,601 (mostly node_modules-like noise under Projects and ~/.claude); Windows 161 (mostly Downloads, incl. the `Projects/Trading & Poker` tree). ~/.claude transcripts were excluded.

Scan: `python3 -I scan.py json_candidates.txt jsonl_filtered.txt x`. For each JSON file it runs a byte search for `"hands"`, `"match_id"`, `"bots"`, then `json.load`, and keeps files with all four top-level keys (`match_id`, `status`, `bots`, `hands`). Files over 200 MB are skipped. For JSONL it keeps files whose first 200 KB contain `hole`, `action` or `hand`.

Summary output:
- Match JSON with the required top-level keys: **65 files** (all in 4 directories, listed below).
- JSONL under the project or Windows tree: 6,864 files pass the loose prefilter. Most are unrelated polymarket / cricket / tipster data. A second filter (`hole_cards|action_log|hand_id|"street"|hole`) leaves **2,383** poker files, all in our own repo.
- Zips: 4 zips hold match JSON (`q1 results/iveybot.zip` 25 entries, `q1 results/skantbot8.zip` 24, and the same two under `Downloads/Projects/Trading & Poker/`). Zip names matching fullhouse, match, replay, leaderboard, qualifier or finals: none. Path-only hits were `fullhouse-engine/...` folder names.
- Leaderboard, replay, standings or tournament named CSV/PNG/JSON files: none. The only name hits are gstack test fixtures under `~/.claude/skills`.

## 2. Real-looking match JSON (65 files, 45 unique)

Each file has `status: complete`, a UUID `match_id` and an `INTERNAL-*` `tournament` field. Hands are counted as length of `hands`.

| Directory | Files | Unique | mtime | Hands per match (min / median / max) | tournament values |
|---|---|---|---|---|---|
| `/home/gsgill/Projects/Poker-bot/fullhouse-engine/q1 results/iveybot/` | 14 | 14 | 2026-06-02 10:59 to 11:02 | 100 / 440.5 / 800 | INTERNAL-Qualifier-Final, -Final2, -Final3, -Final4, Fullhouse-2026-Qualifier-v4, -v5 |
| `/home/gsgill/Projects/Poker-bot/fullhouse-engine/q1 results/recent_matches/` | 20 | 20 | 2026-06-03 09:54 to 09:55 | 84 / 776 / 800 | INTERNAL-Q1Extra800 (15), INTERNAL-Q1Extra (3), INTERNAL-Extra-B (2) |
| `/home/gsgill/Projects/Poker-bot/fullhouse-engine/q1 results/skantbot8/skantbot8/` | 11 | 11 | 2026-06-02 08:34 to 08:38 | 235 / 400 / 800 | INTERNAL-Qualifier-Final* and Fullhouse-2026-Qualifier-v4, -v5 |
| `/mnt/c/Users/gunee/Downloads/Projects/Trading & Poker/recent_matches/` | 20 | 0 (copy) | 2026-06-03 09:54 to 09:55 | same as row 2 | same as row 2 |

- The `Downloads/.../recent_matches` set and the `q1 results/recent_matches` set have identical md5 sets (20 of 20 match). Together with the 14 + 11 unique files this gives 45 unique matches.
- Hands across the 45 unique matches: min 84, median 469, max 800.
- Hand records have keys `hand_num, street_ended, pot, community_cards, action_log, revealed_cards, winners, my_decisions`. Top level: `match_id, tournament, round, status, started_at, completed_at, n_hands_target, bots, hands`.

**Bots in the 45 unique matches:** 146 distinct bot ids, 68 of them in 2 or more matches. Most frequent (by unique matches):
- IveyBot, id `9fa3d814-e6de-455f-ba9b-3ac87b2e185c`: 16 matches
- skantbot8, id `695ec11e-4f7a-4bdd-b9d5-6b4987927f48`: 14 matches
- Bot1: two different ids (`db316693...`, `62c6a84f-e315-44f7-9be5-6f46678f8e67`), 7 matches each
- shark-v1 7, BluffedMyWayHere 6, Roar 6, TheHouse 3 (ids recur across files)

Other bot names visible in the data include Lomaan, talan, +ev, Bluffinator and codex_iterated_abstract_pressure, which are not our bots.

## 3. Decision-log JSONL (2,383 poker files, all under the repo)

Bot identity is not in the path for any of these files, so the "bot" column is based on the file contents.

| Path | Lines | mtime | Bot (from content) | Sample line (first 300 chars) |
|---|---|---|---|---|
| `/home/gsgill/Projects/Poker-bot/fullhouse-engine/decision_log_05a4381f.jsonl` | 209 | 2026-05-16 21:37 | unknown, 6-max harness (hand_id `6max_match_h0000`) | `{"hand_id": "6max_match_h0000", "street": "preflop", "position": "BTN", "hand": "93o", "board": [], "pot": 350, "stack": 10000, "owed": 100, ... "branch": "preflop_branch_5", ...` |
| `/home/gsgill/Projects/Poker-bot/fullhouse-engine/decision_log_6052f786.jsonl` | 42 | 2026-05-16 12:15 | unknown, HU local runner (hand_id `local_a8a20888_h0000`) | `{"hand_id": "local_a8a20888_h0000", "street": "preflop", "position": "BTN", "hand": "Q9s", "board": [], "pot": 150, "stack": 9950, ...` |
| `/home/gsgill/Projects/Poker-bot/fullhouse-engine/harness/results/probe_77_live/probe__1495008.jsonl` | 103 | 2026-05-22 22:36 | unknown, probe_77 live run | `{"match_id": "", "hand_id": "local_8787a3b2_h0000", "hand_idx": 1, "seat": 0, "position": "BTN", "street": "preflop", "hand": "AKs", ...` |
| `harness/results/probe_7_6/` (240 files) | median 591 lines | 2026-05-22 19:37 | harness opponent pairs in filenames (e.g. `..._overbet_bot_2_norm_...`) | `{"match_id": "cmp_table_aggressor_all_in_monkey_calling_station_chatgpt-12_overbet_bot_2_norm", "hand_id": "cmp_table_..._h0000", "hand_idx": 1, "seat": 2, "position": "BB", ...` |
| `harness/results/probe_7_6_hu/` (920 files) | median 468 | 2026-05-22 19:34 to 19:35 | as above, HU | as above |
| `harness/results/probe_7_6_hu_v2/` (920 files) | median 468 | 2026-05-22 20:38 to 20:39 | as above, HU v2 | as above |
| `harness/results/probe_7_6_6max_v2/` (300 files) | median 596 | 2026-05-22 20:39 to 20:40 | as above, 6-max v2 | as above |

Total 2,383 poker JSONL files, all written by our harness. The 1,347 + 1,016 + ... polymarket and cricket JSONL in the broad search were not poker data and are excluded.

## 4. Own harness vs downloaded

**Ours (harness or local runner):**
- All 2,383 JSONL files above (`harness/results/probe_*`, `decision_log_*.jsonl`). Their `match_id` / `hand_id` values are our own forms (`cmp_...`, `local_<hex>_h...`, `6max_match_h...`).
- Nothing in the match-JSON scan lived under `harness/`, `results/` or `sandbox/` output paths. The scan found no local `--json` match output with these keys.

**Look downloaded (not produced by our repo):**
- The 45 unique match JSON files in `q1 results/iveybot/`, `q1 results/skantbot8/skantbot8/`, `q1 results/recent_matches/`, and `/mnt/c/Users/gunee/Downloads/Projects/Trading & Poker/recent_matches/`.
- How they were told apart: (a) no `.py` file in the repo writes `n_hands_target` or `INTERNAL-` (grep over `*.py` found only a vendored pygments file in `.venv`); (b) `match_id` is a UUID v4 in all 65 files, while our runners use `cmp_`/`local_`/`6max_match_h` ids; (c) bot names include competitors' bots (Lomaan, talan, +ev, codex_iterated_abstract_pressure) beyond our own.
- Caveat: the `INTERNAL-` tournament prefix means these came from an internal tournament system, not verified as the public portal. Origin is not proven from the machine alone.

## 5. Are bot ids/names the same across match files?

Yes for ids, no for names.
- IveyBot id `9fa3d814-e6de-455f-ba9b-3ac87b2e185c` appears in 16 unique matches (across `q1 results/iveybot` and `recent_matches`).
- skantbot8 id `695ec11e-4f7a-4bdd-b9d5-6b4987927f48` appears in 14 unique matches.
- Names are not unique: `Bot1` maps to two ids (`db316693...`, `62c6a84f...`), `MaximumVibes` to two, and four ids carry more than one name (including a `None` entry).
- Use `bot_id` as the key. Names are display labels only.

## 6. Addendum 2026-12-16: `alikilic1631/...GrandSlam-` `prevmatches/` (46 files)

46 files, 45 unique match ids (`2e661931-...(1).json` is a byte copy), 21,687 hands (22,045 counting the copy). All 45 are byte-identical to the files already in `data/real_s1/public/alikilic1631__.../` and inside our 110 matches (see `real-data-public-sets.md`), so nothing is new. Stages: Q1 internal 6 matches, Day 1 5 (3 failed), Qualifier II 34 (rounds 1-61); 2-4 June 2026; no finals. Owner's bot GrandSlam (`fa8ff3f0-3b06-4447-bf05-5598adfff318`, Qualifier II 37th) is in all 45. Format as in section 2 plus `seed: null`; hole cards only at showdown (`revealed_cards`), `my_decisions` empty in every hand; Day 1 files list 9 to 18 bots for 6 seats (busted bots replaced). Details: `real-data-finals-logs.md`, scripts `results/ghost/finals/`, manifest `data/real_s1_prevmatches_alikilic/MANIFEST.csv`.
