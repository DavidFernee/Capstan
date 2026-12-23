# ASLR and DEP before any program code, for the CCAM native routes (decisions 4, 5, 9, 12 and
# 17 of 15 December 2026 and later; docs/architecture/DECISIONS-2026-12-15.md).
#
# The CCAM route (`capstan native`, through the assembler and linker) and `--direct` write
# executables with no runtime of their own. bin/capstan gives every one of them this code as its
# entry point: the linked route links this file (assembled with --defsym CAP_LINKED=1) and
# starts at cap_startup_entry; a --direct image gets the same bytes appended, from
# tools/ccam_startup.py, with the final jump patched to the image's own entry. The driver's
# post-link check (tools/aslr_dep_check.py --ccam) refuses any CCAM output whose entry point is
# not these bytes, so no route produces a program without the check.
#
# The checks are those of the C runtime (runtime/capstan_platform.h) and the native runtime
# (lib/native/rt.cap, rt_platform_problem), on the kernel's x86-64 Linux interface only:
#   - the personality (personality(0xffffffff)) is the Linux domain with no flag outside the
#     allow-list UNAME26, SHORT_INODE, WHOLE_SECONDS and STICKY_TIMEOUTS; ADDR_NO_RANDOMIZE and
#     READ_IMPLIES_EXEC are named;
#   - /proc/sys/kernel/randomize_va_space is exactly "2", with or without one newline
#     (decision 6);
#   - the program headers (AT_PHDR, AT_PHENT, AT_PHNUM from the auxiliary vector on the initial
#     stack; 56 bytes each, 1 to 64 of them) have no PT_LOAD both writable and executable, no
#     PT_INTERP or PT_DYNAMIC, and a PT_GNU_STACK without PF_X;
#   - no line of /proc/self/maps is both writable and executable, and the stack's is not
#     executable; a line whose permissions are not four characters, an empty file and one that
#     ends in the middle of a line are refused.
# A refusal writes "capstan: refusing to run: <reason>; to fix it, <fix> [ASLR and DEP are
# mandatory: ...]" to standard error and exits with status 104 (exit_group). What cannot be
# read is refused. The executable itself is ET_EXEC at a fixed address, as the native backend's
# (spec Annex E.1.2).
#
# Each check is a function on a value, for tests/platform/test_ccam_startup.c, which calls them
# directly; tests/platform/mutate_ccam_startup.py removes each line marked "# check:" and
# requires that test to fail. Memory is read only through the bounds each function is given:
# the buffer and length it is passed, the program headers within phnum * 56 bytes, and the
# auxiliary vector within a bounded walk.
#
# Position-independent, self-contained in .text (messages included), no relocations except the
# final jump of the linked form: tools/ccam_startup.py checks that.

        .text
        .globl cap_startup_entry
        .type cap_startup_entry, @function
# The process entry point. The kernel's initial stack is at %rsp; after the check every general
# register but %rsp is zero again, as the kernel leaves them, and the direction flag is clear.
cap_startup_entry:
        movq %rsp, %rdi
        call .L_cap_startup_check
        xorl %eax, %eax
        xorl %ebx, %ebx
        xorl %ecx, %ecx
        xorl %edx, %edx
        xorl %esi, %esi
        xorl %edi, %edi
        xorl %ebp, %ebp
        xorl %r8d, %r8d
        xorl %r9d, %r9d
        xorl %r10d, %r10d
        xorl %r11d, %r11d
        xorl %r12d, %r12d
        xorl %r13d, %r13d
        xorl %r14d, %r14d
        xorl %r15d, %r15d
        cld
        .ifdef CAP_LINKED
        jmp _start
        .else
        .byte 0xe9
        .globl cap_startup_jump
cap_startup_jump:
        .long 0
        .endif

# cap_chk_personality(%rdi = personality, or -errno): 0 or the message to refuse with.
        .globl cap_chk_personality
        .type cap_chk_personality, @function
cap_chk_personality:
.L_cap_chk_personality:
        testq %rdi, %rdi
        js .Lpers_unread                        # check: unreadable personality
        testq $0x40000, %rdi
        jnz .Lpers_norandom                     # check: ADDR_NO_RANDOMIZE
        testq $0x400000, %rdi
        jnz .Lpers_readexec                     # check: READ_IMPLIES_EXEC
        movq %rdi, %rax
        andq $~0x7020000, %rax
        jnz .Lpers_other                        # check: personality allow-list
        xorl %eax, %eax
        ret
