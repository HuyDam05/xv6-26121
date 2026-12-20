# Test matrix - Đề tài 26121 (Crash consistency và fsck)

Cập nhật: 06/12/2026 (W07, N25). Bảng chính đã đồng bộ với tên ca trong
`scripts/run_tests.sh`, `scripts/log_recovery_test.sh` và `scripts/w06_qemu_test.py`.
Các mục W04–W06 bên dưới giữ nguyên làm lịch sử.

Quy ước:
- **Ca độc lập** = một ID trong bảng. **Lượt chạy** = một lần thực thi (một ca có thể chạy ở CPUS=1 và CPUS=4).
- Cột "Trong make test": Có = chạy tự động mỗi lần `make test` / CI.
- Tùy chọn sửa của fsck là `-y` (bản sơ bộ ghi nhầm là `-r`).
- Điểm crash: (1) Sau write_log, trước write_head. (2) Sau write_head (commit point).
  (3) Giữa install_trans. (4) Khi ghi block trong bwrite. (5) Sau install_trans, trước khi xóa log header.

| ID | Nhóm | Kịch bản | Kết quả mong đợi | Cách chạy | Trong make test | Trạng thái | Minh chứng |
|---|---|---|---|---|---|---|---|
| P01 | Crash point | Crash tại điểm (1) | Không redo, fsck clean | crash_loop.sh | Không | PASS | W06/VuKhacHung/crash-cpus1/4.csv |
| P02 | Crash point | Crash tại điểm (2) | Redo đủ, fsck clean | crash_loop.sh | Không | PASS | như P01 |
| P03 | Crash point | Crash tại điểm (3) | Redo lại từ đầu, fsck clean | crash_loop.sh | Không | PASS | như P01 |
| P04 | Crash point | Crash tại điểm (4) | Redo không làm hỏng dữ liệu, fsck clean | crash_loop.sh | Không | PASS | W06/VuKhacHung/point4-analysis.md |
| P05 | Crash point | Crash tại điểm (5) | Bitmap/inode nhất quán | crash_loop.sh | Không | PASS | như P01 |
| L00 | Log | Ảnh crash nguyên vẹn (đối chứng) | Phải replay | log_recovery_test.sh | Có (CPUS=1, 4) | PASS | W07/huy/N25-make-test.log |
| L01 | Log/CRC | log-flip: sai 1 byte log block | CRC lệch, bỏ transaction | log_recovery_test.sh | Có (CPUS=1, 4) | PASS | như L00 |
| L02 | Log/CRC | log-magic: header sai magic | Từ chối header, cảnh báo | log_recovery_test.sh | Có (CPUS=1, 4) | PASS | như L00 |
| L03 | Log/CRC | log-n: n ngoài khoảng (255) | Từ chối, không panic | log_recovery_test.sh | Có (CPUS=1, 4) | PASS | như L00 |
| L04 | Crash-injection | crash_ctl tham số sai | Báo lỗi, không crash | log_recovery_test.sh | Có (CPUS=1, 4) | PASS | như L00 |
| L05 | Log/CRC | log-n-neg: n = -1 | Từ chối, không panic | log_recovery_test.sh | Có (CPUS=1, 4) | PASS | như L00 |
| L06 | Log/CRC | Header ghi dở (cắt nửa) | CRC lệch, bỏ transaction | – | Không | Planned | – |
| U01 | CRC32 | crc32("123456789"), nối tiếp 4+5 byte, chuỗi rỗng | 0xCBF43926, 0xCBF43926, 0 | tests/crc32_host_test.c | Có | PASS | như L00 |
| C01 | Crash-injection | Công tắc tắt (CRASH_NONE) | Kernel chạy bình thường | usertests | Không (bước CI riêng) | PASS | CI |
| C03 | Crash-injection | Crash sau đúng N lần ghi block | Dừng đúng N | crash_loop.sh | Không | PASS | W06/VuKhacHung |
| F01 | fsck | Ảnh gốc | fsck -n clean | run_tests.sh | Có | PASS | như L00 |
| F02a | fsck | Superblock sai magic | Báo lỗi | run_tests.sh | Có | PASS | như L00 |
| F02b | fsck | Superblock sai size | Báo lỗi | run_tests.sh | Có | PASS | như L00 |
| F03 | fsck | bitmap-clear | Phát hiện | run_tests.sh | Có | PASS | như L00 |
| F04 | fsck | bitmap-set | Phát hiện | run_tests.sh | Có | PASS | như L00 |
| F05 | fsck | nlink-bump | Phát hiện | run_tests.sh | Có | PASS | như L00 |
| F06 | fsck | dup-block | Phát hiện | run_tests.sh | Có | PASS | như L00 |
| F07 | fsck | dirent-drop (orphan) | Phát hiện | run_tests.sh | Có | PASS | như L00 |
| F08 | fsck | Thư mục thiếu "." | Phát hiện | run_tests.sh (qua Y06) | Có | PASS | như L00 |
| F09 | fsck | Dirent trỏ inode rỗng/ngoài phạm vi | Phát hiện, -y xóa dirent | – | Không | Planned | – |
| F10 | fsck | addrs trỏ ngoài vùng data | Phát hiện | – | Không | Planned | – |
| F11 | fsck | Thư mục tạo vòng lặp | Không treo | – | Không | Planned | – |
| F12 | fsck | fsck -n không ghi ảnh | Checksum không đổi | run_tests.sh | Có | PASS | như L00 |
| F13a | fsck | Thiếu tham số | Exit khác 0 | run_tests.sh | Có | PASS | như L00 |
| F13b | fsck | Option sai | Exit khác 0 | run_tests.sh | Có | PASS | như L00 |
| F13c | fsck | File ảnh không tồn tại | Exit khác 0 | run_tests.sh | Có | PASS | như L00 |
| F14 | ireclaim | File unlink còn mở lúc crash | Kernel thu hồi, fsck clean | w06_qemu_test.py ireclaim (N18C) | Có (CPUS=1, 4) | PASS | như L00 |
| Y01 | Repair | Sửa bitmap-clear (-y) | Sửa và verify clean | run_tests.sh | Có | PASS | như L00 |
| Y02 | Repair | Sửa bitmap-set (-y) | Sửa và verify clean | run_tests.sh | Có | PASS | như L00 |
| Y03 | Repair | Sửa nlink (-y) | Sửa và verify clean | run_tests.sh | Có | PASS | như L00 |
| Y04 | Repair | Orphan vào /lost+found | Sửa và verify clean | run_tests.sh | Có | PASS | như L00 |
| Y05 | Repair | dup-block | Từ chối sửa an toàn | run_tests.sh | Có | PASS | như L00 |
| Y06 | Repair | dir-dot | Từ chối sửa an toàn | run_tests.sh | Có | PASS | như L00 |
| Y07 | Repair | -y lần hai | Không sửa thêm (idempotent) | run_tests.sh | Có | PASS | như L00 |
| Y08 | Repair | 2–3 orphan; 6 ca từ chối giữ SHA-256 | Như N20B | thủ công (Đức) | Không | PASS (W06) | W06/VuTienDuc |
| Y09 | Repair | Demo repair tự động: chèn lỗi bitmap, nlink, 2 orphan → fsck -n → fsck -y → boot đọc lại file; dup-block bị từ chối; SHA-256 ảnh gốc giữ nguyên | SUMMARY: DEMO REPAIR PASS | demo_repair.sh (CPUS=1) | Có | PASS | log make test |
| M01 | mkfs | Ảnh mới có /lost+found | fsck clean | gián tiếp qua F01, Y04 | Có | PASS | như L00 |
| T01 | Stress | crash_loop 10 lượt | Có seed/điểm trong CSV | crash_loop.sh | Không | PASS | W04/huy |
| T02 | Stress | 200+ lượt crash | Tất cả fsck clean | crash_loop.sh | Không | PASS (230/230 tích lũy W04–W07; W07: NMAX=12) | W07/VuKhacHung/crash-total-summary.txt |
| T03 | Stress | Chạy lại cùng seed | Cùng kết quả | crash_loop.sh | Không | Chưa xác minh | – |
| T04 | Stress | CPUS=1 và 4 | Đều PASS | crash_loop.sh | Không | PASS | W06/VuKhacHung |
| T05 | Stress | stressfs ghi đồng thời rồi crash | fsck clean | – | Không | Planned | – |
| R01 | Rò rỉ | Free block/inode trước = sau | Delta = 0 | fsusage_leak_test.sh (N15) | Có (CPUS=1, 4) | PASS | như L00 |
| R02 | Hồi quy | usertests | ALL TESTS PASSED | test-xv6.py usertests | Không (bước CI riêng) | PASS | CI |
| R03 | Hồi quy | grind | Không panic | grind | Không | PASS (600 s, CPUS=1 và 4) | W07/VuTienDuc/grind-cpus1/4.log, regression-summary.log |
| R04 | Rò rỉ RAM | Free page trước = sau | Delta = 0 | w06_qemu_test.py freepages (N18B) | Có (CPUS=1, 4) | PASS | như L00 |
| B01 | Đo đạc | Overhead CRC32 (≥5 lần/biến thể) | Mean, độ lệch | crcbench (Hùng) | Không | PASS (5,44% / 5,42%) | W06/VuKhacHung |
| B02 | Đo đạc | fsck -n theo kích thước ảnh | Mean/min/max/std | benchmark_fsck.py | Không | PASS (W06) | W06/huy/N19C-*.csv |
| B03 | Đo đạc | fsck -n theo số file và trên ảnh hỏng | Mean/min/max/std | benchmark_fsck_w07.py | Không | PASS (W07) | W07/huy/N25-fsck-bench-*.csv |

