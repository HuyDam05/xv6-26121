#include "kernel/types.h"
#include "kernel/recstat.h"
#include "user/user.h"

int
main(void)
{
  struct recstat s;

  if (recstat(&s) < 0) {
    fprintf(2, "recstat: syscall failed\n");
    exit(1);
  }

  printf("=== Recovery statistics ===\n");
  printf("replayed=%lu\n", s.replayed);
  printf("installed_blocks=%lu\n", s.installed_blocks);
  printf("bad_magic=%lu\n", s.bad_magic);
  printf("bad_crc=%lu\n", s.bad_crc);
  printf("reclaimed_inodes=%lu\n", s.reclaimed_inodes);
  printf("reclaimed_blocks=%lu\n", s.reclaimed_blocks);

  exit(0);
}
