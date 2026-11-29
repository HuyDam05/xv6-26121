# W06 – N18: Physical memory leak and orphan reclamation tests

**Thành viên:** Đàm Quang Huy – 20233439

## 1. Implementation

- Bổ sung bộ đếm free_pages trong kernel/kalloc.c.
- Tăng bộ đếm khi kfree() giải phóng page.
- Giảm bộ đếm khi kalloc() cấp phát thành công.
- Bảo vệ bộ đếm bằng kmem.lock.
- Bổ sung system call getfreepages(), syscall số 26.
- Xây dựng chương trình user/freepagetest.c.
- Tự động hóa free page test và ireclaimtest bằng scripts/w06_qemu_test.py.

## 2. Testing

- Build kernel: PASS.
- Free page test CPUS=1: 10/10 vòng PASS.
- Free page baseline CPUS=1: 32533 pages.
- Free page delta CPUS=1: 0.
- Free page test CPUS=4: cập nhật kết quả.
- Usertests CPUS=1/4: cập nhật kết quả.
- Automated free page tests: cập nhật kết quả.
- Automated ireclaim tests: cập nhật kết quả.

## 3. Safety and limitations

Bộ đếm phản ánh số trang vật lý trống tại thời điểm đọc. Phép so sánh trước và sau được thực hiện sau khi các tiến trình con đã được thu hồi bằng wait().

Kiểm thử không phát hiện rò rỉ trong workload đã chạy, nhưng không chứng minh toàn bộ kernel không có memory leak.

Các bài kiểm thử crash sử dụng bản sao riêng của fs.img.

## 4. Evidence

Các file log kiểm thử được lưu tại docs/bao-cao/W06/huy/.
