/*
 * CSE331 Phase II - Part C: kernel instrumentation module
 * Creates /proc/stride_stats; one line per task:
 *   pid tickets stride pass utime stime dispatches wait_total comm
 *
 * TODO(Person 3):
 *   - add instrumentation fields to task_struct (see TODO in
 *     include/linux/sched.h) and update them in kernel/sched.c (see the
 *     TODO at the stride_picked label and in stride_init_task()).
 *   - kernel/ksyms.c: EXPORT_SYMBOL(stride_enabled); and
 *     EXPORT_SYMBOL(tasklist_lock) if it is not exported already.
 *   - build as a module against the 2.4.27-10 tree:
 *       gcc -D__KERNEL__ -DMODULE -I/usr/src/linux/include -O2 -c stride_stats.c
 *     then insmod stride_stats.o, cat /proc/stride_stats, rmmod stride_stats
 */
#include <linux/module.h>
#include <linux/kernel.h>
#include <linux/sched.h>
#include <linux/proc_fs.h>

static int stride_read_proc(char *page, char **start, off_t off,
			    int count, int *eof, void *data)
{
	int len = 0;
	/* TODO(Person 3):
	 *   read_lock(&tasklist_lock);
	 *   for_each_task(p) len += sprintf(page + len, "...", ...);
	 *   read_unlock(&tasklist_lock);
	 *   watch out for PAGE_SIZE (one page per read in 2.4 read_proc)
	 */
	*eof = 1;
	return len;
}

int init_module(void)
{
	create_proc_read_entry("stride_stats", 0444, NULL, stride_read_proc, NULL);
	return 0;
}

void cleanup_module(void)
{
	remove_proc_entry("stride_stats", NULL);
}

MODULE_LICENSE("GPL");
