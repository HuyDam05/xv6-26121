# W07 N23A - Extended crash point 4 analysis

## 1. Objective

Extend the W06 analysis from NMAX=6 to NMAX=12.
Investigate whether recovery still occurs for every N >= 5.

## 2. Environment

- Base commit: f9b1c7e
- QEMU RISC-V virt, 128 MB RAM
- CPUS=1 and CPUS=4
- Crash point: CRASH_DISK_WRITE (4)
- Workload: user/crashtest.c
- NMAX=12

## 3. Official stress results

20 point-4 runs were collected from the 100 official W07
crash stress runs.

- PASS: 20/20
- FAIL: 0
- With recovery: 9
- Without recovery: 11
- Panic: 0
- Unexpected CRC warnings: 0

## 4. Bwrite trace experiment

A temporary printk was inserted immediately before
crash_check(CRASH_DISK_WRITE) in kernel/bio.c.

The experiment used a separate detached worktree.
The instrumentation is not intended for the main kernel.

Both CPUS=1 and CPUS=4 produced the same sequence:

| N | Block | Phase | Expected replay |
|---|---|---|---|
| 1 | 3 | T1 write log | No |
| 2 | 4 | T1 write log | No |
| 3 | 5 | T1 write log | No |
| 4 | 2 | T1 commit header | No |
| 5 | 35 | T1 install | Yes |
| 6 | 47 | T1 install | Yes |
| 7 | 33 | T1 install | Yes |
| 8 | 2 | T1 clear header | Yes |
| 9 | 3 | T2 write log | No |
| 10 | 4 | T2 write log | No |
| 11 | 5 | T2 write log | No |
| 12 | 2 | T2 commit header | No |

Both trace experiments passed crash, reboot and fsck.

## 5. Interpretation

Crash point 4 interrupts execution before the selected
bwrite reaches the disk.

For N=1..4, transaction 1 has not committed.

For N=5..8, transaction 1 has committed but its log
header has not yet been cleared. Recovery replays it.

For N=9..12, transaction 1 has completed and
transaction 2 has not committed.

All 20 official W07 point-4 runs match these
replay expectations for their observed N values.

The W06 threshold N=5 is valid for the first
three-block transaction, but cannot be generalized
to every subsequent disk write.

## 6. Evidence

- crash-total.csv
- point4-summary.txt
- point4-trace.patch
- point4-trace-summary.txt
- point4-trace/trace-cpus1.csv
- point4-trace/trace-cpus4.csv
- point4-trace/*.log

## 7. Limitations

- The trace is specific to this workload and filesystem.
- Transaction sizes may differ in other workloads.
- Trace instrumentation may affect execution timing.
- The two trace runs are excluded from the official
  230-run dataset.
- Filesystem consistency does not alone prove
  atomicity of file contents. N23B addresses this gap.
