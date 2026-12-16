#!/bin/bash
# Runs the lines of results/experiments/ev3/queue_pb.txt one at a time (each run_arm_pb.py: at most 3 matches in parallel, chunks wait for load < 24). From season2-handoff/.
# A line is a full command; the first line is removed when it starts. Stops when queue_pb.txt is empty and queue_pb.stop exists. From season2-handoff/.
cd "$(dirname "$0")/../../.."
Q=results/experiments/ev3/queue_pb.txt
touch $Q
while true; do
  line=$(head -n1 $Q)
  if [ -z "$line" ]; then
    [ -f results/experiments/ev3/queue_pb.stop ] && break
    sleep 20; continue
  fi
  sed -i '1d' $Q
  echo "$(date +%T) START $line" >> results/experiments/ev3/queue_pb.log
  bash -c "$line" >> results/experiments/ev3/queue_pb.log 2>&1
  echo "$(date +%T) END" >> results/experiments/ev3/queue_pb.log
done
echo QUEUE_DONE >> results/experiments/ev3/queue_pb.log
