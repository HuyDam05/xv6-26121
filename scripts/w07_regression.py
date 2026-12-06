#!/usr/bin/env python3

import re
import shutil
import signal
import subprocess
import tempfile
import time
from datetime import datetime
from pathlib import Path

import pexpect

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/bao-cao/W07/VuTienDuc"

SHA = subprocess.check_output(
    ["git", "rev-parse", "HEAD"],
    cwd=ROOT,
    text=True
).strip()

GRIND_SECONDS = 600

def boot(image, cpus, log):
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
            "-drive",
            f"file={image},if=none,format=raw,id=x0",
            "-device",
            "virtio-blk-device,drive=x0,bus=virtio-mmio-bus.0",
        ],
        encoding="utf-8",
        timeout=120,
    )

    q.logfile_read = log

    try:
        q.expect(r"\$ ")
        return q
    except Exception:
        stop(q)
        raise

def stop(q):
    if q is not None:
        if q.isalive():
            q.kill(signal.SIGKILL)
        q.close(force=True)

def header(log, cpus, command):
    log.write(f"COMMIT: {SHA}\n")
    log.write(f"CPUS: {cpus}\n")
    log.write(f"COMMAND: {command}\n")
    log.write(f"START: {datetime.now().isoformat()}\n")
    log.flush()

def verify_fsck(image, log):
    r = subprocess.run(
        [str(ROOT / "fsck/fsck"), "-n", str(image)],
        capture_output=True,
        text=True,
        timeout=60,
    )

    log.write(r.stdout + r.stderr)

    if (
        r.returncode != 0
        or "fsck: clean" not in r.stdout
        or "WARNING:" in r.stdout + r.stderr
    ):
        raise RuntimeError("fsck verification failed")

def usertests(cpus, image):
    path = OUT / f"usertests-cpus{cpus}.log"
    q = None

    with path.open("w") as log:
        header(log, cpus, "usertests -q")
        start = time.monotonic()

        try:
            q = boot(image, cpus, log)
            q.sendline("usertests -q")

            result = q.expect([
                "ALL TESTS PASSED",
                r"panic:",
                r"SOME TESTS FAILED",
                pexpect.EOF,
                pexpect.TIMEOUT,
            ], timeout=3600)

            if result != 0:
                raise RuntimeError(
                    f"usertests failed: {result}"
                )

            q.expect(r"\$ ")
            q.sendline("sync")
            q.expect(r"\$ ")

            stop(q)
            q = None

            verify_fsck(image, log)

            log.write(
                f"\nDURATION: {time.monotonic()-start:.1f}s\n"
            )
            log.write("RESULT: PASS\n")

        except Exception as e:
            log.write(f"\nRESULT: FAIL: {e}\n")
            raise
        finally:
            stop(q)

    print(f"PASS USERTESTS CPUS={cpus}", flush=True)

def grind(cpus, image):
    path = OUT / f"grind-cpus{cpus}.log"
    q = None

    with path.open("w") as log:
        header(log, cpus, "grind")
        try:
            q = boot(image, cpus, log)
            q.sendline("grind")

            start = time.monotonic()
            activity = 0
            last_activity = start
            next_report = 60

            while time.monotonic() - start < GRIND_SECONDS:
                try:
                    q.expect([
                        r"panic:",
                        r"grind: [^\r\n]*",
                        r"\$ ",
                        r"[AB]+",
                        pexpect.EOF,
                    ], timeout=5)

                    if q.match_index == 3:
                        activity += len(q.match.group(0))
                        last_activity = time.monotonic()
                    else:
                        raise RuntimeError(
                            f"Unexpected grind output: {q.after}"
                        )

                except pexpect.TIMEOUT:
                    pass

                elapsed = time.monotonic() - start

                if time.monotonic() - last_activity > 120:
                    raise RuntimeError(
                        "No grind activity for 120 seconds"
                    )

                if elapsed >= next_report:
                    print(
                        f"GRIND CPUS={cpus}: "
                        f"{int(elapsed)}/600 seconds",
                        flush=True,
                    )
                    next_report += 60

            elapsed = time.monotonic() - start

            log.write(f"\nDURATION: {elapsed:.1f}s\n")
            log.write(f"ACTIVITY CHARACTERS: {activity}\n")

            if activity == 0:
                raise RuntimeError("No grind activity")

            stop(q)
            q = None

            log.write("\n=== REBOOT AFTER GRIND ===\n")

            q = boot(image, cpus, log)
            q.sendline("sync")
            q.expect(r"\$ ")

            stop(q)
            q = None

            verify_fsck(image, log)

            log.write("RESULT: PASS\n")

        except Exception as e:
            log.write(f"\nRESULT: FAIL: {e}\n")
            raise
        finally:
            stop(q)

    print(f"PASS GRIND CPUS={cpus}", flush=True)

def main():
    OUT.mkdir(parents=True, exist_ok=True)

    print(f"COMMIT: {SHA}", flush=True)

    with tempfile.TemporaryDirectory(
        prefix="duc-w07-regression-"
    ) as tmp:

        work = Path(tmp)

        for cpus in (1, 4):
            for name, test in (
                ("usertests", usertests),
                ("grind", grind),
            ):
                image = work / f"{name}-{cpus}.img"

                shutil.copyfile(ROOT / "fs.img", image)

                test(cpus, image)

    print("SUMMARY: 4/4 PASS", flush=True)

if __name__ == "__main__":
    main()
