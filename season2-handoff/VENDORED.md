# VENDORED

Official Fullhouse Hackathon engine, copied unmodified. Do not edit these files; put needed changes in notes or a wrapper.

- Source: https://github.com/uzlez/fullhouse-engine
- Commit: a80b26957db5f5515d9273a15d1b73aadf8985db
- Commit date: Sun May 24 20:39:43 2026 +0100 ("Merge branch 'fixes/schema-defaults'")
- Cloned to: /tmp/claude-1000/s/607335823378/scratchpad/vendor/fullhouse-engine
- Official README is at OFFICIAL_README.md (copy of README.md).

## Version differences vs the task spec
- requirements.txt pins only eval7==0.1.7 and treys==0.1.8; numpy/scipy/scikit-learn are ">=" ranges and flask>=3.0.0 is unpinned. The official sandbox/Dockerfile pins numpy==1.26.4, scipy==1.13.0, treys==0.1.8, scikit-learn==1.5.2, eval7==0.1.7 on python:3.10-slim, matching the spec. .venv uses the Dockerfile pins (plus flask 3.x, pytest for local use).
- The official repo has 5 bots (aggressor, mathematician, ref_bot_2, shark, template), not 6.
- Not copied: .gitignore (upstream repo metadata). Copied extras: db/schema.sql, demo.py, Makefile, sandbox.sh, LICENSE, CONTRIBUTING.md.

## Season 1 bot (ours, not official)
- bots/skantbot8/bot.py copied from /home/gsgill/Projects/Poker-bot/fullhouse-engine/bots/skantbot8/ (only file: bot.py; __pycache__ not copied)
- Last parent-repo commit touching it: 03c3db6e5644ef5ddc530dfa4474117e587ea36c Fri May 29 20:53:04 2026 +0100
- sha256: 7271dc3e561217d69d3ac64a22b824774b656f34fb1dc781d58fff3729de7c37

## sha256 of vendored files (verified equal to upstream a80b269)
```
d63a0a5c6560e979e7a52eba159469f58fdd4b1821732e1d2de631cf3b71a5f8  OFFICIAL_README.md
95c87ade625041f7cc6221d6cc36eac11f89f3f452753b20a402126c31f7e9c2  engine/game.py
9759284729099b98d7e784824fc7ff8705c1fa846c6b8ebede848832e4a2325a  engine/tournament.py
f07bd9bc6ab77796abbcd22aa1ff2ea753af430a496bdd5421c65cb0a1b18f9a  sandbox/Dockerfile
527ce69a451e825f680ad3b8aa92176d795534e87b01e387211d86074de760d3  sandbox/match.py
fa7114e6b3f944b8fdc4ea83dd12e74a216ffea1a3702aed45f7459c203eaa5f  sandbox/runner.py
e1065f4c99991082d7fb86d97e0022016a9a909ba82356edddab1d8cdb5586aa  sandbox/validator.py
04db5e1eeb0f3e39b6325af598743c6fe1a57b587d5d54feb5544fea465bff44  bots/aggressor/bot.py
782e554e28f81093bb7d164b89e703fd37c931f0c56bc586f9a488af1261cf4b  bots/mathematician/bot.py
b617c65292ccc02e2b40e7c9eb9c33f819accdc8bdf250830e1df37fed8a765c  bots/ref_bot_2/bot.py
1409a778b3cc6905196194d834a77be7fcfdc0f5a02213121501bb7bcf09edf9  bots/shark/bot.py
05f7e37469d35454cbced230509a960af1a191b4469a360062a2ed37b43fab13  bots/template/bot.py
b86d521fa4337fbb926eedba6d7cfb7ba088d0de7d67df0d6101a271f54f0ae9  tests/test_engine.py
9aa015a405f89ec31ad218286c560fc69a42346c6486963781b08f386681b73f  db/schema.sql
0582a2f807956ca307365f2b54ae2b5ed5fa6e779e60b8dea46fd03435982a37  requirements.txt
312670745dc264a7c6b144286155c4509c997e74381bb71539114ba70dbade39  Makefile
3d4d2bb42e4bdda1841fad89be3e0b57bbbf98b7a5e0452c050922da8b764405  sandbox.sh
56a471390e82085f707debc00f06c0c39fc221133151541d99104782ca522012  demo.py
dbcf2c5edaee0d36044a925b30f7bdcc876ce4801bacfe1aa3027b78f874ec4c  LICENSE
837ee16de86dd49db2bac403316e932c293e02418b5557b1fdf44f23b937b43b  CONTRIBUTING.md
```

