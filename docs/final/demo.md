# Kịch bản demo cuối kỳ - Nhóm 26121

Tổng thời gian: 20 phút, bao gồm Q&A.

| Nội dung | Phụ trách | Thời gian |
|---|---|---:|
| Giới thiệu và kiến trúc | Huy | 2 phút |
| WAL recovery và CRC32 | Hùng | 5 phút |
| Fsck repair, ireclaim và recstat | Đức | 5 phút |
| Test suite và benchmark | Huy | 3 phút |
| Q&A | Cả nhóm | 5 phút |

## Phần demo của Hùng

Commit đã chạy thử: e58365a14128.
Cấu hình QEMU RISC-V, 1 CPU, 128 MiB. [Nhật ký hai kịch bản](../bao-cao/final/VuKhacHung/demo-e58365a14128/wal-crc.txt).

### Phút 1–2 · Phát lại WAL hợp lệ

Tại thư mục gốc, đóng QEMU đang dùng ảnh. Chạy trong cùng một terminal. Chỉ tiếp tục sau khi `fsck` báo sạch. Hàm `boot_hung` dùng một ảnh riêng cho mỗi lần boot.

```bash
make kernel/kernel fs.img fsck/fsck fsck/corrupt
./fsck/fsck -n fs.img
D=$(mktemp -d)
boot_hung() {
  qemu-system-riscv64 -machine virt -bios none -kernel kernel/kernel \
    -m 128M -smp 1 -nographic -global virtio-mmio.force-legacy=false \
    -drive "file=$1,if=none,format=raw,id=x0" \
    -device virtio-blk-device,drive=x0,bus=virtio-mmio-bus.0
}
cp fs.img "$D/crashed.img"
boot_hung "$D/crashed.img"
```

Trong xv6 chạy `crashtest 2 1`. Khi thấy `CRASH: point=2` và QEMU thoát, header đã được ghi nhưng các block đích chưa được cài đặt. Giữ nguyên ảnh vừa crash.

```bash
cp "$D/crashed.img" "$D/wal.img"
boot_hung "$D/wal.img"
```

Đếm 3 dòng `recovering tail`, chạy `recstat` trong xv6. Chỉ vào `replayed=1`, `installed_blocks=3` và `bad_crc=0`. Thoát bằng Ctrl-A rồi X. Trên máy chủ chạy `./fsck/fsck -n "$D/wal.img"` và kiểm tra `fsck: clean`.

### Phút 3–4 · CRC32 phát hiện log hỏng

```bash
cp "$D/crashed.img" "$D/crc.img"
./fsck/corrupt log-flip "$D/crc.img"
boot_hung "$D/crc.img"
```

Cùng một giao dịch chờ phát lại, nhưng một byte trong log đã bị đảo. Chỉ vào `log: crc mismatch, dropping log`. Chạy `recstat` trong xv6. Kiểm tra `replayed=0`, `installed_blocks=0` và `bad_crc=1`. Thoát bằng Ctrl-A rồi X, chạy `./fsck/fsck -n "$D/crc.img"` trên máy chủ. Cả hai ảnh đều có cấu trúc sạch dù chỉ một ảnh phát lại giao dịch.

### Phút 5 · Kết luận

CRC giúp kernel tránh chép log lỗi về block đích. Phép thử nội dung riêng ghi nhận 6 OLD, 14 NEW, 0 trộn trên 20 lượt. Kết quả W04–W07 có 230/230 lượt crash đạt, W06 có 120/120 lượt kiểm thử log đạt và chi phí CRC khoảng 5,4% mỗi commit trên QEMU. [Số liệu và giới hạn](report-outline.md).

## Phần demo của Đức

### Chuẩn bị trước khi bấm giờ

Từ thư mục gốc của repo, đóng QEMU đang dùng `fs.img`. Cần QEMU RISC-V, bộ công cụ biên dịch RISC-V và Python có `pexpect`.

```bash
git rev-parse --short HEAD
make kernel/kernel fs.img fsck/fsck fsck/corrupt
./fsck/fsck -n fs.img
```

Chỉ bắt đầu khi thấy `fsck: clean`. Nếu ảnh gốc có lỗi, giữ nguyên ảnh đó và dùng bản clone sạch.

### Phút 1 – Phát hiện lỗi trên bản sao

```bash
CPUS=1 bash scripts/demo_repair.sh
```

