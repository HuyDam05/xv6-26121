#include "kernel/types.h"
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
