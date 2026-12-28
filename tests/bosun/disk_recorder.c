// Runs a program and writes down everything it does to the disk beneath one directory, in order,
// so that power_cut.py can work out what a power cut at each point could leave there. Linux only.
//
//   disk_recorder LOG HOME LAST PROGRAM [ARG...]
//
// One line for each successful call, its fields split by tabs, names relative to HOME, bytes in
// hexadecimal: create NAME; write NAME OFFSET BYTES; sync NAME; move FROM TO; link FROM TO;
// remove NAME; mkdir NAME; rmdir NAME. "say BYTES" is what the program wrote to its standard
// output. "unknown CALL NAME" is a call that changes a file in a way this does not describe: the
// reader must fail on it. The program is killed after line LAST has been written, "say" lines not
// counted (0: never). With LAST below 0 it goes on, but is told that the call on line -LAST failed
// with EIO, although it had its effect. What is in HOME/told is written down but not counted. The
// status is the program's, or 137 if it was killed.
#define _GNU_SOURCE
#include <elf.h>
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ptrace.h>
#include <sys/syscall.h>
#include <sys/uio.h>
#include <sys/user.h>
#include <sys/wait.h>
#include <unistd.h>

#define THREADS 64

struct Call { pid_t tid; int inside; unsigned long long nr, arg[6]; char name[2][2 * PATH_MAX]; int home[2]; long long at; };

static struct Call calls[THREADS];
static FILE *out;
static const char *home;
static size_t home_len;
static long lines, last;

static void die(const char *what) { fprintf(stderr, "disk_recorder: %s: %s\n", what, strerror(errno)); exit(3); }

static struct Call *call_of(pid_t tid) {
    struct Call *spare = NULL;
    for (int i = 0; i < THREADS; i++) {
        if (calls[i].tid == tid) return &calls[i];
        if (!calls[i].tid && !spare) spare = &calls[i];
    }
    if (!spare) { errno = EAGAIN; die("too many threads"); }
    memset(spare, 0, sizeof *spare);
    spare->tid = tid;
    return spare;
}

static void copy(pid_t tid, unsigned long long from, void *to, size_t n) {
    struct iovec here = {to, n}, there = {(void *)(uintptr_t)from, n};
    if (process_vm_readv(tid, &here, 1, &there, 1, 0) != (ssize_t)n) die("reading the program's memory");
}

static void text(pid_t tid, unsigned long long from, char *to) {
    for (size_t i = 0; i < PATH_MAX;) {
        size_t now = 256 - (from + i) % 256;   // never past the page that holds the end
        if (now > PATH_MAX - i) now = PATH_MAX - i;
        copy(tid, from + i, to + i, now);
        if (memchr(to + i, 0, now)) return;
        i += now;
    }
    errno = ENAMETOOLONG;
    die("a name");
}

// Name number k of the call: that of the descriptor fd, with the text at `rel` after it.
static void name(struct Call *c, int k, int fd, unsigned long long rel) {
    char link[64], *to = c->name[k];
    size_t n = 0;
    to[0] = 0;
    if (rel) text(c->tid, rel, to);
    if (to[0] != '/') {
        char tail[PATH_MAX];
        snprintf(tail, sizeof tail, "%s", to);
        if (fd == AT_FDCWD) snprintf(link, sizeof link, "/proc/%d/cwd", c->tid);
        else snprintf(link, sizeof link, "/proc/%d/fd/%d", c->tid, fd);
        ssize_t got = readlink(link, to, PATH_MAX - 1);
        if (got < 0) got = 0;
        n = (size_t)got;
        to[n] = 0;
        if (tail[0]) snprintf(to + n, sizeof c->name[k] - n, "/%s", tail);
    }
    c->home[k] = strncmp(to, home, home_len) == 0 && (to[home_len] == '/' || !to[home_len]);
}

static const char *under(struct Call *c, int k) { return c->name[k][home_len] ? c->name[k] + home_len + 1 : "."; }

static void bytes(pid_t tid, unsigned long long from, size_t n) {
    static unsigned char part[65536];
    while (n) {
        size_t now = n < sizeof part ? n : sizeof part;
        copy(tid, from, part, now);
        for (size_t i = 0; i < now; i++) fprintf(out, "%02x", part[i]);
        from += now;
        n -= now;
    }
}

static int done(struct Call *c) {
    const char *what = under(c, c->home[0] ? 0 : 1);
    putc('\n', out);
    if (ferror(out)) die("the log");
    if (strncmp(what, "told", 4) == 0 && (what[4] == '/' || !what[4])) return 0;
    return ++lines == labs(last);
}

