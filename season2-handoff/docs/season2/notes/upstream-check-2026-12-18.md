# Upstream check, 2026-12-18

Previous check: upstream-check-2026-12-16.md (reference commit a80b269, 24 May 2026).
Method: anonymous WebFetch only, no authenticated client, no names or local paths in requests. Page content is a model summary of the fetched page, not verbatim, except where quoted.

## What was fetched

| URL | Loaded | Result |
|---|---|---|
| https://github.com/uzlez/fullhouse-engine/commits/main | Yes (served as mbatv/fullhouse-engine, the repo has moved) | Latest commit still a80b269 (24 May 2026); same nine commits as before, all dated 24 May 2026 or earlier. No season-2 text. |
| https://github.com/uzlez/fullhouse-engine/pulls | Yes | Open: #7 "Engine correctness fixes for 2027: betting rules, sandbox, config" (created 20 Nov 2026); #5 "fix: resolve JS TypeError in demo hand replay" (created 29 May 2026). One closed PR reported, number and dates not shown. |
| https://github.com/uzlez/fullhouse-engine/branches | Partly. Page loaded but ended with "You can't perform that action at this time." | Only `main` (updated 24 May 2026) readable. Other branches not listed, so no comparison possible. |
| https://fullhousehackathon.com/ | Yes | No rules, format, kit or season-2 page linked. Links: /faq/, /about/, /partners/, /#arena, tally.so registration, GitHub, LinkedIn, X, Discord, contact address. |
| https://fullhousehackathon.com/faq/ | Yes | Same text as the 16 Dec quotes. |

Not fetched: the commits.atom feed (the HTML page loaded, so the fallback was not needed), /about/ and /partners/ (not linked from anything new; not needed for the question).

## What is the same

- Engine repo: latest commit a80b269, no new commits.
- Open PRs: #7 and #5, as before. PR #7 is the 2027 correctness PR already noted on 16 Dec (not merged, unknown third-party author).
- FAQ: "Exact dates are TBD and will be emailed to registered students as they are announced." and "Season 2 adds new challenges and opponent populations that reward adaptation rather than memorisation." (quoted verbatim from the FAQ fetch today).
- No rules, format, starter kit or season-2 page on the site.

## What changed

Nothing in the official sources changed in substance.

Observations, not changes:
- The homepage summary says "Coming to London in Q1 2027 and Munich in Q2 2027." This matches the FAQ. The 16 Dec note did not record homepage text, so this is first recorded here, not new.
- The homepage shows registration as "Open" (a status label from the fetch summary). The 16 Dec note did not record this.
- The FAQ adds "FullHouse is a solo competition. Each bot is built by one student." and "FullHouse is for university students at undergraduate, master's and PhD level." These are verbatim in the FAQ fetch today, and the 16 Dec note did not quote them. Treat as existing text, not as a rule change.
- Branches page: could not be read in full (access error at the bottom). The 16 Dec branch list (fixes/* branches) was checked with git ls-remote, not this page, so it is not re-verified here.

## Tool notes

- The uzlez URLs redirect to mbatv/fullhouse-engine; the commits page showed the mbatv repo.
- The homepage fetch was summarised by a small model; quotes taken from it are marked as summary text, not verbatim, except the FAQ sentences, which the FAQ fetch returned in full.
