#!/bin/sh
# TR01 test case 1: U1 runs P1; U2 runs P2 and P3.
# usage (as root):  ./run_tc1.sh linux|stride <run number>
TERM=dumb; export TERM
SCHED=$1
RUN=$2
DIR=/root/tr01
OUT=$DIR/${SCHED}_tc1_run${RUN}.top
mkdir -p $DIR

if [ "$SCHED" = stride ]; then /root/switch 1; else /root/switch 0; fi

su - u1 -c 'nohup /home/u1/u1p1 >/dev/null 2>&1 &'
su - u2 -c 'nohup /home/u2/u2p1 >/dev/null 2>&1 &'
su - u2 -c 'nohup /home/u2/u2p2 >/dev/null 2>&1 &'
sleep 2

# tickets (stride) and pids of the three test processes
grep -E " (u1p1|u2p1|u2p2)$" /proc/stride_stats > $OUT.stats 2>/dev/null
top -n 100 -d 1 -b > $OUT

pkill -x u1p1
pkill -x u2p1
pkill -x u2p2
/root/switch 0
echo "done: $OUT"