Script tự thực hiện cả ba phút đầu. Ở bước 3A, chỉ ra `nlink mismatch` và hai inode mất đường dẫn từ thư mục gốc. Ở bước 3B, chỉ ra một block đang dùng bị đánh dấu rảnh và một block rảnh bị đánh dấu đang dùng. Tách hai lần kiểm tra vì lỗi bitmap có thể làm `fsck -n` bỏ qua bước kiểm tra thư mục. Mã thoát 1 ở hai bước này là kết quả mong đợi.

### Phút 2 – Sửa và xác minh ngoại tuyến

Chỉ vào bước 4. `fsck-safe-repair.py` tạo ảnh tạm, chạy `fsck -y`, sau đó kiểm tra lại bằng `fsck -n`. Khi kiểm tra đạt và ảnh đầu vào vẫn ổn định, script mới thay bản sao dùng để demo. Đối chiếu hai bit bitmap, một giá trị `nlink` và hai tệp được nối lại vào `/lost+found`.

### Phút 3 – Đọc tệp sau sửa và thử ca bị từ chối

- Bước 6 khởi động xv6, chạy `ls` và `wc` để kiểm tra khả năng đọc cùng số byte của hai tệp. Tên tệp phụ thuộc số inode.
- Bước 7 tạo lỗi hai inode tham chiếu cùng block. Chỉ ra mã thoát khác 0 và hai giá trị SHA-256 giống nhau của ảnh lỗi trước và sau khi từ chối sửa.
- Bước 8 xác minh `fs.img` gốc còn nguyên. Chốt bằng `SUMMARY: DEMO REPAIR PASS`.

### Phút 4 – Quan sát kernel thu hồi tài nguyên

```bash
python3 -u scripts/recstat_test.py
```

Tìm `CASE=ireclaim`. Tám tệp đang mở bị xóa tên rồi QEMU bị dừng. Khi khởi động lại, kernel thu hồi tám inode có `nlink=0` và 16 block. Lệnh `recstat` đọc hai bộ đếm `reclaimed_inodes=8`, `reclaimed_blocks=16` qua syscall 27. Kiểm tra dòng cuối `Summary: 10/10 PASS` cho năm tình huống trên mỗi cấu hình CPU.

### Phút 5 – Giải thích hai cách xử lý inode mất đường dẫn

Với tệp thường đủ điều kiện và `nlink=1`, công cụ ngoại tuyến khôi phục tối đa ba tệp vào chỗ còn trống trong `/lost+found`. Với tệp đã bị xóa tên có `nlink=0`, kernel thu hồi tài nguyên khi khởi động. Bộ đếm chỉ có hiệu lực trong lần khởi động hiện tại.

Nếu thiếu thời gian, mở [log sửa ảnh W07](../bao-cao/W07/VuTienDuc/demo-repair.log) và [log recstat W07](../bao-cao/W07/VuTienDuc/recstat-test.log), ghi rõ đây là kết quả đã lưu.

## Phần demo của Huy

### Mở đầu · 2 phút

Giới thiệu tình huống crash giữa các lần ghi inode, thư mục và bitmap. Chỉ ra vùng log, thời điểm commit và vai trò kiểm tra ảnh ngoại tuyến của fsck. Chuyển sang phần WAL của Hùng.

### Kiểm thử và benchmark · 3 phút

1. Mở [Makefile](../../Makefile) và [log W07](../bao-cao/W07/huy/N25-make-test.log) đã chuẩn bị trước. Giải thích cách 29 ca tạo thành 38 lượt. Chỉ rõ phiên bản nếu trình chiếu kết quả cũ.
2. Giải thích cách so sánh block, inode và trang nhớ rảnh trước và sau tải. Phân biệt các bước `usertests` và `crash` chạy riêng trong CI.
3. Mở [CSV B03](../bao-cao/W07/huy/N25-fsck-bench-summary.csv). So sánh 2,430 ms với 3,046 ms khi tăng từ 1 lên 150 tệp, nêu giới hạn về cache và ảnh nền.

## Phương án dự phòng

Nếu demo trực tiếp gặp lỗi môi trường, sử dụng log
và ảnh minh chứng đã lưu để trình bày kết quả thực nghiệm.

Cả nhóm cần chạy thử toàn bộ kịch bản trước khi bảo vệ.
