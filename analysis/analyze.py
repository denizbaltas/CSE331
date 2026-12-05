"""
CSE331 Phase II - Part C analysis (run on the host, not on the VM).
Usage: python analyze.py results/linux results/stride

TODO(Person 3):
  - read every p<pid>.txt written by user/loadgen.c
  - per process: expected = tickets / sum(tickets), actual = prof_ms / sum(prof_ms),
    error = actual - expected   (for the Linux run expected = 1/N)
  - graphs (matplotlib):
      1. CPU-time histogram of the 10 processes, Linux vs Stride
      2. expected vs actual share (bar chart or scatter with y = x line)
      3. throughput (iterations / s) per process
      4. average waiting time (from /proc/stride_stats or wall_ms - prof_ms)
  - print a table for the report (mean |error|, max |error|)
"""
import sys


def main(dirs):
    raise NotImplementedError("TODO(Person 3)")


if __name__ == "__main__":
    main(sys.argv[1:])
