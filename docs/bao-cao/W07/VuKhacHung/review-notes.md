# W07 N23C - Nhận xét code review

Người review: Vũ Khắc Hùng.

## PR #55 - Huy

URL: https://github.com/HuyDam05/xv6-26121/pull/55

Trạng thái: Approved, merged.

Nội dung kiểm tra:

- CRC32 host test được đưa vào make test.
- Tích hợp kiểm tra leak block/inode.
- Tích hợp freepages và ireclaim trên CPUS=1/4.
- Giảm trùng lặp giữa CI và make test.
- Hỗ trợ tùy chỉnh thư mục minh chứng.

Kết quả đối chiếu log N25-make-test.log: exit=0.

Góp ý sau merge:

- Nên bổ sung crash smoke test ngắn với workspace riêng.
- Có thể tích hợp recstat_test.py vào test suite.
- Benchmark fsck nên kiểm tra thêm return code để
  phân biệt ảnh hỏng và lỗi thực thi công cụ.

## PR #56 - Đức

URL: https://github.com/HuyDam05/xv6-26121/pull/56

Trạng thái: Approved, merged.

Nội dung kiểm tra:

- Spinlock bảo vệ recovery statistics.
- Bộ đếm replay và installed_blocks.
- Bộ đếm bad_magic và bad_crc.
- Thống kê inode và block được thu hồi.
- Syscall recstat trả về snapshot qua copyout.
- Không thay đổi thứ tự commit của WAL.

Kết quả đối chiếu recstat-test.log: 10/10 PASS.

Kiểm chứng bổ sung bằng demo N23C:

- Log hợp lệ: replayed=1, installed_blocks=3.
- Log-flip: replayed=0, bad_crc=1.
- Cả hai trường hợp fsck clean.

## N25C - Group commit

Chưa có PR tại thời điểm kiểm tra.
Sẽ review khi thành viên phụ trách mở PR.

## Giới hạn review

Đã đối chiếu mã nguồn, diff và log trên GitHub.
Không tuyên bố đã chạy lại toàn bộ test suite của
hai thành viên.