**Tổng `make test` (final):** 30 ca độc lập (U01 + 19 ca fsck/repair + L00–L05 + R01 + R04 + F14 + Y09),
39 lượt chạy (1 + 19 + 6×2 + 2 + 2 + 2 + 1).
## W04 – Kết quả kiểm thử N10 (Đàm Quang Huy)

### Automated filesystem tests

Lệnh: make test

Kết quả: 15 passed, 0 failed.

- F01: Clean image – PASS
- F02a: Bad superblock magic – PASS
- F02b: Bad superblock size – PASS
- F03: Bitmap clear detection – PASS
- F04: Bitmap set detection – PASS
- F05: Nlink mismatch detection – PASS
- F06: Duplicate block detection – PASS
- F07: Dirent drop detection – PASS
- F12: Read-only image unchanged – PASS
- F13a: Missing arguments – PASS
- F13b: Invalid option – PASS
- F13c: Missing image – PASS
- Y01: Bitmap clear repair – PASS
- Y02: Bitmap set repair – PASS
- Y03: Nlink repair – PASS

### Crash-loop tests

- CPUS=1, seeds 211–220: 10/10 PASS.
- CPUS=4, seeds 311–320: 10/10 PASS.
- CPUS=1, NMAX=6, seeds 411–420: 10/10 PASS.
- CPUS=4, NMAX=6, seeds 511–520: 10/10 PASS.
- POINT=3, COUNT=4: 1/1 PASS.

