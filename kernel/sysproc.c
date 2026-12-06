#include "types.h"
#include "riscv.h"
#include "defs.h"
#include "param.h"
#include "memlayout.h"
#include "spinlock.h"
#include "proc.h"
#include "vm.h"
#include "defs.h"
#include "crash.h"
#include "recstat.h"
void printf(char *, ...);
uint64
sys_exit(void)
{
  int n;
  argint(0, &n);
  kexit(n);
  return 0; // not reached
}

uint64
sys_getpid(void)
{
  return myproc()->pid;
}

uint64
sys_fork(void)
{
  return kfork();
}

uint64
sys_wait(void)
{
  uint64 p;
  argaddr(0, &p);
  return kwait(p);
}

uint64
sys_sbrk(void)
{
  uint64 addr;
  int t;
  int n;

  argint(0, &n);
  argint(1, &t);
  addr = myproc()->sz;

  if (t == SBRK_EAGER || n < 0) {
    if (growproc(n) < 0) {
      return -1;
    }
  } else {
    // Lazily allocate memory for this process: increase its memory
    // size but don't allocate memory. If the processes uses the
    // memory, vmfault() will allocate it.
    if (addr + n < addr)
      return -1;
    if (addr + n > TRAPFRAME)
      return -1;
    myproc()->sz += n;
  }
  return addr;
}

uint64
sys_pause(void)
{
  int n;
  uint ticks0;

  argint(0, &n);
  if (n < 0)
    n = 0;
  acquire(&tickslock);
  ticks0 = ticks;
  while (ticks - ticks0 < n) {
    if (killed(myproc())) {
      release(&tickslock);
      return -1;
    }
    sleep_prepare(&ticks);
    release(&tickslock);
    sleep();
    acquire(&tickslock);
  }
  release(&tickslock);
  return 0;
}

uint64
sys_kill(void)
{
  int pid;

  argint(0, &pid);
  return kkill(pid);
}

// return how many clock tick interrupts have occurred
// since start.
uint64
sys_uptime(void)
{
  uint xticks;

  acquire(&tickslock);
  xticks = ticks;
  release(&tickslock);
  return xticks;
}
uint64
sys_psinfo(void)
{
  char *mem = kalloc();
  if (mem == 0) {
    printk("Loi: Khong the cap phat bo nho\n");
    return -1;
  }
  printk("[Kernel] Cap phat 4096 bytes tai: %p\n", mem);

  kfree((void *)mem);
  printk("[Kernel] Thu hoi bo nho tai: %p\n", mem);

  print_psinfo();
  return 0;
}

// crash_ctl(point, count): dat diem crash cho lan chay hien tai cua kernel.
// point = 0 hoac count = 0 la tat. Tham so sai tra ve -1, khong crash.
uint64
sys_crash_ctl(void)
{
  int point, count;

  argint(0, &point);
  argint(1, &count);
  if (point < CRASH_NONE || point > CRASH_MAXPOINT || count < 0)
    return -1;
  crash_set(point, count);
  return 0;
}

// Return the number of free physical memory pages.
uint64
sys_getfreepages(void)
{
  return kfreepages();
}

// Return a snapshot of recovery statistics for this boot.
uint64
sys_recstat(void)
{
  uint64 addr;
  struct recstat stats;

  argaddr(0, &addr);

  recstat_read(&stats);

  if (copyout(myproc()->pagetable, myproc()->sz, addr, (char *)&stats,
              sizeof(stats)) < 0)
    return -1;

  return 0;
}
