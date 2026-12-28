/* A stand-in for a Mac, for tests only: it loads the executables that `capstanc native --macos` writes and runs them
   on Linux (64-bit ARM, or qemu-aarch64 on another machine). tests/mac/mac.py builds and uses it.

   It does what dyld does with the file (maps the segments, moves the addresses in the list, fills in the functions of
   libSystem) and gives those functions Apple's numbers, structures and calling convention: what a function takes "..."
   comes on the stack, every register that a function may change is changed, and sp must be a multiple of 16. It is an
   independent reading of Apple's headers, not a Mac: only a real one shows that a Mac takes the file.

   MAC_FAULT=NAME makes one thing wrong, to see that the program refuses to start: see `fault`. */
#define _GNU_SOURCE
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/random.h>
#include <netinet/in.h>
#include <linux/futex.h>
#include <pthread.h>
#include <signal.h>
#include <sys/eventfd.h>
#include <sys/resource.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/statfs.h>
#include <sys/syscall.h>
#include <sys/un.h>
#include <time.h>
#include <unistd.h>

extern char **environ;
static __thread int d_errno;
static const char *fault_name = "";
static uint8_t *image;
static uint64_t slide;
struct seg { uint64_t at, size; int prot; } segs[16];
static int nsegs;

static int fault(const char *n) { return strcmp(fault_name, n) == 0; }

static void bad(const char *what) {
    fprintf(stderr, "loader: %s\n", what);
    _exit(99);
}

/* ---- Apple's numbers of errors ---- */
static int to_darwin(int e) {
    static const int m[][2] = {{EAGAIN, 35}, {EDEADLK, 11}, {EINPROGRESS, 36}, {ENOTSOCK, 38}, {ELOOP, 62}, {ENAMETOOLONG, 63},
        {ENOTEMPTY, 66}, {EDQUOT, 69}, {ENOSYS, 78}, {EOVERFLOW, 84}, {EILSEQ, 92}, {EOPNOTSUPP, 102}, {EADDRINUSE, 48},
        {ECONNREFUSED, 61}, {EMSGSIZE, 40}, {EAFNOSUPPORT, 47}, {EADDRNOTAVAIL, 49}, {ENETUNREACH, 51}, {ECONNRESET, 54}, {ENOBUFS, 55},
        {EISCONN, 56}, {ENOTCONN, 57}, {EHOSTUNREACH, 65}, {EALREADY, 37}, {EDESTADDRREQ, 39}, {EPROTONOSUPPORT, 43}, {ETIMEDOUT, 60}, {ESTALE, 70}};
    for (unsigned i = 0; i < sizeof m / sizeof m[0]; i++) if (m[i][0] == e) return m[i][1];
    if (e < 35) return e;
    return 5;
}
static long ret(long r) { if (r == -1) d_errno = to_darwin(errno); return r; }

/* ---- the functions ---- */
static int at_dir(int fd) { return fd == -2 ? AT_FDCWD : fd; }
static int open_flags(int f) {
    static const int m[][2] = {{0x200, O_CREAT}, {0x800, O_EXCL}, {0x20000, O_NOCTTY}, {0x400, O_TRUNC}, {0x8, O_APPEND},
        {0x4, O_NONBLOCK}, {0x100000, O_DIRECTORY}, {0x100, O_NOFOLLOW}, {0x1000000, O_CLOEXEC}};
    int out = f & 3;
    f &= ~3;
    for (unsigned i = 0; i < sizeof m / sizeof m[0]; i++) if (f & m[i][0]) { out |= m[i][1]; f &= ~m[i][0]; }
    if (f) bad("open() with a flag that is not in Apple's fcntl.h");
    return out;
}
struct d_stat {
    int32_t dev; uint16_t mode, nlink; uint64_t ino; uint32_t uid, gid; int32_t rdev, pad;
    int64_t atim[2], mtim[2], ctim[2], btim[2]; int64_t size, blocks; int32_t blksize; uint32_t flags, gen; int32_t spare; int64_t q[2];
};
_Static_assert(sizeof(struct d_stat) == 144, "stat");
static long stat_out(int r, struct stat *s, struct d_stat *d) {
    if (r) return ret(-1);
    memset(d, 0, sizeof *d);
    d->dev = (int32_t)s->st_dev; d->mode = s->st_mode; d->nlink = s->st_nlink; d->ino = s->st_ino; d->uid = s->st_uid; d->gid = s->st_gid;
    d->rdev = (int32_t)s->st_rdev; d->size = s->st_size; d->blocks = s->st_blocks; d->blksize = s->st_blksize;
    d->atim[0] = s->st_atim.tv_sec; d->atim[1] = s->st_atim.tv_nsec;
    d->mtim[0] = s->st_mtim.tv_sec; d->mtim[1] = s->st_mtim.tv_nsec;
    d->ctim[0] = s->st_ctim.tv_sec; d->ctim[1] = s->st_ctim.tv_nsec;
    return 0;
}
static long f_exit(long c) { _exit((int)c); }
static long f_write(long fd, const void *p, long n) { return ret(write((int)fd, p, (size_t)n)); }
static long f_read(long fd, void *p, long n) { return ret(read((int)fd, p, (size_t)n)); }
static int is_shared(long fd);
/* What shared memory holds when the program closes it goes to the file MAC_SHM_OUT. */
static long f_close(long fd) {
    const char *to = getenv("MAC_SHM_OUT");
    struct stat s;
    if (to && is_shared(fd) && !fstat((int)fd, &s)) {
        uint8_t *p = mmap(NULL, (size_t)s.st_size, PROT_READ, MAP_SHARED, (int)fd, 0);
        FILE *f = fopen(to, "wb");
        if (p == MAP_FAILED || !f || fwrite(p, 1, (size_t)s.st_size, f) != (size_t)s.st_size || fclose(f)) bad("shared memory cannot be read back");
    }
    return ret(close((int)fd));
}
static long f_open(const char *p, long f, long mode) { return ret(open(p, open_flags((int)f), (mode_t)mode)); }
/* A Mac has /private/tmp, which /tmp is a link to. */
static long f_openat(long d, const char *p, long f, long mode) {
    if (!strcmp(p, "private")) p = ".";
    return ret(openat(at_dir((int)d), p, open_flags((int)f), (mode_t)mode)); }