.Lpers_unread:
        leaq cap_msg_pers_unread(%rip), %rax
        ret
.Lpers_norandom:
        leaq cap_msg_pers_norandom(%rip), %rax
        ret
.Lpers_readexec:
        leaq cap_msg_pers_readexec(%rip), %rax
        ret
.Lpers_other:
        leaq cap_msg_pers_other(%rip), %rax
        ret

# cap_chk_va(%rdi = bytes, %rsi = length): /proc/sys/kernel/randomize_va_space is "2" or "2\n".
        .globl cap_chk_va
        .type cap_chk_va, @function
cap_chk_va:
.L_cap_chk_va:
        cmpq $1, %rsi
        je .Lva_one
        cmpq $2, %rsi
        jne .Lva_bad
        cmpb $10, 1(%rdi)
        jne .Lva_bad
.Lva_one:
        cmpb $50, (%rdi)
        jne .Lva_bad                            # check: randomize_va_space must be 2
        xorl %eax, %eax
        ret
.Lva_bad:
        leaq cap_msg_va(%rip), %rax
        ret

# cap_chk_phdrs(%rdi = program headers, %rsi = their number, each 56 bytes): 0 or a message.
        .globl cap_chk_phdrs
        .type cap_chk_phdrs, @function
cap_chk_phdrs:
.L_cap_chk_phdrs:
        xorl %ecx, %ecx
        xorl %r8d, %r8d
.Lph_loop:
        cmpq %rsi, %rcx
        jae .Lph_done
        imulq $56, %rcx, %rdx
        movl (%rdi,%rdx), %eax
        movl 4(%rdi,%rdx), %r9d
        cmpl $1, %eax
        jne .Lph_notload
        movl %r9d, %r10d
        andl $3, %r10d
        cmpl $3, %r10d
        je .Lph_wx                              # check: W+X PT_LOAD
.Lph_notload:
        cmpl $2, %eax
        je .Lph_dynamic                         # check: PT_DYNAMIC
        cmpl $3, %eax
        je .Lph_dynamic                         # check: PT_INTERP
        cmpl $0x6474e551, %eax
        jne .Lph_next
        movl $1, %r8d
        testl $1, %r9d
        jnz .Lph_xstack                         # check: executable PT_GNU_STACK
.Lph_next:
        incq %rcx
        jmp .Lph_loop
.Lph_done:
        testl %r8d, %r8d
        jz .Lph_nostack                         # check: missing PT_GNU_STACK
        xorl %eax, %eax
        ret
.Lph_wx:
        leaq cap_msg_ph_wx(%rip), %rax
        ret
.Lph_dynamic:
        leaq cap_msg_ph_dynamic(%rip), %rax
        ret
.Lph_xstack:
        leaq cap_msg_ph_xstack(%rip), %rax
        ret
.Lph_nostack:
        leaq cap_msg_ph_nostack(%rip), %rax
        ret

# /proc/self/maps, parsed a buffer at a time. The state is nine quadwords: 0 field (0 range,
# 1 permissions, 2 offset, 3 device, 4 inode, 5 path), 8 inside a field, 16 range length,
# 24 permissions length, 32 writable, 40 executable, 48 path length, 56 path is not "[stack",
# 64 lines.
# cap_chk_maps_feed(%rdi = state, %rsi = bytes, %rdx = length): 0 or a message.
        .globl cap_chk_maps_feed
        .type cap_chk_maps_feed, @function
cap_chk_maps_feed:
.L_cap_chk_maps_feed:
        xorl %ecx, %ecx
.Lmf_loop:
        cmpq %rdx, %rcx
        jae .Lmf_ok
        movzbl (%rsi,%rcx), %eax
        incq %rcx
        cmpl $10, %eax
        je .Lmf_newline
        cmpl $32, %eax
        je .Lmf_space
        cmpl $9, %eax
        je .Lmf_space
        cmpq $5, 0(%rdi)
        jae .Lmf_path
        movq $1, 8(%rdi)
        cmpq $0, 0(%rdi)
        jne .Lmf_notrange
        incq 16(%rdi)
        jmp .Lmf_loop
.Lmf_notrange:
        cmpq $1, 0(%rdi)
        jne .Lmf_loop
        movq 24(%rdi), %r8
        cmpq $1, %r8
        jne .Lmf_notw
        cmpl $119, %eax
        jne .Lmf_notw
        movq $1, 32(%rdi)
