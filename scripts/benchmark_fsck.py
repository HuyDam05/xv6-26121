#!/usr/bin/env python3

import csv
import os
import re
import shutil
import statistics
import subprocess
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)

SIZES = [2000, 8000, 32000]
REPEATS = 5

OUT = ROOT / "docs/bao-cao/W06/huy"
OUT.mkdir(parents=True, exist_ok=True)

FSCK = ROOT / "fsck/fsck"


def check_image(image):
    result = subprocess.run(
        [str(FSCK), "-n", str(image)],
        capture_output=True,
        text=True,
        check=True,
    )

    if "fsck: clean" not in result.stdout:
        raise RuntimeError("Filesystem not clean")


rows = []
summary = []

with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    headers = work / "kernel"
    headers.mkdir()

    for header in (ROOT / "kernel").glob("*.h"):
        shutil.copy2(header, headers / header.name)

    shutil.copy2(ROOT / "mkfs/mkfs.c", work / "mkfs.c")

    param = headers / "param.h"
    original = param.read_text()

    for blocks in SIZES:
        updated, count = re.subn(
            r"(#define\s+FSSIZE\s+)\d+",
            lambda m: m.group(1) + str(blocks),
            original,
        )

        if count != 1:
            raise RuntimeError("Cannot update FSSIZE")

        param.write_text(updated)

        mkfs = work / "mkfs"
        image = work / f"bench-{blocks}.img"

        subprocess.run(
            [
                "gcc",
                "-I", str(work),
                "-o", str(mkfs),
                str(work / "mkfs.c"),
            ],
            check=True,
        )

        subprocess.run(
            [str(mkfs), str(image), "README"],
            check=True,
            stdout=subprocess.DEVNULL,
        )

        if image.stat().st_size != blocks * 1024:
            raise RuntimeError("Incorrect image size")

        check_image(image)

        times = []

        for run in range(1, REPEATS + 1):
            start = time.perf_counter()
            check_image(image)
            elapsed = (time.perf_counter() - start) * 1000

            times.append(elapsed)
            rows.append([blocks, run, elapsed])

            print(
                f"PASS blocks={blocks} "
                f"run={run} time={elapsed:.3f} ms"
            )

        summary.append([
            blocks,
            blocks / 1024,
            statistics.mean(times),
            min(times),
            max(times),
            statistics.stdev(times),
        ])

with (OUT / "N19C-fsck-raw.csv").open("w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["blocks", "run", "time_ms"])
    writer.writerows(rows)

with (OUT / "N19C-fsck-summary.csv").open("w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow([
        "blocks", "size_mib", "mean_ms",
        "min_ms", "max_ms", "stddev_ms",
    ])
    writer.writerows(summary)

print("\nFSCK BENCHMARK SUMMARY")
print("Blocks     Mean(ms)    Min(ms)    Max(ms)    StdDev")

for blocks, size, mean, low, high, sd in summary:
    print(
        f"{blocks:<10} {mean:9.3f} "
        f"{low:10.3f} {high:10.3f} {sd:10.3f}"
    )

print("\nN19C RESULT: ALL TESTS PASSED")
