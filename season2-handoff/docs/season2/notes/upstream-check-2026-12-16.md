# Upstream check, 2026-12-16

Previous check: upstream-check-2026-12-15.md (reference commit a80b269, 24 May 2026).
Run: 2026-12-16 13:51 UTC.

## Source status (one line each)

| Source | Latest seen | Change since 15 Dec |
|---|---|---|
| github.com/uzlez/fullhouse-engine (`git ls-remote`) | HEAD and main = a80b26957db5f5515d9273a15d1b73aadf8985db; branches fixes/doc-and-cli-bugs 2533e7c, fixes/portal-launch-prep dc33925, fixes/schema-defaults 28b6d7e, fixes/threading-comment-demo-ux 6bd69de; PR refs 4, 5, 7 unchanged | No |
| github.com/mbatv/fullhouse-engine (current home of the engine, API) | main a80b269, last commit 2026-05-24T19:39:43Z; pushed_at 2026-05-24T20:04:02Z; updated_at 2026-12-15T10:18:45Z (metadata only, same as yesterday) | No (no new commits) |
| mbatv/fullhouse-engine issues and PRs | Issues 1, 2, 3 unchanged since 2026-05-29. PR 4 closed 2026-05-29. PR 5 open, updated 2026-05-29. PR 7 open, created and updated 2026-11-20 | No. PR 7 is new to these notes, see below |
| github.com/mbatv (owner repos, API) | Repos pushed 2026-12-16 are unrelated personal news and feed projects (gfv-news-feed, notion-news-feed, notion-news-feed-gfv, Defense-tech-news-feed). sgghack pushed 2026-12-03 (unrelated hackathon) | No season-2 repo |
| github.com/hdccode (owner, API) | hdccode/fullhouse-engine is a fork of mbatv/fullhouse-engine, created 2026-11-20, pushed 2026-11-20T20:11:25Z. hdccode/fullhouse-research-03 pushed 2026-11-20T19:56:03Z, no description, last commit 2026-09-29 | No |
| fullhousehackathon.com (homepage) | Last-Modified 2026-12-14 08:37:58 GMT; body sha256 07c39d5e78215d57bf3b11e9d67310b1ea820a46ce905a432d3c06151e7d1d62 (first recorded today, no earlier hash to compare) | No (page date 14 Dec, before the 15 Dec check) |
| fullhousehackathon.com/faq/ | Fetched 2026-12-16; text matches the 15 Dec quotes; "Exact dates are TBD" | No |
| fullhousehackathon.com/about/, /partners/ | Not re-fetched today | Not checked today |
| Entrant repos (GitHub search) | See the entrant section below | No (all pushed on or before 13 Dec) |

## Pre-existing items found today (not new since 15 Dec, but not in the 15 Dec notes)

1. mbatv/fullhouse-engine PR #7, "Engine correctness fixes for 2027: betting rules, sandbox, config", created 2026-11-20T20:11:47Z, open. https://github.com/mbatv/fullhouse-engine/pull/7
   Quoted from the PR body: "Fixes rules and sandbox defects found while auditing the engine for FullHouse 2027, and adds the per-table configuration the 2027 NLHE track needs (6/8/10-max, 25/50/100 BB)."
   Also: "New state field `can_raise`." This PR is not merged into main. It touches `engine/game.py`, which our CLAUDE.md marks frozen for the 2026 engine. Treat it as a hint about the 2027 setup, not as confirmed rules. Its author is an unknown third party.
2. Entrant-published claims about 2027 format (both from before 15 Dec):
   - https://github.com/noaRoblesLevy/fullhouse-poker-bot (pushed 2026-12-13): "The 2027 format has not been announced yet and the organisers have said it will change."
   - https://github.com/aurelien-blanquet/Hackathon-Fullhouse (pushed 2026-12-13): README says "six-max No-Limit Hold'em bot for the FullHouse Hackathon (London, Q1 2027)".
   These are not organiser statements. They support the view that 2027 rules are unpublished.
3. Pav1602/fullhouse-engine (pushed 2026-12-16 11:16 UTC) appears in the GitHub search for "fullhouse-engine". It is the team's own origin remote per project memory, so it is excluded from the entrant list. Not read.

## Other entrant repos seen (not read beyond the description, not 2027-specific)

- https://github.com/alikilic1631/Fullhouse-Poker-Tournament-GrandSlam- (pushed 2026-11-15): "Fullhouse 2026 Tournament Finals" bot.
- https://github.com/valarccc/fullhouse-local-play (pushed 2026-10-11): local play based on advitrocks9/fullhouse-bot.
- https://github.com/advitrocks9/fullhouse-bot (pushed 2026-08-05): not opened.

## Changes since 15 December

No change in the official sources: the engine repo (uzlez, and its move to mbatv) has no new commits, the site's last change is dated 14 Dec, and no season-2 rules, kit, dates, or format have been published.

New since 15 Dec: nothing found. The items above are older than 15 Dec and were missed in the 15 Dec notes.

## Quoted official text (unchanged)

- https://fullhousehackathon.com/faq/: "Exact dates are TBD and will be emailed to registered students as they are announced."
- https://fullhousehackathon.com/faq/: "Season 2 adds new challenges and opponent populations that reward adaptation rather than memorisation."

## Tool notes

- The `uzlez` account API returns 404 (as yesterday); the repo now resolves via `mbatv`.
- WebSearch for "fullhouse hackathon 2027 poker bot" and "fullhouse-engine github poker season 2" returned no official 2027 page. The first returned a finalist's LinkedIn post about 2026 with a "2027" nod, not a rule.
- The Claude Docs and claude-artifacts tools were offered but not used; nothing here needed a document.
