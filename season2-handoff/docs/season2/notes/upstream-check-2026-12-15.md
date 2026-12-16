# Upstream check, 2026-12-15

Reference commit: a80b269 (24 May 2026). Check run on 2026-12-15.

## 1. Git remote HEAD

Command:
```
git ls-remote https://github.com/uzlez/fullhouse-engine
```
Output (trimmed to refs that matter):
```
a80b26957db5f5515d9273a15d1b73aadf8985db	HEAD
2533e7c60ede6cf9fe880ef16fdf5f63e307fe13	refs/heads/fixes/doc-and-cli-bugs
dc33925671adffc1a1b00bed1af6c081887725f2	refs/heads/fixes/portal-launch-prep
28b6d7e97e04dac1e2e6b5b3c592ecb5e841e3ff	refs/heads/fixes/schema-defaults
6bd69de53f06ca2f5d613a71864b0cc22716184e	refs/heads/fixes/threading-comment-demo-ux
a80b26957db5f5515d9273a15d1b73aadf8985db	refs/heads/main
32e978ce12da99a49e7adbebcd762ac9b4526708	refs/pull/4/head
665062de5ca03b5de2d6039853db483dbdba063e	refs/pull/5/head
b3038b2760208b0716f6c168e8c6b4ff3a7e7924	refs/pull/5/merge
15d3d8052643f26ddf1ea2ee842856919321b183	refs/pull/7/head
a716101452c5fb65f81ce6ae1c39dda332c683f3	refs/pull/7/merge
```

HEAD is a80b269, the same as the reference. `main` is also a80b269. No clone was made, because the step only calls for one when HEAD differs.

The non-main branches (`fixes/*`) and PR refs (4, 5, 7) exist on the remote. I did not read them. They are not HEAD and do not change the answer.

## 2. Account repos

Command:
```
curl -s "https://api.github.com/users/uzlez/repos?sort=updated&per_page=100"
```
Output:
```
{
  "message": "Not Found",
  "documentation_url": "https://docs.github.com/rest/repos/repos#list-repositories-for-a-user",
  "status": "404"
}
```

Related checks:
```
curl -s https://api.github.com/users/uzlez            -> 404 Not Found
curl -s https://api.github.com/orgs/uzlez/repos?per_page=100 -> 404 Not Found
curl -s https://api.github.com/repos/uzlez/fullhouse-engine -> 301 "Moved Permanently" to https://api.github.com/repositories/1199734426
curl -sL https://api.github.com/repositories/1199734426 -> full_name "mbatv/fullhouse-engine", private false, default_branch main,
    pushed_at 2026-05-24T20:04:02Z, updated_at 2026-12-15T10:18:45Z, archived false,
    html_url https://github.com/mbatv/fullhouse-engine
```

So the `uzlez` account no longer resolves. The engine repo now lives under `mbatv`. The `git ls-remote` on the old URL still works through the redirect. Its `pushed_at` is unchanged from 24 May, so no new commits were pushed. The `updated_at` change is metadata only.

Repos of the owning account (`curl -s "https://api.github.com/users/mbatv/repos?sort=updated&per_page=100"`, 8 repos):

| name | pushed_at | description |
|---|---|---|
| fullhouse-engine | 2026-05-24T20:04:02Z | NLHE poker bot engine with sandbox, Swiss tournament system, and live demo UI. |
| sgghack | 2026-12-03T15:44:40Z | Elfred: due diligence on any pitch deck ... Arctic Express Hackathon 2026. |
| gfv-news-feed | 2026-12-15T03:01:25Z | GFV / Green Flag Ventures news aggregator for Notion |
| notion-news-feed-gfv | 2026-12-15T16:30:24Z | (none) |
| notion-news-feed | 2026-12-15T10:56:45Z | (none) |
| open-invest-mcp | 2026-05-11T17:06:32Z | A free MCP server giving Claude access to SEC EDGAR, ... |
| open-investor-mcp | 2026-05-11T17:06:54Z | (none) |
| Defense-tech-news-feed | 2026-12-15T00:24:56Z | (none) |

