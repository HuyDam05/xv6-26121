# Báo cáo cá nhân W07 - Vũ Khắc Hùng

## 1. Thông tin

- Sinh viên: Vũ Khắc Hùng
- MSSV: 20233428
- Nhóm: 26121
- Đề tài: Crash Consistency and fsck trên xv6-riscv
- Thời gian: 30/11 - 06/12/2026
- Nhiệm vụ: N23A, N23B, N23C và N27.

## 2. Tổng kết nhiệm vụ

| ID | Nội dung | Kết quả |
|---|---|---|
| N23A | Crash stress mở rộng NMAX=12 | 230/230 PASS, PR #57 merged |
| N23B | Kiểm tra tính nguyên tử dữ liệu | 20/20 PASS, PR #58 đang review |
| N23C | Review PR và chuẩn bị demo | Review #55, #56; hai demo PASS |
| N27 | Khung báo cáo và kịch bản demo | Hoàn thành phần cá nhân |

## 3. N23A - Crash stress

Cải tiến scripts/crash_loop.sh để hỗ trợ đường dẫn
WORK và CSV riêng, lưu log fsck và kiểm tra panic,
CRC bất thường.

Mở rộng phạm vi kiểm thử từ NMAX=6 lên NMAX=12.

| Tuần | Số lượt | PASS | FAIL |
|---|---:|---:|---:|
| W04 | 10 | 10 | 0 |
| W05 | 20 | 20 | 0 |
| W06 | 100 | 100 | 0 |
| W07 | 100 | 100 | 0 |
| Tổng | 230 | 230 | 0 |

W07 chạy 60 lượt theo yêu cầu và 40 lượt bổ sung
để đảm bảo đủ minh chứng gốc.

- CPUS=1: 50/50 PASS.
- CPUS=4: 50/50 PASS.
- N > 6: 51 lượt.
- NMAX: 12.
- Panic: 0.
- CRC bất thường: 0.
- 560 file log minh chứng.
- crash-total.csv: 230 lượt đã xác minh.

Phân tích point 4 với workload crashtest:

- N=1-4: transaction đầu chưa commit.
- N=5-8: transaction đầu được replay.
- N=9-12: transaction thứ hai chưa commit.
- 20/20 lượt point 4 phù hợp với phân tích.
- Trace giống nhau trên CPUS=1 và CPUS=4.

PR: #57.
Commit thực hiện: e6be1ee.
Commit cơ sở: f9b1c7e.

## 4. N23B - Kiểm tra tính nguyên tử dữ liệu

Xây dựng user/contentcheck.c và scripts/content_check.sh.

Workload ghi đè 3072 byte trong một transaction.
Sau recovery, kiểm tra toàn bộ nội dung và kích thước file.

| Chỉ tiêu | Kết quả |
|---|---:|
| Tổng lượt | 20 |
| PASS | 20 |
| FAIL | 0 |
| OLD | 6 |
| NEW | 14 |
| Dữ liệu trộn lẫn | 0 |
| Panic | 0 |
| CRC bất thường | 0 |
| Fsck clean | 20/20 |
| Content OK | 20/20 |

Transaction gồm 3 block dữ liệu và 1 block inode.
Crash point 4 tại N=5 cho OLD, tại N=6 cho NEW.

PR: #58.
Commit thực hiện: af2b5b6.
Commit cơ sở: dde66a0.

## 5. N23C - Review và demo

Đã Approve:

- PR #55 của Huy: tích hợp make test.
- PR #56 của Đức: recovery statistics và recstat.

Nhận xét kỹ thuật được lưu trong review-notes.md.

Hai kịch bản demo đã chạy thử thành công:

| Chỉ tiêu | Log hợp lệ | Log-flip |
|---|---:|---:|
| replayed | 1 | 0 |
| installed_blocks | 3 | 0 |
| bad_crc | 0 | 1 |
| Fsck | Clean | Clean |

Demo thực hiện trên commit dde66a0, CPUS=1.

Chưa review group commit N25C vì chưa có PR.

## 6. N27 - Báo cáo cuối kỳ

Đóng góp phần WAL, CRC32, crash injection,
crash stress và atomicity vào docs/final/report-outline.md.

Chuẩn bị phần demo 5 phút tại docs/final/demo.md.

Các số liệu sử dụng:

- 230/230 lượt crash stress PASS.
- 120/120 lượt log suite PASS từ W06.
- 20/20 lượt kiểm tra nội dung PASS.
- CRC32 overhead: 5.44% tại CPUS=1.
- CRC32 overhead: 5.42% tại CPUS=4.

## 7. Đối chiếu công việc W06 và W07

| Công việc còn lại W06 | Kết quả W07 |
|---|---|
| Mở rộng NMAX | Đã mở rộng đến 12 |
| Tăng tổng số crash | Đạt 230 lượt có minh chứng |
| Kiểm tra nội dung file | 20/20 PASS |
| Phân tích point 4 khi N lớn | Đã trace hai transaction |
| Chuẩn bị demo recovery | Đã chạy thử thành công |
| Kiểm tra CRC khi log hỏng | Demo log-flip PASS |

## 8. Giới hạn

- Crash được mô phỏng trên QEMU.
- Fsck của 130 lượt lịch sử được xác minh từ CSV.
- Không tính 40 lượt lịch sử của Huy còn thiếu minh chứng tương ứng.
- Không cộng smoke test, trace và content check vào 230 lượt.
- Atomicity chỉ được kiểm chứng cho workload 3072 byte.
- CRC32 phát hiện lỗi, không sửa dữ liệu bị hỏng.
- Ngưỡng commit phụ thuộc số block trong transaction.

## 9. Công việc W08

- Theo dõi review và CI của PR #58.
- Hoàn thiện báo cáo và slide cuối kỳ.
- Phối hợp chạy thử demo toàn nhóm.
- Không bổ sung tính năng mới sau code freeze.
- Chỉ sửa lỗi, bổ sung đo lường và tài liệu.

## 10. Kết luận

Hoàn thành các thực nghiệm cá nhân W07.
Kết quả kiểm thử cho thấy WAL và CRC32 hoạt động
đúng kỳ vọng trong phạm vi các workload khảo sát.

Phần demo cá nhân đã chạy thử thành công.
Nghiệm thu toàn nhóm cần tiếp tục phối hợp trong W08.