static void give_eio(pid_t tid) {
    struct user_regs_struct regs;
    struct iovec v = {&regs, sizeof regs};
    if (ptrace(PTRACE_GETREGSET, tid, NT_PRSTATUS, &v) != 0) die("the registers");
#if defined(__x86_64__)
    regs.rax = (unsigned long long)-EIO;
#elif defined(__aarch64__)
    regs.regs[0] = (unsigned long long)-EIO;
#else
    errno = ENOSYS;
    die("a failure on this processor");
#endif
    if (ptrace(PTRACE_SETREGSET, tid, NT_PRSTATUS, &v) != 0) die("the registers");
}

static int two(struct Call *c, const char *what) {
    if (!c->home[0] && !c->home[1]) return 0;
    if (!c->home[0] || !c->home[1]) what = "unknown";
    fprintf(out, "%s\t%s\t%s", what, under(c, 0), c->home[1] ? under(c, 1) : "elsewhere");
    return done(c);
}

static int one(struct Call *c, const char *what) {
    if (!c->home[0]) return 0;
    fprintf(out, "%s\t%s", what, under(c, 0));
    return done(c);
}

static int unknown(struct Call *c) {
    if (!c->home[0]) return 0;
    fprintf(out, "unknown\t%llu\t%s", c->nr, under(c, 0));
    return done(c);
}

// Before the call: what it names, while the names are still those.
static void enter(struct Call *c) {
    unsigned long long *a = c->arg;
    c->home[0] = c->home[1] = 0;
    c->at = 0;
    switch (c->nr) {
#ifdef SYS_open
    case SYS_open: case SYS_creat: case SYS_mkdir: case SYS_rmdir: case SYS_unlink: name(c, 0, AT_FDCWD, a[0]); break;
    case SYS_rename: case SYS_link: name(c, 0, AT_FDCWD, a[0]); name(c, 1, AT_FDCWD, a[1]); break;
    case SYS_symlink: name(c, 0, AT_FDCWD, a[1]); break;
#endif
#ifdef SYS_renameat
    case SYS_renameat:
#endif
    case SYS_renameat2: case SYS_linkat: name(c, 0, (int)a[0], a[1]); name(c, 1, (int)a[2], a[3]); break;
    case SYS_openat: case SYS_mkdirat: case SYS_unlinkat: name(c, 0, (int)a[0], a[1]); break;
    case SYS_openat2: name(c, 0, (int)a[0], a[1]); break;
    case SYS_symlinkat: name(c, 0, (int)a[1], a[2]); break;
    case SYS_truncate: name(c, 0, AT_FDCWD, a[0]); break;
    case SYS_write: case SYS_writev: case SYS_pwrite64: case SYS_pwritev: case SYS_pwritev2: case SYS_fsync:
    case SYS_fdatasync: case SYS_ftruncate: case SYS_fallocate: case SYS_sync_file_range: case SYS_syncfs:
        name(c, 0, (int)a[0], 0);
        break;
    case SYS_mmap: if ((a[3] & 1) && (a[2] & 2)) name(c, 0, (int)a[4], 0); break;   // shared and writable
    case SYS_sendfile: name(c, 0, (int)a[0], 0); break;
    case SYS_copy_file_range: case SYS_splice: name(c, 0, (int)a[2], 0); break;
    case SYS_io_uring_setup: snprintf(c->name[0], sizeof c->name[0], "%s", home); c->home[0] = 1; break;
    }
    if (c->nr == SYS_write && c->home[0]) {
        // Where a plain write lands: the descriptor's own offset.
        char path[64], line[128];
        snprintf(path, sizeof path, "/proc/%d/fdinfo/%d", c->tid, (int)a[0]);
        FILE *f = fopen(path, "r");
        if (!f || !fgets(line, sizeof line, f) || sscanf(line, "pos: %lld", &c->at) != 1) die("a file's offset");
        fclose(f);
    }
}

