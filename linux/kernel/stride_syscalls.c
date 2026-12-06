/*
 * CSE331 Phase II - Part B: Stride scheduler system calls
 */
#include <linux/kernel.h>
#include <linux/sched.h>
#include <linux/errno.h>

extern int stride_set_enabled(int on);

asmlinkage int sys_set_stride(int on)
{
	if (on != 0 && on != 1)
		return -EINVAL;

	if (!capable(CAP_SYS_NICE))
		return -EPERM;

	return stride_set_enabled(on);
}


asmlinkage int sys_get_ticket(pid_t pid)
{
	struct task_struct *p;
	int t = -ESRCH;

	read_lock(&tasklist_lock);
	p = pid ? find_task_by_pid(pid) : current;
	if (p)
		t = p->tickets;
	read_unlock(&tasklist_lock);

	return t;
}
