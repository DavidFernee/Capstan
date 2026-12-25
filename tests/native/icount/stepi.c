/* Counts the instructions a program executes by single-stepping it with ptrace: one
   PTRACE_SINGLESTEP per instruction (an iteration of a rep-prefixed string instruction is a
   step of its own), the last being the exit system call. ASLR is left as the system has it.
   Prints "steps status" as the last line of standard output, after anything the program printed.
   Used by tests/native/icount.py. */
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <sys/ptrace.h>
#include <sys/wait.h>
int main(int argc, char **argv) {
    if (argc < 2) { fprintf(stderr, "usage: stepi program [args]\n"); return 2; }
    pid_t pid = fork();
    if (pid < 0) { perror("fork"); return 2; }
    if (pid == 0) {
        if (ptrace(PTRACE_TRACEME, 0, 0, 0) < 0) { perror("ptrace"); _exit(126); }
        execv(argv[1], argv + 1);
        perror("execv");
        _exit(127);
    }
    int st;
    if (waitpid(pid, &st, 0) < 0 || !WIFSTOPPED(st)) { fprintf(stderr, "stepi: the program did not stop at exec\n"); return 2; }
    unsigned long long n = 0;
    for (;;) {
        if (ptrace(PTRACE_SINGLESTEP, pid, 0, 0) < 0) { perror("stepi: PTRACE_SINGLESTEP"); return 2; }
        n++;
        if (waitpid(pid, &st, 0) < 0) { perror("waitpid"); return 2; }
        if (WIFEXITED(st)) { break; }
        if (WIFSIGNALED(st)) { fprintf(stderr, "stepi: killed by signal %d\n", WTERMSIG(st)); return 2; }
        if (WIFSTOPPED(st) && WSTOPSIG(st) != SIGTRAP) { fprintf(stderr, "stepi: stopped by signal %d\n", WSTOPSIG(st)); return 2; }
    }
    printf("%llu %d\n", n, WEXITSTATUS(st));
    return 0;
}
