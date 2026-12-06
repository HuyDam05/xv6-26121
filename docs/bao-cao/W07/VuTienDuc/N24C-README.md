# W07 - N24C: Automated FSCK Repair Demo

Author: Vũ Tiến Đức - 20233340

## Objective

Provide a reproducible demonstration of filesystem
error detection, safe offline repair and orphan recovery.

## Tested revision

0e982cf6c6cadf3623c731260669d9f0e91f2e70

## Implementation

Add scripts/demo_repair.sh.

The script performs the following steps:

1. Create an independent copy of fs.img.
2. Inject nlink and two orphan inode errors.
3. Detect nlink and orphan errors using fsck -n.
4. Inject and detect two bitmap errors.
5. Execute the safe offline repair wrapper.
6. Verify that the repaired image is clean.
7. Boot xv6 and read the recovered files.
8. Reject unsafe duplicate-block repair.
9. Verify that the original fs.img remains unchanged.

## Results

- CPUS=1: PASS.
- CPUS=4: PASS.
- Two bitmap bits repaired.
- One incorrect nlink repaired.
- Two orphan files recovered into lost+found.
- Filesystem clean after repair and reboot.
- Duplicate-block repair correctly refused.
- SHA-256 unchanged for the unsafe image.
- Original fs.img unchanged.

## Safety and limitations

- Repair operates only on offline image copies.
- Read-only checks preserve image SHA-256.
- Orphan recovery supports up to three regular files.
- Only orphan files with nlink=1 are recovered.
- No new lost+found data blocks are allocated.
- Files with nlink=0 are left for kernel ireclaim.
- Recovered file readability and byte counts are checked.
- Full recovered-file content hashes are not checked.

## Evidence

- demo-repair.log
- demo-repair-cpus4.log

## Reproduction

CPUS=1 bash scripts/demo_repair.sh
CPUS=4 bash scripts/demo_repair.sh
