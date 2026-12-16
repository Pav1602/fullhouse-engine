# The opponent pool

Every decision about the bot is judged against this pool, so the pool decides what gets built. It is a standing workstream from day one, not a setup task.

## Why last season's pool failed

- 32 bots that we guessed at: 4 reference, 16 hand-written archetypes, 12 written by LLMs.
- The split was wrong. The held-out set that acted as judge was loose callers and maniacs (median VPIP 0.656). The real field was tight (mean VPIP 0.254; 43 of 62 classifiable bots in the two tightest groups). The training set (0.187) was the realistic one.
- It was small enough for a 60-parameter sweep to memorise.
- It had no real bots, no strong bots and almost nothing that adapted.
- It flattered. goku's author saw +26.1 BB/100 in backtest and +7.6 in the finals. Ours was never compared with reality at all.

## 1. What exists now (all public, checked 15 December 2026)

### Real season 1 entrants, unmodified

| Bot | Result | Where | State |
|---|---|---|---|
| Gunslinger and Tumble-Weed-Dutch v21 | 4th international; Dutch-v2 was 14th in Qualifier 2 | github.com/TimoJanssen1/tumbleweed, `bots/` | MIT. Not yet code-reviewed. Gunslinger re-raises very often, so it is the nearest thing to next year's aggressive returner. |
| Pantheon (v16_squeeze_C_metacap) | 5th international; 26th in Qualifier 2 | github.com/linxkon/hellopockerFH, `hero_bots/bot_v16_squeeze_C_metacap` | MIT. Reviewed. |
| goku | UK 3rd on 7.57 BB/100; 41st in Qualifier 2 | github.com/clarkechong/fullhouse-2026-goku, `bots/bot.py` | No licence file: private sparring only, copy nothing from it. Not yet code-reviewed. |
| Foldilocks (Deep CFR) | 15th of 64; 62nd in Qualifier 2 | github.com/advitrocks9/fullhouse-bot, `bot/` and `data/deep_cfr_model.npz` | MIT. Reviewed. Needs its data file to run. |
| Thorp | finalist, "top 40"; 54th in Qualifier 2 | github.com/ZealousEar/PokerBot, branch `finals-as-submitted` | MIT. Reviewed. Adapts from `match_action_log`. |
| floorfix ("Equilibrium") | top 64 | github.com/txnujk09/fullhouse-poker-bot, `bots/floorfix` | MIT. Reviewed. |
| CrimsonBot | 10th in Qualifier 2 | github.com/luv-barnwal/crimsonbot-fullhouse-poker-bot | MIT. Reviewed. |
| skantbot8 | 29th and 32nd in Qualifier 2; UK 8th and 20th | this repo | ours |
| aggressor, mathematician, ref_bot_2, shark, template | organiser reference bots | github.com/uzlez/fullhouse-engine, `bots/` | MIT |

The reviews are in `finalist-bots-code-review.md`.

### Other people's test pools

Each is a different person's guess at the field. Together they are far more varied than anything one team would write.

