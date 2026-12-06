#include "types.h"
#include "riscv.h"
#include "defs.h"
#include "param.h"
#include "spinlock.h"
#include "sleeplock.h"
#include "fs.h"
#include "buf.h"
#include "crc32.h"
#include "crash.h"
#include "recstat.h"

// Simple logging that allows concurrent FS system calls.
//
// A log transaction contains the updates of multiple FS system
// calls. The logging system only commits when there are
// no FS system calls active. Thus there is never
// any reasoning required about whether a commit might
// write an uncommitted system call's updates to disk.
//
// A system call should call begin_op()/end_op() to mark
// its start and end. Usually begin_op() just increments
// the count of in-progress FS system calls and returns.
// But if it thinks the log is close to running out, it
// sleeps until the last outstanding end_op() commits.
//
// The log is a physical re-do log containing disk blocks.
// The on-disk log format:
//   header block, containing block #s for block A, B, C, ...
//   block A
//   block B
//   block C
//   ...
// Log appends are synchronous.

// Contents of the header block, used for both the on-disk header block
// and to keep track in memory of logged block# before commit.
struct logheader {
  int n;
  int block[LOGBLOCKS];
  uint magic; // LOG_MAGIC: nhan biet header hop le
  uint crc;   // CRC32 cua transaction (xem docs/crc-design.md)
};

#define LOG_MAGIC 0x4C4F4743 // chu "LOGC"

struct log {
  struct spinlock lock;
  int start;
  int outstanding; // how many FS sys calls are executing.
  int committing;  // in commit(), please wait.
  int dev;
  int ncommit;
  struct logheader lh;
};
struct log log;

static struct {
  struct spinlock lock;
  struct recstat stats;
} recovery_stats;

void
recstat_read(struct recstat *out)
{
  acquire(&recovery_stats.lock);
  *out = recovery_stats.stats;
  release(&recovery_stats.lock);
}

void
recstat_add_reclaim(uint64 blocks)
{
  acquire(&recovery_stats.lock);
  recovery_stats.stats.reclaimed_inodes++;
  recovery_stats.stats.reclaimed_blocks += blocks;
  release(&recovery_stats.lock);
}

static void recover_from_log(void);
static void commit();

void
initlog(int dev, struct superblock *sb)
{
  if (sizeof(struct logheader) >= BSIZE)
    panic("initlog: too big logheader");

  initlock(&log.lock, "log");
  initlock(&recovery_stats.lock, "recstat");
  log.start = sb->logstart;
  log.dev = dev;
  recover_from_log();
}

// Copy committed blocks from log to their home location
static void
install_trans(int recovering)
{
  int tail;

  for (tail = 0; tail < log.lh.n; tail++) {
    if (recovering) {
      printk("recovering tail %d dst %d\n", tail, log.lh.block[tail]);
    }
    struct buf *lbuf = bread(log.dev, log.start + tail + 1); // read log block
    struct buf *dbuf = bread(log.dev, log.lh.block[tail]);   // read dst
    memmove(dbuf->data, lbuf->data, BSIZE); // copy block to dst
    bwrite(dbuf);                           // write dst to disk
    if (recovering == 0)
      bunpin(dbuf);
    brelse(lbuf);
    brelse(dbuf);
    // Diem crash 3: da chep xong mot block ve vi tri that, con block khac.
    // Khong goi luc recovery de kernel khoi dong lai khong tu crash.
    if (recovering == 0)
      crash_check(CRASH_INSTALL_MID);
  }
}

// Read the log header from disk into the in-memory log header
static void
read_head(void)
{
  struct buf *buf = bread(log.dev, log.start);
  struct logheader *lh = (struct logheader *)(buf->data);
  int i;
  log.lh.n = lh->n;
  log.lh.magic = lh->magic;
  log.lh.crc = lh->crc;
  if (log.lh.n < 0 || log.lh.n > LOGBLOCKS) {
    // header hong: khong doc block[] de tranh ghi ra ngoai mang
    printk("log: bad header n=%d, dropping log\n", log.lh.n);
    log.lh.n = 0;
  }
  for (i = 0; i < log.lh.n; i++) {
    log.lh.block[i] = lh->block[i];
  }
  brelse(buf);
}

// Write in-memory log header to disk.
// This is the true point at which the
// current transaction commits.
static void
write_head(void)
{
  struct buf *buf = bread(log.dev, log.start);
  struct logheader *hb = (struct logheader *)(buf->data);
  int i;
  hb->n = log.lh.n;
  for (i = 0; i < log.lh.n; i++) {
    hb->block[i] = log.lh.block[i];
  }
  hb->magic = LOG_MAGIC;
  hb->crc = log.lh.crc;
  bwrite(buf);
  brelse(buf);
}

// Tinh lai CRC tu header trong bo nho va cac log block tren dia,
// theo dung thu tu da tinh trong write_log(). Tra ve 1 neu khop.
static int
log_crc_ok(void)
{
  uint32 crc;
  int tail;

  crc = crc32(0, &log.lh.n, sizeof(log.lh.n));
  crc = crc32(crc, log.lh.block, sizeof(int) * log.lh.n);
  for (tail = 0; tail < log.lh.n; tail++) {
    struct buf *lbuf = bread(log.dev, log.start + tail + 1);
    crc = crc32(crc, lbuf->data, BSIZE);
    brelse(lbuf);
  }
  return crc == log.lh.crc;
}

