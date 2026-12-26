/* The same test program as space_guest_x86.S, for an emulated 64-bit ARM board: it loads the page tables
 * that kernel/helm/space.cap built and lets programs' code try to read, write and run memory. It is not
 * part of Schooner. tests/helm/space.py builds it, puts the tables, the programs' pages and the list of
 * attempts in memory, and judges the result.
 *
 * An attempt, at CASES: four 8-byte numbers, the last being the end mark -1 in the first.
 *     root of the map, address of the code to run, address it tries, 1 to run that code as the kernel
 * An answer, on the serial port: six bytes.
 *     class of the exception (0x15 when the attempt went through), its fault code with bit 6 set for a
 *     write, whether the fault was at the address tried, 0, and the two bytes read
 *
 * The kernel's own map says nothing here against programs running its memory, or reading and writing its
 * devices, so only what space.cap says above it keeps them out.
 */
        .set KERNEL_TABLE, 0x40300000
        .set STACK, 0x40400000
        .set CASES, 0x40500000
        .set SERIAL, 0x09000000

        .section .text
        .globl _start
_start: msr daifset, #15
        ldr x0, =STACK
        mov sp, x0
        ldr x1, =KERNEL_TABLE                   /* the kernel's table and, two pages on, a first root */
        mov x0, x1
        mov x2, #0x3000
1:      str xzr, [x0], #8
        subs x2, x2, #8
        b.ne 1b
        ldr x0, =0x0000000000000441             /* devices: the first GiB, never cached */
        str x0, [x1]
        ldr x0, =0x0000000040000705             /* memory: the second */
        str x0, [x1, #8]
        orr x0, x1, #3
        add x1, x1, #0x2000
        str x0, [x1]
        msr ttbr0_el1, x1
        ldr x0, =0xFF00                         /* kind 0 is a device's, 1 is ordinary memory */
        msr mair_el1, x0
        ldr x0, =0x0000000200803510             /* 48 bits, 4 KiB pages, no upper half */
        msr tcr_el1, x0
        ldr x0, =vectors
        msr vbar_el1, x0
        dsb sy
        tlbi vmalle1
        ic iallu
        dsb sy
        isb
        mrs x0, sctlr_el1
        ldr x1, =0x1005                         /* tables, and caches */
        orr x0, x0, x1
        msr sctlr_el1, x0
        isb
        ldr x19, =CASES

try:    ldr x0, [x19]
        cmn x0, #1
        b.eq done
        msr ttbr0_el1, x0
        isb
        tlbi vmalle1
        dsb sy
        isb
        ldp x9, x20, [x19, #8]                  /* the code to run, and the address it tries */
        ldr x10, [x19, #24]
        cbz x10, 1f
        mov x10, #5                             /* as the kernel, with its own stack */
1:      orr x10, x10, #0x3c0
        msr spsr_el1, x10
        msr elr_el1, x9
        mov x0, x20
        mov x1, xzr
        eret

answer: mov w21, w1                             /* what was read */
        mrs x22, esr_el1
        lsr x0, x22, #26
        bl send
        and x0, x22, #0x7f
        bl send
        mrs x0, far_el1
        cmp x0, x20
        cset w0, eq
        bl send
        mov w0, wzr
        bl send
        mov w0, w21
        bl send
        lsr w0, w21, #8
        bl send
        ldr x0, =STACK
        mov sp, x0
        add x19, x19, #32
        b try

other:  mov w0, #0xff                           /* an exception of a kind that nothing here should cause */
        bl send
done:   ldr x0, =0x84000008                     /* switch the board off */
        hvc #0
2:      wfi
        b 2b

send:   ldr x2, =SERIAL
1:      ldr w3, [x2, #0x18]
        tbnz w3, #5, 1b
        strb w0, [x2]
        ret

        .balign 2048
vectors:
        .irp to, other, other, other, other, answer, other, other, other, answer, other, other, other, other, other, other, other
        .balign 128
        b \to
        .endr