- **tumbleweed `field/`**: 35 bots. 26 come from parametric templates in weak, mid and strong tiers; 4 are hand-written elite bots (adaptive_exploiter, multistreet_planner, range_aware_mc, opponent_modeler); 5 are over-folders calibrated to the measured top 64 (fold about 90% to a 3-bet, c-bet about 54%). There are also deliberately broken bots (illegal action, slow, crasher). The generator is `field/generate.py` with `field/templates.py`. Tools worth reusing: `tools/audit_bot.py` (a bot's behaviour fingerprint), `tools/read_logs/parse.py` and `field_profile.py` (read the real match logs; fold to 3-bet and 4-bet by tier).
- **goku `bots/generated-pool`**: 20 AI-generated bots in three bands (4 lower, 8 median, 8 upper), and `bots/lbr_probe.py`, a local-best-response exploitability probe.
- **advitrocks9**: `bots/competitors` (adaptive_hydra, bayesian_exploiter, cfr_equity_v28, cfr_lite, equity_balanced, equity_table, solver_hybrid), `bots/extra` (4 more), `bots/adversarial`, `bots/strong`.
- **linxkon**: 67 bot files across `hero_bots`, `opponent bots`, `advanced testing bots` and `local_arena`.
- **ZealousEar** `tools/synthetic_opponents.py`.
- **rdimitrescu/fullhouse-bot-arena**: three student bots plus copies of several of the above.
- **Our old pool**: 16 archetypes, 12 LLM-written bots, skantbot 2 to 8.
- **Husky Hold'em Bench** (NeurIPS 2025): bots written by frontier LLMs for six-player hold'em over five rounds of self-refinement. The authors say the code and all tournament data are open; the repo is reported as NousResearch/huskyholdem-bench. It uses a different engine, so each bot needs an adapter. Not yet inspected.

### Real statistics to calibrate against

- ZealousEar `data/field_priors.npz`: 74 real bots clustered by VPIP, PFR and aggression, with population means and spreads for 11 features.
- tumbleweed README and figures: fold to 3-bet by leaderboard tier.
- `season1-results.md`: the UK final top 10 with BB/100, and the Qualifier 2 top 64 in order.
- Any real match JSON found on this machine (kickoff task 0.1). The released files have `bot_id` or `bot_name`, every action, and cards shown at showdown.

## 2. What we generate

**Virtual entrants.** Each generated bot is written by an agent playing a student who has the official README and template. Vary these on purpose and record them:

- *Author model*: every model we can run. Different model families write recognisably different bots, and the real field uses all of them, so include other providers' tools if they are installed.
- *Effort*: one shot; a few rounds of fixing crashes; many rounds of playing the reference bots and improving.
- *Reading list*: nothing; last year's public write-ups (aggression, light 3-bets, raise or fold); Hyperion's design; a CFR tutorial; our own research file.
- *Architecture*: let most entrants choose freely, because what they pick by default is itself the forecast. Set small quotas for types that would otherwise be missing: a solved strategy in `data/`, Deep CFR, pure push-or-fold, a bandit-style adapter.
- *Early versions*: keep them. Plenty of real entrants submit a half-finished bot.
- *Bugs*: keep the natural ones. Real bots mislabel positions, count postflop calls as preflop, and time out on half a core. Keep a small "broken" bin too.

**Generations.** This is the forecast of what the competition will present.

- Generation 0: kit only. It should look like last season's field, and that is checked (section 5).
- Generation 1: kit plus last year's write-ups. These are the returners.
- Generation 2: written to beat a sample of generation 1. This is the counter-meta.
- Red team: written to beat our current bot with its source in hand.

Track how the statistics move from one generation to the next. That movement is the prediction.

**Designed populations.** The organisers say season 2 adds opponent populations that reward adaptation. So build parametric bots with dials (tightness, aggression, fold to a raise, bluff rate, where any bet-size cut-off sits, how fast it adapts, sizing scheme) and deal them as whole tables of one type and as mixed tables. Include:

- switchers, which change style part-way through a match;
- slow and fast adapters;
- near-equilibrium bots, from our own solver once it exists;
- exploiters, which best-respond to our base strategy.

**The strong end.** A pool with nothing strong repeats last year's ceiling problem, where 10 of 23 opponents were beaten for the maximum and drowned out the rest. Strong bots come from the real top finishers, solver-derived bots at several sizes, and the red team.

## 3. Scenarios

| | Scenario | Built from |
|---|---|---|
| A | Last season's field | weights fitted to the real clusters and to the anchors in section 5 |
| B | Forecast season 2 entrants | generations 1 and 2, more solver bots |
| C | One-type tables | all nits, all stations, all maniacs, all tight-aggressive, all light 3-bettors, all near-equilibrium, all adaptive |
| D | Mixed designed tables and switchers | parametric bots |
| E | Elite table | real top finishers and the red team |
| F | Format variants | four-player 8-big-blind shove-or-fold; 2 to 6 players; 20, 100 and 300 big blinds deep; 400, 800 and 1,600 hands; duplicate deals |

The score card gives BB/100 with an interval for each scenario. The headline is the average over scenarios together with the worst one.

## 4. Splits

- **Develop**: samples of generations 0 and 1, parametric bots, part of other people's pools. Free to look at.
- **Validate**: generated families from a different author model and prompt, the rest of other people's pools, and the real bots Thorp, floorfix, CrimsonBot and Foldilocks. Used to accept or reject a change.
- **Sealed**: Gunslinger, Pantheon, goku, one whole held-back generation and one red-team set. Looked at only at stage gates. Every look is logged.

Never tune against validate or sealed.

## 5. Checks that the pool is realistic

1. **Statistics.** Scenario A's spread of VPIP, PFR, aggression, fold, call and raise rates against the real means, spreads and cluster shares.
2. **Folding to 3-bets** by strength tier against the measured 87 to 88% for the top 64.
3. **Anchors.** Real bots must score in scenario A roughly what they really scored. skantbot8 as submitted should come out near +4 BB/100, and goku near +7.6. If skantbot8 shows +20, the pool is too soft. Fit scenario A's weights so the anchors land.
4. **Order.** The real bots should not come out in reverse of their real results. Expect loose agreement only, because single qualifiers were noisy.
5. **Variety.** Count the distinct sizing signatures and cap any one cluster's weight.

## 6. Bookkeeping

- `pool/registry.json`, one entry per bot: id, source URL and commit, licence, family, author model, generation, persona, whether it adapts, known bugs, measured statistics, strength against a fixed panel, milliseconds per decision on half a core, split.
- Third-party bots stay unmodified in their own folders with their licence. Adapters live outside them.
- Third-party code is untrusted. Read it before running it, and run it only inside the sandbox container with no network.
- Do not copy other entrants' code into our bot.
