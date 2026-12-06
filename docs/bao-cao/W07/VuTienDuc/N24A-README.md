# W07 - N24A: Kernel Recovery Statistics

Author: Vũ Tiến Đức - 20233340

## Objective

Implement recovery and ireclaim statistics in the kernel,
exposed through syscall recstat (27).

## Implementation

- Add six recovery counters in kernel/recstat.h.
- Protect statistics using a dedicated spinlock.
- Count replayed transactions, installed blocks,
  bad magic and CRC mismatch in kernel/log.c.
- Count reclaimed inodes and blocks in kernel/fs.c.
- Include direct and indirect blocks in reclamation counts.
- Implement sys_recstat with copyout after releasing the lock.
- Add the user-space recstat command.
- Preserve existing recovery behavior and on-disk format.

## Testing results

- Base commit: 76c3782.
- Clean boot: PASS on CPUS=1 and CPUS=4.
- Transaction replay: PASS on both configurations.
- Bad log magic: PASS on both configurations.
- CRC mismatch: PASS on both configurations.
- Ireclaim: 8 inodes and 16 blocks reclaimed per test.
- Automated recstat tests: 10/10 PASS.
- Regression: 19 host + 12 log test executions PASS.
- Usertests -q: ALL TESTS PASSED on CPUS=1 and CPUS=4.
- clang-format and git diff --check: PASS.

## Limitations

- Statistics are reset on each boot.
- Statistics are not persisted to disk.
- Testing covers the selected recovery scenarios.
- Final integrated regression and grind belong to N24B.

## Evidence

- recstat-build.log
- recstat-test.log
- recstat-regression.log
- recstat-usertests-cpus1.log
- recstat-usertests-cpus4.log
