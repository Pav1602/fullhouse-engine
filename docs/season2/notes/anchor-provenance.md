# Anchor provenance

Read-only lookup. Paths are relative to `season2-handoff/`.

## 1. skantbot8 "+4"

- Real number: `docs/season2/season1-results.md:18`, `| 8 | IveyBot (skantbot8) | 4.17 | 117 |`. Stage: the table is headed "combined Q1+Q2+Phase 1" (line 7), so it is not finals-only. Matches: 117. Hands per match: not stated.
- Interval: `season1-results.md:22`, "A rough estimate from hand counts puts the real uncertainty nearer ±4." This is a rough estimate, not a confidence interval.
- The "+4" in the anchor check is a target, not a result: `docs/season2/opponent-pool.md:105`, "skantbot8 as submitted should come out near +4 BB/100".
- Hands per match: `docs/season2/strategy.md:30` gives 400-hand qualifier matches, but the same line gives "800 hands each" for finalists. The notes conflict.

## 2. goku "+7.6" / "7.57"

- `season1-results.md:13`, `| 3 | goku | 7.57 | 117 |`, same combined table. No interval.
- "+7.6" is worded as finals-only: `season1-results.md:50`, "+7.6 over the finals"; `opponent-pool.md:11`, "+7.6 in the finals". Those lines contradict the table's combined-stage header.

## 3. IveyBot real results

- UK 8th, 4.17 BB/100, 117 matches (`season1-results.md:18`).
- Qualifier 2: 29th (`season1-results.md:29`, "**29 IveyBot**"; `:42`).
- Second entry, "pavan kumar": Qualifier 2 32nd, UK 20th on 2.60 (`season1-results.md:22`, `:42`).
- Chips: not stated.

## 4. The 28 logged matches

- Source of +19.0: `docs/season2/notes/ghost-field-v1.md:49` ("28 real matches with our bots, 30 hero seats"); `:54`, "hero BB/100 | 19.0 [3.6, 34.1]". Line 60 says it "is the logs' 19.0, not the +4 of the full event".
- Bots: IveyBot and skantbot8. Two matches had both (`ghost-field-v1.md:50`).
- Stage: not stated. The tournament names are `INTERNAL-*` with origin unproven (`real-data-analysis.md:3`).
- Counts: IveyBot 14, skantbot8 13, "27 bot-matches" (`real-data-analysis.md:88-90`). That is 27, not 28.
- Hands: IveyBot 6,308 (`:88`); skantbot8 5,363 (`:89`).
- Own averages: IveyBot 31.4, skantbot8 8.2, combined 20.7 (`:88-90`). Combined 20.7 (27 bot-matches) differs from 19.0 (28 matches).
- Simple check on `data/real_s1/our_bots_by_match.csv`: 27 rows, 25 distinct `match_id`s, mean hands 450.6 (IveyBot) and 412.5 (skantbot8). The unweighted mean of its `bb100` column does not reproduce 31.4 or 8.2 (I get -75.2 and -4.6), so the notes' method is not verified.

## 5. Total matches per bot in the real event

- IveyBot: 117 (`season1-results.md:18`), with the combined-stage caveat.
- skantbot8: no separate figure; it shares the IveyBot row.
- Second entry: not stated.
- Share of the 28 logged matches: not stated. Dividing 28 by 117 would mix two bots' views.
