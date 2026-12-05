/*
 * CSE331 Phase II - Part B: Stride scheduler system calls
 *
 * TODO(Person 2):
 *   1. kernel/Makefile         -> add:  obj-y += stride_syscalls.o
 *   2. arch/i386/kernel/entry.S -> after the 259 entry (getProcessInfoF26):
 *          .long SYMBOL_NAME(sys_set_stride)    -> 260
 *          .long SYMBOL_NAME(sys_get_ticket)    -> 261
 *   3. include/asm-i386/unistd.h (+ /usr/include/asm/unistd.h on the VM):
 *          #define __NR_set_stride  260
 *          #define __NR_get_ticket  261
 *      NR_syscalls is 270 in include/linux/sys.h, so 260/261 fit.
 *   4. user/stride.h + user/stride_test.c (wrappers and test program).
 *
 * Everything the scheduler needs already exists in kernel/sched.c (Part A):
 *   int stride_enabled;              current state (read only here)
 *   int stride_set_enabled(int on);  takes the right locks, resets passes,
 *                                    returns the previous state
 *   task->tickets, task->stride, task->pass
 */
#include <linux/kernel.h>
#include <linux/sched.h>
#include <linux/errno.h>

/*
 * int set_stride(int on)
 *   on == 1 : enable stride scheduling, on == 0 : back to the Linux scheduler
 *   returns the previous state (0/1), or -EINVAL / -EPERM
 */
asmlinkage int sys_set_stride(int on)
{
	/* TODO(Person 2):
	 *   - if on is not 0 or 1           -> return -EINVAL
	 *   - optional: only root may switch -> if (!capable(CAP_SYS_NICE)) return -EPERM;
	 *   - return stride_set_enabled(on);
	 */
	return -ENOSYS;
}

/*
 * int get_ticket(pid_t pid)
 *   returns the ticket count of process pid (pid == 0 -> the caller),
 *   or -ESRCH if there is no such process
 */
asmlinkage int sys_get_ticket(pid_t pid)
{
	/* TODO(Person 2):
	 *   struct task_struct *p;
	 *   int t = -ESRCH;
	 *   read_lock(&tasklist_lock);
	 *   p = pid ? find_task_by_pid(pid) : current;
	 *   if (p) t = p->tickets;
	 *   read_unlock(&tasklist_lock);
	 *   return t;
	 */
	return -ENOSYS;
}
