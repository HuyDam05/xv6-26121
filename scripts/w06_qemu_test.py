#!/usr/bin/env python3

import os
import re
import sys
import time
import shutil
import selectors
import tempfile
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)

if len(sys.argv) != 3:
    sys.exit("Usage: w06_qemu_test.py freepages|ireclaim 1|4")

mode = sys.argv[1]
cpus = sys.argv[2]

if mode not in ("freepages", "ireclaim"):
    sys.exit("FAIL: invalid test mode")

if cpus not in ("1", "4"):
    sys.exit("FAIL: invalid CPU count")

evidence = ROOT / os.environ.get("EVIDENCE_DIR", "docs/bao-cao/W06/huy")
evidence.mkdir(parents=True, exist_ok=True)


def boot(image):
    return subprocess.Popen(
        [
            "qemu-system-riscv64",
            "-machine", "virt",
            "-bios", "none",
            "-kernel", "kernel/kernel",
            "-m", "128M",
            "-smp", cpus,
            "-display", "none",
            "-monitor", "none",
            "-serial", "stdio",
            "-global", "virtio-mmio.force-legacy=false",
            "-drive", f"file={image},if=none,format=raw,id=x0",
            "-device", "virtio-blk-device,drive=x0,bus=virtio-mmio-bus.0",
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )


def expect(proc, pattern, log, timeout=90):
    data = b""
    deadline = time.monotonic() + timeout

    with selectors.DefaultSelector() as sel:
        sel.register(proc.stdout, selectors.EVENT_READ)

        while time.monotonic() < deadline:
            if not sel.select(1):
                continue

            chunk = os.read(proc.stdout.fileno(), 4096)

            if not chunk:
                raise RuntimeError("QEMU exited unexpectedly")

            log.write(chunk)
            log.flush()
            data += chunk

            if re.search(rb"panic:", data):
                raise RuntimeError("kernel panic")

            match = re.search(pattern, data, re.S)

            if match:
                return match, data

    raise RuntimeError("timeout waiting for expected output")


def send(proc, command):
    proc.stdin.write((command + "\n").encode())
    proc.stdin.flush()


def stop(proc, crash=False):
    if proc.poll() is None:
        if crash:
            proc.kill()
        else:
            proc.terminate()

        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()

    proc.stdin.close()
    proc.stdout.close()


def check_fs(image):
    result = subprocess.run(
        ["./fsck/fsck", "-n", str(image)],
        capture_output=True,
        text=True,
    )

    path = evidence / f"{mode}-cpus{cpus}-fsck.log"
    path.write_text(result.stdout + result.stderr)

    if result.returncode != 0 or "fsck: clean" not in result.stdout:
        raise RuntimeError("filesystem not clean")

    print("PASS: fsck -n clean")


def freepages_test(image):
    path = evidence / f"N18B-auto-cpus{cpus}.log"

    with path.open("wb") as log:
        proc = boot(image)

        try:
            expect(proc, rb"\$ ", log)
            send(proc, "freepagetest")

            expect(
                proc,
                rb"N18B RESULT: ALL TESTS PASSED.*?\$ ",
                log,
            )

        finally:
            stop(proc)

    print(f"PASS N18B CPUS={cpus}")


def ireclaim_test(image):
    path = evidence / f"N18C-prepare-cpus{cpus}.log"

    with path.open("wb") as log:
        proc = boot(image)

        try:
            expect(proc, rb"\$ ", log)
            send(proc, "ireclaimtest prepare")

            match, _ = expect(
                proc,
                rb"IRECLAIM_READY baseline_blocks=(\d+) "
                rb"baseline_inodes=(\d+)\r?\n",
                log,
            )

            blocks = int(match.group(1))
            inodes = int(match.group(2))

        finally:
            stop(proc, crash=True)

    print(f"BASELINE: blocks={blocks} inodes={inodes}")
    print("PASS: QEMU crashed after IRECLAIM_READY")

    path = evidence / f"N18C-reboot-cpus{cpus}.log"

    with path.open("wb") as log:
        proc = boot(image)

        try:
            _, output = expect(proc, rb"\$ ", log)

            if b"ireclaim: orphaned inode" not in output:
                raise RuntimeError("missing orphan reclamation")

            send(
                proc,
                f"ireclaimtest verify {blocks} {inodes}",
            )

            expect(
                proc,
                rb"PASS ireclaim: inode and blocks restored.*?\$ ",
                log,
            )

        finally:
            stop(proc)

    print(f"PASS N18C CPUS={cpus}")


try:
    with tempfile.TemporaryDirectory() as tmp:
        image = Path(tmp) / "test.img"
        shutil.copyfile("fs.img", image)

        if mode == "freepages":
            freepages_test(image)
        else:
            ireclaim_test(image)

        check_fs(image)

    print("RESULT: ALL TESTS PASSED")

except Exception as exc:
    print(f"FAIL: {exc}")
    sys.exit(1)
