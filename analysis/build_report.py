#!/usr/bin/env python3
"""
Builds the full project report from the course template (TR02).
Every template placeholder section is replaced; the template's own styles,
header/footer and title page are kept.

Usage (from analysis/):
    python3 build_report.py "<template.docx>" "<output.docx>"
Numbers come from analyze.py (Part C), tr01_mse.py (TR01) and the
/proc/stride_stats snapshots in tr01/.
"""
import sys
from docx import Document
from docx.shared import Inches

FIG = "results/figures"
TR01 = "tr01"


# ---------------------------------------------------------------- helpers
def set_text(par, new):
    runs = par.runs
    runs[0].text = new
    for r in runs[1:]:
        r._r.getparent().remove(r._r)


def is_page_break(el):
    return b'type="page"' in el.xpath("string(.)").encode() or \
        b'w:type="page"' in __import__("lxml.etree", fromlist=["x"]).tostring(el)


def clear_between(start_el, end_el):
    """Remove body elements after start_el up to end_el (not end_el itself).
    Page breaks and the section properties are kept."""
    from lxml import etree
    el = start_el.getnext()
    while el is not None and el is not end_el:
        if el.tag.endswith("}sectPr"):
            break
        nxt = el.getnext()
        if b'w:type="page"' not in etree.tostring(el):
            el.getparent().remove(el)
        el = nxt


def insert_after(anchor, items):
    for el in items:
        anchor.addnext(el)
        anchor = el


class Blocks:
    """Creates paragraphs/tables/figures detached from the body, in order."""

    def __init__(self, doc):
        self.doc = doc
        self.items = []

    def h(self, text, level):
        try:
            p = self.doc.add_paragraph(text, style=f"Heading {level}")
        except KeyError:
            p = self.doc.add_paragraph(text)
        self.items.append(p._p)

    def p(self, text):
        self.items.append(self.doc.add_paragraph(text)._p)

    def cap(self, text):
        try:
            p = self.doc.add_paragraph(text, style="Caption")
        except KeyError:
            p = self.doc.add_paragraph()
            p.add_run(text).italic = True
        self.items.append(p._p)

    def table(self, rows):
        t = self.doc.add_table(rows=len(rows), cols=len(rows[0]))
        try:
            t.style = self.doc.styles["Table Grid"]
        except KeyError:
            pass
        for i, row in enumerate(rows):
            for j, val in enumerate(row):
                t.cell(i, j).text = str(val)
        for c in t.rows[0].cells:
            for r in c.paragraphs[0].runs:
                r.bold = True
        self.items.append(t._tbl)

    def fig(self, path, caption):
        p = self.doc.add_paragraph()
        p.add_run().add_picture(path, width=Inches(5.6))
        self.items.append(p._p)
        self.cap(caption)


def fill(doc, start_par, end_par, build):
    b = Blocks(doc)
    build(b)
    end_el = end_par._p if end_par is not None else None
    clear_between(start_par._p, end_el)
    insert_after(start_par._p, b.items)


def find(doc, pred, what):
    for p in doc.paragraphs:
        if pred(p):
            return p
    raise SystemExit(f"not found: {what}")


def is_heading(text):
    return lambda p: p.text.strip().upper().startswith(text) and \
        p.style.name.lower().startswith("heading")


def is_exact(text):
    return lambda p: p.text.strip().upper() == text


# ---------------------------------------------------------------- content
def cover(doc):
    for p in doc.paragraphs:
        if "<<TITLE>>" in p.text:
            set_text(p, "Stride Scheduling for Linux 2.4.27: Design, Implementation and Evaluation")
        elif "<<Name Surname" in p.text:
            set_text(p, "[Name Surname], [Name Surname], [Name Surname]")