Tổng: 40/40 lượt crash-loop PASS và
1 lượt thử riêng POINT=3, COUNT=4 PASS.

Mỗi lượt kiểm tra crash, reboot và fsck -n clean.

### Evidence

- docs/bao-cao/W04/huy/n10-make-test.log
- docs/bao-cao/W04/huy/crash_runs_w04_nwide_cpus1.csv
- docs/bao-cao/W04/huy/crash_runs_w04_nwide_cpus4.csv

### Limitations

- Chưa đạt 200+ lượt crash stress.
- Chưa bao phủ mọi tổ hợp point và N.
- Chưa hoàn thành toàn bộ test log corruption.
- CI cần được xác nhận sau khi push.

## W05 – Kết quả kiểm thử N14 (Đàm Quang Huy)

Ngày kiểm thử: 22/11/2026.

### 1. Automated test integration

Lệnh: `make test`

Kết quả: 25 passed, 0 failed; exit code 0.

- Filesystem tests: 19/19 PASS.
- Log recovery tests: 6/6 PASS (CPUS=1).

### 2. Các ca kiểm thử bổ sung trong W05

| ID | Nội dung | Kết quả |
|---|---|---|
| Y04 | Phục hồi orphan vào /lost+found | PASS |
| Y05 | Từ chối sửa duplicate block | PASS |
| Y06 | Từ chối sửa thư mục thiếu entry "." | PASS |
| Y07 | Kiểm tra fsck -y idempotent | PASS |

