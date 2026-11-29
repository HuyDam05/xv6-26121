#include "kernel/types.h"
#include "user/user.h"

#define PAGE_SIZE 4096
#define PAGES     8
#define ROUNDS    10
#define CHILDREN  4

static void
fail(char *msg)
{
  printf("FAIL: %s\n", msg);
  exit(1);
}

static void
allocate_pages(void)
{
  volatile char *p = sbrk(PAGES * PAGE_SIZE);

  if (p == (char *)-1)
    fail("sbrk failed");

  for (int i = 0; i < PAGES; i++)
    p[i * PAGE_SIZE] = 'A';
}

int
main(void)
{
  uint64 before, after, during;
  int pid, status;

  before = getfreepages();

  printf("N18B: Free page RAM test\n");
  printf("BASELINE: %d free pages\n", (int)before);

  if (before == 0 || before > 32768)
    fail("invalid free page count");

  printf("PASS: valid free page count\n");

  pid = fork();

  if (pid < 0)
    fail("fork failed");

  if (pid == 0) {
    uint64 child_before = getfreepages();

    allocate_pages();

    during = getfreepages();

    printf("Allocation: before=%d after=%d\n", (int)child_before, (int)during);

    if (during >= child_before || child_before - during < PAGES)
      fail("free page count did not decrease");

    printf("PASS: allocation reduces free pages\n");
    exit(0);
  }

  if (wait(&status) != pid || status != 0)
    fail("allocation test failed");

  if (getfreepages() != before)
    fail("pages not reclaimed after exit");

  printf("PASS: pages reclaimed after exit\n");

  for (int round = 0; round < ROUNDS; round++) {
    before = getfreepages();

    for (int i = 0; i < CHILDREN; i++) {
      pid = fork();

      if (pid < 0)
        fail("stress fork failed");

      if (pid == 0) {
        allocate_pages();
        pause(2);
        exit(0);
      }
    }

    for (int i = 0; i < CHILDREN; i++) {
      if (wait(&status) < 0 || status != 0)
        fail("child process failed");
    }

    after = getfreepages();

    printf("Round %d: before=%d after=%d ", round + 1, (int)before, (int)after);

    if (before != after)
      fail("memory leak detected");

    printf("PASS\n");
  }

  printf("N18B RESULT: ALL TESTS PASSED\n");

  exit(0);
}
