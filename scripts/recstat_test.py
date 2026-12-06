#!/usr/bin/env python3

import re
import shutil
import signal
import struct
import subprocess
import tempfile
from pathlib import Path

import pexpect

ROOT = Path(__file__).resolve().parents[1]

FIELDS = [
    "replayed",
    "installed_blocks",
    "bad_magic",
    "bad_crc",
    "reclaimed_inodes",
    "reclaimed_blocks",
]

def boot(image, cpus):
    q = pexpect.spawn(
        "qemu-system-riscv64",
        [
            "-machine", "virt",
            "-bios", "none",
            "-kernel", str(ROOT / "kernel/kernel"),
            "-m", "128M",
            "-smp", str(cpus),
            "-nographic",
            "-global", "virtio-mmio.force-legacy=false",
            "-drive", f"file={image},if=none,format=raw,id=x0",
            "-device", "virtio-blk-device,drive=x0,bus=virtio-mmio-bus.0",
        ],
        encoding="utf-8",
        timeout=120,
    )

    try:
        wait(q, r"\$ ")
        return q
    except Exception:
        stop(q)
        raise


def stop(q):
    if q is not None:
        if q.isalive():
            q.kill(signal.SIGKILL)
        q.close(force=True)


def wait(q, pattern):
    result = q.expect([
        pattern,
        r"panic:",
        pexpect.EOF,
        pexpect.TIMEOUT,
    ])

    if result != 0:
        raise RuntimeError(
            f"Unexpected QEMU result: {result}; {q.before}"
        )


def read_stats(q):
    q.sendline("recstat")
    wait(q, r"\$ ")

    output = q.before
    stats = {}

    for field in FIELDS:
        m = re.search(
            rf"^{field}=(\d+)\r?$",
            output,
            re.MULTILINE
        )

        if not m:
            raise RuntimeError(f"Missing field: {field}")

        stats[field] = int(m.group(1))

    return stats


def fsck(image):
    r = subprocess.run(
        [str(ROOT / "fsck/fsck"), "-n", str(image)],
        capture_output=True,
        text=True,
        timeout=60,
    )

    if r.returncode != 0 or "fsck: clean" not in r.stdout:
        raise RuntimeError(r.stdout + r.stderr)

    print(r.stdout.strip())


def check(image, cpus, name, expected):
    q = None

    try:
        q = boot(image, cpus)

        stats = read_stats(q)

        print(f"\nCPUS={cpus} CASE={name}")

        for key in FIELDS:
            print(f"{key}={stats[key]}")

        want = dict.fromkeys(FIELDS, 0)
        want.update(expected)

        if stats != want:
            raise RuntimeError(
                f"Expected {want}, got {stats}"
            )

    finally:
        stop(q)

    fsck(image)
    print(f"PASS CPUS={cpus} {name}")


def crash_image(image, cpus):
    q = None

    try:
        q = boot(image, cpus)
        q.sendline("crashtest 2 1")
        wait(q, r"CRASH: point=2[^\r\n]*\r?\n")
    finally:
        stop(q)

    with image.open("rb") as f:
        f.seek(1024)
        sb = struct.unpack("<8I", f.read(32))
        logstart = sb[5]

        f.seek(logstart * 1024)
        n = struct.unpack("<i", f.read(4))[0]

    if not 0 < n <= 30:
        raise RuntimeError(f"Invalid log n={n}")

    print(f"Crash point 2: committed log n={n}")
    return n


def orphan_image(image, cpus):
    q = None

    try:
        q = boot(image, cpus)
        q.sendline("ireclaimtest prepare")

        wait(
            q,
            r"IRECLAIM_READY baseline_blocks=(\d+) "
            r"baseline_inodes=(\d+)\r?\n"
        )

        blocks = int(q.match.group(1))
        inodes = int(q.match.group(2))
        print(f"Baseline blocks={blocks} inodes={inodes}")

    finally:
        stop(q)

    try:
        q = boot(image, cpus)

        stats = read_stats(q)

        want = dict.fromkeys(FIELDS, 0)
        want.update(
            reclaimed_inodes=8,
            reclaimed_blocks=16
        )

        print(f"\nCPUS={cpus} CASE=ireclaim")

        for key in FIELDS:
            print(f"{key}={stats[key]}")

        if stats != want:
            raise RuntimeError(
                f"Expected {want}, got {stats}"
            )

        q.sendline(f"ireclaimtest verify {blocks} {inodes}")

        wait(q, r"\$ ")

        if "PASS stress: all 8 orphan files reclaimed" not in q.before:
            raise RuntimeError(q.before)

        print(q.before.strip())

    finally:
        stop(q)

    fsck(image)
    print(f"PASS CPUS={cpus} ireclaim")


def main():
    passed = 0

    with tempfile.TemporaryDirectory(
        prefix="duc-w07-recstat-"
    ) as tmp:

        work = Path(tmp)

        for cpus in (1, 4):

            def fresh(name):
                image = work / f"{cpus}-{name}.img"
                shutil.copyfile(ROOT / "fs.img", image)
                return image

            check(fresh("clean"), cpus, "clean", {})
            passed += 1

            crash = fresh("crash")
            n = crash_image(crash, cpus)

            replay = work / f"{cpus}-replay.img"
            shutil.copyfile(crash, replay)

            check(
                replay, cpus, "replay",
                {"replayed": 1, "installed_blocks": n}
            )
            passed += 1

            for mode, field in (
                ("log-magic", "bad_magic"),
                ("log-flip", "bad_crc"),
            ):
                image = work / f"{cpus}-{mode}.img"
                shutil.copyfile(crash, image)

                subprocess.run(
                    [str(ROOT / "fsck/corrupt"),
                     mode, str(image)],
                    check=True,
                )

                check(image, cpus, mode, {field: 1})
                passed += 1

            orphan_image(fresh("orphan"), cpus)
            passed += 1

    print(f"\nSummary: {passed}/10 PASS")


if __name__ == "__main__":
    main()