static long f_fstat(long fd, struct d_stat *o) { struct stat s; return stat_out(fstat((int)fd, &s), &s, o); }
static long f_fstatat(long d, const char *p, struct d_stat *o, long f) {
    struct stat s;
    if (f & ~0x20L) bad("fstatat() with an unknown flag");
    return stat_out(fstatat(at_dir((int)d), p, &s, f & 0x20 ? AT_SYMLINK_NOFOLLOW : 0), &s, o);
}
static long f_getdirentries64(long fd, uint8_t *out, long n, int64_t *base) {
    uint8_t *tmp = malloc((size_t)n);
    long got = syscall(SYS_getdents64, (int)fd, tmp, n * 3 / 4), at = 0;    /* Apple's entries are the longer */
    if (got < 0) { free(tmp); return ret(-1); }
    *base = 0;
    for (long i = 0; i < got;) {
        uint16_t len; memcpy(&len, tmp + i + 16, 2);
        const char *name = (char *)tmp + i + 19;
        uint16_t nl = (uint16_t)strlen(name), rl = (uint16_t)((21 + nl + 1 + 7) & ~7);
        if (at + rl > n) bad("getdirentries: no room");
        memset(out + at, 0, rl);
        memcpy(out + at, tmp + i, 8);
        memcpy(out + at + 16, &rl, 2);
        memcpy(out + at + 18, &nl, 2);
        out[at + 20] = tmp[i + 18];
        memcpy(out + at + 21, name, nl);
        at += rl; i += len;
    }
    free(tmp);
    return at;
}
/* Shared memory: its size can be set once, and it is not written as a file is. */
static struct { dev_t dev; ino_t ino; } shared[64];
static int nshared;
static int is_shared(long fd) {
    struct stat s;
    if (fstat((int)fd, &s)) return 0;
    for (int i = 0; i < nshared; i++) if (shared[i].dev == s.st_dev && shared[i].ino == s.st_ino) return 1;
    return 0;
}
static long f_mmap(void *a, long n, long prot, long flags, long fd, long off) {
    if (!a && fd >= 0 && prot == 3 && flags == 1 && !(off & 16383) && is_shared(fd)) {
        struct stat s;
        if (fstat((int)fd, &s) || off + n > ((s.st_size + 16383) & ~16383L)) { d_errno = 22; return -1; }
        return ret((long)mmap(NULL, (size_t)n, 3, MAP_SHARED, (int)fd, off));
    }
    if (!a && fd >= 0 && prot == 1 && flags == 1 && !off) return ret((long)mmap(NULL, (size_t)n, 1, MAP_SHARED, (int)fd, 0));
    if (a || fd != -1 || off || (prot & 4) || (flags & ~0x40L) != 0x1002) bad("mmap() asked for something else than new memory");
    return ret((long)mmap(NULL, (size_t)n, (int)prot, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0));
}
static long f_munmap(void *a, long n) { return ret(munmap(a, (size_t)n)); }
static long f_mprotect(void *a, long n, long p) { if (p & 4) bad("mprotect() to executable"); return ret(mprotect(a, (size_t)n, (int)p)); }
static long f_fsync(long fd) { return ret(fsync((int)fd)); }
static long f_getrlimit(long r, struct rlimit *l) {
    if (r != 3) bad("getrlimit() of something else than the stack");
    long v = getrlimit(RLIMIT_STACK, l);
    if (l->rlim_cur == RLIM_INFINITY) l->rlim_cur = INT64_MAX;
    return ret(v);
}
static long f_sysctlbyname(const char *n, uint64_t *out, uint64_t *len, void *a, long b) {
    if (!strcmp(n, "hw.logicalcpu") && *len == 4 && !a && !b) { *(int32_t *)out = (int32_t)sysconf(_SC_NPROCESSORS_ONLN); return 0; }
    if (strcmp(n, "hw.memsize") || *len != 8 || a || b) bad("sysctlbyname()");
    *out = (uint64_t)sysconf(_SC_PHYS_PAGES) * (uint64_t)sysconf(_SC_PAGESIZE);
    return 0;
}
static long f_getentropy(void *p, long n) { return ret(getentropy(p, (size_t)n)); }
static long f_clock_gettime(long c, struct timespec *t) {
    if (c != 0 && c != 6 && c != 8) bad("clock_gettime() of an unknown clock");
    return ret(clock_gettime(c == 0 ? CLOCK_REALTIME : c == 6 ? CLOCK_BOOTTIME : CLOCK_MONOTONIC_RAW, t));
}
static long f_fcntl(long fd, long cmd, long arg) {
    if (cmd == 4) { if (arg != 4) bad("fcntl(F_SETFL)"); return ret(fcntl((int)fd, F_SETFL, O_NONBLOCK)); }
    if (cmd != 1 && cmd != 2 && cmd != 67) bad("fcntl()");
    return ret(fcntl((int)fd, cmd == 1 ? F_GETFD : cmd == 2 ? F_SETFD : F_DUPFD_CLOEXEC, (int)arg));
}
static long f_mkdirat(long d, const char *p, long m) { return ret(mkdirat((int)d, p, (mode_t)m)); }
static long f_unlinkat(long d, const char *p, long f) { if (f & ~0x80L) bad("unlinkat()"); return ret(unlinkat((int)d, p, f ? AT_REMOVEDIR : 0)); }
static long f_renameat(long a, const char *p, long b, const char *q) { return ret(renameat((int)a, p, (int)b, q)); }
static long f_linkat(long a, const char *p, long b, const char *q, long f) { if (f) bad("linkat()"); return ret(linkat((int)a, p, (int)b, q, 0)); }
static long f_renameatx_np(long a, const char *p, long b, const char *q, long f) {
    if (f != 2 && f != 4) bad("renameatx_np()");
    if (fault("noswap")) { errno = EOPNOTSUPP; return ret(-1); }
    return ret(syscall(SYS_renameat2, (int)a, p, (int)b, q, f == 4 ? 1 : 2));
}
static long f_poll(struct pollfd *p, long n, long t) { return ret(poll(p, (nfds_t)n, (int)t)); }
static long f_shm_open(const char *n, long flags, long mode) {
    if (flags != 0xa02 || mode != 0600 || n[0] != '/' || strlen(n) > 30 || strchr(n + 1, '/')) bad("shm_open()");
    if (fault("noshm")) { d_errno = 24; return -1; }
    return ret(shm_open(n, O_RDWR | O_CREAT | O_EXCL, 0600));
}
static long f_shm_unlink(const char *n) { return ret(shm_unlink(n)); }
static long f_ftruncate(long fd, long n) {
    struct stat s;
    if (fstat((int)fd, &s) == 0 && s.st_nlink == 0) {
        if (s.st_size && !fault("noseal")) { d_errno = 22; return -1; }
        if (nshared < 64) { shared[nshared].dev = s.st_dev; shared[nshared++].ino = s.st_ino; }
    }
    return ret(ftruncate((int)fd, n));
}
static long f_pwrite(long fd, const void *p, long n, long o) { if (is_shared(fd)) { d_errno = 6; return -1; } return ret(pwrite((int)fd, p, (size_t)n, o)); }
static long f_error(void) { return (long)&d_errno; }
static long f_getpid(void) { return getpid(); }
static long f_geteuid(void) { return geteuid(); }
static long f_issetugid(void) { return fault("setuid"); }
static long f_csops(long pid, long op, uint32_t *out, long n) {
    if (pid != getpid() || op != 0 || n != 4) bad("csops()");
    if (fault("unsigned")) { d_errno = 22; return -1; }
    *out = fault("soft") ? 0x2 : 0x22010003;
    return 0;
}
/* a library of the system, and dyld itself */
static struct { uint32_t h[8]; uint64_t cmd[9]; } cached = {{0xfeedfacf, 0x0100000c, 2, 6, 1, 72, 0x80000085, 0}, {0x4800000019ull, 0x545845545f5full, 0, 0, 0, 0, 0, 0x500000005ull, 0}},
    dyld = {{0xfeedfacf, 0x0100000c, 2, 7, 1, 72, 0x85, 0}, {0x4800000019ull, 0x545845545f5full, 0, 0, 0, 0, 0, 0x500000005ull, 0}};