### 3. Log recovery integration

- L00: Normal recovery – PASS.
- L01: CRC mismatch – PASS.
- L02: Invalid magic – PASS.
- L03: Invalid log n – PASS.
- L04: Invalid crash_ctl arguments – PASS.
- L05: Negative log n – PASS.

### 4. Evidence

- docs/bao-cao/W05/huy/n14-make-test.log

### 5. Limitations

- Log recovery mới được chạy trong make test với CPUS=1.
- Chưa xác nhận CI trên PR W05.
- Chưa hoàn thành toàn bộ test matrix và stress 200+ lần.

## W05 – N15: Filesystem resource leak test

Phụ trách: Đàm Quang Huy

### Test results

| CPUS | Rounds | Delta blocks | Delta inodes | Result |
|---|---:|---:|---:|---|
| 1 | 20 | 0 | 0 | PASS |
| 4 | 20 | 0 | 0 | PASS |

Workload: create, write, hard link, directory,
unlink and resource reclamation.

### Evidence

- docs/bao-cao/W05/huy/n15-cpus1.log
- docs/bao-cao/W05/huy/n15-cpus4.log

### Limitations

Kiểm thử workload tuần tự, chưa chứng minh
không rò rỉ trong mọi trường hợp crash
hoặc ghi đồng thời.

## W06 - N19: Test integration and fsck benchmark

Owner: Dam Quang Huy - 20233439
Date: 29/11/2026

### 1. Log recovery integration

- CPUS=1: 6/6 PASS.
- CPUS=4: 6/6 PASS.
- Host filesystem tests: 19/19 PASS.
- Integrated make test: 31/31 PASS.
- Total distinct test cases: 25.
- Failed tests: 0.
- Exit code: 0.

The log recovery suite is now integrated into make test for both CPUS=1 and CPUS=4.

### 2. FSCK benchmark

- Image sizes: 2000, 8000 and 32000 blocks.
- Five measured runs per image size.
- Total benchmark runs: 15/15 PASS.
- All filesystem images passed fsck -n.
- Metrics: mean, minimum, maximum and standard deviation.
- Raw measurements and summary statistics are available in CSV files.

### 3. Evidence

- docs/bao-cao/W06/huy/N19B-log-cpus4.log
- docs/bao-cao/W06/huy/N19B-make-test.log
- docs/bao-cao/W06/huy/N19C-benchmark.log
- docs/bao-cao/W06/huy/N19C-fsck-raw.csv
- docs/bao-cao/W06/huy/N19C-fsck-summary.csv

### 4. Limitations

The benchmark uses clean filesystem images with identical file contents and warm cache. It measures the effect of filesystem size on fsck execution time, not the effect of file count or disk utilization.

The 31 successful test executions represent 25 distinct test cases.