def abstract(b):
    b.p(
        "This project adds proportional-share stride scheduling to the Linux 2.4.27 kernel "
        "as an alternative to the default time-sharing scheduler. Each process receives a "
        "random number of tickets between 1 and 100 when it is created. The scheduler always "
        "runs the runnable process with the smallest pass value and advances that value by "
        "the process's stride after every timer tick, so CPU time becomes proportional to the "
        "tickets. Stride can be switched on and off at run time with two new system calls, "
        "set_stride() and get_ticket(), and a /proc interface exports per-task scheduler "
        "counters. We evaluated both schedulers on the course virtual machine with a CPU-bound "
        "load generator and with the TR01 fairness procedure, which compares observed CPU "
        "utilisation with the predicted share and reports the mean squared error (MSE). In our "
        "two test cases Stride reduced the MSE by a factor of 2.6 and 3.5 compared with the "
        "default scheduler, and the CPU time of each process followed its tickets. The cost in "
        "the CPU-bound benchmark was about 6 % lower throughput. The measurements were made "
        "under software emulation on a single CPU; the limitations are discussed in the "
        "conclusion."
    )


def introduction(b):
    b.p(
        "An operating system decides which runnable process gets the processor and for how "
        "long. Linux 2.4 uses a time-sharing policy in which each process has a dynamic "
        "counter and a nice value. Priorities are adjusted by the scheduler over time, so a "
        "process that sleeps accumulates credit, but there is no direct way to ask for a "
        "given fraction of the CPU."
    )
    b.p(
        "Proportional-share schedulers solve this by giving each process a number of tickets "
        "and allocating the CPU in proportion to those tickets. Stride scheduling, proposed by "
        "Waldspurger and Weihl [1], does this deterministically. Each process has a stride that "
        "is inversely proportional to its tickets and a pass value that grows by its stride "
        "every time it runs. The runnable process with the smallest pass runs next, so the "
        "number of quanta a process receives stays within one quantum of its ideal share."
    )
    b.p(
        "The goals of this project were: (1) to implement stride scheduling inside the Linux "
        "2.4.27 kernel; (2) to make it switchable at run time, so that both schedulers can be "
        "compared on the same kernel; (3) to provide system calls and instrumentation for the "
        "experiments; and (4) to measure the CPU shares and fairness of both schedulers. With "
        "stride switched off the original Linux scheduler runs unchanged."
    )
    b.p(
        "The work was divided into three parts. Part A is the stride scheduler core in the "
        "kernel. Part B is the system call interface and the user-level wrappers and test "
        "program. Part C is the instrumentation, the experiments and the analysis. Section 2 "
        "describes the design and implementation of each part, Section 3 presents the tests and "
        "results, and Section 4 concludes the report."
    )


