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
- [PR #58](https://github.com/HuyDam05/xv6-26121/pull/58) đã merge.

## 3. Fsck, repair, ireclaim và recstat (Đức)

### 3.1. Kiểm tra ảnh đĩa bằng `fsck -n`

Công cụ [fsck](../../fsck/fsck.c) chạy trên máy chủ khi xv6 đã dừng. Công cụ đọc superblock để xác định bố cục đĩa, kiểm tra inode, lần theo các địa chỉ trực tiếp và gián tiếp, đánh dấu block đã gặp và đối chiếu với bitmap. Nếu hai inode dùng chung một block, dữ liệu hiện có chưa đủ để xác định chủ sở hữu hợp lệ.

Khi các kiểm tra cấu trúc cho phép, công cụ kiểm tra các mục thư mục, đối chiếu số liên kết với `nlink` và duyệt từ inode gốc để tìm inode không thể truy cập. Hai lần chạy chỉ đọc trong demo lần lượt cho thấy lỗi liên kết và lỗi bitmap. SHA-256 của ảnh không đổi sau mỗi lần kiểm tra.

### 3.2. Sửa ngoại tuyến và phục hồi tệp

[Trình bao sửa ảnh](../../scripts/fsck-safe-repair.py) sao chép ảnh đầu vào sang tệp tạm trên cùng hệ thống tệp, chạy `fsck -y` rồi `fsck -n`. Trước khi thay ảnh bằng `os.replace`, trình bao kiểm tra lại inode, kích thước và thời điểm sửa đổi của ảnh đầu vào. Nếu phát hiện lỗi, quá trình dừng và giữ nguyên ảnh đầu vào. Phải dừng QEMU trước khi sửa.

| Trạng thái | Cách xử lý |
|---|---|
| Bitmap hoặc số liên kết sai, có đủ căn cứ | Sửa bit hoặc giá trị `nlink` rồi kiểm tra lại. |
| Tệp thường mất đường dẫn, `nlink=1`, ánh xạ block hợp lệ và còn chỗ | Tạo lại tên `/lost+found/file<inum>` cho tối đa ba tệp. Không cấp thêm block cho thư mục này. |
| Inode đã cấp phát có `nlink=0` sau crash | Để kernel thu hồi qua `ireclaim` khi khởi động. |
| Block trùng hoặc cấu trúc thư mục không an toàn | Báo lỗi và từ chối sửa khi không thể xác định cách khôi phục an toàn. |

Trong [demo W07](../bao-cao/W07/VuTienDuc/demo-repair.log), công cụ sửa hai bit bitmap, một giá trị `nlink` và nối lại hai tệp. Sau khi khởi động, `wc` đọc được 2.441 và 36.976 byte. Phép thử xác minh khả năng đọc và kích thước. Việc so khớp toàn bộ nội dung tệp chưa được kiểm thử. Với lỗi dùng chung block, ảnh bị từ chối sửa có SHA-256 không đổi.

### 3.3. Kiểm chứng `ireclaim` và đo bằng `recstat`

Một tệp đã xóa tên vẫn có thể được tiến trình đang mở sử dụng. Nếu hệ thống sập trước lần đóng cuối, inode và các block có thể vẫn bị chiếm. Bài thử dừng QEMU khi tám tệp đang ở trạng thái này, khởi động lại rồi so sánh số inode và block rảnh với mốc ban đầu.

Syscall 27 trả về sáu bộ đếm trong [recstat.h](../../kernel/recstat.h). Kernel sao chép số liệu khi giữ spinlock riêng, nhả khóa rồi mới gọi `copyout`. Các bộ đếm được đặt lại sau mỗi lần khởi động.

| Tình huống | Giá trị cần quan sát |
|---|---|
| Khởi động sạch | Cả sáu bộ đếm bằng 0. |
| Phát lại giao dịch đã commit | `replayed=1`, `installed_blocks` bằng số block trong log. |
| Magic sai hoặc CRC sai | Tương ứng `bad_magic=1` hoặc `bad_crc=1`, không phát lại. |
| Thu hồi tám tệp đã xóa tên | `reclaimed_inodes=8`, `reclaimed_blocks=16`. |

### 3.4. Kết quả và minh chứng

| Thử nghiệm | Kết quả đã ghi nhận | Nguồn |
|---|---|---|
| W06, thu hồi sau crash | 20/20 lượt đạt, tổng cộng 160 inode và 320 block dữ liệu | [PR #47](https://github.com/HuyDam05/xv6-26121/pull/47) |
| W07, `recstat` | 5 ca × 2 cấu hình CPU, 10/10 đạt | [Log](../bao-cao/W07/VuTienDuc/recstat-test.log) · [PR #56](https://github.com/HuyDam05/xv6-26121/pull/56) |
| W07, demo sửa ảnh | Đạt với 1 và 4 CPU, ảnh gốc được giữ nguyên | [Kết quả](../bao-cao/W07/VuTienDuc/N24C-README.md) · [PR #61](https://github.com/HuyDam05/xv6-26121/pull/61) |
| W07, hồi quy trên `27a3684` | `usertests -q` đạt ở cả hai cấu hình. `grind` chạy 601,0 giây với 1 CPU và 602,8 giây với 4 CPU. Sau đó `fsck` báo sạch. | [Log và SHA](../bao-cao/W07/VuTienDuc/final-regression.md) · [PR #65](https://github.com/HuyDam05/xv6-26121/pull/65) |

Các số liệu trên thuộc W06–W07. Khi chốt báo cáo, ghi riêng SHA và thời lượng đo trên bản cuối cùng từ log mới.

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
