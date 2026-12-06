/*
 * CSE331 Phase II - TR01 helper: switch the scheduler (root only).
 * Usage:  ./switch 0   -> default Linux scheduler
 *         ./switch 1   -> Stride scheduler
 * Prints the previous state.
 */
#include <stdio.h>
#include <stdlib.h>
#include "stride.h"

int main(int argc, char **argv)
{
	int on, old;

	if (argc != 2 || (argv[1][0] != '0' && argv[1][0] != '1') || argv[1][1]) {
		fprintf(stderr, "usage: %s 0|1\n", argv[0]);
		return 1;
	}
	on = argv[1][0] - '0';
	old = set_stride(on);
	if (old < 0) {
		perror("set_stride");
		return 1;
	}
	printf("scheduler: %s (was %s)\n",
	       on ? "stride" : "linux", old ? "stride" : "linux");
	return 0;
}
