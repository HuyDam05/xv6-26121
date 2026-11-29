# Bao cao ca nhan W06 - Vu Khac Hung

- Sinh vien: Vu Khac Hung
- MSSV: 20233428
- Nhom: 26121
- Du an: Crash Consistency and fsck tren xv6-riscv
- Thoi gian: 23-29/11/2026
- Nhiem vu: N21 - WAL, CRC32 va crash injection

## 1. Muc tieu tuan 6

Theo phan cong W06:

- N21A: Chay it nhat 100 luot crash o CPUS=1 va CPUS=4.
- N21B: Benchmark overhead CRC32 trong qua trinh commit.
- N21C: Hoan thien mode corrupt log-*, kiem thu log recovery
  va phan tich crash point 4.
- N22: Luu minh chung, review cheo va bao cao tien do.

## 2. N21A - Crash stress

### Phuong phap

Chay scripts/crash_loop.sh voi:

- CPUS=1: 50 luot, SEED_BASE=801, NMAX=6.
- CPUS=4: 50 luot, SEED_BASE=901, NMAX=6.
- Phan bo deu tren 5 diem crash, moi diem 10 luot
  o tung cau hinh CPU.
- Sau crash, reboot cung anh filesystem va kiem tra fsck -n.

### Ket qua

| Chi tieu | CPUS=1 | CPUS=4 |
|---|---:|---:|
| Tong so luot | 50 | 50 |
| PASS | 50 | 50 |
| Panic | 0 | 0 |
| CRC warning bat ngo | 0 | 0 |
| Point 1 co recovery | 0/10 | 0/10 |
| Point 2 co recovery | 10/10 | 10/10 |
| Point 3 co recovery | 10/10 | 10/10 |
| Point 4 co recovery | 4/10 | 3/10 |
| Point 5 co recovery | 10/10 | 10/10 |

Tong cong 100/100 luot PASS.

Moi cau hinh CPU bao phu du 30 to hop point/N,
voi point tu 1 den 5 va N tu 1 den 6.

### Gioi han

Script kiem tra marker crash, kha nang reboot,
panic va tinh nhat quan cua filesystem bang fsck -n.

Chua co phep doi chieu noi dung byte cua transaction
truoc va sau recovery trong 100 luot tren.

NMAX moi dat 6, chua mo rong sang N lon hon.

### Minh chung

- crash-cpus1.csv, crash-cpus1.log
- crash-cpus4.csv, crash-cpus4.log
- PR #50

## 3. N21B - Benchmark CRC32

### Phuong phap

So sanh kernel co CRC va kernel doi chung bo phep tinh
CRC32 trong write_log(), chi su dung cho benchmark.

- QEMU RISC-V virt, RAM 128 MB.
- CPUS=1 va CPUS=4.
- Workload crcbench: 300 vong tao file, ghi 3072 byte,
  dong va xoa file.
- Moi cau hinh gom 5 luot CRC va 5 luot noCRC.
- Moi luot do 7 khoang, tong 896 commit.
- Don vi chinh: tick/commit do quanh commit().

Overhead = (mean_CRC - mean_noCRC) / mean_noCRC * 100%.

### Ket qua

| Chi tieu | CPUS=1 | CPUS=4 |
|---|---:|---:|
| CRC mean (tick/commit) | 48289.1 | 53418.8 |
| CRC SD | 1025.2 | 615.7 |
| noCRC mean (tick/commit) | 45797.0 | 50673.4 |
| noCRC SD | 927.1 | 1230.0 |
| Overhead CRC | 5.44% | 5.42% |
| So luot do loi | 0 | 0 |

### Nhan xet

Trong workload da khao sat, CRC32 lam tang thoi gian
commit trung binh 5.44% khi CPUS=1 va 5.42%
khi CPUS=4.

Ket qua chi phan anh moi truong QEMU va workload do.
Quy doi tick sang microsecond dua tren gia dinh
timebase 10 MHz; don vi tick la ket qua do truc tiep.

Ban noCRC chi la doi chung hieu nang, khong duoc su dung
thay cho kernel CRC chinh thuc.

### Minh chung

- crc-benchmark-cpus1.csv
- crc-benchmark-cpus4.csv
- crc-benchmark-cpus1-summary.txt
- crc-benchmark-cpus4-summary.txt
- crc-benchmark-README.md
- crc_benchmark.sh, crc_bench_setup.py
- crc-benchmark-kernel.patch, crcbench.c
- PR #54

## 4. N21C - Log recovery va crash point 4

### Mode corrupt log

Bo sung bon mode:

- log-flip: thay doi mot byte trong log block.
- log-magic: lam sai magic cua log header.
- log-n: dat n = 255, vuot gioi han.
- log-n-neg: dat n = -1.

Cong cu kiem tra dieu kien anh dau vao
truoc khi thuc hien corrupt.

Bo log_recovery_test.sh su dung cong cu corrupt log-*
thay cho phuong phap sua byte thu cong.

### Ket qua log recovery

Chay L00-L05:

- CPUS=1: 10 lan, moi lan 6 passed, 0 failed.
- CPUS=4: 10 lan, moi lan 6 passed, 0 failed.

Tong cong 120 luot ca kiem thu PASS
(6 ca x 10 lan x 2 cau hinh CPU).

### Phan tich crash point 4

Trace bwrite cua transaction 3 block:

3 -> 4 -> 5 -> 2 -> 34 -> 47 -> 33 -> 2

Ba lan ghi dau ghi log blocks.
Lan thu tu ghi log header va la commit point.
Ba lan tiep theo install cac block ve vi tri dich.
Lan cuoi xoa log header.

Crash point 4 dien ra truoc lan bwrite thu N.

Voi transaction da trace:
- N=1..4: crash truoc khi header commit duoc ghi,
  khong recovery.
- N=5..6: header commit da duoc ghi,
  boot lai replay 3 block.

Quy luat tren khop 20/20 luot point 4
trong hai CSV crash stress.

Nguong N=5 chi dung voi transaction da phan tich,
khong phai quy luat chung cho moi workload.

### Minh chung

- log-cpus1.log
- log-cpus4.log
- point4-analysis.md
- point4-trace.log
- PR #46: mode log-* va script
- PR #51: ket qua log suite va trace

## 5. Tinh trang GitHub

- PR #46: da merge mode corrupt log-*.
- PR #50: bang chung crash stress N21A.
- PR #51: bang chung log recovery va point 4.
- PR #54: benchmark CRC32 va cong cu tai lap.

Cac PR bang chung can duoc review va merge
theo quy trinh cua nhom.

## 6. TODO W07

- Mo rong NMAX va pham vi stress theo workload.
- Bo sung test kiem tra noi dung transaction
  truoc/sau crash va recovery.
- Phoi hop nhom de dat muc tieu 200+ luot crash
  duoc xac minh.
- Duy tri regression test tren CPUS=1 va CPUS=4.
- Theo doi review, CI va merge cac PR W06.
- Hoan thien minh chung va giai thich ket qua
  phuc vu demo, bao cao cuoi ky.
