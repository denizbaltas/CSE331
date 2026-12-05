/*
 * CSE331 Phase II - Part B test program (uses BOTH system calls)
 * Build on the VM:  gcc -o stride_test stride_test.c
 *
 * TODO(Person 2): fill in. Suggested checks:
 *   1. get_ticket(0) and get_ticket(getpid()) -> same value, in 1..100
 *   2. get_ticket(1)  (init)                  -> 1..100
 *   3. get_ticket(99999)                      -> -1, errno == ESRCH
 *   4. fork 3 children, print each child's ticket from the parent
 *   5. set_stride(1) -> returns old state; set_stride(1) again -> returns 1
 *   6. while enabled: sched_setscheduler(0, SCHED_FIFO, ..) must have no effect
 *      (sched_getscheduler(0) still SCHED_OTHER)
 *   7. set_stride(0) -> returns 1;  set_stride(5) -> -1, errno == EINVAL
 */
#include <stdio.h>
#include <unistd.h>
#include <sched.h>
#include "stride.h"

int main(void)
{
	printf("pid=%d tickets=%d\n", getpid(), get_ticket(0));
	/* TODO(Person 2) */
	return 0;
}