static long f_image_count(void) { return 3; }
static long f_image_header(long i) {
    if (fault("inserted")) cached.h[6] = 0x85;
    if (fault("wxlibrary")) cached.cmd[7] = 0x500000007ull;
    if (fault("lost") && i == 1) return (long)&cached;
    return i == 0 ? (long)&cached : i == 1 ? (long)image : i == 2 ? (long)&dyld : 0;
}
static long f_image_slide(long i) { return i == 1 && !fault("noslide") ? (long)slide : 0; }
static long f_image_name(long i) { return (long)(i == 0 ? "/usr/lib/system/libsystem_c.dylib" : i == 1 ? "program" : i == 2 ? "/usr/lib/dyld" : NULL); }
static long f_main_header(void) { return (long)image; }
static long f_strcmp(const char *a, const char *b) { return strcmp(a, b); }
/* The program's own segments, then a map within the map with one region in it. */
static long f_region(long task, uint64_t *addr, uint64_t *size, uint32_t *depth, uint8_t *info, uint32_t *count) {
    if (task != 515 || *count != 19) bad("mach_vm_region_recurse()");
    if (fault("noregions")) return 5;
    memset(info, 0, 76);
    for (int i = 0; i < nsegs; i++) {
        if (*addr < segs[i].at + segs[i].size && segs[i].prot) {
            *addr = segs[i].at; *size = segs[i].size; *depth = 0;
            info[0] = (uint8_t)segs[i].prot;
            if (fault("wxmemory") && i == nsegs - 1) info[0] = 7;
            return 0;
        }
    }
    if (*addr < 0x180000000ull + 0x4000000) {
        uint64_t at = 0x180000000ull;
        if (*addr > at) at = *addr;
        *addr = at;
        if (*depth == 0) { *size = 0x4000000; info[0] = 1; info[48] = 1; return 0; }
        *depth = fault("deep") ? *depth : 1;
        info[0] = 5;
        if (fault("deep")) info[48] = 1;
        if (fault("wxsubmap") && at >= 0x182000000ull) info[0] = 6;
        *size = 0x100000;
        return 0;
    }
    return 1;
}
/* ---- sockets ---- */
static uint8_t quiet[1024];                                 /* SO_NOSIGPIPE of each */
static int over_ipv4;                                       /* ::1 is 127.0.0.1, on a machine without IPv6 */
static long f_socket(long family, long kind, long protocol) {
    if ((family != 30 && family != 2) || (kind != 1 && kind != 2) || protocol) bad("socket()");
    if (fault("nosocket")) { d_errno = 78; return -1; }
    int fd = socket(family == 30 ? AF_INET6 : AF_INET, (int)kind, 0);
    over_ipv4 = fd < 0 && family == 30 && errno == EAFNOSUPPORT && getenv("MAC_NET6_AS_4");
    if (over_ipv4) fd = socket(AF_INET, (int)kind, 0);
    if (fd >= 1024) bad("too many files for the stand-in");
    if (fd >= 0) quiet[fd] = 0;
    return ret(fd);
}
static long f_connect(long fd, const uint8_t *a, uint32_t n) {
    struct sockaddr_storage to;
    if (!(n == 28 && a[0] == 28 && a[1] == 30) && !(n == 16 && a[0] == 16 && a[1] == 2)) bad("connect() to what is no address on a Mac");
    int flags = fcntl((int)fd, F_GETFL), closes = fcntl((int)fd, F_GETFD);
    if (!(flags & O_NONBLOCK) || !(closes & FD_CLOEXEC) || !quiet[fd]) bad("connect() of a socket that waits, stays open or raises a signal");
    memcpy(&to, a, n);
    to.ss_family = a[1] == 30 ? AF_INET6 : AF_INET;
    if (a[1] == 30 && over_ipv4) {
        struct sockaddr_in6 *six = (struct sockaddr_in6 *)&to;
        struct sockaddr_in four = {.sin_family = AF_INET, .sin_port = six->sin6_port, .sin_addr = {htonl(INADDR_LOOPBACK)}};
        if (memcmp(&six->sin6_addr, &in6addr_loopback, 16) || six->sin6_flowinfo || six->sin6_scope_id) bad("connect() to another than ::1");
        memcpy(&to, &four, n = sizeof four);
    }
    return ret(connect((int)fd, (struct sockaddr *)&to, n));
}
static long f_setsockopt(long fd, long level, long name, const int *v, uint32_t n) {
    if (level != 0xffff || n != 4 || *v == 0) bad("setsockopt()");
    if (name == 0x1022) { if (fault("nooption")) { d_errno = 22; return -1; } quiet[fd] = 1; return 0; }
    if (name != 0x1001) bad("setsockopt() of an unknown option");
    return ret(setsockopt((int)fd, SOL_SOCKET, SO_SNDBUF, v, n));
}
static long f_getsockopt(long fd, long level, long name, int *v, uint32_t *n) {
    if (level != 0xffff || name != 0x1007 || *n != 4) bad("getsockopt()");
    long r = getsockopt((int)fd, SOL_SOCKET, SO_ERROR, v, n);
    if (*v) *v = to_darwin(*v);
    return ret(r);
}
static long f_send(long fd, const void *p, long n, long flags) {
    if (flags != 0x80) bad("send()");
    return ret(send((int)fd, p, (size_t)n, MSG_DONTWAIT | (quiet[fd] ? MSG_NOSIGNAL : 0)));
}
struct d_msghdr { void *name; uint32_t namelen, p1; struct iovec *iov; int32_t iovlen, p2; void *control; uint32_t controllen; int32_t flags; };
static long f_recvmsg(long fd, struct d_msghdr *m, long flags) {
    if (flags != 0x80 || m->name || m->namelen || m->iovlen != 1 || !m->control != !m->controllen) bad("recvmsg()");
    struct msghdr h = {0};
    union { struct cmsghdr c; uint8_t room[128]; } beside;
    h.msg_iov = m->iov; h.msg_iovlen = 1;
    if (m->control) { h.msg_control = &beside; h.msg_controllen = sizeof beside; }
    long r = recvmsg((int)fd, &h, MSG_DONTWAIT);
    m->flags = (h.msg_flags & MSG_TRUNC ? 0x10 : 0) | (h.msg_flags & MSG_CTRUNC ? 0x20 : 0) | 0x8;     /* and one that the program does not know */
    struct cmsghdr *c = r >= 0 && m->control ? CMSG_FIRSTHDR(&h) : NULL;
    m->controllen = 0;
    if (c) {                                                /* files: Apple's header is 12 bytes */
        uint32_t *to = m->control, n = (uint32_t)(c->cmsg_len - CMSG_LEN(0));
        to[0] = 12 + n; to[1] = 0xffff; to[2] = 1;
        memcpy(to + 3, CMSG_DATA(c), n);
        m->controllen = 12 + n;
    }
    return ret(r);
}
/* one file beside the bytes */
static long f_sendmsg(long fd, struct d_msghdr *m, long flags) {
    uint32_t *from = m->control;
    if (flags != 0x80 || m->name || m->namelen || m->iovlen != 1 || m->controllen != 16 || from[0] != 16 || from[1] != 0xffff || from[2] != 1) bad("sendmsg()");
    struct msghdr h = {0};
    union { struct cmsghdr c; uint8_t room[CMSG_SPACE(4)]; } beside;
    memset(&beside, 0, sizeof beside);
    h.msg_iov = m->iov; h.msg_iovlen = 1; h.msg_control = &beside; h.msg_controllen = sizeof beside;
    beside.c.cmsg_len = CMSG_LEN(4); beside.c.cmsg_level = SOL_SOCKET; beside.c.cmsg_type = SCM_RIGHTS;
    memcpy(CMSG_DATA(&beside.c), from + 3, 4);
    return ret(sendmsg((int)fd, &h, MSG_DONTWAIT | (quiet[fd] ? MSG_NOSIGNAL : 0)));
}
#include "window.h"
/* ---- threads ---- */
static long f_pause(void) { return ret(pause()); }
static long f_pthread_create(uint64_t *t, void *how, void *(*f)(void *), void *with) {
    pthread_t made;
    if (how) bad("pthread_create() with attributes");
    if (fault("nothread")) return 35;
    int r = pthread_create(&made, NULL, f, with);
    *t = (uint64_t)made;
    return r ? to_darwin(r) : 0;
}
static long f_pthread_detach(uint64_t t) { return pthread_detach((pthread_t)t) ? 3 : 0; }
static long f_pthread_exit(void *with) { pthread_exit(with); }
static long f_wait(uint32_t *at, uint64_t v, long size, long flags) {
    if (size != 4 || flags || v >> 32 || (uint64_t)at % 4) bad("os_sync_wait_on_address()");
    long r = syscall(SYS_futex, at, FUTEX_WAIT_PRIVATE, (uint32_t)v, NULL, NULL, 0);
    if (r < 0 && errno == EAGAIN) return 0;                 /* another value: it did not wait */
    return ret(r);
}
static long wake(uint32_t *at, long size, long flags, int n) {
    if (size != 4 || flags) bad("os_sync_wake_by_address()");
    if (syscall(SYS_futex, at, FUTEX_WAKE_PRIVATE, n, NULL, NULL, 0) > 0) return 0;
    d_errno = 2;                                            /* nobody waits */
    return -1;
}
static long f_wake_any(uint32_t *at, long size, long flags) { return wake(at, size, flags, 1); }
static long f_wake_all(uint32_t *at, long size, long flags) { return wake(at, size, flags, INT32_MAX); }
/* A kqueue with one event of the program's own: an eventfd here. */
struct d_kevent { uint64_t ident; int16_t filter; uint16_t flags; uint32_t fflags; int64_t data; void *udata; };
static long f_kqueue(void) { if (fault("noqueue")) { d_errno = 24; return -1; } return ret(eventfd(0, EFD_CLOEXEC | EFD_NONBLOCK)); }
static long f_kevent(long fd, const struct d_kevent *c, long nc, struct d_kevent *e, long ne, const struct timespec *t) {
    uint64_t v = 1;
    if (nc == 1 && ne == 0 && !e && c->ident == 0 && c->filter == -10 && !c->data && !c->udata) {
        if (c->flags == 0x21 && !c->fflags) return 0;
        if (!c->flags && c->fflags == 0x01000000) return write((int)fd, &v, 8) == 8 ? 0 : ret(-1);
    }
    if (nc || c || ne != 1 || !e || !t || t->tv_sec || t->tv_nsec) bad("kevent()");
    if (read((int)fd, &v, 8) != 8) return 0;
    *e = (struct d_kevent){0, -10, 0x20, 0, 0, NULL};
    return 1;
}
static uint32_t f_task = 515;
static long f_fstatfs(long fd, uint8_t *o) {
    struct statfs s;
    if (fstatfs((int)fd, &s)) return ret(-1);
    memset(o, 0, 2168);
    memcpy(o + 48, &s.f_fsid, 8);
    strcpy((char *)o + 88, "/");
    char p[64], t[4096];
    snprintf(p, sizeof p, "/proc/self/fd/%d", (int)fd);
    ssize_t k = readlink(p, t, sizeof t - 1);
    if (k > 0) { t[k] = 0; if (strstr(t, "/other-mount")) strcpy((char *)o + 88, "/elsewhere"); }
    return 0;
}