def design(b):
    b.h("2.1 Stride scheduler core (Part A)", 2)
    b.p(
        "The stride scheduler is implemented in four kernel files: include/linux/sched.h, "
        "kernel/fork.c, kernel/sched.c and kernel/timer.c. The changes are collected in "
        "patches/partA-stride.patch."
    )
    b.p(
        "Task state. Three fields were appended to the end of task_struct: tickets (an int "
        "between 1 and 100), stride (STRIDE_MULTIPLIER / tickets, with STRIDE_MULTIPLIER = "
        "120000) and pass (a 64-bit virtual time). The fields are placed at the end because "
        "entry.S reaches the first fields of task_struct through fixed offsets."
    )
    b.p(
        "Ticket assignment. do_fork() calls stride_init_task() after the new PID is obtained. "
        "The function draws a ticket count from a small linear congruential generator mixed "
        "with the TSC and jiffies, sets the stride and starts the pass at zero. get_random_bytes() "
        "was not used because the first kernel tasks are forked before the random driver is "
        "initialised, which would crash the boot."
    )
    b.p(
        "Selection. When stride is enabled, schedule() scans the run queue and picks the task "
        "with the smallest pass; ties are broken by the lower PID. The idle task is never a "
        "candidate. The stride branch skips the goodness() computation and the counter "
        "recalculation of the default scheduler. When stride is disabled the original code path "
        "is executed unchanged."
    )
    b.p(
        "Accounting. On every timer tick update_process_times() calls stride_tick(), which adds "
        "the stride to the pass of the running task and requests a reschedule. The quantum is "
        "therefore one tick, which is 10 ms with HZ = 100. A process that joins the run queue, "
        "either new or woken from sleep, has its pass raised to the global pass (the pass of the "
        "last chosen task), so that a process sleeping for a long time cannot monopolise the CPU "
        "when it returns."
    )
    b.p(
        "Run-time control. stride_set_enabled() takes tasklist_lock and then runqueue_lock, "
        "resets every pass to zero when stride is switched on, and returns the previous state. "
        "While stride is enabled sched_setscheduler() has no effect, so the Linux real-time "
        "classes cannot override the stride decisions."
    )
    b.table([
        ["Decision", "Reason"],
        ["Fields appended at the end of task_struct", "entry.S uses fixed offsets for the first fields"],
        ["LCG seeded from TSC and jiffies", "get_random_bytes() is not available during early boot"],
        ["64-bit pass, only add and compare", "avoids the 64-bit division (__udivdi3), which does not link in the kernel"],
        ["Global pass clamp in add_to_runqueue()", "prevents a sleeper from catching up with a large credit"],
        ["Uniprocessor assumption", "the course VM has one CPU; SMP would need additional locking"],
    ])
    b.cap("Table 2.1 Main design decisions of the stride scheduler")

    b.h("2.2 System calls and user interface (Part B)", 2)
    b.p(
        "Two system calls were added to the kernel. set_stride(int on) switches the scheduler: "
        "it returns EINVAL unless the argument is 0 or 1, returns EPERM for a caller without "
        "CAP_SYS_NICE, and otherwise returns the previous state. get_ticket(pid_t pid) returns "
        "the number of tickets of a process; pid 0 means the calling process, and ESRCH is "
        "returned when the PID does not exist. get_ticket() reads the task list under "
        "tasklist_lock."
    )
    b.p(
        "The calls are numbered 260 (set_stride) and 261 (get_ticket), after the Phase 1 call "
        "getProcessInfoF26 (259). They were registered in arch/i386/kernel/entry.S, "
        "include/asm-i386/unistd.h and kernel/Makefile (which compiles kernel/stride_syscalls.c). "
        "The user-level wrappers are in user/stride.h and use the same _syscall1 macros as the "
        "Phase 1 test code."
    )
    b.p(
        "The test program user/stride_test.c checks seven properties: ticket values for the "
        "calling process, for PID 1 and for a non-existent PID; the creation of three children "
        "with tickets; the return value of two consecutive set_stride(1) calls; that "
        "sched_setscheduler() has no effect under stride; and the EINVAL error for an invalid "
        "argument. All seven checks pass on the test VM (Section 3.5)."
    )
    b.p(
        "The Part B changes are collected in patches/partB-syscalls.patch. The new system call "
        "numbers were added to include/asm-i386/unistd.h in the kernel source tree and to "
        "/usr/include/asm/unistd.h on the test VM, so that the user-level wrappers compile against "
        "the same numbers."
    )

    b.h("2.3 Instrumentation and measurement tools (Part C)", 2)
    b.p(
        "Four counters were added to task_struct and are maintained for both schedulers: "
        "sched_dispatches (how many times the task was switched onto the CPU), sched_wait_start "
        "(the time at which the task last became runnable) and sched_wait_total (the total time "
        "spent runnable but not running). They are updated at one point, the label stride_picked "
        "in schedule(), which both the stride branch and the default branch reach. Waiting time "
        "is counted from the moment a task enters the run queue (add_to_runqueue()) or leaves "
        "the CPU while still runnable, which avoids counting sleep as waiting."
    )
    b.p(
        "The module stride_stats.ko creates /proc/stride_stats. Each line contains the PID, "
        "tickets, stride, pass, user and system CPU ticks, the number of dispatches, the total "
        "wait in jiffies and the command name. The module is read-only and takes tasklist_lock "
        "while it walks the task list."
    )
    b.p(
        "The load generator user/loadgen.c starts a configurable number of CPU-bound children "
        "that wait on a pipe until the parent closes it, so that all children start together. "
        "Each child measures its CPU time with ITIMER_VIRTUAL and ITIMER_PROF. getitimer() "
        "returns the remaining time, so the child starts both timers with a large value and "
        "computes the used time as the difference. The line written for each child contains "
        "PID, tickets, user time, profiling time, iteration count and wall time. The TR01 "
        "procedure is implemented by user/run_tc1.sh and user/run_tc2.sh, which start the test "
        "processes as ordinary users, switch the scheduler as root, and sample the system with "
        "top -n 100 -d 1 -b. The analysis is done on the host by analysis/analyze.py (Part C) "
        "and analysis/tr01_mse.py (TR01)."
    )
    b.p(
        "The Part C kernel changes are collected in patches/partC-instrumentation.patch, which "
        "applies to the Part A and Part B tree."
    )


