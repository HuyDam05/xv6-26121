
#include "kernel/types.h"
#include "kernel/stat.h"
#include "kernel/fcntl.h"
#include "kernel/fs.h"
#include "user/user.h"

#define FILE_NAME "atomic.dat"
#define NBLOCKS   3
#define DATA_SIZE (NBLOCKS * BSIZE)

static char oldbuf[DATA_SIZE];
static char newbuf[DATA_SIZE];
static char actual[DATA_SIZE];

static void
fail(const char *message)
{
  printf("CONTENT ERROR: %s\n", message);
  exit(1);
}

static void
init_patterns(void)
{
  for (int i = 0; i < NBLOCKS; i++) {
    memset(oldbuf + i * BSIZE, 'A' + i, BSIZE);
    memset(newbuf + i * BSIZE, 'X' + i, BSIZE);
  }
}

static void
prepare_old(void)
{
  int fd = open(FILE_NAME, O_CREATE | O_TRUNC | O_RDWR);

  if (fd < 0)
    fail("Cannot create baseline file");

  if (write(fd, oldbuf, DATA_SIZE) != DATA_SIZE)
    fail("Cannot write old data");

  close(fd);
  sync();

  printf("BASELINE: OLD ready, bytes=%d\n", DATA_SIZE);
}

static void
run_test(int point, int count)
{
  prepare_old();

  int fd = open(FILE_NAME, O_RDWR);

  if (fd < 0)
    fail("Cannot open baseline file");

  printf("UPDATE: point=%d count=%d bytes=%d\n", point, count, DATA_SIZE);

  if (point != 0) {
    if (crash_ctl(point, count) < 0)
      fail("Cannot configure crash");
  }

  // Mot lan write de cap nhat ca ba block.
  if (write(fd, newbuf, DATA_SIZE) != DATA_SIZE)
    fail("Cannot write new data");

  crash_ctl(0, 0);
  close(fd);
  sync();

  printf("UPDATE: completed without crash\n");

  if (point != 0)
    fail("Expected crash did not occur");
}

static void
verify_content(void)
{
  int fd = open(FILE_NAME, O_RDONLY);
  int total = 0;
  int n;
  char extra;

  if (fd < 0)
    fail("File missing after recovery");

  while (total < DATA_SIZE) {
    n = read(fd, actual + total, DATA_SIZE - total);

    if (n <= 0)
      fail("File truncated or unreadable");

    total += n;
  }

  n = read(fd, &extra, 1);
  close(fd);

  if (n != 0)
    fail("Unexpected file length");

  if (memcmp(actual, oldbuf, DATA_SIZE) == 0) {
    printf("CONTENT: OLD\n");
    printf("CONTENT_OK: 1\n");
    return;
  }

  if (memcmp(actual, newbuf, DATA_SIZE) == 0) {
    printf("CONTENT: NEW\n");
    printf("CONTENT_OK: 1\n");
    return;
  }

  printf("CONTENT: MIXED_OR_CORRUPT\n");
  printf("CONTENT_OK: 0\n");
  exit(1);
}

int
main(int argc, char *argv[])
{
  init_patterns();

  if (argc == 4 && strcmp(argv[1], "run") == 0) {
    int point = atoi(argv[2]);
    int count = atoi(argv[3]);

    if (point < 0 || point > 5 || (point != 0 && count <= 0))
      fail("Invalid crash parameters");

    run_test(point, count);
    exit(0);
  }

  if (argc == 2 && strcmp(argv[1], "verify") == 0) {
    verify_content();
    exit(0);
  }

  printf("Usage:\n");
  printf("  contentcheck run <point> <count>\n");
  printf("  contentcheck verify\n");

  exit(1);
}