## engine_2027/ (organiser branch, not merged; vendored 2026-12-15)

- Source: github.com/uzlez/fullhouse-engine, branch `origin/fix/engine-2027-correctness` (as cloned in pool/src/organisers__fullhouse-engine)
- Commit: 15d3d8052643f26ddf1ea2ee842856919321b183 ("Fix Docker sandbox launch and kill wedged containers"); parent ff5a16d "Engine correctness fixes for 2027"
- Export: `git -C pool/src/organisers__fullhouse-engine archive origin/fix/engine-2027-correctness | tar -x -C engine_2027/` (clone checkout untouched). Never edit; the bench selects it with `--engine 2027`.
- Its own tests: `cd engine_2027 && ../.venv/bin/python -m pytest tests -q` = 27 passed, 1 skipped (Docker-only test).
- Docker image for it: `fullhouse-sandbox:2027` (built from sandbox_local/Dockerfile.rootless with context engine_2027/sandbox/; the Dockerfile is byte-identical to 2026's, runner.py differs).
- sha256 of every exported file (computed on the exported tree, excluding __pycache__):
```
d68d101f2e48cef78ea5caf9c396f240483e9e176e30e40e7702f9551c09fec4  .gitignore
837ee16de86dd49db2bac403316e932c293e02418b5557b1fdf44f23b937b43b  CONTRIBUTING.md
dbcf2c5edaee0d36044a925b30f7bdcc876ce4801bacfe1aa3027b78f874ec4c  LICENSE
312670745dc264a7c6b144286155c4509c997e74381bb71539114ba70dbade39  Makefile
83217ede82cbd14648efb1ad3169f323e1090da64d010e3b6d6954e12955deb2  README.md
04db5e1eeb0f3e39b6325af598743c6fe1a57b587d5d54feb5544fea465bff44  bots/aggressor/bot.py
782e554e28f81093bb7d164b89e703fd37c931f0c56bc586f9a488af1261cf4b  bots/mathematician/bot.py
b617c65292ccc02e2b40e7c9eb9c33f819accdc8bdf250830e1df37fed8a765c  bots/ref_bot_2/bot.py
1409a778b3cc6905196194d834a77be7fcfdc0f5a02213121501bb7bcf09edf9  bots/shark/bot.py
05f7e37469d35454cbced230509a960af1a191b4469a360062a2ed37b43fab13  bots/template/bot.py
9aa015a405f89ec31ad218286c560fc69a42346c6486963781b08f386681b73f  db/schema.sql
56a471390e82085f707debc00f06c0c39fc221133151541d99104782ca522012  demo.py
223799324e577ef78291683d3e5a9af618c6f2dafea64be5025899490dd573f8  engine/game.py
ae6b6b33753db9964000248b3df0a3c2af3eaf89b783f6c032b5a56b70c8f34c  engine/tournament.py
0582a2f807956ca307365f2b54ae2b5ed5fa6e779e60b8dea46fd03435982a37  requirements.txt
46f1a1e24c27a85ba108b43c1b4902848853f9fc1d4575c03ec809616892e632  sandbox.sh
f07bd9bc6ab77796abbcd22aa1ff2ea753af430a496bdd5421c65cb0a1b18f9a  sandbox/Dockerfile
a8d9900397c78ae1a45383f8ea7550d326873e4360d6db1cb5d3cdca95461743  sandbox/match.py
27089b5a1fd19b27e4a29c1c148f4c1bcd1a50f901ca5bdb52f16db9a03e23d5  sandbox/runner.py
e1065f4c99991082d7fb86d97e0022016a9a909ba82356edddab1d8cdb5586aa  sandbox/validator.py
b86d521fa4337fbb926eedba6d7cfb7ba088d0de7d67df0d6101a271f54f0ae9  tests/test_engine.py
03b19325b5a07b262535505ad5cfa30b5caabd45871e16590c2a32fa01352095  tests/test_rules.py
a210b88ad36d395851ccad44705dec1d516d53751df525f9270df78fe3603027  tests/test_sandbox.py
c395dc3816cb8c36be9b1e54b1a178d1afa745a366ec14151b404c4d237b7051  tests/test_tournament.py
```
