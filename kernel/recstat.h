#ifndef XV6_RECSTAT_H
#define XV6_RECSTAT_H

struct recstat {
  uint64 replayed;
  uint64 installed_blocks;
  uint64 bad_magic;
  uint64 bad_crc;
  uint64 reclaimed_inodes;
  uint64 reclaimed_blocks;
};

#endif