### 5. Status

- N19A - Test matrix synchronization: DONE.
- N19B - Multi-CPU log recovery integration: PASS.
- N19C - FSCK performance benchmark: PASS.

## W07 - N25: Gom toàn bộ test vào make test và mở rộng benchmark fsck

Owner: Đàm Quang Huy - 20233439
Date: 06/12/2026

### 1. make test

- Thêm vào make test: U01 (crc32 host test), R01 (fsusage leak, CPUS=1/4),
  R04 (free page, CPUS=1/4), F14 (ireclaim crash/reboot, CPUS=1/4).
- Bỏ các bước chạy riêng tương ứng trong .github/workflows/test.yml (không chạy trùng).
- Log của các test QEMU ghi vào EVIDENCE_DIR (mặc định results/make-test, đã gitignore).
- Kết quả: 29 ca độc lập / 38 lượt chạy PASS (U01: 1; fsck/repair: 19; L00–L05: 12; R01: 2; R04: 2; F14: 2), 0 FAIL, exit code 0. Thời gian chạy 3m17s trên HP (Ryzen 5 5500U), Ubuntu.

### 2. Benchmark fsck mở rộng (B03)

- Ảnh hợp lệ với 1, 50, 150 file (4 KiB/file) và 6 ảnh hỏng (bitmap-clear, bitmap-set,
  nlink-bump, dirent-drop, dup-block, dir-dot); 5 lần đo mỗi cấu hình.
- Kết quả (mean ± stddev, ms, 5 lần/cấu hình):

| Loại | Cấu hình | Mean | Min | Max | Stddev |
|---|---|---:|---:|---:|---:|
| Hợp lệ | 1 file | 2,430 | 1,941 | 2,903 | 0,390 |
| Hợp lệ | 50 file | 2,579 | 2,163 | 2,985 | 0,294 |
| Hợp lệ | 150 file | 3,046 | 2,627 | 3,510 | 0,346 |
| Hỏng | bitmap-clear | 1,598 | 1,290 | 1,965 | 0,273 |
| Hỏng | bitmap-set | 1,547 | 1,306 | 1,625 | 0,136 |
| Hỏng | nlink-bump | 2,429 | 2,106 | 2,692 | 0,233 |
| Hỏng | dirent-drop | 2,714 | 1,761 | 3,150 | 0,566 |
| Hỏng | dup-block | 1,298 | 0,919 | 1,886 | 0,453 |
| Hỏng | dir-dot | 2,728 | 1,743 | 2,988 | 0,551 |

- Nhận xét: trên ảnh hợp lệ, thời gian tăng theo số file (2,43 → 3,05 ms, +25% khi từ 1 lên 150 file),
  vì fsck phải duyệt thêm inode và dirent. Trên ảnh hỏng, mean nằm trong khoảng 1,30–2,73 ms; dup-block nhanh nhất.
  Ảnh hỏng được tạo từ fs.img của dự án, khác nội dung với các ảnh hợp lệ tự tạo,
  nên chỉ so sánh trong cùng nhóm, không so trực tiếp hợp lệ với hỏng.
  Stddev 0,14–0,57 ms, tương đương 5–21% mean, do đo trên host ở mức mili-giây.

### 3. Evidence

- docs/bao-cao/W07/huy/N25-make-test.log
- docs/bao-cao/W07/huy/N25-benchmark.log
- docs/bao-cao/W07/huy/N25-fsck-bench-raw.csv
- docs/bao-cao/W07/huy/N25-fsck-bench-summary.csv

### 4. Limitations

- make test có 29 ca độc lập, chưa đạt mục tiêu 30.
- usertests và crash_loop 200 lượt vẫn chạy riêng vì thời gian dài.
- Benchmark đo trên host, warm cache; mỗi ảnh hỏng chỉ có một lỗi; độ lệch lớn ở mức mili-giây.
