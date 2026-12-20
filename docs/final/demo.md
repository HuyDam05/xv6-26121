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

### Chuẩn bị

- QEMU RISC-V.
- Kernel xv6 đã biên dịch.
- Filesystem sạch.
- Công cụ fsck và corrupt.
- User program crashtest và recstat.

Commit đã chạy thử: dde66a0.
Cấu hình: CPUS=1, RAM 128 MB.

### Demo 1: WAL recovery (2 phút)

1. Kiểm tra filesystem ban đầu bằng fsck -n.
2. Boot xv6 trên bản sao filesystem.
3. Chạy crashtest 2 1.
4. Quan sát CRASH: point=2.
5. Giữ lại ảnh crash, reboot trên bản sao.
6. Quan sát ba dòng recovering tail.
7. Chạy recstat.
8. Thoát QEMU và kiểm tra fsck -n.

Kết quả thực nghiệm:

- Log header block: 2.
- Committed blocks: 3.
- Replayed: 1.
- Installed blocks: 3.
- Bad CRC: 0.
- Fsck: clean.

### Demo 2: CRC32 phát hiện log hỏng (2 phút)

1. Sao chép ảnh crash chưa recovery.
2. Dùng corrupt log-flip để đảo một byte.
3. Boot xv6 trên ảnh đã bị sửa.
4. Quan sát crc mismatch, dropping log.
5. Chạy recstat.
6. Thoát QEMU và kiểm tra fsck -n.

Kết quả thực nghiệm:

- Replayed: 0.
- Installed blocks: 0.
- Bad CRC: 1.
- Không replay transaction bị hỏng.
- Fsck: clean.

### Tổng kết (1 phút)

- 230/230 lượt crash stress PASS.
- 120/120 lượt kiểm thử log suite PASS.
- 20/20 lượt kiểm tra atomicity PASS.
- Overhead CRC32 khoảng 5.4% trên QEMU.

### Minh chứng

docs/bao-cao/W07/VuKhacHung/demo/

Hai kịch bản của Hùng đã chạy thử thành công ngày 06/12/2026.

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

Huy bổ sung kịch bản make test và benchmark.

## Phương án dự phòng

Nếu demo trực tiếp gặp lỗi môi trường, sử dụng log
và ảnh minh chứng đã lưu để trình bày kết quả thực nghiệm.

Cả nhóm cần chạy thử toàn bộ kịch bản trước khi bảo vệ.
