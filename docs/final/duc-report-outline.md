# Final Report Outline - Vũ Tiến Đức

> **Bản cũ W07.** Xem [mục 3 trong đề cương chung](report-outline.md#3-fsck-repair-ireclaim-và-recstat-đức). Cập nhật nội dung mới trong tài liệu chung.

Student ID: 20233340

## 1. Filesystem consistency checking

- xv6 on-disk filesystem layout.
- Superblock and inode validation.
- Direct and indirect block validation.
- Duplicate block detection.
- Bitmap consistency checking.
- Directory and nlink consistency checking.
- Unreachable inode detection.

## 2. Offline filesystem repair

- Bitmap repair.
- Safe nlink correction.
- Recovery of unreachable regular files.
- Recovery into preallocated lost+found.
- Temporary-image verification before replacement.
- Refusal of ambiguous or unsafe repairs.

## 3. Kernel orphan reclamation

- Open-but-unlinked files.
- Persistent orphan inodes after a crash.
- Boot-time ireclaim.
- Block and inode reclamation verification.
- W06 stress test: 20/20 PASS.
- 160 inodes and 320 data blocks reclaimed
  across 20 successful test cycles.

## 4. Kernel recovery statistics

- Shared struct recstat.
- System call number 27.
- Dedicated spinlock.
- Transaction replay counter.
- Installed block counter.
- Bad magic and CRC mismatch counters.
- Reclaimed inode and block counters.
- User-space recstat command.
- W07 automated functional tests: 10/10 PASS.

## 5. Regression testing

Tested revision:
dde66a06183ae4a6c7c5b71ded6be5c5f00a7798

- Usertests CPUS=1: ALL TESTS PASSED.
- Usertests CPUS=4: ALL TESTS PASSED.
- Grind CPUS=1: 601.6 seconds PASS.
- Grind CPUS=4: 601.2 seconds PASS.
- Post-grind filesystem checks: clean.
- Final integrated regression: 4/4 PASS on 27a3684.

## 6. Automated repair demonstration

- Detect two bitmap inconsistencies.
- Detect nlink and orphan errors.
- Repair two bitmap bits and one incorrect nlink.
- Recover two orphan files.
- Read recovered files from xv6.
- Reject duplicate-block repair.
- Preserve SHA-256 of unsafe image.
- Preserve original fs.img.
- Demo PASS on CPUS=1 and CPUS=4.

## 7. Limitations

- Offline repair only.
- No repair on mounted or active images.
- At most three regular orphan files per recovery.
- Orphan recovery requires nlink=1.
- No new lost+found blocks are allocated.
- nlink=0 orphan inodes are handled by kernel ireclaim.
- Recovery statistics reset after reboot.
- Statistics are not persisted on disk.
- Stress testing cannot prove absence of all filesystem bugs.

## 8. Main W07 pull requests

- PR #56: Kernel recovery statistics (N24A).
- PR #60: Integrated regression and grind (N24B).
- PR #61: Automated filesystem repair demo (N24C).

## 9. Evidence

docs/bao-cao/W06/VuTienDuc/
docs/bao-cao/W07/VuTienDuc/
