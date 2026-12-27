/* What board.c and window.c share. */
typedef unsigned char u8;
typedef unsigned int u32;
typedef unsigned long long u64;
typedef unsigned long usize;

__attribute__((noreturn)) void stop(const char *why, u64 number);

/* Shows the machine's screen until its window is closed. */
void show(u8 *ram, u64 ram_bytes);

/* The flash chips, in flash.c. `at` counts bytes from the chips' first and is a whole number of words. */
#define FLASH_BYTES 0x4000000u
void flash_open(const char *path);
int flash_there(void);
u32 flash_read(u32 at);
void flash_write(u32 at, u32 v);