def tests(b):
    b.h("3.1 Test environment", 2)
    b.p(
        "All experiments were run in the course Debian 3.1 virtual machine, kernel 2.4.27-10 with "
        "the Stride changes of Parts A and B, on an Apple Silicon host. The x86 guest is emulated "
        "by QEMU's software translator, so absolute timings are slower than on native hardware; "
        "both schedulers were measured under identical conditions. The VM has one CPU and HZ = "
        "100, so one scheduling quantum is 10 ms. The scheduler is switched at run time with "
        "set_stride(), tickets are read with get_ticket() and /proc/stride_stats. The test "
        "processes were started as ordinary users (u1, u2); only the scheduler switch was done "
        "as root."
    )

    b.h("3.2 Comparing scheduler performance (Part C)", 2)
    b.p(
        "Ten identical CPU-intensive processes (loop i = (i + 1) % 1000) were released together "
        "through a pipe barrier and ran for 30 s. Each process reports its CPU time, its iteration "
        "count and its wall-clock time. The experiment was repeated 10 times per scheduler, giving "
        "100 processes per scheduler. For Linux the expected CPU share is 1/N; for Stride it is "
        "tickets divided by the sum of tickets."
    )
    b.cap("Table 3.1 Summary of the Part C comparison (10 runs x 10 processes per scheduler)")
    b.table([
        ["Metric", "Linux", "Stride"],
        ["Mean |error| of CPU share (percentage points)", "0.15", "0.03"],
        ["Max |error| of CPU share (percentage points)", "0.50", "0.63"],
        ["MSE of CPU share (percentage points squared)", "0.04", "0.01"],
        ["CPU time per process, min-max (ms)", "2970-3230", "140-7840"],
        ["Mean throughput (loop iterations per second)", "6.91 M", "6.52 M"],
        ["Mean waiting time, wall minus CPU (s)", "27.1", "27.0"],
    ])
    b.p(
        "Under the default scheduler the ten processes receive equal CPU time, about 3 s each "
        "(10 %). Under Stride the CPU time follows the tickets: the processes received between "
        "140 ms and 7.8 s. The share error with respect to the expected value is small for both "
        "schedulers (below 0.7 percentage points at worst). Throughput is about 6 % lower under "
        "Stride. We did not measure the cost of Stride's selection code separately, so we report "
        "the difference without attributing it to a specific cause. The waiting time is the same "
        "for both schedulers because every process runs for the same 30 s window."
    )
    b.fig(f"{FIG}/hist_cpu_time.png",
          "Figure 3.1 CPU time per process (sorted by rank), mean over 10 runs")
    b.fig(f"{FIG}/expected_vs_actual.png",
          "Figure 3.2 Expected versus actual CPU share; each point is one process in one run")
    b.fig(f"{FIG}/throughput.png",
          "Figure 3.3 Throughput (loop iterations per second) for both schedulers")
    b.fig(f"{FIG}/waiting_time.png",
          "Figure 3.4 Average waiting time per process for both schedulers")

    b.h("3.3 Fairness tests (TR01 procedure)", 2)
    b.p(
        "Each test session samples the CPU utilisation of the test processes with "
        "top -n 100 -d 1 -b, which gives 100 samples per process. For each process the predicted "
        "utilisation is 100/N under Linux and 100 x tickets / sum of tickets under Stride, with "
        "the tickets read from /proc/stride_stats when the processes start. The MSE of a process "
        "in a session is the mean squared difference between observed and predicted utilisation "
        "over the 100 samples. The session MSE averages the processes, and the test-case MSE "
        "averages the 10 sessions. A lower MSE means a fairer scheduler for that test case."
    )
    b.h("3.3.1 Test case 1: U1 runs P1; U2 runs P2 and P3", 3)
    b.cap("Table 3.2 Test case 1 MSE (10 sessions per scheduler)")
    b.table([
        ["Process", "Linux MSE", "Stride MSE", "Linux predicted %", "Stride predicted % (mean)"],
        ["u1p1", "6.64", "2.86", "33.33", "35.80"],
        ["u2p1", "9.82", "3.69", "33.33", "25.29"],
        ["u2p2", "9.53", "3.60", "33.33", "38.91"],
        ["Test case", "8.67", "3.39", "", ""],
    ])
    b.fig(f"{TR01}/tc1_mse_warm0.png",
          "Figure 3.5 Test case 1: MSE per process and per test case")

    b.h("3.3.2 Test case 2: U1 runs 4 processes; U2 runs 6 processes", 3)
    b.cap("Table 3.3 Test case 2 MSE (10 sessions per scheduler)")
    b.table([
        ["Process", "Linux MSE", "Stride MSE", "Stride predicted % (mean)"],
        ["u1p1", "7.40", "1.29", "11.29"],
        ["u1p2", "7.69", "3.65", "9.63"],
        ["u1p3", "7.56", "0.46", "7.37"],
        ["u1p4", "6.56", "1.09", "12.25"],
        ["u2p1", "7.04", "5.70", "8.70"],
        ["u2p2", "6.76", "3.57", "11.48"],
        ["u2p3", "7.23", "6.00", "10.31"],
        ["u2p4", "7.60", "5.04", "8.85"],
        ["u2p5", "9.66", "0.54", "9.49"],
        ["u2p6", "30.98", "1.02", "10.63"],
        ["Test case", "9.85", "2.84", ""],
    ])
    b.p(
        "Stride has the lower MSE in both test cases: 2.6 times lower in test case 1 and 3.5 times "
        "lower in test case 2. Discarding the first 15 samples of each session as warm-up changes "
        "the test-case MSE to 9.73 (Linux) and 3.03 (Stride), so the conclusion does not depend on "
        "the warm-up. The Linux value of u2p6 (30.98) is an outlier. In its samples the utilisation "
        "alternates between 0 % and about 17 %, which is what 1-second sampling of 10 ms ticks gives "
        "when ten processes share one CPU. We did not find a fault in the measurement and report "
        "the value as measured."
    )
    b.fig(f"{TR01}/tc2_mse_warm0.png",
          "Figure 3.6 Test case 2: MSE per process and per test case")

    b.h("3.4 Instrumentation output", 2)
    b.p(
        "The stride_stats module prints the scheduler state of every task. Table 3.4 is an excerpt "
        "of one Stride session of test case 2. Dispatch counts follow the ticket counts: the process "
        "with 90 tickets was dispatched 89 times, the processes with 6 tickets 4 to 17 times. The "
        "waiting column is measured from the creation of each process, so it includes start-up "
        "time; the processes were started one after another, and each su call takes about a second "
        "in the emulated VM."
    )
    b.cap("Table 3.4 Excerpt of /proc/stride_stats, Stride, test case 2, session 1")
    b.table([
        ["Process", "Tickets", "Stride", "CPU ticks (utime)", "Dispatches", "Wait (jiffies)"],
        ["u1p1", "77", "1558", "179", "175", "755"],
        ["u1p2", "6", "20000", "13", "17", "880"],
        ["u1p3", "59", "2033", "124", "125", "774"],
        ["u2p5", "90", "1333", "88", "89", "426"],
        ["u2p6", "6", "20000", "3", "4", "258"],
    ])

    b.h("3.5 Functional tests (Parts A and B)", 2)
    b.p(
        "Part A was tested by starting three CPU-bound processes (yes > /dev/null) with stride "
        "enabled. top reported 49.3 %, 38.6 % and 12.0 % CPU for the three processes, which is "
        "not an equal split as under the default scheduler (Figure 3.7). The kernel was booted "
        "with stride disabled and with stride enabled; both boots completed without an Oops or "
        "panic."
    )
    b.fig("../docs/img/partA_top_stride.png",
          "Figure 3.7 top output with stride enabled (Part A test)")
    b.p(
        "Part B was tested with user/stride_test.c on the kernel built with the Part B changes. "
        "All seven checks pass: get_ticket() returns the caller's tickets for pid 0 and for its own "
        "PID, returns a value for PID 1, returns -1 with ESRCH for a non-existent PID, the three "
        "children receive 21, 22 and 44 tickets, two consecutive set_stride(1) calls return the "
        "previous state 0 and then 1, sched_getscheduler() returns SCHED_OTHER, and set_stride(5) "
        "fails with EINVAL."
    )


