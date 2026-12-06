#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

WORK=results/w07-content
EVIDENCE=docs/bao-cao/W07/VuKhacHung
LOGS="$EVIDENCE/content-logs"
CSV="$EVIDENCE/content-check.csv"

mkdir -p "$WORK" "$LOGS"

if ! git diff --quiet HEAD -- kernel/; then
    echo "ERROR: Kernel contains local modifications"
    exit 2
fi

if [ -e "$CSV" ]; then
    echo "ERROR: Existing CSV. Preserve it before rerunning."
    exit 2
fi

make -s kernel/kernel fs.img fsck/fsck user/_contentcheck

UPROGS=$(make -s --no-print-directory \
    --eval='w07-print-uprogs: ; @echo $(UPROGS)' \
    w07-print-uprogs)

./mkfs/mkfs "$WORK/base.img" README \
    $UPROGS user/_contentcheck

./fsck/fsck -n "$WORK/base.img"

echo "===== N23B CONTENT ATOMICITY TEST ====="
echo "Date: $(date -Is)"
echo "Commit: $(git rev-parse HEAD)"
echo "CPUS=1 and CPUS=4"
echo "Workload: 3072-byte overwrite"
qemu-system-riscv64 --version | head -n 1
sha256sum user/contentcheck.c scripts/content_check.sh

echo \
'run,cpus,point,n,expected,actual,content_ok,crashed,reboot_ok,panic,crc_msgs,fsck_exit,status' \
> "$CSV"

qemu_run() {
    local cpu="$1"
    local image="$2"
    local command="$3"
    local output="$4"
    local seconds="$5"

    timeout --kill-after=2s "${seconds}s" \
        qemu-system-riscv64 \
        -machine virt -bios none \
        -kernel kernel/kernel \
        -m 128M -smp "$cpu" -nographic \
        -global virtio-mmio.force-legacy=false \
        -drive "file=$image,if=none,format=raw,id=x0" \
        -device virtio-blk-device,drive=x0,bus=virtio-mmio-bus.0 \
        < <(sleep 3; printf '%s\n' "$command"; sleep "$seconds") \
        > "$output" 2>&1 || true
}

run=0
pass=0
fail=0

for cpu in 1 4; do
    for point in 1 2 3 4 5; do
        for rep in 1 2; do

            run=$((run + 1))
            n=1
            expected=NEW

            case "$point" in
                1) expected=OLD ;;
                3) n="$rep" ;;
                4)
                    n=$((4 + rep))
                    if [ "$n" -eq 5 ]; then
                        expected=OLD
                    fi
                    ;;
            esac

            tag="r${run}_c${cpu}_p${point}_n${n}"
            image="$WORK/current.img"
            crashlog="$LOGS/$tag.crash.log"
            rebootlog="$LOGS/$tag.reboot.log"
            fscklog="$LOGS/$tag.fsck.log"

            cp "$WORK/base.img" "$image"

            qemu_run "$cpu" "$image" \
                "contentcheck run $point $n" \
                "$crashlog" 30

            crashed=0

            if grep -Fq "CRASH: point=$point" "$crashlog" &&
               grep -Fq "BASELINE: OLD ready, bytes=3072" "$crashlog" &&
               grep -Fq "UPDATE: point=$point count=$n bytes=3072" "$crashlog"
            then
                crashed=1
            fi

            qemu_run "$cpu" "$image" \
                "contentcheck verify" \
                "$rebootlog" 12

            reboot_ok=0
            content_ok=0

            if grep -Fq "init: starting sh" "$rebootlog"; then
                reboot_ok=1
            fi

            actual=$(tr -d '\r' < "$rebootlog" |
                sed -n 's/^CONTENT: //p' | tail -n 1)

            actual="${actual:-MISSING}"

            if grep -Fq "CONTENT_OK: 1" "$rebootlog" &&
               [ "$actual" = "$expected" ]; then
                content_ok=1
            fi

            panic=$(cat "$crashlog" "$rebootlog" |
                grep -ci 'panic' || true)

            crc_msgs=$(cat "$crashlog" "$rebootlog" |
                grep -Eic 'crc mismatch|bad magic|bad header' || true)

            fsck_exit=0
            ./fsck/fsck -n "$image" > "$fscklog" 2>&1 ||
                fsck_exit=$?

            status=FAIL

            if [ "$crashed" -eq 1 ] &&
               [ "$reboot_ok" -eq 1 ] &&
               [ "$content_ok" -eq 1 ] &&
               [ "$panic" -eq 0 ] &&
               [ "$crc_msgs" -eq 0 ] &&
               [ "$fsck_exit" -eq 0 ] &&
               grep -Fq "fsck: clean" "$fscklog"
            then
                status=PASS
                pass=$((pass + 1))
            else
                fail=$((fail + 1))
            fi

            echo "$run,$cpu,$point,$n,$expected,$actual,$content_ok,$crashed,$reboot_ok,$panic,$crc_msgs,$fsck_exit,$status" \
                >> "$CSV"

            echo "[$run/20] $status CPU=$cpu point=$point N=$n expected=$expected actual=$actual content_ok=$content_ok fsck=$fsck_exit"

        done
    done
done

echo "===== N23B FINAL RESULT ====="
echo "TOTAL: $run"
echo "PASS:  $pass"
echo "FAIL:  $fail"
echo "CSV:   $CSV"

[ "$fail" -eq 0 ]