.Lmf_notw:
        cmpq $2, %r8
        jne .Lmf_notx
        cmpl $120, %eax
        jne .Lmf_notx
        movq $1, 40(%rdi)
.Lmf_notx:
        incq 24(%rdi)
        jmp .Lmf_loop
.Lmf_space:
        cmpq $5, 0(%rdi)
        jae .Lmf_pathspace
        cmpq $0, 8(%rdi)
        je .Lmf_loop
        incq 0(%rdi)
        movq $0, 8(%rdi)
        jmp .Lmf_loop
.Lmf_pathspace:
        cmpq $0, 48(%rdi)
        je .Lmf_loop
.Lmf_path:
        movq 48(%rdi), %r8
        cmpq $6, %r8
        jae .Lmf_pathcount
        leaq cap_stack_prefix(%rip), %r9
        movzbl (%r9,%r8), %r10d
        cmpl %r10d, %eax
        je .Lmf_pathcount
        movq $1, 56(%rdi)
.Lmf_pathcount:
        incq 48(%rdi)
        jmp .Lmf_loop
.Lmf_newline:
        cmpq $4, 24(%rdi)
        jne .Lmf_parse                          # check: four permission characters
        incq 64(%rdi)
        cmpq $0, 40(%rdi)
        je .Lmf_reset
        cmpq $0, 32(%rdi)
        jne .Lmf_wx                             # check: W+X maps line
        cmpq $6, 48(%rdi)
        jb .Lmf_reset
        cmpq $0, 56(%rdi)
        je .Lmf_xstack                          # check: executable stack
.Lmf_reset:
        movq $0, 0(%rdi)
        movq $0, 8(%rdi)
        movq $0, 16(%rdi)
        movq $0, 24(%rdi)
        movq $0, 32(%rdi)
        movq $0, 40(%rdi)
        movq $0, 48(%rdi)
        movq $0, 56(%rdi)
        jmp .Lmf_loop
.Lmf_ok:
        xorl %eax, %eax
        ret
.Lmf_parse:
        leaq cap_msg_maps_parse(%rip), %rax
        ret
.Lmf_wx:
        leaq cap_msg_maps_wx(%rip), %rax
        ret
.Lmf_xstack:
        leaq cap_msg_maps_xstack(%rip), %rax
        ret

# cap_chk_maps_end(%rdi = state): after the last buffer.
        .globl cap_chk_maps_end
        .type cap_chk_maps_end, @function
cap_chk_maps_end:
.L_cap_chk_maps_end:
        movq 0(%rdi), %rax
        orq 8(%rdi), %rax
        orq 16(%rdi), %rax
        orq 24(%rdi), %rax
        testq %rax, %rax
        jnz .Lme_middle                         # check: maps ends in the middle of a line
        cmpq $0, 64(%rdi)
        je .Lme_empty                           # check: empty maps
        xorl %eax, %eax
        ret
.Lme_middle:
        leaq cap_msg_maps_middle(%rip), %rax
        ret
.Lme_empty:
        leaq cap_msg_maps_empty(%rip), %rax
        ret

# cap_startup_check(%rdi = the kernel's initial stack pointer): returns if ASLR and DEP hold,
# otherwise writes the refusal and exits with status 104.
        .globl cap_startup_check
        .type cap_startup_check, @function
cap_startup_check:
.L_cap_startup_check:
        pushq %rbp
        movq %rsp, %rbp
        pushq %rbx
        pushq %r12
        pushq %r13
        pushq %r14
        pushq %r15
        subq $4232, %rsp
        andq $-16, %rsp
        movq %rdi, %r12
        # Frame: 0..31 randomize_va_space, 64..135 the maps state, 256..4351 the maps buffer.
        # 1. The personality.
        movl $135, %eax
        movl $0xffffffff, %edi
        syscall
        movq %rax, %rdi
        call .L_cap_chk_personality
        testq %rax, %rax
        jnz .Lrefuse
        # 2. /proc/sys/kernel/randomize_va_space.
        movl $257, %eax
        movq $-100, %rdi
        leaq cap_path_va(%rip), %rsi
        movl $0x80000, %edx
        xorl %r10d, %r10d
        syscall
        testq %rax, %rax
        js .Lva_unread
        movq %rax, %r13
        xorl %r14d, %r14d
