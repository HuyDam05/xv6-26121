# Nhóm 26121 – Crash Consistency và fsck trên xv6-riscv

Học phần Operating Systems [Multimedia] – 20261 · Đề tài 26121 (File systems, ★★★)

| Thành viên | MSSV | Phần chính |
|---|---|---|
| Đàm Quang Huy | 20233439 | Hạ tầng kiểm thử, make test/CI, fsusage, free-page counter, benchmark fsck |
| Vũ Tiến Đức | 20233340 | fsck (-n, -y), phục hồi orphan, ireclaim, recstat |
| Vũ Khắc Hùng | 20233428 | WAL + CRC32, crash injection, log recovery, crash stress, benchmark CRC |

Chi tiết đóng góp: [DONG-GOP.md](DONG-GOP.md). Bảng kiểm thử: [docs/test-matrix.md](docs/test-matrix.md). Kịch bản demo: [docs/final/demo.md](docs/final/demo.md).

Phiên bản nộp: tag `final`.

---

## 1. Đã làm được gì

| Yêu cầu đề bài | Cài đặt | File chính |
|---|---|---|
| CRC32 trên log commit | `struct logheader` có `magic` và `crc`; CRC tính trên `n`, danh sách block đích và nội dung các log block. Khi boot, `recover_from_log` chỉ replay nếu magic đúng, `n` hợp lệ và CRC khớp; sai thì bỏ log (`crc mismatch, dropping log`). | `kernel/crc32.c`, `kernel/log.c`, `kernel/fs.h` |
| Điểm crash trong commit và ghi đĩa | 5 điểm: (1) sau `write_log`, (2) sau `write_head` (commit point), (3) trong `install_trans` sau mỗi block, (4) trước lần `bwrite` thứ N, (5) sau install, trước khi xóa header. Bật bằng syscall `crash_ctl(point, N)` (số 23); mặc định tắt. Crash = QEMU thoát ngay. | `kernel/crash.c`, `kernel/log.c`, `kernel/bio.c`, `user/crashtest.c` |
| fsck kiểm tra | Superblock, inode, block trực tiếp/gián tiếp, block trùng, bitmap, `nlink`, `.`/`..`, vòng lặp thư mục, inode mồ côi. `-n` không ghi ảnh (SHA-256 giữ nguyên). | `fsck/fsck.c` |
| fsck sửa | `-y` sửa bitmap, `nlink`, đưa orphan vào `/lost+found` (tối đa 3 file thường `nlink = 1`). Ca không an toàn (block trùng, thư mục hỏng) bị từ chối, ảnh giữ nguyên. | `fsck/fsck.c` |
| Script crash-and-reboot trên host | Chọn điểm và N theo seed → crash → boot lại cùng ảnh → `fsck -n` → ghi CSV. | `scripts/crash_loop.sh` |
| 200+ lượt crash | 230/230 PASS (W04–W07), CPUS=1 và 4, N tới 12, 0 panic. | `docs/bao-cao/W07/VuKhacHung/` |
| Test ảnh hỏng | `corrupt` tạo lỗi 10 chế độ: bitmap-clear, bitmap-set, nlink-bump, dirent-drop, dup-block, dir-dot, log-flip, log-magic, log-n, log-n-neg. | `fsck/corrupt.c`, `scripts/run_tests.sh` |
| Bổ sung trong kernel | `ireclaim` thu hồi inode mồ côi lúc boot; syscall `fsusage` (25), `getfreepages` (26), `recstat` (27). | `kernel/fs.c`, `kernel/kalloc.c`, `kernel/recstat.h` |

**Chưa làm (stretch goal):** group commit và syscall `fsync()`.

## 2. Cài đặt

Đã thử trên Ubuntu 24.04. WSL2 Ubuntu 24.04 dùng cùng các lệnh.

```bash
sudo apt update
sudo apt install -y git make gcc gcc-riscv64-linux-gnu qemu-system-riscv \
                    xxd bc python3 python3-pexpect clang-format
```

- Ubuntu cũ hơn không có gói `qemu-system-riscv`: dùng `qemu-system-misc`.
- `xxd` cần cho `scripts/log_recovery_test.sh`; `python3-pexpect` cần cho `demo_repair.sh`, `recstat_test.py`, `w07_regression.py`, `ireclaim_stress.py`.

```bash
git clone https://github.com/HuyDam05/xv6-26121.git
cd xv6-26121
git checkout final
make kernel/kernel fs.img        # build kernel, user programs, fs.img
make qemu                        # boot xv6; thoát: Ctrl-A rồi X
```

