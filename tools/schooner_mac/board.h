/* What board.c and window.c share. */
typedef unsigned char u8;
typedef unsigned int u32;
typedef unsigned long long u64;
typedef unsigned long usize;

__attribute__((noreturn)) void stop(const char *why, u64 number);

/* Shows the machine's screen until its window is closed. */
void show(u8 *ram, u64 ram_bytes);
