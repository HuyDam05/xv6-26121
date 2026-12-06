# Kịch bản demo cuối kỳ - Nhóm 26121

Tổng thời gian: 20 phút, bao gồm Q&A.

| Nội dung | Phụ trách | Thời gian |
|---|---|---:|
| Giới thiệu và kiến trúc | Huy | 2 phút |
| WAL recovery và CRC32 | Hùng | 5 phút |
| Fsck repair và ireclaim | Đức | 5 phút |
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

Đức bổ sung kịch bản fsck repair và ireclaim.

## Phần demo của Huy

Huy bổ sung kịch bản make test và benchmark.

## Phương án dự phòng

Nếu demo trực tiếp gặp lỗi môi trường, sử dụng log
và ảnh minh chứng đã lưu để trình bày kết quả thực nghiệm.

Cả nhóm cần chạy thử toàn bộ kịch bản trước khi bảo vệ.