static void
recover_from_log(void)
{
  int bad_magic = 0;
  int bad_crc = 0;
  int installed = 0;

  read_head();

  if (log.lh.n > 0) {
    if (log.lh.magic != LOG_MAGIC) {
      printk("log: bad magic, dropping log\n");
      bad_magic = 1;
      log.lh.n = 0;
    } else if (!log_crc_ok()) {
      printk("log: crc mismatch, dropping log\n");
      bad_crc = 1;
      log.lh.n = 0;
    }
  }

  installed = log.lh.n;
  install_trans(1);

  log.lh.n = 0;
  log.lh.crc = 0;
  write_head();

  acquire(&recovery_stats.lock);
  recovery_stats.stats.bad_magic += bad_magic;
  recovery_stats.stats.bad_crc += bad_crc;
  if (installed > 0) {
    recovery_stats.stats.replayed++;
    recovery_stats.stats.installed_blocks += installed;
  }
  release(&recovery_stats.lock);
}

// called at the start of each FS system call.
void
begin_op(void)
{
  acquire(&log.lock);
  while (1) {
    if (log.committing) {
      sleep_prepare(&log);
      release(&log.lock);
      sleep();
      acquire(&log.lock);
    } else if (log.lh.n + (log.outstanding + 1) * MAXOPBLOCKS > LOGBLOCKS) {
      // this op might exhaust log space; wait for commit.
      sleep_prepare(&log);
      release(&log.lock);
      sleep();
      acquire(&log.lock);
    } else {
      log.outstanding += 1;
      release(&log.lock);
      break;
    }
  }
}

// called at the end of each FS system call.
// commits if this was the last outstanding operation.
void
end_op(void)
{
  int do_commit = 0;

  acquire(&log.lock);
  log.outstanding -= 1;
  if (log.committing)
    panic("log.committing");
  if (log.outstanding == 0) {
    do_commit = 1;
    log.committing = 1;
  } else {
    // begin_op() may be waiting for log space,
    // and decrementing log.outstanding has decreased
    // the amount of reserved space.
    wakeup(&log);
  }
  release(&log.lock);

  if (do_commit) {
    // call commit w/o holding locks, since not allowed
    // to sleep with locks.
    commit();
    acquire(&log.lock);
    log.committing = 0;
    log.ncommit += 1;
    wakeup(&log);
    release(&log.lock);
  }
}

// Copy modified blocks from cache to log.
static void
write_log(void)
{
  int tail;
  uint32 crc;

  // CRC: n, danh sach block dich, roi noi dung tung log block.
  crc = crc32(0, &log.lh.n, sizeof(log.lh.n));
  crc = crc32(crc, log.lh.block, sizeof(int) * log.lh.n);

  for (tail = 0; tail < log.lh.n; tail++) {
    struct buf *to = bread(log.dev, log.start + tail + 1); // log block
    struct buf *from = bread(log.dev, log.lh.block[tail]); // cache block
    memmove(to->data, from->data, BSIZE);
    crc = crc32(crc, to->data, BSIZE); // tinh tren ban da chep vao log block
    bwrite(to);                        // write the log
    brelse(from);
    brelse(to);
  }
  log.lh.crc = crc;
}

static void
commit()
{
  if (log.lh.n > 0) {
    write_log(); // Write modified blocks from cache to log
    // Diem crash 1: log block da xuong dia, header chua ghi (chua commit).
    crash_check(CRASH_COMMIT_BEFORE_HDR);
    write_head(); // Write header to disk -- the real commit
    // Diem crash 2: header da xuong dia (da commit), chua install.
    crash_check(CRASH_COMMIT_AFTER_HDR);
    install_trans(0); // Now install writes to home locations
    // Diem crash 5: da install xong, header van n > 0 (chua xoa log).
    crash_check(CRASH_INSTALL_DONE);
    log.lh.n = 0;
    log.lh.crc = 0;
    write_head(); // Erase the transaction from the log
  }
}

// Caller has modified b->data and is done with the buffer.
// Record the block number and pin in the cache by increasing refcnt.
// commit()/write_log() will do the disk write.
//
// log_write() replaces bwrite(); a typical use is:
//   bp = bread(...)
//   modify bp->data[]
//   log_write(bp)
//   brelse(bp)
void
log_write(struct buf *b)
{
  int i;

  acquire(&log.lock);
  if (log.lh.n >= LOGBLOCKS)
    panic("too big a transaction");
  if (log.outstanding < 1)
    panic("log_write outside of trans");

  for (i = 0; i < log.lh.n; i++) {
    if (log.lh.block[i] == b->blockno) // log absorption
      break;
  }
  log.lh.block[i] = b->blockno;
  if (i == log.lh.n) { // Add new block to log?
    bpin(b);
    log.lh.n++;
  }
  release(&log.lock);
}

uint64
sys_sync(void)
{
  acquire(&log.lock);
  if (log.committing || log.outstanding > 0) {
    int n = log.ncommit + 1;
    while (log.ncommit < n) {
      sleep_prepare(&log);
      release(&log.lock);
      sleep();
      acquire(&log.lock);
    }
  }
  release(&log.lock);
  return 0;
}
