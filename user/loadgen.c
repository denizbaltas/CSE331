/*
 * CSE331 Phase II - Part C: CPU-intensive load generator
 * Usage (VM):  ./loadgen <nproc=10> <seconds=30> <stride 0|1> <outdir>
 *
 * TODO(Person 3):
 *   - parent: set_stride(mode); fork nproc children; wait for all;
 *             set_stride(0) at the end.
 *   - child : record its ticket with get_ticket(0);
 *             loop  i = (i + 1) % 1000;  counting iterations (throughput);
 *             every ~100 ms read getitimer(ITIMER_VIRTUAL / ITIMER_PROF)
 *             (start both timers with a large value first, see man getitimer);
 *             after <seconds> wall time, write one line to <outdir>/p<pid>.txt:
 *               pid tickets user_ms prof_ms iterations wall_ms
 *   - IMPORTANT: start all children at the same moment (e.g. they block on a
 *     pipe that the parent closes), otherwise early children get a head start.
 *   - analysis/analyze.py reads the files:
 *       actual share   = prof_ms / sum(prof_ms)
 *       expected share = tickets / sum(tickets)
 */
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <sys/time.h>
#include <sys/wait.h>
#include "stride.h"

int main(int argc, char **argv)
{
	/* TODO(Person 3) */
	return 0;
}
