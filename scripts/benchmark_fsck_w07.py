#!/usr/bin/env python3
import csv, os, shutil, statistics, subprocess, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)

REPEATS = int(os.environ.get("REPEATS", "5"))
FILE_COUNTS = [1, 50, 150]
FILE_SIZE = 4096
CORRUPT_MODES = ["bitmap-clear", "bitmap-set", "nlink-bump",
                 "dirent-drop", "dup-block", "dir-dot"]
OUT = ROOT / os.environ.get("EVIDENCE_DIR", "docs/bao-cao/W07/huy")
OUT.mkdir(parents=True, exist_ok=True)
FSCK, CORRUPT, MKFS = ROOT/"fsck/fsck", ROOT/"fsck/corrupt", ROOT/"mkfs/mkfs"

def run_fsck(image):
    start = time.perf_counter()
    r = subprocess.run([str(FSCK), "-n", str(image)], capture_output=True, text=True)
    return (time.perf_counter() - start) * 1000, "fsck: clean" in r.stdout

def measure(label, kind, image, expect_clean, rows, summary):
    times = []
    for run in range(1, REPEATS + 1):
        ms, clean = run_fsck(image)
        if clean != expect_clean:
            raise RuntimeError(f"{label}: expected clean={expect_clean}, got {clean}")
        times.append(ms)
        rows.append([kind, label, run, f"{ms:.3f}"])
        print(f"PASS {kind} {label} run={run} time={ms:.3f} ms")
    summary.append([kind, label, REPEATS, f"{statistics.mean(times):.3f}",
                    f"{min(times):.3f}", f"{max(times):.3f}",
                    f"{statistics.stdev(times):.3f}"])

rows, summary = [], []
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    for n in FILE_COUNTS:                          # A: ảnh hợp lệ, n file
        d = work / f"files-{n}"; d.mkdir()
        names = []
        for i in range(n):
            name = f"f{i:03d}"
            (d / name).write_bytes(bytes([i % 256]) * FILE_SIZE)
            names.append(name)
        image = work / f"files-{n}.img"
        subprocess.run([str(MKFS), str(image), *names], cwd=d,
                       check=True, stdout=subprocess.DEVNULL)
        measure(f"files={n}", "valid", image, True, rows, summary)

    for mode in CORRUPT_MODES:                     # B: ảnh hỏng
        image = work / f"corrupt-{mode}.img"
        shutil.copy2(ROOT / "fs.img", image)       # làm trên bản sao, không phá fs.img gốc
        subprocess.run([str(CORRUPT), mode, str(image)], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        measure(mode, "corrupt", image, False, rows, summary)

with (OUT / "N25-fsck-bench-raw.csv").open("w", newline="") as f:
    w = csv.writer(f); w.writerow(["kind", "config", "run", "time_ms"]); w.writerows(rows)
with (OUT / "N25-fsck-bench-summary.csv").open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["kind", "config", "runs", "mean_ms", "min_ms", "max_ms", "stddev_ms"])
    w.writerows(summary)
print(f"\nSummary: {len(summary)} configs x {REPEATS} runs, all PASS")

