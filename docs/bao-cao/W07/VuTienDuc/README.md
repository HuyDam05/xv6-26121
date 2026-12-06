# W07 - Vũ Tiến Đức

Student ID: 20233340

## N24A - Kernel recovery statistics

- Implemented syscall recstat (27).
- Six recovery and reclamation counters.
- Dedicated spinlock.
- Automated tests: 10/10 PASS.
- Regression: 31/31 test executions PASS.
- Usertests CPUS=1/4: PASS.
- PR #56 merged and approved by Hung.

Details: N24A-README.md

## N24B - Integrated regression

- Tested revision: dde66a0.
- Usertests CPUS=1/4: PASS.
- Grind CPUS=1: 601.6 seconds.
- Grind CPUS=4: 601.2 seconds.
- Post-grind fsck: clean.
- Summary: 4/4 PASS.
- PR #60 merged.
- Final integrated regression: 4/4 PASS on 27a3684. See final-regression.md.

Details: N24B-README.md

## N24C - Automated FSCK repair demo

- Bitmap and nlink repair.
- Recovery of two orphan files.
- Boot and recovered-file read verification.
- Unsafe duplicate-block repair refused.
- Original image unchanged.
- CPUS=1/4: PASS.
- PR #61 merged.

Details: N24C-README.md

## N27 - Final report and demo

- docs/final/duc-report-outline.md
- docs/final/duc-demo.md

## Pull requests

https://github.com/HuyDam05/xv6-26121/pull/56
https://github.com/HuyDam05/xv6-26121/pull/60
https://github.com/HuyDam05/xv6-26121/pull/61
