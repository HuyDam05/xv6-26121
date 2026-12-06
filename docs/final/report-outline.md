# Dàn ý báo cáo cuối kỳ - Nhóm 26121

## Đề tài: Crash Consistency and fsck trên xv6-riscv

Mục tiêu độ dài: 15-20 trang.

## 1. Giới thiệu và kiến trúc hệ thống (Huy)

- Bài toán crash consistency.
- Kiến trúc filesystem xv6.
- Các thành phần được triển khai.
- Phạm vi và mục tiêu dự án.

## 2. WAL, CRC32 và crash injection (Hùng)

### 2.1. Write-Ahead Logging

- Cơ chế begin_op, end_op và commit.
- Ghi log block, commit header, install và clear header.
- Cơ chế replay khi khởi động lại.

### 2.2. Kiểm tra tính toàn vẹn bằng CRC32

- Tính CRC32 cho transaction trong log.
- Kiểm tra magic, header và CRC khi recovery.
- Từ chối replay khi log không hợp lệ.

Kết quả W06:
- 120/120 lượt ca kiểm thử log suite PASS.
- Overhead CRC32 CPUS=1: 5.44%.
- Overhead CRC32 CPUS=4: 5.42%.
- PR minh chứng: #46, #51, #54.

### 2.3. Crash injection

- Point 1: trước commit header.
- Point 2: sau commit header.
- Point 3: trong quá trình install.
- Point 4: trước lần bwrite thứ N.
- Point 5: sau install, trước clear header.

### 2.4. Crash stress

| Tuần | Số lượt | PASS |
|---|---:|---:|
| W04 | 10 | 10 |
| W05 | 20 | 20 |
| W06 | 100 | 100 |
| W07 | 100 | 100 |
| Tổng | 230 | 230 |

- W07: 50 lượt CPUS=1 và 50 lượt CPUS=4.
- NMAX=12, có 51 lượt N > 6.
- 560 file log minh chứng.
- PR #57 đã merge.

### 2.5. Phân tích crash point 4

Với workload crashtest đã khảo sát:

- N=1-4: transaction đầu chưa commit.
- N=5-8: transaction đầu được replay.
- N=9-12: transaction thứ hai chưa commit.
- 20/20 lượt thực nghiệm phù hợp với phân tích.

### 2.6. Kiểm tra tính nguyên tử của dữ liệu

Workload ghi đè 3072 byte trong một transaction.

- 20/20 PASS.
- OLD: 6 lượt.
- NEW: 14 lượt.
- Dữ liệu trộn lẫn: 0.
- Point 4, N=5: OLD.
- Point 4, N=6: NEW.
- PR #58: chờ review và merge.

## 3. Fsck, repair, ireclaim và recstat (Đức)

- Kiểm tra tính nhất quán filesystem.
- Cơ chế repair.
- Thu hồi inode mồ côi.
- Thống kê recovery.
- Kiểm thử và giới hạn.

Đức bổ sung kết quả và minh chứng cuối cùng.

## 4. Test suite và benchmark (Huy)

- Make test và CI.
- Kiểm tra leak RAM, block và inode.
- Benchmark fsck.
- Group commit nếu hoàn thành và được merge.

Huy bổ sung kết quả và minh chứng cuối cùng.

## 5. Giới hạn và hướng phát triển (Cả nhóm)

Phần WAL và CRC32:

- Crash được mô phỏng trên QEMU.
- Không đại diện cho mọi lỗi phần cứng lưu trữ.
- CRC32 phát hiện lỗi, không sửa dữ liệu hỏng.
- Kiểm tra atomicity giới hạn ở workload 3072 byte.
- Ngưỡng replay phụ thuộc kích thước transaction.
- Kết quả fsck lịch sử được lưu trong CSV.

## 6. Kết luận và bảng đóng góp (Cả nhóm)

- Tổng hợp kết quả theo thành viên.
- Danh sách PR và commit.
- Tính năng hoàn thành trước code freeze.
- Công việc còn tồn tại.
