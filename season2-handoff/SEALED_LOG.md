# Sealed log

Every run on a sealed scenario appends one line here: UTC time | scenarios | seeds | hands | bot | reason. Never run sealed scenarios for tuning.

2026-12-15T19:00Z..20:45Z | qualification matches (pool/qual/run_all.py, before this log and guard existed) | seeds=1,2 | hands=200 | bots=ZealousEar x2 refs, txnujk09 x3, luv-barnwal x1 (clean-run sealed bots) | cmd=python3 -I pool/qual/run_all.py 12 | reason: load/latency qualification only, no strength or behaviour statistic was read from them; retro-logged when the sealed split was fixed on 15 Dec 2026
2026-12-16 04:03:07Z | sealed_one_station,sealed_one_trapper | seeds=301-340 | hands=400 | bot=skantbot8 | run=sealed_sub_skb8_house | reason: Gate 1 sealed look, one run, plan in EXPERIMENTS.md
2026-12-16 04:06:27Z | sealed_one_station,sealed_one_trapper | seeds=301-340 | hands=400 | bot=ev2g_debug | run=sealed_sub_ev2g_house | reason: Gate 1 sealed look, one run, plan in EXPERIMENTS.md
2026-12-16 04:22:28Z | sealed_field | seeds=301-324 | hands=400 | bot=skantbot8 | run=sealed_skb8_sealed_field | reason: Gate 1 sealed look, one run, plan in EXPERIMENTS.md
2026-12-16 04:31:28Z | sealed_field | seeds=301-324 | hands=400 | bot=ev2g_debug | run=sealed_ev2g_sealed_field | reason: Gate 1 sealed look, one run, plan in EXPERIMENTS.md
