# Fullhouse season 2

## Mission

Build the bot that wins season 2 of the Fullhouse Hackathon (London, Q1 2027; Munich, Q2 2027). The season 2 rules and starter kit are not published yet. The organisers say it will reward adapting to opponent populations during play. So build a strong bot for last season's game, and build tools that carry over if the game changes.

## How compute is spent

The budget on this project is model compute, not human time. Guneet is mostly away, so do not wait on him and do not plan by the calendar. Your compute is for thinking. Cheaper models do the doing.

The lead session, on the most capable model, does four things: decides what matters next, writes briefs for workers, judges the evidence that comes back, and thinks up ideas no other team will have. It does not read long files end to end, browse the web, write routine code, generate bots in bulk, watch experiments run or dig through logs.

Everything else goes to sub-agents on cheaper models, chosen per task:
- Haiku: searching, fetching, running commands and reporting the output, formatting, mechanical edits, bulk generation of simple bots.
- Sonnet: writing and reviewing code, analysing results, reading papers and repositories and summarising them.
- The lead model: only when the task is itself a design question, or a cheaper model has failed at it twice.

Delegating well:
- A brief gives the goal, the inputs as paths, the exact deliverable (a file path and a format), the test that shows it is done, and a word limit for the reply.
- Workers write results to files and reply with a short summary. Large outputs never come back into the lead's context.
- Run independent jobs in parallel. Long CPU jobs run in the background. Do not sit waiting on them.
- Check cheaply. Workers return the command and its output. Spot-check with a grep or one re-run. For a claim that matters, have a second cheap agent check it independently.
- Keep the lead's context small. Files are the memory: `STATUS.md`, `EXPERIMENTS.md`, `IDEAS.md`. Start a fresh session sooner than carry a huge one.

What the saved compute is for:
- At every gate, and whenever a result is surprising, stop and think properly. What did this show? What is the non-obvious next move? What would no other team try?
- Keep `IDEAS.md` going the whole time: each idea, why it might work in this game, and the cheapest test that would kill it. Wild ideas belong there. The test decides, not the first impression.
- Send cheap research agents after niche sources: papers, theses, repositories, forums, post-mortems from other bot contests, other games with hidden information. They bring back short summaries. You combine and judge.

Waste to avoid: re-running an experiment without a new question, parameter sweeps against a pool the bot can memorise, redoing work already in `docs/season2/`, polishing code that has not yet shown it helps, long narration.

Writing code is fast for agents. The slow part is running enough hands to trust a result, and that is CPU time on this machine. Start long runs early and size them to the machine.

## Read first

- `docs/season2/strategy.md`: the plan, the ideas and the build order
- `docs/season2/opponent-pool.md`: the pool every result is judged against
- `docs/season2/season1-results.md`: real results from last season
- `docs/season2/finalist-bots-code-review.md`: how last year's posted finalist bots play
- `docs/season2/repo-audit.md`: audit of this repo and the official engine
- `docs/season2/research.md`: literature and field intelligence, with sources
- `docs/season2/notes/`: the raw research notes behind `research.md`

The older planning files in `docs/season1/` (`Tournament analysis.md`, `PLAN_*`, `V8*`, `REMEDIATION_*`) are history. Their lessons are summarised in `repo-audit.md`. Their format facts are stale (200 hands, 256 MB, 32 finalists).

## Ground truth

From the official season 1 engine, github.com/uzlez/fullhouse-engine at commit a80b269 (24 May 2026):

- Six-player No-Limit Hold'em, blinds 50/100, no antes, 10,000 chips each. Stacks carry over between hands. A bot that loses its stack is dropped for the rest of the match. Score is final stack minus 10,000.
- 2 seconds per decision, half a CPU core, 768 MB, Python 3.10, eval7 0.1.7, numpy 1.26.4, scipy 1.13.0, treys 0.1.8, scikit-learn 1.5.2. A timeout, exception or illegal action is a fold.
- Upload: `bot.py` up to 5 MB plus an optional read-only `data/` folder up to 200 MB, read at import time only. A warm-up call with 30 seconds allowed comes before the first hand.
- Not allowed: threading, multiprocessing, subprocess, pickle, sockets, ctypes, importlib, eval or exec, file writes, any network call.
- The bot receives action requests only. Each carries `match_action_log`: the last 200 actions at the table across hands, with `hand_num`, `seat`, `bot_id`, `action`, `amount`. It is never sent hand results, showdowns or other players' cards. A `{"type": "warmup"}` message arrives first.
- This repo's own `sandbox/` and `harness/` are an older copy and do not match the above. They broadcast `hand_complete` with every player's cards. skantbot8's opponent model only updates on `hand_complete` (`bots/skantbot8/bot.py:706`) and never reads `match_action_log`, so it very probably never ran in the real event.

## Rules of evidence

1. Nothing counts unless it ran in the real sandbox. A fast in-process runner is for exploring, and only once a test shows it gives the same decisions and results as the Docker sandbox on the same seeds.
2. Every feature proves it fired. A debug build counts how often each module changed a decision. A count of zero in a sandbox match means the feature is dead, whatever any report says.
3. A claim about code comes with file and line. A claim about a result comes with the command, the seeds and the output. Never state something about code you have not read.
4. Three opponent sets: develop, validate, sealed. Never tune against validate or sealed. Log every look at sealed.
5. Paired comparisons only: same decks, all seat rotations, an interval on the difference, and a bar stated before the run. Report the average and the worst scenario.
6. Few dials. Prefer structure and computed decisions to tuned numbers.
7. Legal game actions only. Nothing that touches the sandbox, other bots' files or the clock.
8. Third-party bots are untrusted code. Read before running, and run only inside the sandbox container with no network.

## How to work

- Work the way "How compute is spent" says, in every session.
- Log every experiment in `EXPERIMENTS.md`: the question, the command, the seeds, the result with its interval, the decision.
- End every session by rewriting `STATUS.md`, one page at most: the bottom line first, in plain English, with numbers; what is verified and what is not; what is blocked; the next step. `STATUS.md` is what gets reviewed from outside, so give every claim in it a file and line or a command that can be re-run.
- At the start of every session check github.com/uzlez/fullhouse-engine and fullhousehackathon.com for season 2 rules or a new kit. If anything has changed, report the differences before doing anything else.
- Do not push to any remote until Guneet says which remote to use. The existing remote is public.
- Ask before spending money or deleting data. Otherwise keep going.
- New ideas beyond the plan are wanted. Test them the same way as everything else.