/* A call as Apple's compiler makes it: `stack` says which argument comes on the stack. */
static long f_dlsym(long where, const char *name);
static const struct { const char *name; void *f; int stack; } functions[] = {
    {"_exit", f_exit, 0}, {"write", f_write, 0}, {"read", f_read, 0}, {"close", f_close, 0}, {"open", f_open, 2}, {"openat", f_openat, 3},
    {"fstat", f_fstat, 0}, {"fstatat", f_fstatat, 0}, {"__getdirentries64", f_getdirentries64, 0}, {"mmap", f_mmap, 0}, {"munmap", f_munmap, 0},
    {"mprotect", f_mprotect, 0}, {"fsync", f_fsync, 0}, {"getrlimit", f_getrlimit, 0}, {"sysctlbyname", f_sysctlbyname, 0},
    {"getentropy", f_getentropy, 0}, {"clock_gettime", f_clock_gettime, 0}, {"fcntl", f_fcntl, 2}, {"mkdirat", f_mkdirat, 0},
    {"unlinkat", f_unlinkat, 0}, {"renameat", f_renameat, 0}, {"linkat", f_linkat, 0}, {"renameatx_np", f_renameatx_np, 0}, {"poll", f_poll, 0},
    {"socket", f_socket, 0}, {"connect", f_connect, 0}, {"setsockopt", f_setsockopt, 0}, {"getsockopt", f_getsockopt, 0}, {"send", f_send, 0},
    {"recvmsg", f_recvmsg, 0}, {"shm_open", f_shm_open, 2}, {"shm_unlink", f_shm_unlink, 0},
    {"sendmsg", f_sendmsg, 0}, {"dlsym", f_dlsym, 0},
    {"pause", f_pause, 0}, {"kqueue", f_kqueue, 0}, {"kevent", f_kevent, 0}, {"pthread_create", f_pthread_create, 0},
    {"pthread_detach", f_pthread_detach, 0}, {"pthread_exit", f_pthread_exit, 0}, {"os_sync_wait_on_address", f_wait, 0},
    {"os_sync_wake_by_address_any", f_wake_any, 0}, {"os_sync_wake_by_address_all", f_wake_all, 0},
    {"ftruncate", f_ftruncate, 0}, {"pwrite", f_pwrite, 0}, {"__error", f_error, 0}, {"getpid", f_getpid, 0}, {"geteuid", f_geteuid, 0},
    {"issetugid", f_issetugid, 0}, {"csops", f_csops, 0}, {"_dyld_image_count", f_image_count, 0}, {"_dyld_get_image_header", f_image_header, 0},
    {"_dyld_get_image_vmaddr_slide", f_image_slide, 0}, {"_dyld_get_image_name", f_image_name, 0}, {"_NSGetMachExecuteHeader", f_main_header, 0},
    {"strcmp", f_strcmp, 0}, {"mach_vm_region_recurse", f_region, 0}, {"fstatfs", f_fstatfs, 0}, {"mach_task_self_", &f_task, -1}, WINDOW_FUNCTIONS};
