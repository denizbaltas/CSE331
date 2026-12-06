#!/usr/bin/env python3
"""
CSE331 Phase II - TR01 test cases (any number of processes).

Usage:  python3 tr01_mse.py tr01/ tc1 [warmup]
        warmup = number of first samples to discard (default 0)

Test session = one `top -n 100 -d 1 -b` file: <sched>_<tc>_run<M>.top, with
/proc/stride_stats snapshot <same name>.stats taken when the processes started.

For every session and process:
    predicted %CPU = 100/N              (default Linux scheduler)
                   = 100*tickets/sum    (Stride; tickets from the .stats file)
    MSE(process, session) = mean over the samples of (observed - predicted)^2
Session MSE = average over the processes; test-case MSE = average over sessions.

Writes <tc>_mse.png into the input directory.
"""
import glob
import os
import re
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

NAME = re.compile(r"^u\d+p\d+$")


def read_stats(path):
    """{proc: tickets} from a /proc/stride_stats snapshot (test processes only)."""
    tickets = {}
    with open(path) as f:
        for line in f:
            fields = line.split()
            if len(fields) >= 9 and NAME.match(fields[-1]):
                tickets[fields[-1]] = int(fields[1])
    return tickets


def parse_top(path, procs):
    """{proc: [%CPU per sample]} from a `top -b` batch file."""
    samples = {p: [] for p in procs}
    cur = {}
    with open(path, errors="replace") as f:
        for line in f:
            if line.startswith("top - "):
                for p in procs:
                    if p in cur:
                        samples[p].append(cur[p])
                cur = {}
                continue
            fields = line.split()
            if len(fields) >= 12 and fields[0].isdigit() and fields[-1] in procs:
                try:
                    cur[fields[-1]] = float(fields[8])
                except ValueError:
                    pass
    for p in procs:
        if p in cur:
            samples[p].append(cur[p])
    return samples


def mse(obs, pred):
    if not obs:
        return float("nan")
    return sum((o - pred) ** 2 for o in obs) / len(obs)


def main(d, tc, warmup=0):
    summary = {}
    for sched in ["linux", "stride"]:
        files = sorted(glob.glob(os.path.join(d, f"{sched}_{tc}_run*.top")))
        session_mse = []
        per_proc = {}
        preds = {}
        for top in files:
            tickets = read_stats(top + ".stats")
            procs = sorted(tickets, key=lambda n: (int(n[1:].split("p")[0]), n))
            n = len(procs)
            samples = parse_top(top, procs)
            for p in procs:
                samples[p] = samples[p][warmup:]
            if sched == "linux":
                pred = {p: 100.0 / n for p in procs}
            else:
                total = sum(tickets[p] for p in procs)
                pred = {p: 100.0 * tickets[p] / total for p in procs}
            pp = {p: mse(samples[p], pred[p]) for p in procs}
            for p in procs:
                per_proc.setdefault(p, []).append(pp[p])
                preds.setdefault(p, []).append(pred[p])
            session_mse.append(sum(pp.values()) / n)
        summary[sched] = {"files": len(files), "sessions": session_mse,
                          "per_proc": per_proc, "preds": preds}

    print(f"test case {tc} (warm-up samples discarded: {warmup})")
    print(f"{'scheduler':<10}{'sessions':>9}{'test MSE':>11}")
    for sched in ["linux", "stride"]:
        s = summary[sched]
        if not s["sessions"]:
            print(f"{sched:<10}  no data")
            continue
        print(f"{sched:<10}{s['files']:>9}{sum(s['sessions'])/len(s['sessions']):>11.2f}")

    print("\nper process (mean MSE over sessions / mean predicted %CPU)")
    for sched in ["linux", "stride"]:
        s = summary[sched]
        for p in sorted(s["per_proc"], key=lambda n: (int(n[1:].split("p")[0]), n)):
            m = sum(s["per_proc"][p]) / len(s["per_proc"][p])
            pr = s["preds"][p]
            print(f"  {sched:<7}{p:<7} MSE {m:7.2f}   predicted {sum(pr)/len(pr):6.2f}%")

    # bar chart: test-case MSE and per-process MSE for both schedulers
    procs = sorted(set(p for s in summary.values() for p in s["per_proc"]),
                   key=lambda n: (int(n[1:].split("p")[0]), n))
    labels = procs + ["test case"]
    width = 0.38
    fig, ax = plt.subplots(figsize=(max(7, 0.7 * len(labels)), 4))
    for i, sched in enumerate(["linux", "stride"]):
        s = summary[sched]
        if not s["sessions"]:
            continue
        vals = [sum(s["per_proc"][p]) / len(s["per_proc"][p]) if p in s["per_proc"]
                else float("nan") for p in procs]
        vals.append(sum(s["sessions"]) / len(s["sessions"]))
        xs = [x + (i - 0.5) * width for x in range(len(labels))]
        ax.bar(xs, vals, width=width, label=sched)
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=45 if len(labels) > 6 else 0)
    ax.set_ylabel("MSE of %CPU (percentage points squared)")
    ax.set_title(f"TR01 {tc}: MSE per process and per test case")
    ax.legend()
    fig.tight_layout()
    out = os.path.join(d, f"{tc}_mse_warm{warmup}.png")
    fig.savefig(out, dpi=150)
    print("\nfigure written to", out)


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        print(__doc__)
        sys.exit(1)
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 0)