def conclusion(b):
    b.p(
        "The stride scheduler works inside Linux 2.4.27 and can be switched on and off at run "
        "time. Under stride the CPU time of each process follows its tickets, and the fairness "
        "error measured with the TR01 procedure is 2.6 to 3.5 times lower than the error of the "
        "default scheduler in our two test cases. The instrumentation shows the dispatch counts "
        "and waiting times for both schedulers, which made the comparison possible without "
        "modifying the measured programs."
    )
    b.p(
        "The results have limitations. The VM is emulated on an Apple Silicon host, so absolute "
        "timings are not those of native hardware. The implementation assumes one CPU; SMP would "
        "need additional locking of the pass values. Accounting is tick-based, so a process that "
        "blocks before a tick is not charged for that interval; we did not implement I/O-bound "
        "workloads. The sampling of top is one second, which makes individual samples noisy. "
        "set_stride() requires root, while the TR01 procedure asks for ordinary users; we resolved "
        "this by switching the scheduler as root and running the test processes as ordinary "
        "users."
    )
    b.p(
        "Possible future work includes an in-kernel share estimate that replaces the top sampling, "
        "a multiprocessor version with per-CPU run queues, and support for user-selectable tickets "
        "without requiring root."
    )


def references(b):
    b.p(
        "[1] C. A. Waldspurger and W. E. Weihl, \"Stride Scheduling: Deterministic "
        "Proportional-Share Resource Management,\" MIT Laboratory for Computer Science, "
        "Technical Memorandum MIT/LCS/TM-528, 1995."
    )
    b.p(
        "[2] D. P. Bovet and M. Cesati, Understanding the Linux Kernel, 3rd ed. Sebastopol, CA: "
        "O'Reilly Media, 2005."
    )
    b.p(
        "[3] Linux kernel 2.4.27 source code, The Linux Kernel Archives, https://www.kernel.org."
    )
    b.p(
        "[4] CSE 331 Operating Systems Design, Term Project Phase II: Stride Scheduling "
        "(project description) and Phase 2 Tests (TR01), Yeditepe University, Spring 2023."
    )
    b.p(
        "[5] getitimer(2), setitimer(2) and top(1) manual pages, Linux man-pages project."
    )


