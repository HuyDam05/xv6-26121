# Phân tích crash điểm 4 (`CRASH_DISK_WRITE`) - W06 N21C

Vũ Khắc Hùng, tuần 6.

## 1. Câu hỏi

Ở W05 và W06, crash loop cho điểm 4 chỉ có một phần số lượt tạo recovery
(`recovering tail`). Tại sao, và có thể dự đoán lượt nào có recovery không?

## 2. Cách đo

- `crash_check(CRASH_DISK_WRITE)` nằm trong `bwrite` (`kernel/bio.c`), **trước**
  `virtio_disk_rw`. Vì vậy `crashtest 4 N` nghĩa là: dừng QEMU ngay trước khi
  block của lần `bwrite` thứ N xuống đĩa.
- Để biết lần ghi thứ N ứng với block nào, tạm thêm một dòng
  `printk("TRACE bwrite block=%d\n", b->blockno);` ngay trước `crash_check`
  trong `bwrite`. Thay đổi này chỉ chạy thử trên nhánh tạm
  (`tmp/hung-w06-trace`, tách từ `main` `65051fa`), **không commit**.
- Chạy: ảnh mới từ `make`, `-smp 1`, lệnh `crashtest 4 8`.
  Log gốc: `point4-trace.log`.

## 3. Trace

Sau dòng lệnh `crashtest 4 8` có đúng 8 lần `bwrite`, `CRASH: point=4` xuất
hiện ngay sau lần thứ 8:

| Lần ghi (N) | Block | Giai đoạn |
|---|---|---|
| 1 | 3 | ghi log block 1 |
| 2 | 4 | ghi log block 2 |
| 3 | 5 | ghi log block 3 |
| 4 | 2 | ghi header log (commit point) |
| 5 | 34 | install block đích 1 |
| 6 | 47 | install block đích 2 |
| 7 | 33 | install block đích 3 |
| 8 | 2 | ghi header xóa transaction |

Block 2 là `logstart` (header), block 3 đến 5 là ba block đầu của vùng log,
34/47/33 là các block đích (khớp với `recovering tail ... dst 34, 47, 33`
ở các lần boot lại trước đó).

Chín dòng `TRACE` xuất hiện **trước** dấu nhắc `$` là ghi đĩa lúc khởi động
(`recover_from_log` xóa header, rồi một transaction cùng ba block đích,
nhiều khả năng là `init` tạo file thiết bị `console` trên ảnh mới; đây là suy
luận chưa kiểm chứng). Chúng không tính vào N vì điểm crash chỉ được đặt khi
chạy `crashtest`.

## 4. Suy ra quy luật

Vì crash xảy ra trước khi lần ghi thứ N xuống đĩa:

| N | Block chưa kịp ghi | Header commit trên đĩa? | Kỳ vọng boot lại |
|---|---|---|---|
| 1 | 3 | chưa | bỏ, không recovery |
| 2 | 4 | chưa | không recovery |
| 3 | 5 | chưa | không recovery |
| 4 | 2 (header) | chưa | không recovery |
| 5 | 34 | rồi | replay 3 block |
| 6 | 47 | rồi | replay 3 block |
| 7 | 33 | rồi | replay 3 block |
| 8 | 2 (xóa header) | rồi, n > 0 | replay 3 block |

Tức là **có recovery khi và chỉ khi N >= 5**, với transaction 3 block của
workload `crashtest`.

## 5. Đối chiếu với crash loop W06

Dữ liệu: `crash-cpus1.csv` và `crash-cpus4.csv` (mỗi file 10 lượt điểm 4,
`NMAX=6`).

| Cấu hình | N = 1, 2, 3, 4 (`recovering_lines`) | N = 5, 6 (`recovering_lines`) |
|---|---|---|
| CPUS=1 | 6 lượt, tất cả 0 | 4 lượt, tất cả 3 |
| CPUS=4 | 7 lượt, tất cả 0 | 3 lượt, tất cả 3 |

Cả 20 lượt đều khớp quy luật, không có ngoại lệ. Số dòng `recovering` bằng 3
trùng với số block của transaction.

Lệnh kiểm chứng lại từ CSV:

    awk -F, 'NR>1 && $4==4{print "n="$5" recovering="$8}' crash-cpus1.csv crash-cpus4.csv | sort | uniq -c

## 6. Kết luận

- Điểm 4 không đảm bảo recovery: chỉ có khi lần ghi thứ N rơi vào sau commit
  point (header), tức N >= 5 với transaction 3 block. Đó là hành vi đúng của
  WAL, không phải lỗi: crash trước commit point thì transaction bị bỏ hoàn
  toàn và đĩa vẫn nhất quán.
- Điểm 5 luôn có recovery (30 lượt W06 + W05) vì header vẫn n > 0.

## 7. Giới hạn

- Trace chạy ở `CPUS=1` trên ảnh mới, một transaction 3 block. Số block của
  transaction (và do đó ngưỡng N = 5) phụ thuộc workload; workload khác sẽ có
  ngưỡng khác.
- `crash_loop` dùng `NMAX=6`, nên chưa thực nghiệm N = 7 và 8 (theo trace
  cũng thuộc vùng có recovery) bằng crash loop.
- Trace mới ở `CPUS=1`; ở `CPUS=4` chỉ có đối chiếu gián tiếp qua CSV
  (kết quả giống nhau).
- Dòng `printk` thêm vào `bwrite` chỉ dùng để đo, không nằm trong repo.