.Lva_read:
        movl $32, %edx
        subq %r14, %rdx
        jbe .Lva_close_unread
        xorl %eax, %eax
        movq %r13, %rdi
        leaq (%rsp,%r14), %rsi
        syscall
        cmpq $-4, %rax
        je .Lva_read
        testq %rax, %rax
        js .Lva_close_unread
        jz .Lva_done
        addq %rax, %r14
        jmp .Lva_read
.Lva_done:
        movl $3, %eax
        movq %r13, %rdi
        syscall
        movq %rsp, %rdi
        movq %r14, %rsi
        call .L_cap_chk_va
        testq %rax, %rax
        jnz .Lrefuse
        # 3. The program headers, from the auxiliary vector above argv and the environment.
        movq (%r12), %rcx
        cmpq $1048576, %rcx
        ja .Laux_bad
        leaq 16(%r12,%rcx,8), %rbx
        xorl %ecx, %ecx
.Lenv_loop:
        cmpq $1048576, %rcx
        jae .Laux_bad
        cmpq $0, (%rbx)
        leaq 8(%rbx), %rbx
        je .Laux_start
        incq %rcx
        jmp .Lenv_loop
.Laux_start:
        xorl %r13d, %r13d
        xorl %r14d, %r14d
        xorl %r15d, %r15d
        xorl %ecx, %ecx
.Laux_loop:
        cmpq $256, %rcx
        jae .Laux_bad
        movq (%rbx), %rax
        movq 8(%rbx), %rdx
        testq %rax, %rax
        jz .Laux_done
        cmpq $3, %rax
        cmove %rdx, %r13
        cmpq $4, %rax
        cmove %rdx, %r14
        cmpq $5, %rax
        cmove %rdx, %r15
        addq $16, %rbx
        incq %rcx
        jmp .Laux_loop
.Laux_done:
        testq %r13, %r13
        jz .Laux_bad
        cmpq $56, %r14
        jne .Laux_bad
        testq %r15, %r15
        jz .Laux_bad
        cmpq $64, %r15
        ja .Laux_bad
        movq %r13, %rdi
        movq %r15, %rsi
        call .L_cap_chk_phdrs
        testq %rax, %rax
        jnz .Lrefuse
        # 4. /proc/self/maps.
        movl $257, %eax
        movq $-100, %rdi
        leaq cap_path_maps(%rip), %rsi
        movl $0x80000, %edx
        xorl %r10d, %r10d
        syscall
        testq %rax, %rax
        js .Lmaps_unread
        movq %rax, %r13
        xorl %eax, %eax
        movl $9, %ecx
        leaq 64(%rsp), %rdi
        rep stosq
.Lmaps_read:
        xorl %eax, %eax
        movq %r13, %rdi
        leaq 256(%rsp), %rsi
        movl $4096, %edx
        syscall
        cmpq $-4, %rax
        je .Lmaps_read
        testq %rax, %rax
        js .Lmaps_close_unread
        jz .Lmaps_done
        leaq 64(%rsp), %rdi
        leaq 256(%rsp), %rsi
        movq %rax, %rdx
        call .L_cap_chk_maps_feed
        testq %rax, %rax
        jnz .Lmaps_close_refuse
        jmp .Lmaps_read
.Lmaps_done:
        movl $3, %eax
        movq %r13, %rdi
        syscall
        leaq 64(%rsp), %rdi
        call .L_cap_chk_maps_end
        testq %rax, %rax
        jnz .Lrefuse
        leaq -40(%rbp), %rsp
        popq %r15
        popq %r14
        popq %r13
        popq %r12
        popq %rbx
        popq %rbp
        ret
.Lva_close_unread:
        movl $3, %eax
        movq %r13, %rdi
        syscall
.Lva_unread:
        leaq cap_msg_va_unread(%rip), %rax
        jmp .Lrefuse
.Laux_bad:
        leaq cap_msg_aux(%rip), %rax
        jmp .Lrefuse
.Lmaps_close_refuse:
        movq %rax, %rbx
        movl $3, %eax
        movq %r13, %rdi
        syscall
        movq %rbx, %rax
        jmp .Lrefuse
.Lmaps_close_unread:
        movl $3, %eax
        movq %r13, %rdi
        syscall
.Lmaps_unread:
        leaq cap_msg_maps_unread(%rip), %rax
