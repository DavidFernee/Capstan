/* The machine's flash chips, kept in a file: what Schooner saves is still there when the machine starts again.
 *
 * They are the two that QEMU's `virt` board has side by side, 16 bits each, which kernel/storage_flash.cap works with Intel's
 * commands: 64 MiB in sectors of 256 KiB. They answer together, so both must be told the same.
 *
 * The file has one page that says what it is, and then what the chips keep, with every bit turned over: an erased chip is all
 * ones, and so a new file is all zeros and takes no room. Each change goes to the file at once. macOS may still put changes on the
 * disk in another order, so when the chips are asked for their status after a change (0x70), they say that they are busy until
 * macOS says that all of it is on the disk. Whoever waits for that can rely on the order, also when the Mac itself loses power.
 *
 * This file has nothing of macOS in it but fcntl's number below, so that tests/helm/flash_chip.py can try it on Linux. */
#include "board.h"

extern int open(const char *, int, ...);
extern int fcntl(int, int, ...);
extern int ftruncate(int, long long);
extern long pread(int, void *, usize, long long);
extern long pwrite(int, const void *, usize, long long);
extern int pthread_create(void **, const void *, void *(*)(void *), void *);
extern int pthread_detach(void *);

#ifdef __APPLE__
#define OPEN_ALONE (2 | 4 | 0x20 | 0x200)       /* read and write, do not wait, nobody else at the same time, make it if need be */
#define TO_THE_DISK 51                          /* F_FULLFSYNC */
#else
#define OPEN_ALONE (2 | 0100)
#define TO_THE_DISK 1
#endif

#define HEAD 4096
#define SECTOR 0x40000
#define BOTH 0x10001u
enum { KEPT, QUERY, STATUS };
enum { NOTHING, A_WORD, SURE };

static u32 kept[FLASH_BYTES / 4];               /* turned over, as in the file */
static int file = -1, shows = KEPT, next = NOTHING, wrong, changed, wanted;
static int syncing, sync_failed;                /* the other thread writes these */
static const char mark[32] = "Schooner's flash chips, form 1\n";

static void on_disk(int status) { if (status != 0) { wrong = 1; } }

void flash_open(const char *path) {
    char head[sizeof mark];
    file = open(path, OPEN_ALONE, 0600);
    if (file < 0) { stop("the storage file cannot be opened, or another machine has it", 0); }
    long there = pread(file, head, sizeof head, 0);
    if (there == 0) {                           /* new. Its length comes first: a file cut off here is refused, not taken for a chip */
        if (ftruncate(file, HEAD + FLASH_BYTES) != 0 || pwrite(file, mark, sizeof mark, 0) != sizeof mark || fcntl(file, TO_THE_DISK) < 0) { stop("the storage file cannot be made", 0); }
    } else if (there != sizeof head || __builtin_memcmp(head, mark, sizeof mark) != 0) {
        stop("that is not a storage file, and it was left as it is", 0);
    }
    for (usize n = 0; n < FLASH_BYTES;) {
        long some = pread(file, (u8 *)kept + n, FLASH_BYTES - n, (long long)(HEAD + n));
        if (some <= 0) { stop("the storage file is not whole, and it was left as it is", n); }
        n += (usize)some;
    }
}

int flash_there(void) { return file >= 0; }

static void keep(u32 at, usize bytes) {
    on_disk(pwrite(file, (u8 *)kept + at, bytes, HEAD + (long long)at) != (long)bytes);
    changed = 1;
}

static void *sync_file(void *unused) {
    (void)unused;
    if (fcntl(file, TO_THE_DISK) < 0) { __atomic_store_n(&sync_failed, 1, __ATOMIC_SEQ_CST); }
    __atomic_store_n(&syncing, 0, __ATOMIC_SEQ_CST);
    return 0;
}

static void begin_sync(void) {
    void *thread = 0;
    changed = 0;
    __atomic_store_n(&syncing, 1, __ATOMIC_SEQ_CST);
    if (pthread_create(&thread, 0, sync_file, 0) != 0) {
        sync_file(0);
    } else {
        pthread_detach(thread);
    }
}

static u32 status(void) {
    if (__atomic_load_n(&syncing, __ATOMIC_SEQ_CST)) { return 0; }
    if (wanted && changed) {
        begin_sync();
        return 0;
    }
    wanted = 0;
    if (__atomic_load_n(&sync_failed, __ATOMIC_SEQ_CST)) { wrong = 1; }
    return (wrong ? 0x90 : 0x80) * BOTH;        /* ready, and whether something could not be kept. That stays so until the next start. */
}

/* What each chip says of itself, as far as a driver needs it: "QRY", Intel's commands, 32 MiB, one kind of sector. */
static u32 query(u32 word) {
    static const u8 says[] = {'Q', 'R', 'Y', 1, 0};
    u32 v = 0;
    if (word >= 0x10 && word < 0x10 + sizeof says) { v = says[word - 0x10]; }
    if (word == 0x27) { v = 25; }               /* 2 to the power of 25 bytes */
    if (word == 0x28) { v = 1; }                /* 16 bits wide */
    if (word == 0x2c) { v = 1; }
    if (word == 0x2d) { v = FLASH_BYTES / SECTOR - 1; }
    if (word == 0x30) { v = 2; }                /* 128 KiB in each, in units of 256 bytes: 0x200 */
    return v * BOTH;
}

u32 flash_read(u32 at) {
    if (shows == KEPT) { return ~kept[at / 4]; }
    return shows == QUERY ? query(at / 4) : status();
}

void flash_write(u32 at, u32 v) {
    if (next == A_WORD) {                       /* a word can only lose ones */
        next = NOTHING;
        kept[at / 4] |= ~v;
        keep(at / 4 * 4, 4);
        return;
    }
    if ((v & 0xffff) != v >> 16) { stop("the two flash chips were told different things, at", at); }
    v &= 0xff;
    if (next == SURE) {
        next = NOTHING;
        if (v == 0xd0) {
            __builtin_memset((u8 *)kept + at / SECTOR * SECTOR, 0, SECTOR);
            keep(at / SECTOR * SECTOR, SECTOR);
        } else {
            wrong = 1;
        }
        return;
    }
    shows = STATUS;
    switch (v) {
    case 0xff: shows = KEPT; break;
    case 0x98: shows = QUERY; break;
    case 0x40: next = A_WORD; break;
    case 0x20: next = SURE; break;
    case 0x70: wanted = 1; break;
    case 0x50: break;                           /* forget what went wrong: what the file could not keep is not forgotten */
    default: stop("the flash chips do not know this command", v);
    }
}