Flag: none of these looks like a season 2 kit. `sgghack` is an unrelated hackathon entry.

## 3. Official site

Commands (each returned HTTP 200):
```
curl -sL https://fullhousehackathon.com
curl -sL https://fullhousehackathon.com/about/
curl -sL https://fullhousehackathon.com/faq/
curl -sL https://fullhousehackathon.com/partners/
```
The pages are server-rendered Next.js. Text was pulled from the raw HTML, the JSON-LD, and the RSC payload. Apostrophes are shown as in the source.

No page has a rules document, a format page, a kit page, or a season 2 kit release date.

### Quotes that mention season 2 or the 2027 events

From https://fullhousehackathon.com/ (homepage):
- "Love poker? Love coding? Ambitious students are invited to build autonomous poker bots, compete for cash prizes, and meet leading quant firms. Coming to London in Q1 2027 and Munich in Q2 2027."
- JSON-LD, event "FullHouse Hackathon 2027: London": "Student algorithmic poker competition in London, Q1 2027. Exact date TBD."
- JSON-LD, event "FullHouse Hackathon 2027: Munich": "Student algorithmic poker competition in Munich, Q2 2027. Exact date TBD."

From https://fullhousehackathon.com/faq/ (FAQ):
- "FullHouse 2026 had a prize pool of more than £6,000, and Season 2 brings bigger prizes. Finalists also meet the quant firms that sponsor the event. Separately, every registered student gets a referral link, and the top referrers win cash prizes."
- "FullHouse Hackathon is a student algorithmic poker competition. You write an autonomous poker bot in Python, and it plays Texas Hold'em against every other bot in the field. FullHouse began in London in 2026 as the UK's first quantitative poker hackathon, and returns in 2027 in London (Q1) and Munich (Q2)."
- "FullHouse is a solo competition. Each bot is built by one student."
- "London is in Q1 2027 and Munich is in Q2 2027. Exact dates are TBD and will be emailed to registered students as they are announced. You choose your event on the registration form."
- "You build a bot in Python and submit it, and it is ranked over millions of hands in a fixed sandbox. In 2026, the top 64 bots by chip EV advanced to the finals. Season 2 adds new challenges and opponent populations that reward adaptation rather than memorisation."
- "Register through the form on this site. Choose London or Munich, tell us about your studies, and you'll get a personal referral link to share with friends."

From https://fullhousehackathon.com/partners/ (partners):
- "Season 2 finals are in London in Q1 2027 and Munich in Q2 2027. We are reaching maths, physics, computer science and engineering students at universities including UCL, Imperial, Oxford, Cambridge, Warwick, LSE, St Andrews, TUM, LMU, ETH Zürich, EPFL and Bocconi, with a dedicated push to bring in PhD researchers alongside top undergraduates."
- "For our headline partner: design a challenge round and give the keynote" (a partner offer, listed on the page)
- "Meet the finalists in person at the London and Munich finals" (a partner offer, listed on the page)

From https://fullhousehackathon.com/about/ (about):
- The page lists the 2026 format only: "01 - Submit your bot (Python, Texas Hold'em interface)" and "02 - Qualify (top 64 bots advance by chip EV)". It says nothing about 2027 format.

### Season 2 facts that are NOT published

Checked against the four pages above. The site does not state:
- match length, time limits, or number of hands per match (the FAQ only says "ranked over millions of hands in a fixed sandbox");
- scoring beyond "chip EV" for the 2026 top-64 cut;
- duplicate deals, or challenge-round rules (the partners page mentions a partner-designed challenge round, nothing more);
- sponsors for 2027 (the about page names 2026 sponsors only);
- eligibility rules beyond "students" and the registration form;
- a kit release date.

Exact event dates are "TBD" on both the homepage and the FAQ.

Not checked: the registration form at https://tally.so/r/KpQkEk (not requested; not fetched).

## 4. Changed since a80b269

Changed since a80b269: **no** (main still at a80b269 per `git ls-remote`; mbatv/fullhouse-engine `pushed_at` still 2026-05-24). The rename from `uzlez` to `mbatv` is a change in location, not in code.
