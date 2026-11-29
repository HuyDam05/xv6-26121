# W06 - N19: Tích hợp kiểm thử và đánh giá hiệu năng fsck

**Dự án:** 26121 - Crash Consistency and fsck

**Thành viên:** Đàm Quang Huy

**MSSV:** 20233439

**Thời gian:** 23/11/2026 - 29/11/2026

## 1. Mục tiêu

- N19A: Đồng bộ test matrix với kết quả kiểm thử thực tế.
- N19B: Tích hợp kiểm thử log recovery trên CPUS=1 và CPUS=4 vào make test.
- N19C: Đánh giá thời gian thực thi fsck theo kích thước filesystem.

## 2. N19A - Test matrix synchronization

Cập nhật docs/test-matrix.md nhằm đồng bộ danh sách test case, mã định danh, lệnh thực thi, trạng thái và kết quả kiểm thử.

Chuẩn hóa tùy chọn sửa lỗi filesystem từ -r thành -y tại các ca phù hợp với chức năng đã triển khai.

Phân biệt số lượng ca kiểm thử độc lập và tổng số lượt thực thi trên các cấu hình CPU khác nhau.

## 3. N19B - Multi-CPU log recovery integration

### 3.1. Implementation

Mở rộng target test trong Makefile để thực thi log_recovery_test.sh trên cả CPUS=1 và CPUS=4.

Bộ kiểm thử bao gồm:

- L00: Recovery bình thường.
- L01: CRC mismatch.
- L02: Invalid log magic.
- L03: Invalid log header n=255.
- L04: Invalid crash_ctl arguments.
- L05: Negative log header n=-1.

### 3.2. Testing results

| Test suite | Passed | Failed |
|---|---:|---:|
| Host filesystem tests | 19 | 0 |
| Log recovery CPUS=1 | 6 | 0 |
| Log recovery CPUS=4 | 6 | 0 |
| Total | 31 | 0 |

Make test exit code: 0.

Kết quả: PASS.

Bộ kiểm thử tích hợp thực hiện thành công 31 lượt kiểm thử, tương ứng với 25 ca kiểm thử độc lập.

## 4. N19C - FSCK performance benchmark

### 4.1. Implementation

Xây dựng scripts/benchmark_fsck.py để tự động tạo ảnh filesystem hợp lệ với các kích thước khác nhau và đo thời gian thực thi fsck -n.

Script sử dụng bản sao tạm thời của mã nguồn mkfs và kernel headers, không thay đổi cấu hình FSSIZE mặc định của dự án.

### 4.2. Experimental methodology

- Kích thước block: 1024 bytes.
- Kích thước filesystem: 2000, 8000 và 32000 block.
- Số lần đo: 5 lần cho mỗi kích thước.
- Tổng số lần đo: 15.
- Công cụ đo: Python time.perf_counter().
- Đơn vị thời gian: millisecond (ms).
- Các ảnh filesystem có nội dung file giống nhau.
- Xác minh filesystem clean trước khi benchmark.
- Thống kê: mean, min, max và standard deviation.

### 4.3. Testing results

| Blocks | Size (MiB) | Runs | Result |
|---:|---:|---:|---|
| 2000 | 1.95 | 5 | PASS |
| 8000 | 7.81 | 5 | PASS |
| 32000 | 31.25 | 5 | PASS |

Total: 15/15 PASS.

Chi tiết thời gian thực thi, giá trị trung bình, giá trị nhỏ nhất, giá trị lớn nhất và độ lệch chuẩn được lưu trong N19C-fsck-summary.csv.

Toàn bộ dữ liệu đo được lưu trong N19C-fsck-raw.csv.

### 4.4. Evaluation and limitations

Benchmark cung cấp số liệu thực nghiệm phục vụ đánh giá khả năng mở rộng của fsck theo kích thước filesystem.

Phương pháp đo sử dụng filesystem sạch, nội dung file cố định và cache đã được làm nóng. Kết quả chưa đại diện cho filesystem bị hỏng, filesystem có nhiều file hoặc các mức sử dụng block khác nhau.

## 5. Source code changes

- Makefile
- scripts/benchmark_fsck.py
- docs/test-matrix.md
- docs/bao-cao/W06/huy/N19-README.md

## 6. Evidence

- N19B-log-cpus4.log
- N19B-make-test.log
- N19C-benchmark.log
- N19C-fsck-raw.csv
- N19C-fsck-summary.csv

## 7. Conclusion

Hoàn thành các mục tiêu kỹ thuật N19A, N19B và N19C ở mức kiểm thử local.

Bộ kiểm thử log recovery đã được mở rộng cho hai cấu hình CPU. Benchmark fsck hoàn thành 15 lần đo trên ba kích thước filesystem, tất cả ảnh đều vượt qua kiểm tra fsck -n.

Kết quả kiểm thử và số liệu benchmark được lưu đầy đủ để phục vụ tái lập thực nghiệm và báo cáo cuối kỳ.

Trạng thái review, CI và merge được xác nhận riêng trên GitHub.
