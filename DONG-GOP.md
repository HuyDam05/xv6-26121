# Đóng góp thành viên – Nhóm 26121

Đề tài: Crash consistency và fsck trên xv6-riscv (Operating Systems [Multimedia] – 20261)

| Thành viên | MSSV | GitHub | Vai trò chính |
|---|---|---|---|
| Đàm Quang Huy | 20233439 | HuyDam05 | Trưởng nhóm; quản lý dự án, hạ tầng kiểm thử, CI, kernel diagnostics (fsusage, free page) |
| Vũ Tiến Đức | 20233340 | [denjiII1](https://github.com/denjiII1) | fsck (-n, -y), ireclaim, phục hồi orphan, recstat |
| Vũ Khắc Hùng | 20233428 | hungdzpro517 | WAL + CRC32, crash injection, log recovery, crash stress, benchmark CRC |

## 1. Nhiệm vụ theo tuần (căn cứ: báo cáo tuần và PR đã merge)

| Tuần | Đàm Quang Huy | Vũ Tiến Đức | Vũ Khắc Hùng |
|---|---|---|---|
| W01 | GitHub Projects, Figma, quy trình nhánh/PR, test matrix sơ bộ (PR #1, #9) | Đọc fs.c/fs.h/mkfs.c, sơ đồ bố cục đĩa, danh sách kiểm tra fsck (PR #7, #8) | Đọc log.c, sơ đồ commit/recovery 5 điểm crash, đề xuất logheader magic + CRC32 (PR #10) |
| W02 | Crash thủ công, crash_loop.sh, mkfs tạo /lost+found (PR #20, #21, #22) | fsck -n: superblock, inode, block trực tiếp/gián tiếp, block trùng, bitmap (PR #14, #19) | crc32 + test host, crc-design, logheader magic/crc, khung crash-injection (PR #11, #12, #13, #15) |
| W03 | Sửa syscall trùng số 22, fsck/corrupt.c 5 mode, run_tests.sh + make test, crash_loop dùng crash_ctl, design proposal (PR #29–#32) | fsck kiểm tra nlink, thư mục, inode mồ côi (PR #23–#25) | Hook điểm crash 1–5, syscall crash_ctl, crashtest; proposal phần Log/CRC (PR #26–#28) |
| W04 | Syscall fsusage + fsusagetest; make test 15 ca, crash loop CPUS=1/4, CI chạy make test (PR #37, #38) | fsck -y sửa bitmap và nlink, từ chối ca không an toàn (PR #33) | log_recovery_test.sh L00–L04, crash loop điểm 4/5, giữ log QEMU (PR #34–#36) |
| W05 | make test 25 ca (19 host + 6 log), fsleaktest CPUS=1/4 (PR #43, #44) | Kiểm chứng ireclaim; phục hồi một orphan an toàn (PR #41, #42) | Ca log n âm (L05), báo cáo W05 (PR #39, #45) |
| W06 | Free-page counter + getfreepages, tự động hóa ireclaim (PR #52); log suite CPUS=4, benchmark fsck (PR #53) | Stress ireclaim 20/20, clang-format CI, repair nhiều orphan (PR #47–#49) | Mode log-*, 100 lượt crash, CRC overhead 5,44%/5,42%, phân tích point 4 (PR #46, #50, #51, #54) |
| W07 | N25: make test 29 ca / 38 lượt, CI, test matrix, benchmark fsck B03 (PR #55); N26: .mailmap, DONG-GOP.md | N24A thống kê recovery/ireclaim (PR #56); N24B usertests + grind 600 s CPUS=1/4 (PR #60); N24C demo repair tự động (PR #61); báo cáo cá nhân và khung demo (PR #62), hồi quy tích hợp trên `27a3684` ([PR #65](https://github.com/HuyDam05/xv6-26121/pull/65)) | N23A 230 lượt crash, NMAX=12 (PR #57); N23B kiểm chứng nội dung transaction sau recovery (PR #58) |

## 2. Thống kê commit (không tính merge, đã chuẩn hóa tên bằng .mailmap)

Lệnh tái lập: xem vòng lặp `git shortlog -sn --no-merges --since … --until …` trong PR N26.

| Tuần | Huy | Đức | Hùng | HuyDam05 (noreply) |
|---|---:|---:|---:|---:|
| W01 | 2 | 0 | 1 | 6 |
| W02 | 4 | 0 | 6 | 4 |
| W03 | 4 | 7 | 5 | 0 |
| W04 | 3 | 1 | 4 | 0 |
| W05 | 2 | 2 | 2 | 0 |
| W06 | 2 | 3 | 6 | 0 |
| W07 | 1 | 4 | 2 | 0 |
| **Tổng** | **18** | **17** | **26** | **10** |

Sau khi gán lại 10 commit noreply theo tác giả thực tế (bảng bên dưới: 4 của Huy, 6 của Đức):
Huy 22, Đức 23, Hùng 26.

### Commit dưới tài khoản `HuyDam05 <HuyDam05@users.noreply.github.com>`

Các commit này được tạo bằng tài khoản GitHub của Huy (commit trên web hoặc chưa đặt git config),
nên `.mailmap` không tách được theo người. Tác giả thực tế:

| Commit | Ngày | Nội dung | Tác giả thực tế |
|---|---|---|---|
| ca3e23e, efe0ccb, abf2920, bbd64aa | 24/10 | Cấu trúc repo, README, kiến trúc, backlog | Đàm Quang Huy |
| 59c6044, df3167f | 25/10 | Ghi chú onboarding fsck, clang-format (PR #7, #8) | Vũ Tiến Đức |
| 861112f, 2be5e0f, 7b73253, aa3e65d | 31/10–01/11 | fsck kiểm tra inode/bitmap, báo cáo W02 (PR #14, #19) | Vũ Tiến Đức |

**Xác nhận của Vũ Tiến Đức (20/12/2026).** Tôi xác nhận sáu commit sau là phần việc của tôi theo yêu cầu tại [PR #64](https://github.com/HuyDam05/xv6-26121/pull/64).

- W01 · [#7](https://github.com/HuyDam05/xv6-26121/pull/7) và [#8](https://github.com/HuyDam05/xv6-26121/pull/8) — `59c6044`, `df3167f`.
- W02 · [#14](https://github.com/HuyDam05/xv6-26121/pull/14) và [#19](https://github.com/HuyDam05/xv6-26121/pull/19) — `861112f`, `2be5e0f`, `7b73253`, `aa3e65d`.

Các tổng ở mục 2 là số liệu tại thời điểm lập bảng N26, trước PR #65. Việc xác nhận tác giả độc lập với tỷ lệ đóng góp ở mục 3.

Số commit không phản ánh đầy đủ mức đóng góp (nhiều commit chỉ chứa log/CSV minh chứng);
mục 1 là căn cứ chính.

## 3. Tỷ lệ đóng góp (cả nhóm thống nhất)

| Thành viên | Tỷ lệ | Xác nhận |
|---|---:|---|
| Đàm Quang Huy | [ĐIỀN]% | ☐ |
| Vũ Tiến Đức | [ĐIỀN]% | ☐ |
| Vũ Khắc Hùng | [ĐIỀN]% | ☐ |
