#!/bin/sh
# wait (inside one background command) until the 1-minute load average is under 24
while :; do l=$(cut -d' ' -f1 /proc/loadavg | cut -d. -f1); [ "$l" -lt 24 ] && break; sleep 15; done
