/*
 * CSE331 Phase II - Part C: kernel instrumentation module
 * Creates /proc/stride_stats with one line per task:
 *   pid tickets stride pass utime stime dispatches wait_jiffies comm
 *
 *   utime, stime : CPU time in jiffies (HZ ticks)
 *   dispatches   : times the task was switched onto the CPU
 *   wait_jiffies : total time it was runnable but not running
 *
 * The counters are maintained in kernel/sched.c (stride_picked label,
 * stride_init_task) for BOTH schedulers, so the same module reads both.
 *
 * Build against the 2.4.27-10 tree (same headers the kernel was built with):
 *   gcc -D__KERNEL__ -DMODULE -I/usr/src/kernel-source-2.4.27/include -O2 -c stride_stats.c
 *   insmod ./stride_stats.o ; cat /proc/stride_stats ; rmmod stride_stats
 */
#include <linux/module.h>
#include <linux/kernel.h>
#include <linux/sched.h>
#include <linux/proc_fs.h>

static int stride_read_proc(char *page, char **start, off_t off,
			    int count, int *eof, void *data)
{
	struct task_struct *p;
	int len = 0;

	/* one page per read in 2.4; stop before the page is full */
	read_lock(&tasklist_lock);
	for_each_task(p) {
		if (len > PAGE_SIZE - 160)
			break;
		len += sprintf(page + len, "%d %d %lu %Lu %lu %lu %lu %lu %s\n",
			       p->pid, p->tickets, p->stride, p->pass,
			       p->times.tms_utime, p->times.tms_stime,
			       p->sched_dispatches, p->sched_wait_total,
			       p->comm);
	}
	read_unlock(&tasklist_lock);

	*eof = 1;
	return len;
}

int init_module(void)
{
	if (!create_proc_read_entry("stride_stats", 0444, NULL,
				    stride_read_proc, NULL))
		return -ENOMEM;
	return 0;
}

void cleanup_module(void)
{
	remove_proc_entry("stride_stats", NULL);
}

MODULE_LICENSE("GPL");
