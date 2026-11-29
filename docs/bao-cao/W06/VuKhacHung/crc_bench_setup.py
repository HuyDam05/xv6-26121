#!/usr/bin/env python3
"""Them ha tang do benchmark CRC32 (W06 N21B) - CHI chay tren nhanh benchmark rieng.

Chay trong thu muc goc repo:  python3 crc_bench_setup.py

Thay doi:
  * kernel/log.c : do tick (thanh ghi 'time') cua commit() va cua cac lan tinh CRC,
                   in "BENCH ..." sau moi 128 commit; macro BENCH_NOCRC (mac dinh 0)
                   dung de dung ban doi chung chi bo cac lenh crc32.
  * user/crcbench.c : workload co dinh (tao file, ghi 3 block, dong, xoa).
  * Makefile : them _crcbench vao UPROGS.
Moi 'neo' phai khop dung mot lan, neu khong script dung lai va khong ghi file nao.
Khong merge cac thay doi nay vao main: kernel se in "BENCH" khi dang chay binh thuong.
"""
import os
import sys


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def rep(s, old, new, name):
    n = s.count(old)
    if n != 1:
        sys.exit("Khong ap dung duoc (%s): neo xuat hien %d lan" % (name, n))
    return s.replace(old, new)


if not (os.path.exists("kernel/log.c") and os.path.exists("Makefile")):
    sys.exit("Hay chay trong thu muc goc repo (can kernel/log.c va Makefile).")
if os.path.exists("user/crcbench.c"):
    sys.exit("user/crcbench.c da ton tai; khong lam gi.")

log = read("kernel/log.c")
if "BENCH_NOCRC" in log:
    sys.exit("kernel/log.c da co BENCH_NOCRC; khong lam gi.")
mk = read("Makefile")
if "_crcbench" in mk:
    sys.exit("Makefile da co _crcbench; khong lam gi.")

BENCH_HEAD = r'''#include "crash.h"

// ---- BENCH (W06 N21B): chi dung tren nhanh feat/hung-w06-log-benchmark ----
#ifndef BENCH_NOCRC
#define BENCH_NOCRC 0 // 1 = ban doi chung: bo cac lenh crc32 (CRC = 0)
#endif
#define BENCH_EVERY 128 // in thong ke sau moi 128 commit

static inline uint64
bench_time(void)
{
  uint64 x;
  asm volatile("csrr %0, time" : "=r"(x));
  return x;
}

static uint64 bench_commit_ticks; // tong tick trong commit()
static uint64 bench_crc_ticks;    // tong tick trong cac lan tinh CRC
static uint64 bench_blocks;       // tong so log block da commit
static int bench_commits;         // so commit trong khoang hien tai
'''
log = rep(log, '#include "crash.h"\n', BENCH_HEAD, "include crash.h")

log = rep(log, '''  int tail;
  uint32 crc;

  // CRC: n, danh sach block dich, roi noi dung tung log block.
  crc = crc32(0, &log.lh.n, sizeof(log.lh.n));
  crc = crc32(crc, log.lh.block, sizeof(int) * log.lh.n);
''', '''  int tail;
  uint32 crc = 0;
  uint64 t;

  // CRC: n, danh sach block dich, roi noi dung tung log block.
  t = bench_time();
#if !BENCH_NOCRC
  crc = crc32(0, &log.lh.n, sizeof(log.lh.n));
  crc = crc32(crc, log.lh.block, sizeof(int) * log.lh.n);
#endif
  bench_crc_ticks += bench_time() - t;
''', "write_log dau")

log = rep(log, '''    crc = crc32(crc, to->data, BSIZE); // tinh tren ban da chep vao log block
''', '''    t = bench_time();
#if !BENCH_NOCRC
    crc = crc32(crc, to->data, BSIZE); // tinh tren ban da chep vao log block
#endif
    bench_crc_ticks += bench_time() - t;
''', "write_log vong lap")

log = rep(log, '''  if (log.lh.n > 0) {
    write_log(); // Write modified blocks from cache to log
''', '''  if (log.lh.n > 0) {
    uint64 t0 = bench_time();
    int nblk = log.lh.n;
    write_log(); // Write modified blocks from cache to log
''', "commit dau")

log = rep(log, '''    write_head(); // Erase the transaction from the log
  }
}
''', '''    write_head(); // Erase the transaction from the log
    bench_commit_ticks += bench_time() - t0;
    bench_blocks += nblk;
    if (++bench_commits == BENCH_EVERY) {
      printk("BENCH commits=%d blocks=%d commit_ticks=%d crc_ticks=%d\\n",
             bench_commits, (int)bench_blocks, (int)bench_commit_ticks,
             (int)bench_crc_ticks);
      bench_commits = 0;
      bench_blocks = 0;
      bench_commit_ticks = 0;
      bench_crc_ticks = 0;
    }
  }
}
''', "commit cuoi")

mk = rep(mk, "\t$U/_crashtest\\\n", "\t$U/_crashtest\\\n\t$U/_crcbench\\\n", "Makefile UPROGS")

CRCBENCH = r'''#include "kernel/types.h"
#include "kernel/stat.h"
#include "kernel/fcntl.h"
#include "user/user.h"

// Workload co dinh cho benchmark CRC32 (W06 N21B): moi vong tao mot file,
// ghi 3 block, dong roi xoa. Moi vong sinh vai commit, moi commit vai log block.

enum { ITER = 300, SZ = 3072 };

char buf[SZ];

int
main(void)
{
  memset(buf, 'x', SZ);
  for (int i = 0; i < ITER; i++) {
    int fd = open("crcbench.tmp", O_CREATE | O_RDWR);
    if (fd < 0) {
      printf("crcbench: open failed\n");
      exit(1);
    }
    if (write(fd, buf, SZ) != SZ) {
      printf("crcbench: write failed\n");
      exit(1);
    }
    close(fd);
    if (unlink("crcbench.tmp") < 0) {
      printf("crcbench: unlink failed\n");
      exit(1);
    }
  }
  printf("crcbench: done\n");
  exit(0);
}
'''

write("kernel/log.c", log)
write("Makefile", mk)
write("user/crcbench.c", CRCBENCH)
print("OK: da them do benchmark vao kernel/log.c, Makefile va user/crcbench.c")