## 3. Chạy kiểm thử

| Lệnh | Nội dung | Kết quả mong đợi | Thời gian* |
|---|---|---|---|
| `make test` | crc32 host test; 19 ca fsck/repair; log recovery L00–L05 ở CPUS=1 và 4; fsleak, free page, ireclaim ở CPUS=1 và 4; demo repair Y09 | Mỗi ca in `PASS`, exit 0 | ~3 phút |
| `./test-xv6.py usertests` | usertests gốc của xv6 | `ALL TESTS PASSED` | vài phút |
| `./test-xv6.py crash` | Crash test của test-xv6.py (kill lúc ghi, boot lại, ireclaim) | `OK` | < 1 phút |
| `bash scripts/crash_loop.sh 10` | 10 lượt crash → reboot → fsck | `fail=0` | ~2 phút |
| `CPUS=4 NMAX=12 bash scripts/crash_loop.sh 50` | Crash stress mở rộng | `fail=0` | ~10 phút |
| `CPUS=1 bash scripts/demo_repair.sh` | Chèn lỗi → fsck -n → fsck -y → boot đọc lại file → từ chối dup-block | `SUMMARY: DEMO REPAIR PASS` | ~1 phút |
| `python3 scripts/recstat_test.py` | Bộ đếm recovery/ireclaim qua syscall `recstat` | `Summary: 10/10 PASS` | ~1 phút |
| `bash scripts/content_check.sh` | Dữ liệu sau recovery là toàn bộ cũ hoặc toàn bộ mới | PASS | vài phút |

\* Đo trên máy 2 nhân, không có KVM.

Không chạy hai QEMU cùng lúc trên cùng `fs.img`. Log và CSV của `make test` ghi vào `results/make-test/` (đã gitignore).

## 4. Demo nhanh bằng tay

```bash
make fs.img && ./fsck/fsck -n fs.img       # fsck: clean
make qemu
$ crashtest 2 1                             # CRASH: point=2, QEMU thoát
make qemu                                   # boot lại: recovering tail ...
$ recstat                                   # replayed = 1
# Ctrl-A X
./fsck/fsck -n fs.img                       # fsck: clean
```

Sửa ảnh hỏng (luôn làm trên bản sao):

```bash
cp fs.img /tmp/bad.img
./fsck/corrupt bitmap-clear /tmp/bad.img
./fsck/fsck -n /tmp/bad.img                 # báo lỗi, exit 1
./fsck/fsck -y /tmp/bad.img                 # sửa
./fsck/fsck -n /tmp/bad.img                 # fsck: clean
```

## 5. Kết quả chính

- Crash stress: 230/230 PASS, 0 panic, fsck -n clean sau mỗi lần reboot.
- Tính nguyên tử dữ liệu sau recovery: 20/20 PASS (6 toàn bộ cũ, 14 toàn bộ mới, 0 trộn).
- `make test`: 30 ca độc lập / 39 lượt PASS.
- Overhead CRC32 khoảng 5,4% (CPUS=1 và 4, trên QEMU).
- usertests PASS; grind 600 s PASS ở CPUS=1 và 4.

## 6. Giới hạn

- Crash được mô phỏng bằng cách tắt QEMU, không đại diện cho mọi lỗi phần cứng (ví dụ ghi block dở dang).
- CRC32 chỉ phát hiện log hỏng, không sửa được.
- fsck -y phục hồi tối đa 3 orphan là file thường `nlink = 1`; không tự sửa block trùng và thư mục hỏng.
- `recstat` không lưu qua lần boot.
- Chưa có group commit và `fsync()`.

## 7. Cấu trúc thư mục

```text
kernel/   log.c, crc32.c, crash.c, bio.c, fs.c, kalloc.c, recstat.h ...
user/     crashtest, recstat, fsusagetest, freepagetest, ireclaimtest, fsleaktest, logstress, contentcheck ...
fsck/     fsck.c (kiểm tra/sửa), corrupt.c (tạo ảnh hỏng) – chạy trên host
scripts/  run_tests.sh, log_recovery_test.sh, crash_loop.sh, demo_repair.sh, content_check.sh, benchmark ...
tests/    crc32_host_test.c
docs/     proposal, test-matrix, báo cáo tuần (bao-cao/), báo cáo cuối và demo (final/)
```

README gốc của MIT xv6 nằm ở file `README`.
