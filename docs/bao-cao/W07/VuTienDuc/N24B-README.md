# W07 - N24B: Integrated Regression and Grind

Author: Vũ Tiến Đức - 20233340

## Tested revision

dde66a06183ae4a6c7c5b71ded6be5c5f00a7798

## Test results

| Test | Configuration | Result |
|---|---|---|
| usertests -q | CPUS=1 | ALL TESTS PASSED |
| usertests -q | CPUS=4 | ALL TESTS PASSED |
| grind | CPUS=1 | PASS, 601.6 seconds |
| grind | CPUS=4 | PASS, 601.2 seconds |
| Post-grind fsck | CPUS=1 | Clean |
| Post-grind fsck | CPUS=4 | Clean |

Summary: 4/4 PASS.

Total grind duration: 1202.8 seconds.

## Method

- Run each test on an independent copy of fs.img.
- Monitor grind activity and kernel panic messages.
- Require at least 600 seconds of grind per CPU configuration.
- Stop QEMU after reaching the required duration.
- Reboot and verify filesystem consistency with fsck -n.

## Conclusion and limitations

No panic or inactivity timeout was detected by the test harness.
Both post-grind filesystem checks were clean.

Grind is an infinite stress workload, not a finite test suite.
Results apply to the tested revision only.
Final integrated regression completed: 4/4 PASS on 27a3684. See final-regression.md.

## Evidence

- usertests-cpus1.log
- usertests-cpus4.log
- grind-cpus1.log
- grind-cpus4.log
- regression-summary.log

## Reproduction

python3 -u scripts/w07_regression.py
