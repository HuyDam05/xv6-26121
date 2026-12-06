#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

CPUS="${CPUS:-1}"

WORK="$(mktemp -d)"
trap 'rm -rf -- "$WORK"' EXIT

IMG="$WORK/demo-repair.img"
NEG="$WORK/demo-unsafe.img"

FSCK="./fsck/fsck"
CORRUPT="./fsck/corrupt"

echo "=== W07 N24C: FSCK REPAIR DEMO ==="
echo "COMMIT: $(git rev-parse HEAD)"
echo "CPUS: $CPUS"
echo "START: $(date -Is)"

make -s kernel/kernel fs.img fsck/fsck fsck/corrupt

ORIGINAL_SHA="$(sha256sum fs.img | awk '{print $1}')"

echo
echo "=== 1. CREATE INDEPENDENT IMAGE ==="

cp fs.img "$IMG"

"$FSCK" -n "$IMG"

echo
echo "=== 2. INJECT NLINK AND ORPHAN ERRORS ==="

"$CORRUPT" nlink-bump "$IMG"

DROP1="$("$CORRUPT" dirent-drop "$IMG")"
DROP2="$("$CORRUPT" dirent-drop "$IMG")"

echo "$DROP1"
echo "$DROP2"

INODE1="$(echo "$DROP1" | awk '{print $NF}')"
INODE2="$(echo "$DROP2" | awk '{print $NF}')"

test "$INODE1" != "$INODE2"

echo
echo "=== 3A. DETECT NLINK AND ORPHAN ERRORS ==="

BEFORE="$(sha256sum "$IMG" | awk '{print $1}')"

set +e
"$FSCK" -n "$IMG" 2>&1 | tee "$WORK/nlink-orphan.log"
RC=${PIPESTATUS[0]}
set -e

echo "FSCK EXIT: $RC"

test "$RC" -eq 1
test "$BEFORE" = "$(sha256sum "$IMG" | awk '{print $1}')"

grep -q 'nlink mismatch' "$WORK/nlink-orphan.log"
grep -q "orphan inode $INODE1:" "$WORK/nlink-orphan.log"
grep -q "orphan inode $INODE2:" "$WORK/nlink-orphan.log"

echo "PASS: detected nlink and two orphan errors"

echo
echo "=== 3B. INJECT AND DETECT BITMAP ERRORS ==="

"$CORRUPT" bitmap-set "$IMG"
"$CORRUPT" bitmap-clear "$IMG"

BEFORE="$(sha256sum "$IMG" | awk '{print $1}')"

set +e
"$FSCK" -n "$IMG" 2>&1 | tee "$WORK/bitmap.log"
RC=${PIPESTATUS[0]}
set -e

echo "FSCK EXIT: $RC"

test "$RC" -eq 1
test "$BEFORE" = "$(sha256sum "$IMG" | awk '{print $1}')"

grep -q 'used but marked free' "$WORK/bitmap.log"
grep -q 'marked used in bitmap but not referenced' "$WORK/bitmap.log"

echo "PASS: detected both bitmap errors"
echo "PASS: read-only checks did not modify image"

echo
echo "=== 4. SAFE OFFLINE REPAIR ==="

python3 scripts/fsck-safe-repair.py "$IMG" \
    | tee "$WORK/repair.log"

grep -q "recovered inode $INODE1" "$WORK/repair.log"
grep -q "recovered inode $INODE2" "$WORK/repair.log"

echo
echo "=== 5. VERIFY REPAIRED IMAGE ==="

"$FSCK" -n "$IMG" | tee "$WORK/after.log"

grep -q 'fsck: clean' "$WORK/after.log"

echo
echo "=== 6. BOOT AND READ RECOVERED FILES ==="

python3 - "$IMG" "$CPUS" "$INODE1" "$INODE2" <<'PY'
import re
import signal
import struct
import sys
from pathlib import Path

import pexpect

image, cpus, *inodes = sys.argv[1:]

# Obtain original file sizes from their on-disk inodes.
sizes = {}

with open(image, "rb") as f:
    f.seek(1024)
    sb = struct.unpack("<8I", f.read(32))

    for value in inodes:
        inum = int(value)
        offset = (sb[6] + inum // 16) * 1024
        offset += (inum % 16) * 64

        f.seek(offset)
        inode = struct.unpack("<4h14I", f.read(64))

        assert inode[0] == 2
        assert inode[3] == 1
        sizes[inum] = inode[4]

q = pexpect.spawn(
    "qemu-system-riscv64",
    [
        "-machine", "virt",
        "-bios", "none",
        "-kernel", "kernel/kernel",
        "-m", "128M",
        "-smp", cpus,
        "-nographic",
        "-global", "virtio-mmio.force-legacy=false",
        "-drive", f"file={image},if=none,format=raw,id=x0",
        "-device",
        "virtio-blk-device,drive=x0,bus=virtio-mmio-bus.0",
    ],
    encoding="utf-8",
    timeout=120,
)

q.logfile_read = sys.stdout

def prompt():
    result = q.expect([
        r"\$ ",
        r"panic:",
        pexpect.EOF,
        pexpect.TIMEOUT,
    ])
    if result != 0:
        raise RuntimeError("QEMU failed")

try:
    prompt()

    q.sendline("ls /lost+found")
    prompt()

    for inum in sizes:
        if not re.search(rf"\bfile{inum}\b", q.before):
            raise RuntimeError(f"Missing recovered file {inum}")

    for inum, expected_size in sizes.items():
        path = f"/lost+found/file{inum}"

        q.sendline(f"wc {path}")
        prompt()

        match = re.search(
            rf"(\d+)\s+(\d+)\s+(\d+)\s+{re.escape(path)}",
            q.before,
        )

        if not match:
            raise RuntimeError(f"Cannot read {path}")

        actual_size = int(match.group(3))

        if actual_size != expected_size:
            raise RuntimeError(f"Wrong byte count for {path}")

        print(
            f"PASS: read {path}, bytes={actual_size}",
            flush=True,
        )

    q.sendline("sync")
    prompt()

finally:
    if q.isalive():
        q.kill(signal.SIGKILL)

    q.close(force=True)
PY

"$FSCK" -n "$IMG"

echo
echo "=== 7. NEGATIVE TEST: UNSAFE DUPLICATE BLOCK ==="

cp fs.img "$NEG"

"$CORRUPT" dup-block "$NEG"

NEG_BEFORE="$(sha256sum "$NEG" | awk '{print $1}')"

set +e
python3 scripts/fsck-safe-repair.py "$NEG"
NEG_RC=$?
set -e

NEG_AFTER="$(sha256sum "$NEG" | awk '{print $1}')"

echo "NEGATIVE EXIT: $NEG_RC"
echo "SHA BEFORE: $NEG_BEFORE"
echo "SHA AFTER:  $NEG_AFTER"

test "$NEG_RC" -ne 0
test "$NEG_BEFORE" = "$NEG_AFTER"

echo "PASS: unsafe repair refused; image unchanged"

echo
echo "=== 8. VERIFY ORIGINAL FS.IMG ==="

test "$ORIGINAL_SHA" = "$(sha256sum fs.img | awk '{print $1}')"

echo "PASS: original fs.img unchanged"

echo "END: $(date -Is)"
echo "SUMMARY: DEMO REPAIR PASS"
