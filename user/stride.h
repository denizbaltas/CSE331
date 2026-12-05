/*
 * CSE331 Phase II - user level wrappers for the stride system calls.
 * TODO(Person 2): verify numbers match include/asm-i386/unistd.h.
 */
#ifndef _STRIDE_USER_H
#define _STRIDE_USER_H

#include <sys/types.h>
#include <linux/unistd.h>
#include <errno.h>

#ifndef __NR_set_stride
#define __NR_set_stride 260
#endif
#ifndef __NR_get_ticket
#define __NR_get_ticket 261
#endif

/* same style as Phase 1 (_syscallN macros from <linux/unistd.h>) */
static inline _syscall1(int, set_stride, int, on)
static inline _syscall1(int, get_ticket, pid_t, pid)

#endif