# ---------------------------------------------------------------- main
def main(template, out):
    doc = Document(template)

    cover(doc)

    abs_start = find(doc, is_exact("ABSTRACT"), "ABSTRACT")
    toc = find(doc, is_exact("TABLE OF CONTENTS"), "TABLE OF CONTENTS")
    fill(doc, abs_start, toc, abstract)

    intro = find(doc, is_heading("INTRODUCTION"), "INTRODUCTION")
    design_h = find(doc, is_heading("DESIGN"), "DESIGN")
    fill(doc, intro, design_h, introduction)

    design_h = find(doc, is_heading("DESIGN"), "DESIGN")
    tests_h = find(doc, is_heading("TESTS"), "TESTS")
    fill(doc, design_h, tests_h, design)

    tests_h = find(doc, is_heading("TESTS"), "TESTS")
    concl_h = find(doc, is_heading("CONCLUSION"), "CONCLUSION")
    fill(doc, tests_h, concl_h, tests)

    concl_h = find(doc, is_heading("CONCLUSION"), "CONCLUSION")
    refs_h = find(doc, is_heading("REFERENCES"), "REFERENCES")
    fill(doc, concl_h, refs_h, conclusion)

    refs_h = find(doc, is_heading("REFERENCES"), "REFERENCES")
    fill(doc, refs_h, None, references)

    doc.save(out)
    print("written", out)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    main(sys.argv[1], sys.argv[2])
