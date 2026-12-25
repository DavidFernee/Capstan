/* A test program for an emulated x86-64 processor: it loads the page tables that
 * kernel/helm/space.cap built and lets user-mode code try to read, write and run memory.
 * It is not part of Schooner: the kernel is written in Capstan. tests/helm/space.py builds it,
 * puts the tables, the programs' pages and the list of attempts in memory, and judges the result.
 *
 * An attempt, at CASES: four 8-byte numbers, the last being the end mark -1 in the first.
 *     root of the map, address of the user code, address it tries, unused
 * An answer, on the serial port: six bytes.
 *     vector (128 when the attempt went through), error code, whether the fault was at the address
 *     tried, 0, and the two bytes read
 */
        .set KERNEL_TABLE, 0x300000
        .set CASES, 0x500000
        .set STACK, 0x400000

        .section .text
        .code32
        .align 4
        .long 0x1BADB002, 0, -0x1BADB002        /* multiboot header */

        .globl _start
_start: cli
        cld
        mov $KERNEL_TABLE, %edi                 /* the kernel's table, a directory, a first root */
        xor %eax, %eax
        mov $3072, %ecx
        rep stosl
        movl $KERNEL_TABLE + 0x1003, KERNEL_TABLE
        movl $KERNEL_TABLE + 0x0003, KERNEL_TABLE + 0x2000
        mov $0x83, %eax                         /* 2 MiB pages, for the kernel alone */
        mov $KERNEL_TABLE + 0x1000, %edi
1:      mov %eax, (%edi)
        add $0x200000, %eax
        add $8, %edi
        cmp $KERNEL_TABLE + 0x2000, %edi
        jne 1b
        mov %cr4, %eax
        or $0x20, %eax
        mov %eax, %cr4
        mov $KERNEL_TABLE + 0x2000, %eax
        mov %eax, %cr3
        mov $0xC0000080, %ecx                   /* EFER: long mode, and pages that never run */
        rdmsr
        or $0x900, %eax
        wrmsr
        mov %cr0, %eax
        or $0x80010001, %eax
        mov %eax, %cr0
        lgdt gdt_at
        ljmp $8, $long

        .code64
long:   mov $16, %eax
        mov %eax, %ss
        xor %eax, %eax
        mov %eax, %ds
        mov %eax, %es
        mov $STACK, %esp
        mov $tss, %eax                          /* fill in the task segment's address */
        mov %ax, gdt + 42
        shr $16, %eax
        mov %al, gdt + 44
        mov %ah, gdt + 47
        movq $STACK, tss + 4
        mov $40, %eax
        ltr %ax
        mov $other, %eax                        /* every vector, then the three that are expected */
        mov $idt, %edi
        mov $256, %ecx
1:      call gate
        add $16, %edi
        dec %ecx
        jnz 1b
        mov $general, %eax
        mov $idt + 13 * 16, %edi
        call gate
        mov $page, %eax
        mov $idt + 14 * 16, %edi
        call gate
        mov $through, %eax
        mov $idt + 128 * 16, %edi
        call gate
        lidt idt_at
        movq $CASES, next

try:    mov next, %rbx
        mov (%rbx), %rax
        cmp $-1, %rax
        je done
        mov %rax, %cr3
        mov 16(%rbx), %rdi
        mov 8(%rbx), %rcx
        mov %rdi, tried
        pushq $27                               /* user stack segment, stack, flags, code segment */
        pushq $0
        pushq $2
        pushq $35
        pushq %rcx
        xor %eax, %eax
        iretq

through:
        push $0
        mov $128, %ebx
        jmp answer
page:   mov $14, %ebx
        jmp answer
general:
        mov $13, %ebx
        jmp answer
other:  push $0
        mov $255, %ebx
answer: mov %eax, %ecx                          /* what was read */
        mov %ebx, %eax
        call send
        mov (%rsp), %rax
        call send
        mov %cr2, %rdx
        cmp %rdx, tried
        sete %al
        call send
        xor %eax, %eax
        call send
        mov %cl, %al
        call send
        mov %ch, %al
        call send
        mov $STACK, %esp
        addq $32, next
        jmp try

done:   mov $0xf4, %dx
        xor %eax, %eax
        out %al, %dx
        hlt

send:   mov %al, %ah                            /* a byte to the serial port, when it is ready */
        mov $0x3fd, %dx
1:      in %dx, %al
        test $0x20, %al
        jz 1b
        mov $0x3f8, %dx
        mov %ah, %al
        out %al, %dx
        ret

gate:   mov %ax, (%rdi)                         /* an interrupt gate that user mode may call */
        movw $8, 2(%rdi)
        movw $0xEE00, 4(%rdi)
        mov %eax, %edx
        shr $16, %edx
        mov %edx, 6(%rdi)
        ret

        .section .data
        .align 16
gdt:    .quad 0, 0x00AF9A000000FFFF, 0x00CF92000000FFFF, 0x00CFF2000000FFFF, 0x00AFFA000000FFFF
        .quad 0x0000890000000067, 0
gdt_at: .word gdt_at - gdt - 1
        .long gdt
        .align 16
idt_at: .word 4095
        .quad idt
next:   .quad 0
tried:  .quad 0
tss:    .fill 104, 1, 0
        .align 16
idt:    .fill 4096, 1, 0
