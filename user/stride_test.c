#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <sched.h>
#include <errno.h>
#include <sys/wait.h>
#include "stride.h"

int main(void)
{
	int t0, tself, t1, tbad;
	int i, ret, old1, old2, old3, pol;
	pid_t pids[3];
	struct sched_param sp;

	t0 = get_ticket(0);
	tself = get_ticket(getpid());
	printf("[1] get_ticket(0)=%d, get_ticket(getpid())=%d -> %s\n",
	       t0, tself,
	       (t0 == tself && t0 >= 1 && t0 <= 100) ? "PASS" : "FAIL");

	t1 = get_ticket(1);
	printf("[2] get_ticket(1)=%d -> %s\n",
	       t1, (t1 >= 1 && t1 <= 100) ? "PASS" : "FAIL");

	errno = 0;
	tbad = get_ticket(99999);
	printf("[3] get_ticket(99999)=%d, errno=%d (ESRCH=%d) -> %s\n",
	       tbad, errno, ESRCH,
	       (tbad == -1 && errno == ESRCH) ? "PASS" : "FAIL");

	printf("[4] Forking 3 children:\n");
	for (i = 0; i < 3; i++) {
		pids[i] = fork();
		if (pids[i] == 0) {
			sleep(1);
			exit(0);
		}
	}
	for (i = 0; i < 3; i++) {
		int tc = get_ticket(pids[i]);
		printf("    child %d (pid=%d) tickets=%d -> %s\n",
		       i + 1, pids[i], tc,
		       (tc >= 1 && tc <= 100) ? "PASS" : "FAIL");
	}
	for (i = 0; i < 3; i++) {
		waitpid(pids[i], NULL, 0);
	}

	old1 = set_stride(1);
	old2 = set_stride(1);
	printf("[5] set_stride(1) old=%d, second set_stride(1) old=%d -> %s\n",
	       old1, old2,
	       ((old1 == 0 || old1 == 1) && old2 == 1) ? "PASS" : "FAIL");

	sp.sched_priority = 1;
	sched_setscheduler(0, SCHED_FIFO, &sp);
	pol = sched_getscheduler(0);
	printf("[6] sched_getscheduler(0)=%d (SCHED_OTHER=%d) -> %s\n",
	       pol, SCHED_OTHER, (pol == SCHED_OTHER) ? "PASS" : "FAIL");

	old3 = set_stride(0);
	errno = 0;
	ret = set_stride(5);
	printf("[7] set_stride(0)=%d, set_stride(5)=%d, errno=%d (EINVAL=%d) -> %s\n",
	       old3, ret, errno, EINVAL,
	       (old3 == 1 && ret == -1 && errno == EINVAL) ? "PASS" : "FAIL");

	return 0;
}
