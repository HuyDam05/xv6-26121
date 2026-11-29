# W06 N21B - Benchmark CRC32

Sinh vien: Vu Khac Hung - 20233428
Ngay do: 29/11/2026

## 1. Muc tieu

Do overhead cua CRC32 trong qua trinh commit transaction
cua xv6-riscv, so sanh hai cau hinh:

- CRC: tinh CRC32 trong write_log().
- noCRC: bo cac phep tinh CRC32 trong write_log(),
  chi su dung lam doi chung benchmark.

Khong thay doi chuc nang CRC32 tren nhanh main.

## 2. Phuong phap

- Moi truong: QEMU RISC-V virt, RAM 128 MB.
- Cau hinh: CPUS=1 va CPUS=4.
- Workload: crcbench, 300 vong tao file, ghi 3072 byte,
  dong file va xoa file.
- Moi cau hinh: 5 lan CRC va 5 lan noCRC, chay xen ke.
- Moi lan ghi nhan 7 khoang BENCH, tong 896 commit.
- Do tick thanh ghi time quanh commit().
- Hai kernel su dung cung workload va anh fs.img ban dau.

Cong thuc:

Overhead (%) = (mean_CRC - mean_noCRC) / mean_noCRC * 100

## 3. Ket qua

| Chi tieu | CPUS=1 | CPUS=4 |
|---|---:|---:|
| CRC mean (tick/commit) | 48289.1 | 53418.8 |
| CRC SD | 1025.2 | 615.7 |
| noCRC mean (tick/commit) | 45797.0 | 50673.4 |
| noCRC SD | 927.1 | 1230.0 |
| Overhead CRC | 5.44% | 5.42% |
| So lan do loi | 0 | 0 |

## 4. Nhan xet

Trong workload da do, CRC32 lam tang thoi gian commit
trung binh 5.44% o CPUS=1 va 5.42% o CPUS=4.

Ket qua gan nhau o hai cau hinh, cho thay overhead
CRC32 trong thi nghiem nay vao khoang 5.4%.

## 5. Gioi han

- Ket qua do tren QEMU, khong dai dien cho phan cung that.
- Don vi do chinh la tick/commit.
- Quy doi microsecond gia dinh QEMU virt timebase 10 MHz.
- Chi khao sat mot workload va 5 lan do moi bien the.
- Ban noCRC chi la doi chung, khong dung de recovery
  hoac thay the kernel chinh thuc.

## 6. Bang chung va tai lap

Du lieu tho:
- crc-benchmark-cpus1.csv
- crc-benchmark-cpus4.csv

Thong ke:
- crc-benchmark-cpus1-summary.txt
- crc-benchmark-cpus4-summary.txt

Cong cu:
- crc_bench_setup.py
- crc_benchmark.sh
- crc-benchmark-kernel.patch
- crcbench.c

Nhanh benchmark goc: feat/hung-w06-log-benchmark.
Benchmark duoc phat trien tu main cua nhom.

De tai lap, dung checkout main tuong ung voi thoi diem
benchmark, ap dung crc_bench_setup.py mot lan,
build hai kernel BENCH_NOCRC=0/1, sau do chay
crc_benchmark.sh voi CPUS=1 va CPUS=4, RUNS=5.

Khong merge ma instrument BENCH vao main.