#define N ((int)(sizeof functions / sizeof functions[0]))

/* The address the program calls for a function it has, whether it was linked or asked for by name. */
extern uint8_t entries[];
extern int32_t stacks[];
extern void *targets[];
static uint64_t entry_of(const char *name) {
    int k = 0;
    while (k < N && strcmp(functions[k].name, name)) k++;
    if (k == N) { fprintf(stderr, "loader: libSystem has no %s\n", name); _exit(99); }
    stacks[k] = functions[k].stack; targets[k] = functions[k].f;
    return functions[k].stack < 0 ? (uint64_t)functions[k].f : (uint64_t)(entries + 16 * k);
}
static long f_dlsym(long where, const char *name) {
    if (where != -2) bad("dlsym()");
    return (long)entry_of(name);
}

/* One entry of 32 bytes for each function: x17 = its number, then the common part, which moves the argument from the
   stack, makes the call, and afterwards spoils every register that a function may change. */
__asm__(".text\n.balign 16\n.globl entries\nentries:\n"
        ".set i, 0\n.rept 128\nmov x17, #i\nb common\n.balign 16\n.set i, i + 1\n.endr\n"
        "common:\n"
        "mov x16, sp\ntst x16, #15\nb.ne unaligned\n"
        "stp x29, x30, [sp, #-32]!\nstr x16, [sp, #16]\nmov x29, sp\n"
        "adrp x9, stacks\nadd x9, x9, :lo12:stacks\nldr w10, [x9, x17, lsl #2]\n"
        "cmp w10, #2\nb.ne 1f\nmov x2, #-1\nldr x2, [x16]\n1: cmp w10, #3\nb.ne 2f\nldr x3, [x16]\n2:\n"
        "adrp x9, on_stack\nadd x9, x9, :lo12:on_stack\nstr x16, [x9]\n"
        "adrp x9, targets\nadd x9, x9, :lo12:targets\nldr x9, [x9, x17, lsl #3]\nblr x9\n"
        "adrp x9, fractions\nadd x9, x9, :lo12:fractions\nldp d0, d1, [x9]\nldp d2, d3, [x9, #16]\n"
        "ldp x29, x30, [sp], #32\n"
        "movn x1, #0x1111, lsl #32\nmov x2, x1\nmov x3, x1\nmov x4, x1\nmov x5, x1\nmov x6, x1\nmov x7, x1\nmov x8, x1\nmov x9, x1\n"
        "mov x10, x1\nmov x11, x1\nmov x12, x1\nmov x13, x1\nmov x14, x1\nmov x15, x1\nmov x16, x1\nmov x17, x1\nmov x18, x1\n"
        "ret\n"
        "unaligned: bl unaligned_c\n");
