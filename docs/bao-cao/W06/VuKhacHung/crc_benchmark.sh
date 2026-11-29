#!/usr/bin/env bash
# xv6-26121 / Hung W06 N21B: do overhead cua viec tinh CRC32 trong commit().
#
# So sanh hai kernel dung CUNG ma nguon, chi khac cac lenh crc32 trong write_log():
#   KERNEL_CRC   : BENCH_NOCRC=0 (co tinh CRC)
#   KERNEL_NOCRC : BENCH_NOCRC=1 (doi chung, bo cac lenh crc32)
# Workload co dinh: chuong trinh 'crcbench' trong xv6 (xem user/crcbench.c).
# Don vi do: tick cua thanh ghi 'time' (QEMU virt: 10 MHz -> 10 tick = 1 us, gia dinh).
#
# Dung:
#   KERNEL_CRC=/tmp/crcbench/kernel-crc KERNEL_NOCRC=/tmp/crcbench/kernel-nocrc \
#   IMG=/tmp/crcbench/fs.img CPUS=1 RUNS=5 OUT=crc-benchmark-cpus1.csv \
#   bash crc_benchmark.sh
set -euo pipefail

: "${KERNEL_CRC:?can dat KERNEL_CRC}"
: "${KERNEL_NOCRC:?can dat KERNEL_NOCRC}"
IMG="${IMG:-fs.img}"
CPUS="${CPUS:-1}"
RUNS="${RUNS:-5}"
OUT="${OUT:-crc-benchmark.csv}"
TIMEOUT="${TIMEOUT:-180}"
BOOT_DELAY="${BOOT_DELAY:-3}"
TICKS_PER_US="${TICKS_PER_US:-10}"
SUMMARY="${OUT%.csv}-summary.txt"

for f in "$KERNEL_CRC" "$KERNEL_NOCRC" "$IMG"; do
  [[ -f "$f" ]] || { echo "Khong thay file: $f" >&2; exit 2; }
done
for tool in qemu-system-riscv64 timeout awk pkill; do
  command -v "$tool" > /dev/null || { echo "Missing: $tool" >&2; exit 2; }
done

WORK="$(mktemp -d)"
trap 'rm -rf -- "$WORK"' EXIT

run_one() {
  local variant="$1" kernel="$2" run="$3"
  local img="$WORK/$variant.$run.img" log="$WORK/$variant.$run.log"
  local pid waited=0 stats intervals commits blocks ctick rtick

  cp -- "$IMG" "$img"
  : > "$log"
  (
    timeout --signal=TERM --kill-after=2s "$TIMEOUT" \
      qemu-system-riscv64 -machine virt -bios none -kernel "$kernel" \
      -m 128M -smp "$CPUS" -nographic \
      -global virtio-mmio.force-legacy=false \
      -drive "file=$img,if=none,format=raw,id=x0" \
      -device virtio-blk-device,drive=x0,bus=virtio-mmio-bus.0 \
      < <(sleep "$BOOT_DELAY"; echo crcbench; sleep "$TIMEOUT") \
      > "$log" 2>&1
  ) &
  pid=$!

  while (( waited < TIMEOUT )); do
    grep -Fq 'crcbench: done' "$log" && break
    sleep 1
    waited=$((waited + 1))
  done
  pkill -f "$img" 2> /dev/null || true
  wait "$pid" 2> /dev/null || true

  if ! grep -Fq 'crcbench: done' "$log"; then
    echo "ERROR: $variant lan $run khong chay xong crcbench (xem $log)" >&2
    cp -- "$log" "./crc-bench-fail-$variant-$run.log" 2> /dev/null || true
    return 1
  fi

  # Cong tat ca cac khoang BENCH day du (moi khoang 128 commit).
  stats="$(awk '
    /BENCH commits=/ {
      n++
      for (i = 1; i <= NF; i++)
        if (split($i, kv, "=") == 2) v[kv[1]] += kv[2] + 0
    }
    END { printf "%d %d %d %d %d\n", n, v["commits"], v["blocks"], v["commit_ticks"], v["crc_ticks"] }
  ' "$log")"
  read -r intervals commits blocks ctick rtick <<< "$stats"

  if (( intervals < 3 || commits == 0 )); then
    echo "ERROR: $variant lan $run chi co $intervals khoang BENCH (can >= 3)" >&2
    return 1
  fi

  awk -v var="$variant" -v cpus="$CPUS" -v run="$run" -v iv="$intervals" \
      -v c="$commits" -v b="$blocks" -v ct="$ctick" -v rt="$rtick" 'BEGIN {
    printf "%s,%s,%s,%s,%s,%s,%s,%s,%.2f,%.2f\n", var, cpus, run, iv, c, b, ct, rt, ct / c, rt / b
  }' >> "$OUT"
  echo "  [$variant lan $run] $intervals khoang, $commits commit: $(awk -v ct="$ctick" -v c="$commits" 'BEGIN{printf "%.1f", ct/c}') tick/commit"
}

