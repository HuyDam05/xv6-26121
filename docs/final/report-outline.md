# Dàn ý báo cáo cuối kỳ - Nhóm 26121

## Đề tài: Crash Consistency and fsck trên xv6-riscv

Bản chung của nhóm · 15–20 trang · [Mã nguồn và cách chạy](https://github.com/HuyDam05/xv6-26121)

### Ba trang đầu

1. **Bìa.** Đề tài 26121, Crash Consistency and fsck trên xv6-riscv. Đàm Quang Huy (20233439), Vũ Tiến Đức (20233340), Vũ Khắc Hùng (20233428). In đường dẫn GitHub công khai và SHA của tag `final` khi chốt.
2. **Phân công.** Đối chiếu [bảng đóng góp](../../DONG-GOP.md) với PR, phần việc, mức hoàn thành và tỷ lệ đóng góp do từng thành viên xác nhận.
3. **Yêu cầu kỹ thuật.** Ghi mức đáp ứng (%) theo cách tính nhóm thống nhất. Dẫn [ma trận kiểm thử](../test-matrix.md) và bằng chứng cho CRC, fsck, điểm crash, vòng lặp crash/reboot, 200+ lượt, ảnh hỏng, `make test`, hồi quy và benchmark. Tách các mục mở rộng chưa thực hiện.

## 1. Giới thiệu và kiến trúc hệ thống (Đàm Quang Huy)

Một lần tạo tệp có thể thay đổi inode, mục thư mục và bitmap. Nếu hệ thống dừng giữa các lần ghi, các cấu trúc này có thể mô tả những trạng thái khác nhau. Nhóm kiểm tra hai câu hỏi. xv6 xử lý giao dịch dở dang thế nào khi khởi động lại? Nếu ảnh đĩa còn sai lệch, công cụ ngoại tuyến có đủ căn cứ để sửa hay không?

- **Trên xv6.** [Hệ thống tệp](../../kernel/fs.c) sửa các block qua bộ đệm. [WAL](../../kernel/log.c) ghi bản sao vào vùng log và ghi header để xác nhận commit. Khi boot, kernel kiểm tra log trước khi phát lại và thu hồi inode mất liên kết bằng `ireclaim`.
- **Trên máy chủ.** [Vòng lặp crash](../../scripts/crash_loop.sh) tạo bản sao, kích hoạt điểm dừng trong QEMU, khởi động lại trên chính bản sao đó rồi chạy `fsck -n` sau khi QEMU thoát. [Công cụ tạo lỗi](../../fsck/corrupt.c) giúp kiểm tra riêng tình huống log hoặc siêu dữ liệu hỏng.
- **Phạm vi đánh giá.** Dùng `recstat` để quan sát recovery, `fsck` để kiểm tra cấu trúc và `contentcheck` để kiểm tra từng byte. Đo chi phí CRC trong kernel và thời gian kiểm tra ảnh trên máy chủ bằng hai phép đo riêng.

## 2. WAL, CRC32 và crash injection (Vũ Khắc Hùng)

### 2.1. Từ ghi log đến phục hồi

`begin_op` dành chỗ trong log. Khi thao tác cuối cùng kết thúc, `end_op` gọi `commit`. Kernel ghi bản sao các block vào log bằng `write_log`, ghi header với `n > 0` bằng `write_head`, chép các block về vị trí đích bằng `install_trans` rồi xóa trạng thái chờ bằng header có `n = 0`.

Mốc commit là lần ghi header đầu tiên. Nếu crash xảy ra sau mốc này và trước khi xóa header, kernel có thể chép lại cùng nội dung vào cùng địa chỉ, kể cả khi một phần đã được cài đặt. [Kịch bản WAL/CRC](demo.md) dùng hai bản sao của cùng một ảnh crash để so sánh.

### 2.2. CRC32 và chi phí commit

[Kernel](../../kernel/log.c) tính CRC32 nối tiếp trên `n`, danh sách `n` block đích và nội dung các log block theo đúng thứ tự. Khi boot, kernel giới hạn `n` trước khi đọc danh sách. Với log đang chờ, kernel kiểm tra magic và tính lại CRC. Nếu CRC sai, kernel bỏ giao dịch và tăng `bad_crc`. Giao dịch bị bỏ có thể làm mất cập nhật vừa commit.

Bộ L00–L05 đạt 120/120 lượt ở W06 (6 ca × 10 lần × 2 cấu hình). Benchmark dùng 300 vòng tạo, ghi 3.072 byte, đóng và xóa tệp. Mỗi cấu hình chạy 5 lượt mỗi biến thể, mỗi lượt đo 896 commit. Chi phí tăng bằng `(CRC − đối chứng) / đối chứng × 100%`.

| CPU | Có CRC (tick/commit) | Đối chứng (tick/commit) | Tăng |
|---:|---:|---:|---:|
| 1 | 48.289,1 | 45.797,0 | 5,44% |
| 4 | 53.418,8 | 50.673,4 | 5,42% |

Nguồn [kết quả W06](../bao-cao/W06/VuKhacHung/README.md) · [#46](https://github.com/HuyDam05/xv6-26121/pull/46) · [#51](https://github.com/HuyDam05/xv6-26121/pull/51) · [#54](https://github.com/HuyDam05/xv6-26121/pull/54). Đơn vị đo là thời gian mỗi commit trên QEMU.

### 2.3. Năm điểm crash

`crash_ctl(point, N)` (syscall 23) đặt bộ đếm trong [crash.c](../../kernel/crash.c). Khi điểm được chọn xuất hiện lần thứ N, kernel in marker rồi dừng QEMU.

| Điểm | Vị trí | Trạng thái khi dừng |
|---:|---|---|
| 1 | Sau `write_log` | Chưa ghi header commit |
| 2 | Sau `write_head` | Đã commit, chưa cài đặt |
| 3 | Sau mỗi block trong `install_trans` khi commit | Header còn hiệu lực |
| 4 | Trước lần `bwrite` thứ N trong [bio.c](../../kernel/bio.c) | Phụ thuộc lần ghi |
| 5 | Sau cài đặt, trước khi xóa header | Có thể phát lại cùng dữ liệu |

### 2.4. Crash stress

[Tổng hợp W04–W07](../bao-cao/W07/VuKhacHung/crash-total.csv) ghi nhận 230/230 lượt đạt, lần lượt 10, 20, 100 và 100 lượt. Riêng W07 có 50 lượt mỗi cấu hình 1 và 4 CPU, `NMAX=12`, 51 lượt có N > 6. Không ghi nhận panic hoặc cảnh báo CRC bất thường. Mỗi lượt phải có marker crash, khởi động lại được và `fsck -n` báo sạch. [PR #57](https://github.com/HuyDam05/xv6-26121/pull/57) đã merge. Báo cáo riêng mẫu trên bản chốt theo SHA và CPU.

### 2.5. Vì sao điểm 4 có lúc phát lại, có lúc không?

Với `crashtest`, giao dịch đầu ghi ba log block. Điểm 4 chặn trước lần ghi được chọn. Tại N=1–4, header chưa được ghi. Tại N=5–8, header đã được ghi và chưa bị xóa. Tại N=9–12, giao dịch đầu đã hoàn thành, giao dịch sau chưa commit. Trong 20 lượt điểm 4 ở W07, 9 lượt có replay và 11 lượt không replay, đều phù hợp với [trace](../bao-cao/W07/VuKhacHung/point4-analysis.md).

### 2.6. Kiểm tra tính nguyên tử của nội dung

`fsck -n` có thể báo sạch ngay cả khi nội dung tệp sai. [Thử nghiệm ghi đè](../bao-cao/W07/VuKhacHung/content-check-README.md) so sánh đủ 3.072 byte sau reboot với ba block cũ A/B/C và ba block mới X/Y/Z. [20/20 lượt](../bao-cao/W07/VuKhacHung/content-check.csv) đạt, 6 OLD, 14 NEW, 0 trộn. Giao dịch này ghi thêm một block inode nên điểm 4 tại N=5 vẫn cho OLD và N=6 cho NEW. [PR #58](https://github.com/HuyDam05/xv6-26121/pull/58) đã merge.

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

## 4. Test suite và benchmark (Đàm Quang Huy)

### 4.1. Kiểm thử tự động

Theo [log của Huy ở W07](../bao-cao/W07/huy/N25-make-test.log), `make test` đạt 38/38 lượt, mã thoát 0. Có 29 ca độc lập vì một số ca chạy trên cả 1 và 4 CPU.

| Nhóm | Ca độc lập | Lượt |
|---|---:|---:|
| U01, CRC32 trên máy chủ | 1 | 1 |
| Kiểm tra và sửa ảnh | 19 | 19 |
| L00–L05, phục hồi log | 6 | 12 |
| R01, R04, F14, kiểm tra block/inode, trang nhớ và thu hồi sau crash | 3 | 6 |
| **Tổng** | **29** | **38** |

Đối chiếu số block và inode rảnh qua `fsusage`, số trang rảnh qua `getfreepages` trước và sau tải thử. Kiểm tra riêng việc trả lại tài nguyên sau crash. [CI](../../.github/workflows/test.yml) chạy kiểm tra định dạng, build, `make test`, `usertests` và `crash` trên Linux. Job macOS kiểm tra build. Đối chiếu trạng thái CI theo SHA được chốt.

### 4.2. Thời gian chạy fsck trên máy chủ

[Benchmark B03](../../scripts/benchmark_fsck_w07.py) đo `fsck -n` khi bộ nhớ đệm đã ấm, 5 lượt mỗi cấu hình. Với tệp 4 KiB, tăng từ 1 lên 150 tệp làm thời gian trung bình tăng khoảng 25%.

| Số tệp | Trung bình (ms) | Độ lệch chuẩn (ms) |
|---:|---:|---:|
| 1 | 2,430 | 0,390 |
| 50 | 2,579 | 0,294 |
| 150 | 3,046 | 0,346 |

Sáu ảnh lỗi có thời gian trung bình từ 1,298 ms (`dup-block`) đến 2,728 ms (`dir-dot`). Các ảnh này dùng ảnh nền khác nhóm ảnh hợp lệ nên chỉ so sánh trong từng nhóm. [CSV của Huy](../bao-cao/W07/huy/N25-fsck-bench-summary.csv) · [PR #55](https://github.com/HuyDam05/xv6-26121/pull/55).

## 5. Giới hạn và hướng phát triển (Hùng, Đức, Huy)

- **Hùng.** Dừng QEMU tại điểm xác định chưa mô phỏng mọi lỗi ghi dở dang của thiết bị. CRC32 phát hiện sai lệch, không khôi phục nội dung hỏng. Phép thử từng byte chỉ bao phủ mẫu 3.072 byte trong một giao dịch.
- **Đức.** Giới hạn phục hồi tối đa ba tệp thường đủ điều kiện. Từ chối sửa block trùng và cấu trúc thư mục không an toàn. `recstat` chỉ phản ánh lần boot hiện tại.
- **Huy.** Kết quả đo phụ thuộc tải máy chủ và cache. Nhóm chưa triển khai chính sách group commit tùy chỉnh và syscall `fsync()`. Xv6 vốn có thể gộp các thao tác đang chồng lấn trong cùng giao dịch.

## 6. Kết luận và bảng đóng góp (Hùng, Đức, Huy)

Tổng hợp ba loại bằng chứng riêng biệt gồm khả năng replay và bỏ log sai CRC, tính nhất quán cấu trúc sau reboot và kết quả so khớp nội dung. Dẫn [phân công và PR](../../DONG-GOP.md), đối chiếu phiên bản nộp với kết quả đã đo. Ghi rõ cấu hình, SHA và phạm vi của từng thử nghiệm.
