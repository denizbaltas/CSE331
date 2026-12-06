#!/bin/sh
# TR01 test case 2: U1 runs 4 processes (u1p1-u1p4); U2 runs 6 processes (u2p1-u2p6).
# usage (as root):  ./run_tc2.sh linux|stride <run number>
TERM=dumb; export TERM
SCHED=$1
RUN=$2
DIR=/root/tr01
OUT=$DIR/${SCHED}_tc2_run${RUN}.top
mkdir -p $DIR

if [ "$SCHED" = stride ]; then /root/switch 1; else /root/switch 0; fi

for i in 1 2 3 4; do
	su - u1 -c "nohup /home/u1/u1p$i >/dev/null 2>&1 &"
done
for i in 1 2 3 4 5 6; do
	su - u2 -c "nohup /home/u2/u2p$i >/dev/null 2>&1 &"
done
sleep 2

# tickets (stride) and pids of the ten test processes
grep -E " (u1p[1-4]|u2p[1-6])$" /proc/stride_stats > $OUT.stats 2>/dev/null
top -n 100 -d 1 -b > $OUT

for i in 1 2 3 4; do pkill -x u1p$i; done
for i in 1 2 3 4 5 6; do pkill -x u2p$i; done
/root/switch 0
echo "done: $OUT"