# The refusal: the message at %rax, framed, on standard error; then exit_group(104).
.Lrefuse:
        movq %rax, %rbx
        leaq cap_msg_head(%rip), %rdi
        call .Lwrite_err
        movq %rbx, %rdi
        call .Lwrite_err
        leaq cap_msg_tail(%rip), %rdi
        call .Lwrite_err
        movl $231, %eax
        movl $104, %edi
        syscall
        ud2
# Write the NUL-terminated text at %rdi to fd 2 (one write; a short write is not retried, as the
# process ends at once).
.Lwrite_err:
        movq %rdi, %rsi
        xorl %edx, %edx
.Lstrlen:
        cmpb $0, (%rsi,%rdx)
        je .Lstrlen_done
        incq %rdx
        jmp .Lstrlen
.Lstrlen_done:
        movl $1, %eax
        movl $2, %edi
        syscall
        ret

cap_stack_prefix:
        .ascii "[stack"
cap_path_va:
        .asciz "/proc/sys/kernel/randomize_va_space"
cap_path_maps:
        .asciz "/proc/self/maps"
cap_msg_head:
        .asciz "capstan: refusing to run: "
cap_msg_tail:
        .asciz " [ASLR and DEP are mandatory: decisions 4 and 5 of 15 December 2026]\n"
cap_msg_pers_unread:
        .asciz "the process's personality cannot be read, so ASLR cannot be established; to fix it, allow the personality(2) system call where the program runs"
cap_msg_pers_norandom:
        .asciz "address-space layout randomisation is turned off for this process (personality ADDR_NO_RANDOMIZE, as `setarch -R` sets); to fix it, run it without `setarch -R`; under gdb, `set disable-randomization off`"
cap_msg_pers_readexec:
        .asciz "the process's personality has READ_IMPLIES_EXEC, which makes every readable mapping executable; to fix it, run it without `setarch -X`"
cap_msg_pers_other:
        .asciz "the process's personality has a flag or execution domain that is not known to leave address-space layout randomisation and DEP intact (such as `setarch -L`, `-Z`, `-3` or `-B`); to fix it, run it without the `setarch` option that set the flag"
cap_msg_va:
        .asciz "address-space layout randomisation is not complete: /proc/sys/kernel/randomize_va_space is not 2; to fix it, set `kernel.randomize_va_space = 2` (`sysctl -w kernel.randomize_va_space=2`)"
cap_msg_va_unread:
        .asciz "/proc/sys/kernel/randomize_va_space cannot be read, so ASLR cannot be established; to fix it, mount /proc and let the program read /proc/sys/kernel/randomize_va_space"
cap_msg_aux:
        .asciz "the executable's program headers are not in the auxiliary vector, so DEP cannot be established; to fix it, build the program with `capstan native`"
cap_msg_ph_wx:
        .asciz "the executable has a segment that is both writable and executable; to fix it, build the program with `capstan native`"
cap_msg_ph_dynamic:
        .asciz "the executable would load libraries (PT_INTERP or PT_DYNAMIC), which a native executable never does; to fix it, build the program with `capstan native`"
cap_msg_ph_xstack:
        .asciz "the executable asks for an executable stack (PT_GNU_STACK with PF_X); to fix it, build the program with `capstan native`"
cap_msg_ph_nostack:
        .asciz "the executable has no PT_GNU_STACK, which the loader reads as a request for an executable stack; to fix it, build the program with `capstan native`"
cap_msg_maps_unread:
        .asciz "/proc/self/maps cannot be read, so no mapping can be shown not to be both writable and executable; to fix it, mount /proc and let the program read /proc/self/maps"
cap_msg_maps_parse:
        .asciz "/proc/self/maps has a line that cannot be parsed; to fix it, run it on a Linux kernel whose /proc/self/maps has the usual format"
cap_msg_maps_wx:
        .asciz "memory is both writable and executable; to fix it, run it without the tool that made that memory (a debugger's or profiler's code, such as valgrind's)"
cap_msg_maps_xstack:
        .asciz "the stack is executable; to fix it, run it without the tool that made the stack executable"
cap_msg_maps_middle:
        .asciz "/proc/self/maps ends in the middle of a line; to fix it, mount /proc where the program runs"
cap_msg_maps_empty:
        .asciz "/proc/self/maps is empty; to fix it, mount /proc where the program runs"

        .section .note.GNU-stack, "", @progbits
