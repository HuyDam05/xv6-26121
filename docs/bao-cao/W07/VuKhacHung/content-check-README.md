# W07 N23B - Kiểm tra tính nguyên tử của dữ liệu sau recovery

## 1. Thông tin

- Sinh viên: Vũ Khắc Hùng
- MSSV: 20233428
- Nhóm: 26121
- Nhiệm vụ: N23B
- Commit cơ sở: dde66a06183ae4a6c7c5b71ded6be5c5f00a7798
- Môi trường: QEMU RISC-V virt, RAM 128 MB
- Cấu hình: CPUS=1 và CPUS=4

## 2. Mục tiêu

Các bài kiểm thử crash stress trước đó xác minh khả năng
khởi động lại, phục hồi log và tính nhất quán của filesystem.

Tuy nhiên, fsck clean chưa đủ để chứng minh nội dung file
không bị ghi dở dang.

N23B kiểm tra trực tiếp tính nguyên tử của dữ liệu sau crash:
file phải chứa toàn bộ dữ liệu cũ hoặc toàn bộ dữ liệu mới,
phù hợp với trạng thái commit của transaction.

## 3. Phương pháp thực hiện

Xây dựng chương trình user/contentcheck.c:

- Tạo file atomic.dat có kích thước 3072 byte.
- Dữ liệu OLD: ba block chứa lần lượt A, B, C.
- Dữ liệu NEW: ba block chứa lần lượt X, Y, Z.
- Ghi và đồng bộ dữ liệu OLD trước khi kích hoạt crash.
- Ghi đè toàn bộ 3072 byte bằng một lần gọi write().
- Sau reboot, đọc lại toàn bộ file và so sánh từng byte.
- Kiểm tra kích thước file và phát hiện dữ liệu trộn lẫn.

Xây dựng scripts/content_check.sh để tự động hóa:

- Sao chép filesystem sạch cho từng lượt.
- Kích hoạt crash theo point và count.
- Khởi động lại QEMU.
- Kiểm tra nội dung OLD hoặc NEW theo kỳ vọng.
- Kiểm tra panic, lỗi CRC và fsck.
- Ghi CSV và log minh chứng.

Không sửa mã kernel chính thức hoặc Makefile.

## 4. Xác định ranh giới commit

Thực hiện trace bwrite trên worktree riêng.

Kết quả trên CPUS=1 và CPUS=4 giống nhau:

| N | Block | Giai đoạn |
|---:|---:|---|
| 1 | 3 | Ghi log |
| 2 | 4 | Ghi log |
| 3 | 5 | Ghi log |
| 4 | 6 | Ghi log |
| 5 | 2 | Ghi commit header |
| 6 | 1299 | Install block dữ liệu |
| 7 | 1300 | Install block dữ liệu |
| 8 | 1301 | Install block dữ liệu |
| 9 | 35 | Install inode |
| 10 | 2 | Xóa log header |

Transaction gồm bốn block: ba block dữ liệu và một block inode.

Vì crash point 4 xảy ra trước khi bwrite ghi block xuống đĩa:

- N=5: commit header chưa được ghi, kỳ vọng OLD.
- N=6: commit header đã được ghi, kỳ vọng NEW.
- N=10: dữ liệu đã install nhưng header chưa xóa,
  recovery replay bốn block.

## 5. Kết quả kiểm thử chính thức

| Point | N | Kỳ vọng | CPUS=1 | CPUS=4 |
|---|---|---|---|---|
| 1 | 1 | OLD | 2/2 PASS | 2/2 PASS |
| 2 | 1 | NEW | 2/2 PASS | 2/2 PASS |
| 3 | 1, 2 | NEW | 2/2 PASS | 2/2 PASS |
| 4 | 5, 6 | OLD, NEW | 2/2 PASS | 2/2 PASS |
| 5 | 1 | NEW | 2/2 PASS | 2/2 PASS |
| Tổng | | | 10/10 PASS | 10/10 PASS |

Tổng kết:

- Tổng số lượt: 20.
- PASS: 20.
- FAIL: 0.
- Dữ liệu OLD: 6 lượt.
- Dữ liệu NEW: 14 lượt.
- Dữ liệu trộn lẫn hoặc hỏng: 0.
- Panic: 0.
- Lỗi CRC bất thường: 0.
- fsck clean: 20/20.
- content_ok=1: 20/20.

## 6. Minh chứng

- user/contentcheck.c: chương trình kiểm thử.
- scripts/content_check.sh: script tự động hóa.
- content-check.csv: kết quả 20 lượt.
- content-check.log: log tổng.
- content-check-summary.txt: kết quả đối chiếu minh chứng.
- content-control.log: kiểm thử đối chứng không crash.
- content-logs/: 60 file crash, reboot và fsck log.
- content-trace/: log thực nghiệm trace.
- content-trace.patch: patch instrumentation.
- content-trace-summary.txt: thứ tự ghi block.

## 7. Cách tái lập

Từ thư mục gốc repository, chạy:

    bash scripts/content_check.sh

Script yêu cầu QEMU, RISC-V GCC, make và công cụ fsck
của dự án.

Nếu đã tồn tại content-check.csv, cần sao lưu minh chứng
cũ trước khi chạy lại.

## 8. Giới hạn

- Chỉ khảo sát workload ghi đè 3072 byte trong một transaction.
- Chưa kiểm tra các lần ghi lớn bị chia thành nhiều transaction.
- Chưa khảo sát nhiều tiến trình đồng thời ghi cùng một file.
- Trace được thực hiện trên kernel thử nghiệm riêng.
- Không cộng 20 lượt N23B vào tập 230 lượt N23A,
  nhằm giữ hai bộ kết quả độc lập.

## 9. Kết luận

Hoàn thành N23B với 20/20 lượt PASS trên cả CPUS=1 và CPUS=4.

Trong phạm vi workload khảo sát, WAL đảm bảo tính nguyên tử
của dữ liệu: nội dung sau recovery khớp hoàn toàn với trạng
thái cũ hoặc trạng thái mới theo ranh giới commit.

Kết quả bổ sung kiểm chứng nội dung dữ liệu cho các kết quả
crash stress và fsck đã đạt được ở N23A.
