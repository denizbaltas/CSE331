"""
CSE331 Phase II - Part C analysis (run on the host, not on the VM).

Usage:
    python3 analyze.py results/linux results/stride

Each argument is one scheduler's result directory. It contains one sub-directory
per run (repetition), and each run directory contains one file per process:
    p<pid>.txt  with one line:  pid tickets user_ms prof_ms iterations wall_ms
(format written by user/loadgen.c)

Directory names containing "linux" are treated as the default Linux scheduler:
there the expected share is 1/N (no tickets are used). All other directories
are treated as Stride, where expected = tickets / sum(tickets).

Outputs (in results/figures/):
    hist_cpu_time.png   CPU time per process, one bar group per scheduler
    expected_vs_actual.png
    throughput.png      iterations per second per process
    waiting_time.png    average waiting time per process (wall - cpu)
and a text table on stdout (mean |error|, max |error|, MSE per scheduler).
"""
import glob
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def read_run(run_dir):
    """Return a list of dict rows for one run (one row per process)."""
    rows = []
    for path in sorted(glob.glob(os.path.join(run_dir, "p*.txt"))):
        with open(path) as f:
            parts = f.read().split()
        if len(parts) < 6:
            continue
        pid, tickets, user_ms, prof_ms, iters, wall_ms = map(float, parts[:6])
        rows.append({
            "pid": int(pid),
            "tickets": int(tickets),
            "prof_ms": prof_ms,
            "iterations": iters,
            "wall_ms": wall_ms,
        })
    return rows


def analyse_run(rows, is_linux):
    """Compute expected/actual share per process for a single run."""
    if not rows:
        return []
    total_prof = sum(r["prof_ms"] for r in rows) or 1.0
    total_tickets = sum(r["tickets"] for r in rows) or 1
    n = len(rows)
    for r in rows:
        r["actual"] = r["prof_ms"] / total_prof
        r["expected"] = (1.0 / n) if is_linux else r["tickets"] / total_tickets
        r["error"] = r["actual"] - r["expected"]
        r["wait_ms"] = max(r["wall_ms"] - r["prof_ms"], 0.0)
        wall_s = r["wall_ms"] / 1000.0 or 1.0
        r["throughput"] = r["iterations"] / wall_s
    return rows


def collect(sched_dir):
    """All runs of one scheduler directory -> list of analysed rows."""
    is_linux = "linux" in os.path.basename(os.path.normpath(sched_dir)).lower()
    all_rows = []
    run_dirs = sorted(d for d in glob.glob(os.path.join(sched_dir, "*")) if os.path.isdir(d))
    for run_dir in run_dirs:
        rows = analyse_run(read_run(run_dir), is_linux)
        for r in rows:
            r["run"] = os.path.basename(run_dir)
        all_rows.extend(rows)
    return all_rows, is_linux


def summary(rows):
    """Mean |error|, max |error| and MSE of the share error."""
    if not rows:
        return None
    errs = [r["error"] for r in rows]
    return {
        "mean_abs": sum(abs(e) for e in errs) / len(errs),
        "max_abs": max(abs(e) for e in errs),
        "mse": sum(e * e for e in errs) / len(errs),
        "runs": len({r["run"] for r in rows}),
        "procs": len(rows),
    }


def main(dirs):
    if not dirs:
        print(__doc__)
        return 1

    results = {}
    for d in dirs:
        name = os.path.basename(os.path.normpath(d))
        rows, is_linux = collect(d)
        results[name] = rows
        s = summary(rows)
        if s is None:
            print(f"{name}: no data found (expected p*.txt in run sub-directories)")
            continue
        print(f"{name}: runs={s['runs']} procs={s['procs']} "
              f"mean|err|={s['mean_abs']:.4f} max|err|={s['max_abs']:.4f} "
              f"MSE={s['mse']:.6f}")

    figs = os.path.join(os.path.dirname(os.path.abspath(dirs[0])), "figures")
    os.makedirs(figs, exist_ok=True)

    names = [n for n in results if results[n]]

    # 1. CPU-time histogram (mean prof_ms per process position, per scheduler)
    fig, ax = plt.subplots(figsize=(8, 4))
    for name in names:
        rows = results[name]
        by_pid = {}
        for r in rows:
            by_pid.setdefault(r["run"], []).append(r["prof_ms"])
        # sort each run's processes by CPU time, then average by rank
        ranked = [sorted(v) for v in by_pid.values()]
        width = 0.8 / max(len(names), 1)
        xs = range(1, max(len(v) for v in ranked) + 1)
        means = [sum(v[i] for v in ranked if i < len(v)) / sum(1 for v in ranked if i < len(v))
                 for i in range(len(xs))]
        ax.bar([x + names.index(name) * width for x in xs], means, width=width, label=name)
    ax.set_xlabel("process rank (sorted by CPU time)")
    ax.set_ylabel("CPU time (ms, mean over runs)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(figs, "hist_cpu_time.png"), dpi=150)
    plt.close(fig)

    # 2. expected vs actual share (mean over runs, per ticket value for stride)
    fig, ax = plt.subplots(figsize=(5, 5))
    for name in names:
        rows = results[name]
        ax.scatter([r["expected"] for r in rows], [r["actual"] for r in rows], label=name, alpha=0.6)
    lim = max([r["expected"] for n in names for r in results[n]] +
              [r["actual"] for n in names for r in results[n]] + [0.05]) * 1.1
    ax.plot([0, lim], [0, lim], "k--", linewidth=1, label="y = x (ideal)")
    ax.set_xlabel("expected share (tickets / sum)")
    ax.set_ylabel("actual share (CPU time / sum)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(figs, "expected_vs_actual.png"), dpi=150)
    plt.close(fig)

    # 3. throughput per process
    fig, ax = plt.subplots(figsize=(8, 4))
    for name in names:
        rows = results[name]
        vals = [r["throughput"] for r in rows]
        ax.hist(vals, bins=15, alpha=0.5, label=name)
    ax.set_xlabel("throughput (loop iterations / s)")
    ax.set_ylabel("number of processes")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(figs, "throughput.png"), dpi=150)
    plt.close(fig)

    # 4. average waiting time per scheduler
    fig, ax = plt.subplots(figsize=(5, 4))
    labels = names
    means = [sum(r["wait_ms"] for r in results[n]) / len(results[n]) / 1000.0 for n in names]
    ax.bar(labels, means)
    ax.set_ylabel("average waiting time (s)")
    fig.tight_layout()
    fig.savefig(os.path.join(figs, "waiting_time.png"), dpi=150)
    plt.close(fig)

    print(f"figures written to {figs}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
