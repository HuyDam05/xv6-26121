# Final Demo - Vũ Tiến Đức

> **Bản cũ W07.** Xem [phần demo của Đức](demo.md#phần-demo-của-đức). Cập nhật nội dung mới trong tài liệu chung.

Duration: 5 minutes.

## Preparation

make kernel/kernel fs.img fsck/fsck fsck/corrupt

Ensure no other QEMU instance is using fs.img.

## Part 1: FSCK error detection (1 minute)

Run:

CPUS=1 bash scripts/demo_repair.sh

Explain:
- The original image is copied.
- Bitmap, nlink and orphan errors are injected.
- fsck -n detects errors without modifying the image.
- Detection is staged because fsck checks bitmap
  consistency before directory consistency.

## Part 2: Safe offline repair (1 minute)

Explain:
- Repair is performed on a temporary image.
- The temporary image must pass fsck verification.
- The original demo image is replaced only after validation.
- Two orphan files are restored into lost+found.

## Part 3: Boot verification and negative test (1 minute)

Show:
- fsck: clean.
- xv6 boot succeeds.
- Recovered files can be read.
- Unsafe duplicate-block repair is refused.
- SHA-256 remains unchanged.

## Part 4: Kernel ireclaim and recstat (1 minute)

Run:

python3 -u scripts/recstat_test.py

Show the ireclaim cases:

reclaimed_inodes=8
reclaimed_blocks=16

Explain:
- Open-but-unlinked files remain allocated during execution.
- Boot-time ireclaim releases persistent orphan resources.
- recstat exposes recovery counters through syscall 27.

## Part 5: Results and limitations (1 minute)

Present:
- W06 ireclaim stress: 20/20 PASS.
- W07 recstat tests: 10/10 PASS.
- Usertests CPUS=1/4: ALL TESTS PASSED.
- Grind: more than 600 seconds per CPU configuration.
- Repair demo CPUS=1/4: PASS.

Limitations:
- Offline repair only.
- Maximum three regular orphan files.
- No new lost+found block allocation.
- Recovery counters reset at each boot.

If live testing exceeds the allocated time,
use the recorded test logs for the remaining results.