// After the call, which gave r and did not fail. 1: this was the last line wanted.
static int leave(struct Call *c, long long r) {
    unsigned long long *a = c->arg;
    switch (c->nr) {
#ifdef SYS_open
    case SYS_open: return (a[1] & (O_CREAT | O_TRUNC)) == 0 ? 0 : (a[1] & O_EXCL) ? one(c, "create") : unknown(c);
    case SYS_mkdir: return one(c, "mkdir");
    case SYS_rmdir: return one(c, "rmdir");
    case SYS_unlink: return one(c, "remove");
    case SYS_rename: return two(c, "move");
    case SYS_link: return two(c, "link");
#endif
    case SYS_openat:
        if ((a[2] & O_TMPFILE) == O_TMPFILE) return unknown(c);
        return (a[2] & (O_CREAT | O_TRUNC)) == 0 ? 0 : (a[2] & O_EXCL) ? one(c, "create") : unknown(c);
    case SYS_openat2: {
        unsigned long long flags;
        copy(c->tid, a[2], &flags, sizeof flags);
        return (flags & (O_CREAT | O_TRUNC)) == 0 ? 0 : (flags & O_EXCL) ? one(c, "create") : unknown(c);
    }
    case SYS_mkdirat: return one(c, "mkdir");
    case SYS_unlinkat: return one(c, (a[2] & AT_REMOVEDIR) ? "rmdir" : "remove");
#ifdef SYS_renameat
    case SYS_renameat: return two(c, "move");
#endif
    case SYS_renameat2: return two(c, a[4] <= 1 ? "move" : "unknown");
    case SYS_linkat: return two(c, "link");
    case SYS_fsync: case SYS_fdatasync: return one(c, "sync");
    case SYS_write:
        if (c->home[0]) {
            fprintf(out, "write\t%s\t%lld\t", under(c, 0), c->at);
            bytes(c->tid, a[1], (size_t)r);
            return done(c);
        }
        if (a[0] == 1) {
            fprintf(out, "say\t");
            bytes(c->tid, a[1], (size_t)r);
            putc('\n', out);
        }
        return 0;
    case SYS_writev:
        if (a[0] == 1) {
            fprintf(out, "say\t");
            for (unsigned long long i = 0; i < a[2] && r > 0; i++) {
                struct iovec v;
                copy(c->tid, a[1] + i * sizeof v, &v, sizeof v);
                size_t n = v.iov_len < (size_t)r ? v.iov_len : (size_t)r;
                bytes(c->tid, (uintptr_t)v.iov_base, n);
                r -= (long long)n;
            }
            putc('\n', out);
            return 0;
        }
        return unknown(c);
    default: return unknown(c);   // home[0] is set only for the calls that enter() names
    }
}

int main(int argc, char **argv) {
    if (argc < 5) { fprintf(stderr, "usage: disk_recorder LOG HOME LAST PROGRAM [ARG...]\n"); return 2; }
    static char real[PATH_MAX];
    if (!realpath(argv[2], real)) die(argv[2]);
    home = real;
    home_len = strlen(home);
    last = atol(argv[3]);
    if (!(out = fopen(argv[1], "we"))) die(argv[1]);
    pid_t child = fork();
    if (child < 0) die("fork");
    if (child == 0) {
        if (ptrace(PTRACE_TRACEME, 0, 0, 0) != 0) die("ptrace");
        raise(SIGSTOP);
        execvp(argv[4], argv + 4);
        die(argv[4]);
    }
    int status;
    if (waitpid(child, &status, 0) != child || !WIFSTOPPED(status)) die("the program did not start");
    long options = PTRACE_O_TRACESYSGOOD | PTRACE_O_EXITKILL | PTRACE_O_TRACECLONE | PTRACE_O_TRACEFORK | PTRACE_O_TRACEVFORK | PTRACE_O_TRACEEXEC;
    if (ptrace(PTRACE_SETOPTIONS, child, 0, options) != 0) die("ptrace options");
    if (ptrace(PTRACE_SYSCALL, child, 0, 0) != 0) die("ptrace");
    for (;;) {
        pid_t tid = waitpid(-1, &status, __WALL);
        if (tid < 0) die("wait");
        if (WIFEXITED(status) || WIFSIGNALED(status)) {
            call_of(tid)->tid = 0;
            if (tid != child) continue;
            if (fclose(out) != 0) die("the log");
            return WIFEXITED(status) ? WEXITSTATUS(status) : 128 + WTERMSIG(status);
        }
        int signal = WSTOPSIG(status), pass = 0;
        if (signal == (SIGTRAP | 0x80)) {
            struct __ptrace_syscall_info s;
            struct Call *c = call_of(tid);
            if (ptrace(PTRACE_GET_SYSCALL_INFO, tid, sizeof s, &s) <= 0) die("a system call");
            if (s.op == PTRACE_SYSCALL_INFO_ENTRY) {
                c->nr = s.entry.nr;
                for (int i = 0; i < 6; i++) c->arg[i] = s.entry.args[i];
                c->inside = 1;
                enter(c);
            } else if (s.op == PTRACE_SYSCALL_INFO_EXIT && c->inside) {
                c->inside = 0;
                if (!s.exit.is_error && leave(c, s.exit.rval)) {
                    if (last < 0) {
                        give_eio(tid);
                        if (ptrace(PTRACE_SYSCALL, tid, 0, 0) != 0) die("ptrace");
                        continue;
                    }
                    kill(child, SIGKILL);
                    last = 0;
                    continue;
                }
            }
        } else if (signal != SIGTRAP && signal != SIGSTOP) {
            pass = signal;
        }
        if (ptrace(PTRACE_SYSCALL, tid, 0, pass) != 0 && errno != ESRCH) die("ptrace");
    }
}
