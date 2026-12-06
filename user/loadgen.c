/*
 * CSE331 Phase II - Part C: CPU-intensive load generator
 * Usage (VM):  ./loadgen <nproc> <seconds> <stride 0|1> <outdir>
 *
 * Parent : (stride=1 only) set_stride(1); create a pipe used as a start
 *          barrier; fork nproc children; close the pipe so all children
 *          start at the same moment; wait for them; set_stride(0).
 * Child  : close the write end, block on the pipe until EOF, read its ticket
 *          with get_ticket(0), start ITIMER_VIRTUAL and ITIMER_PROF with a
 *          large value (getitimer returns the REMAINING time, so used time =
 *          initial - remaining), run a CPU loop for <seconds> of wall time,
 *          then write one line to <outdir>/p<pid>.txt:
 *              pid tickets user_ms prof_ms iterations wall_ms
 *
 * analysis/analyze.py reads these files:
 *     actual share   = prof_ms / sum(prof_ms)
 *     expected share = tickets / sum(tickets)   (1/N for the default Linux run)
 *
 * NOTE: set_stride() needs root (CAP_SYS_NICE). Stride runs therefore have to
 * be started as root; the Linux runs do not call set_stride at all.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <unistd.h>
#include <fcntl.h>
#include <sys/types.h>
#include <sys/stat.h>
#include <sys/time.h>
#include <sys/wait.h>
#include "stride.h"

/* large enough that the timers never expire during a run */
#define BIG_TIMER_SEC 3600L
#define INNER_LOOP    1000UL

static long long tv_to_ms(struct timeval tv)
{
	return (long long)tv.tv_sec * 1000LL + tv.tv_usec / 1000;
}

static long long now_ms(void)
{
	struct timeval tv;
	gettimeofday(&tv, NULL);
	return tv_to_ms(tv);
}

/* start one timer (ITIMER_VIRTUAL or ITIMER_PROF) with a large value */
static void start_timer(int which)
{
	struct itimerval it;

	it.it_interval.tv_sec = 0;
	it.it_interval.tv_usec = 0;
	it.it_value.tv_sec = BIG_TIMER_SEC;
	it.it_value.tv_usec = 0;
	if (setitimer(which, &it, NULL) < 0)
		perror("setitimer");
}

/* CPU time used since start_timer(): initial value minus remaining value */
static long long used_ms(int which)
{
	struct itimerval it;

	if (getitimer(which, &it) < 0) {
		perror("getitimer");
		return -1;
	}
	return BIG_TIMER_SEC * 1000LL - tv_to_ms(it.it_value);
}

static void run_child(int barrier_rd, int seconds, const char *outdir)
{
	char buf;
	char path[512];
	FILE *f;
	volatile unsigned long i = 0;
	unsigned long long iterations = 0;
	long long t0, t_end, wall_ms, user_ms, prof_ms;
	int tickets;
	unsigned long k;

	/* wait for the parent to close its write end: all children start together */
	while (read(barrier_rd, &buf, 1) > 0)
		;
	close(barrier_rd);

	tickets = get_ticket(0);

	start_timer(ITIMER_VIRTUAL);
	start_timer(ITIMER_PROF);

	t0 = now_ms();
	t_end = t0 + (long long)seconds * 1000LL;

	for (;;) {
		for (k = 0; k < INNER_LOOP; k++)
			i = (i + 1) % 1000;
		iterations += INNER_LOOP;
		if (now_ms() >= t_end)
			break;
	}

	wall_ms = now_ms() - t0;
	user_ms = used_ms(ITIMER_VIRTUAL);
	prof_ms = used_ms(ITIMER_PROF);

	snprintf(path, sizeof(path), "%s/p%d.txt", outdir, (int)getpid());
	f = fopen(path, "w");
	if (!f) {
		perror(path);
		exit(1);
	}
	fprintf(f, "%d %d %lld %lld %llu %lld\n",
		(int)getpid(), tickets, user_ms, prof_ms, iterations, wall_ms);
	fclose(f);
}

int main(int argc, char **argv)
{
	int nproc, seconds, stride_on, i, fds[2], status;
	const char *outdir;
	pid_t pid;

	if (argc != 5) {
		fprintf(stderr, "usage: %s <nproc> <seconds> <stride 0|1> <outdir>\n",
			argv[0]);
		return 1;
	}
	nproc = atoi(argv[1]);
	seconds = atoi(argv[2]);
	stride_on = atoi(argv[3]);
	outdir = argv[4];

	if (nproc <= 0 || seconds <= 0 || (stride_on != 0 && stride_on != 1)) {
		fprintf(stderr, "bad arguments\n");
		return 1;
	}

	mkdir(outdir, 0755);	/* ignore EEXIST */

	if (stride_on) {
		if (set_stride(1) < 0) {
			perror("set_stride(1) (must run as root)");
			return 1;
		}
	}

	if (pipe(fds) < 0) {
		perror("pipe");
		return 1;
	}

	for (i = 0; i < nproc; i++) {
		pid = fork();
		if (pid < 0) {
			perror("fork");
			break;
		}
		if (pid == 0) {
			close(fds[1]);	/* children only read the barrier */
			run_child(fds[0], seconds, outdir);
			exit(0);
		}
	}

	/* parent: closing the write end releases every child at once */
	close(fds[0]);
	close(fds[1]);

	while (wait(&status) > 0)
		;

	if (stride_on) {
		if (set_stride(0) < 0)
			perror("set_stride(0)");
	}
	return 0;
}
