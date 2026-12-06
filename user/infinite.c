/*
 * CSE331 Phase II - TR01 test process: infinite CPU-burst loop.
 * Build (as the test user, in its home directory):  gcc infinite.c -o u1p1
 */
int main(void)
{
	volatile unsigned long i = 0;

	for (;;)
		i = (i + 1) % 1000;
	return 0;
}