int32_t stacks[128];
void *targets[128];
__attribute__((used)) void unaligned_c(void) { bad("sp is not a multiple of 16"); }

static uint32_t r32(const uint8_t *p) { uint32_t v; memcpy(&v, p, 4); return v; }
static uint64_t r64(const uint8_t *p) { uint64_t v; memcpy(&v, p, 8); return v; }

int main(int argc, char **argv) {
    if (argc < 2) bad("which program?");
    const char *f = getenv("MAC_FAULT");
    if (f) { fault_name = f; unsetenv("MAC_FAULT"); }
    program = argv[1];
    if (getenv("MAC_ARGV0")) { argv[1] = strdup(getenv("MAC_ARGV0")); unsetenv("MAC_ARGV0"); }
    int fd = open(program, O_RDONLY);
    struct stat st;
    if (fd < 0 || fstat(fd, &st)) bad("the program cannot be read");
    uint8_t *file = mmap(NULL, (size_t)st.st_size, PROT_READ, MAP_PRIVATE, fd, 0);
    close(fd);
    if (r32(file) != 0xfeedfacf || r32(file + 4) != 0x0100000c) bad("not a program for 64-bit ARM");
    uint32_t rnd;
    if (getentropy(&rnd, 4)) bad("no randomness");
    slide = (uint64_t)(rnd % 0x1000 + 1) * 0x4000;
    uint64_t base = 0x100000000ull, entry = 0;
    const uint8_t *fix = NULL;
    const uint8_t *c = file + 32;
    uint64_t off[16];
    int constant = -1;
    for (uint32_t k = 0; k < r32(file + 16); k++, c += r32(c + 4)) {
        uint32_t cmd = r32(c);
        if (cmd == 0x19) {
            segs[nsegs].at = r64(c + 24); segs[nsegs].size = r64(c + 32); segs[nsegs].prot = (int)r32(c + 60);
            off[nsegs] = r64(c + 40);
            if (r32(c + 68) & 0x10) constant = nsegs;
            if (r64(c + 48) > segs[nsegs].size || off[nsegs] + r64(c + 48) > (uint64_t)st.st_size) bad("a segment past the end of the file");
            if (segs[nsegs].prot) {
                segs[nsegs].at += slide;
                if (segs[nsegs].size) {
                    if (segs[nsegs].at % 0x4000 || off[nsegs] % 0x4000) bad("a segment that is not at a page");
                    uint8_t *m = mmap((void *)segs[nsegs].at, segs[nsegs].size, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED_NOREPLACE, -1, 0);
                    if (m == MAP_FAILED) bad("no room for a segment");
                    memcpy(m, file + off[nsegs], r64(c + 48));
                }
            }
            nsegs++;
        } else if (cmd == 0x80000034) fix = file + r32(c + 8);
        else if (cmd == 0x80000028) entry = r64(c + 8);
    }
    image = (uint8_t *)(base + slide);
    if (!fix || !entry) bad("no list of addresses, or no way in");
    /* the addresses */
    const uint8_t *starts = fix + r32(fix + 4), *imports = fix + r32(fix + 8), *names = fix + r32(fix + 12);
    if (r32(starts) != (uint32_t)nsegs) bad("the list of addresses has another number of segments");
    for (int i = 0; i < nsegs; i++) {
        if (!r32(starts + 4 + 4 * i)) continue;
        const uint8_t *s = starts + r32(starts + 4 + 4 * i);
        uint16_t pages, format; memcpy(&pages, s + 20, 2); memcpy(&format, s + 6, 2);
        if (format != 6 || r64(s + 8) + base + slide != segs[i].at) bad("the start of a segment's addresses");
        for (int p = 0; p < pages; p++) {
            uint16_t first; memcpy(&first, s + 22 + 2 * p, 2);
            if (first == 0xffff) continue;
            uint8_t *at = image + r64(s + 8) + (uint64_t)p * 0x4000 + first;
            for (;;) {
                uint64_t v = r64(at), to;
                if (v >> 63) {
                    uint32_t ord = (uint32_t)(v & 0xffffff);
                    if (ord >= r32(fix + 16)) bad("an import that is not in the list");
                    const char *name = (const char *)names + (r32(imports + 4 * ord) >> 9);
                    if ((r32(imports + 4 * ord) & 0xff) != 1) bad("an import from another library");
                    if (name[0] != '_') bad("an import without its _");
                    to = entry_of(name + 1);
                } else to = (v & 0xfffffffffull) + (uint64_t)image;
                memcpy(at, &to, 8);
                if (!((v >> 51) & 0xfff)) break;
                at += 4 * ((v >> 51) & 0xfff);
            }
        }
    }
    for (int i = 0; i < nsegs; i++)
        if (segs[i].prot && segs[i].size) {
            int p = i == constant ? 1 : segs[i].prot;
            segs[i].prot = p;
            if (mprotect((void *)segs[i].at, segs[i].size, p)) bad("mprotect");
        }
    if (fault("nostack")) { mprotect(image, 0x4000, 3); uint32_t *fl = (uint32_t *)(image + 24); *fl |= 0x20000; mprotect(image, 0x4000, 5); }
    if (fault("nopie")) { mprotect(image, 0x4000, 3); uint32_t *fl = (uint32_t *)(image + 24); *fl &= ~0x200000u; mprotect(image, 0x4000, 5); }
    if (fault("unrestricted")) {
        mprotect(image, 0x4000, 3);
        for (int i = 0; i < 0x1000; i++) if (!memcmp(image + i, "__RESTRICT", 10)) image[i + 2] = 'X';
        mprotect(image, 0x4000, 5);
    }
    __builtin___clear_cache((char *)image, (char *)image + segs[1].size);
    int (*start)(int, char **, char **) = (int (*)(int, char **, char **))(image + entry);
    start(argc - 1, argv + 1, environ);
    bad("the program came back");
}
