// Firmware for an emulated 64-bit ARM board, below the kernel: it starts Schooner at the kernel's level and answers its
// calls for random numbers (ARM's DEN0098) and for switching off. tests/helm/chance_arm.py builds it once for
// each way of answering, MODE, to see that the kernel stops unless it is given good random numbers.
//
//   MODE 0: as it should be                     5: says yes, and gives nothing
//        1: there is no such call               6: says yes, and gives one number for ever
//        2: the call has none to give, ever     7: a number that comes with an error
//        3: none to give, nine times in ten     8: a version from before the standard
//        4: says yes, and gives all ones         9: good, and the same at every start, for a test that must
//                                                  know where the kernel will be
//
// Its numbers are for tests alone: they come from the board's clock.
#ifndef MODE
#define MODE 0
#endif
        .arch armv8.2-a
        .globl _start
        .text
_start:
        mov     x0, #(1 << 31)          // the kernel's level is a 64-bit one
        msr     hcr_el2, x0
        mov     x0, #3                  // it may use the clock
        msr     cnthctl_el2, x0
        msr     cntvoff_el2, xzr
        ldr     x0, =0x30d00800         // no maps, no caches
        msr     sctlr_el1, x0
        adr     x0, vectors
        msr     vbar_el2, x0
        ldr     x0, =ENTRY
        msr     elr_el2, x0
        mov     x0, #0x3c5              // EL1, its own stack, interrupts off
        msr     spsr_el2, x0
        adr     x0, stack
        mov     sp, x0
        isb
        eret

        .balign 2048
vectors:
        .rept   8
        .balign 128
        b       .
        .endr
        .balign 128                     // from the kernel's level: a call
        b       call
        .rept   7
        .balign 128
        b       .
        .endr

call:   stp     x9, x10, [sp, #-16]!
        stp     x11, x12, [sp, #-16]!
        ldr     w9, =0x84000008         // SYSTEM_OFF: the board's own firmware does it
        cmp     w0, w9
        b.eq    off
        ldr     w9, =0x84000050         // TRNG_VERSION
        cmp     w0, w9
        b.eq    version
        ldr     w9, =0xc4000053         // TRNG_RND64
        cmp     w0, w9
        b.eq    random
no:     mov     x0, #-1
back:   ldp     x11, x12, [sp], #16
        ldp     x9, x10, [sp], #16
        eret
off:    smc     #0
        b       .

version:
#if MODE == 1
        b       no
#elif MODE == 8
        mov     x0, #0x0fff
        b       back
#else
        mov     x0, #0x10000
        b       back
#endif

random:
        cmp     x1, #128                // what the kernel asks for
        b.ne    no
#if MODE == 1
        b       no
#elif MODE == 2
        mov     x0, #-3
        b       back
#elif MODE == 4
        mov     x2, #-1
        mov     x3, #-1
        b       good
#elif MODE == 5
        b       good
#elif MODE == 6
        ldr     x2, =0x0123456789abcdef
        mov     x3, x2
        b       good
#endif
        adr     x9, state
        ldp     x10, x11, [x9]
#if MODE == 3
        add     x11, x11, #1
        str     x11, [x9, #8]
        mov     x12, #10
        udiv    x3, x11, x12
        msub    x3, x3, x12, x11
        cbz     x3, 1f
        mov     x0, #-3
        mov     x3, #0
        b       back
1:
#endif
#if MODE != 9
        mrs     x12, cntvct_el0
        eor     x10, x10, x12
#endif
        bl      stir
        mov     x2, x10
        bl      stir
        mov     x3, x10
        str     x10, [x9]
#if MODE == 7
        mov     x0, #-2
        b       back
#endif
good:   mov     x0, #0
        b       back

stir:   eor     x10, x10, x10, lsl #13
        eor     x10, x10, x10, lsr #7
        eor     x10, x10, x10, lsl #17
        ret

        .balign 16
state:  .quad   0x9e3779b97f4a7c15, 0
        .ltorg
        .space  1024
        .balign 16
stack:
