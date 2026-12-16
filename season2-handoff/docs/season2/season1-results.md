# Season 1 results we could recover

The participant portal's sign-in no longer works (15 December 2026), so the official leaderboard and match replays cannot be reached. These two tables were recovered from finalists' public repositories.

## UK National Championship, final standings (top 10 of 52)

Source: `docs/final_leaderboard.png` in github.com/clarkechong/fullhouse-2026-goku. The image is headed "final standings · 52 bots · combined Q1+Q2+Phase 1" and shows only the top 10.

| # | Bot | BB/100 | Matches |
|---|---|---|---|
| 1 | Hyperion | 10.95 | 117 |
| 2 | Oxvard | 7.64 | 80 |
| 3 | goku | 7.57 | 117 |
| 4 | make_no_mistakes | 5.54 | 80 |
| 5 | SevenDeuces | 5.27 | 115 |
| 6 | BATNEEC | 4.97 | 80 |
| 7 | RODBOTv2 | 4.31 | 80 |
| 8 | IveyBot (skantbot8) | 4.17 | 117 |
| 9 | Overfitted | 4.11 | 116 |
| 10 | NecessarySkew | 3.94 | 80 |

Our second entry of the same code ("pavan kumar") finished 20th on 2.60 BB/100. The two entries differ by 1.57 BB/100 with identical code, which is a floor on the noise in this table. A rough estimate from hand counts puts the real uncertainty nearer ±4.

What it means: the UK title was won at about 11 BB/100 and we were at about 4. Everything from 4th to 10th sits within 1.6 BB/100 of us.

## Qualifier 2, the 64 qualifiers in finishing order

Source: `tools/read_logs/leaderboard.py` in github.com/TimoJanssen1/tumbleweed, which says these are the handles as they appear in the official ranking and in the match logs' `bot_name` fields.

1 jew · 2 CallMeMaybe · 3 SevenDeuces · 4 NecessarySkew · 5 Looper257 · 6 Oxvard · 7 BussBot-v3 · 8 Taleto13 · 9 winning · 10 CrimsonBot · 11 FerdaBot · 12 Khan't Fold · 13 make_no_mistakes · 14 Tumble-Weed-Dutch-v2 · 15 Lekemog · 16 ant-bot · 17 twader · 18 Hyperion · 19 durak · 20 jotaroZAWARUDO · 21 TheQuantBot · 22 talan · 23 Overfitted · 24 Inefficiency · 25 +ev · 26 Pantheon · 27 sam_bot_lfg_2 · 28 50CentRaise · **29 IveyBot** · 30 bav · 31 poker? I barely know her · **32 pavan kumar** · 33 I hate arsenal · 34 Pascal · 35 RODBOTv2 · 36 BATNEEC · 37 GrandSlam · 38 Javis · 39 Freelo · 40 Super2Trooper · 41 goku · 42 72o · 43 alan · 44 elprofesoriqo · 45 not_so_simple_bot · 46 Lyra · 47 SaviourBot · 48 TheHouse · 49 I'mDeffoCappin · 50 VolatileNeuron · 51 never played poker · 52 gems_VC2 · 53 PhoonTooMuchForPoker · 54 Thorp · 55 SummerSun · 56 SuperExtraDeluxeMegaBot · 57 NEMESIS · 58 G-Forge · 59 TheCrystalline · 60 Bot2 · 61 BeginnersLuck V3 · 62 Foldilocks · 63 BOTv2 · 64 Worm

## Bots on these lists whose code is public

| Bot | Qualifier 2 | Finals | Code |
|---|---|---|---|
| Tumble-Weed-Dutch / Gunslinger | 14th | 4th international | TimoJanssen1/tumbleweed |
| Pantheon (v16_squeeze_C_metacap) | 26th | 5th international | linxkon/hellopockerFH |
| goku | 41st | UK 3rd, 7.57 BB/100 | clarkechong/fullhouse-2026-goku |
| CrimsonBot | 10th | top 64 | luv-barnwal/crimsonbot-fullhouse-poker-bot |
| Thorp | 54th | "top 40" | ZealousEar/PokerBot, branch `finals-as-submitted` |
| Foldilocks (Deep CFR) | 62nd | 15th of 64 | advitrocks9/fullhouse-bot |
| IveyBot / pavan kumar (skantbot8) | 29th / 32nd | UK 8th / 20th | this repo |

Qualifier rank and final rank barely agree (goku 41st then UK 3rd, Hyperion 18th then UK 1st, CrimsonBot 10th then outside the top places). A single qualifier says little about strength.

## Other real numbers

- Top-64 bots folded to a 3-bet about 87 to 88% of the time (tumbleweed README, measured from the Qualifier 2 logs).
- 74 real bots clustered by a finalist: 23 nit, 20 tight-aggressive, 9 loose-aggressive, 3 calling stations, 7 maniacs, 12 with too little data. Mean VPIP 0.254, PFR 0.144, fold on 61% of actions, call on 13% (ZealousEar `data/field_priors.npz`).
- goku: +26.1 BB/100 in its author's backtest, +18.5 in Qualifier 2, +7.6 over the finals. Test pools flatter a bot.
- International winner CallMeMaybe: 18 BB/100 at the final table, next best 11 (its author's post).
- Pantheon's author counts +433,707 chips over 36 finals matches and 21,273 hands played, with a bust in 17 of the 36.