summarize() {
  awk -F, -v tpu="$TICKS_PER_US" -v cpus="$CPUS" '
    NR > 1 && $2 == cpus {
      v = $1; x = $9; n[v]++; s[v] += x; ss[v] += x * x
      if (!(v in mn) || x < mn[v]) mn[v] = x
      if (!(v in mx) || x > mx[v]) mx[v] = x
      ct[v] += $7; cr[v] += $8; rb[v] += $10
    }
    END {
      split("crc nocrc", names, " ")
      printf "CPUS=%s, do bang tick cua thanh ghi time (10 tick = 1 us, gia dinh QEMU virt 10 MHz)\n", cpus
      for (k = 1; k <= 2; k++) {
        v = names[k]
        if (n[v] == 0) continue
        m[v] = s[v] / n[v]
        sd = (n[v] > 1) ? sqrt((ss[v] - n[v] * m[v] * m[v]) / (n[v] - 1)) : 0
        printf "%-6s: %d lan do | tick/commit: mean=%.1f sd=%.1f min=%.1f max=%.1f | mean = %.2f us/commit\n", v, n[v], m[v], sd, mn[v], mx[v], m[v] / tpu
      }
      if (m["crc"] > 0 && m["nocrc"] > 0) {
        printf "Overhead CRC (mean tick/commit): (%.1f - %.1f) / %.1f = %.2f%%\n", m["crc"], m["nocrc"], m["nocrc"], (m["crc"] - m["nocrc"]) / m["nocrc"] * 100
        printf "Tick CRC chiem %.2f%% tong tick commit (ban co CRC)\n", cr["crc"] / ct["crc"] * 100
        printf "Tick tinh CRC trung binh moi log block (ban co CRC): %.1f tick (%.2f us)\n", rb["crc"] / n["crc"], rb["crc"] / n["crc"] / tpu
      }
    }' "$OUT"
}

[[ -f "$OUT" ]] || echo "variant,cpus,run,intervals,commits,blocks,commit_ticks,crc_ticks,ticks_per_commit,crc_ticks_per_block" > "$OUT"

echo "Benchmark CRC32: CPUS=$CPUS, $RUNS lan moi cau hinh, xen ke crc/nocrc"
fails=0
for r in $(seq 1 "$RUNS"); do
  if (( r % 2 == 1 )); then
    run_one crc "$KERNEL_CRC" "$r" || fails=$((fails + 1))
    run_one nocrc "$KERNEL_NOCRC" "$r" || fails=$((fails + 1))
  else
    run_one nocrc "$KERNEL_NOCRC" "$r" || fails=$((fails + 1))
    run_one crc "$KERNEL_CRC" "$r" || fails=$((fails + 1))
  fi
done

echo
summarize | tee "$SUMMARY"
echo "So lan do loi: $fails"
(( fails == 0 ))
