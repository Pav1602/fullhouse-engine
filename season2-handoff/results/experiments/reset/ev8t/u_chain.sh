#!/bin/bash
cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff
export PYTHONHASHSEED=0
E=results/experiments/reset/ev8t
nice -n 19 .venv/bin/python $E/u_t1_corpus.py > $E/u_t1_corpus_ev8u2.log 2>&1
nice -n 19 .venv/bin/python $E/u_matches.py std --workers 4 > $E/u_std.log 2>&1
nice -n 19 .venv/bin/python $E/u_matches.py reset --workers 4 > $E/u_reset.log 2>&1
nice -n 19 .venv/bin/python $E/u_t2_pairs.py > $E/u_t2_pairs.log 2>&1
nice -n 19 .venv/bin/python $E/u_t5.py run ev8u_debug > $E/u_t5_rerun.log 2>&1
D=results/experiments/rc1/fuzz
nice -n 19 .venv/bin/python $D/u_t3.py > $D/u_t3.log 2>&1
export FUZZ_BOT=$PWD/results/experiments/ev3/frozen/ev8u/bot.py FUZZ_DBG=$PWD/results/experiments/ev3/frozen/ev8u_debug/bot.py FUZZ_RECOVERY_OUT=$PWD/$D/recovery_ev8u.json
nice -n 19 .venv/bin/python $D/fuzz_run.py $D/u_run_s1.json 1 --passes 2 > $D/u_run_s1.log 2>&1
nice -n 19 .venv/bin/python $D/fuzz_run.py $D/u_run_rel.json 2 --passes 2 > $D/u_run_rel.log 2>&1
nice -n 19 .venv/bin/python $D/fuzz_run.py $D/u_run_dbg.json 2 --passes 2 --debug > $D/u_run_dbg.log 2>&1
nice -n 19 .venv/bin/python $D/recovery.py > $D/u_recovery.log 2>&1
echo CHAINDONE > $E/u_chain.done
