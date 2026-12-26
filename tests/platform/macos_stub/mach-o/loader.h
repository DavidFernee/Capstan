/* A stand-in for macOS's <mach-o/loader.h>, declaring only what runtime/capstan_platform.h uses, so
   that tests/platform/macos_syntax.py can compile that header's macOS part on Linux. The layouts
   and values are Apple's (xnu, EXTERNAL_HEADERS/mach-o/loader.h). */
#pragma once
#include <stdint.h>
#include "../mach/mach.h"
struct mach_header { uint32_t magic; int32_t cputype; int32_t cpusubtype; uint32_t filetype; uint32_t ncmds; uint32_t sizeofcmds; uint32_t flags; };
struct mach_header_64 { uint32_t magic; int32_t cputype; int32_t cpusubtype; uint32_t filetype; uint32_t ncmds; uint32_t sizeofcmds; uint32_t flags; uint32_t reserved; };
struct load_command { uint32_t cmd; uint32_t cmdsize; };
struct segment_command_64 { uint32_t cmd; uint32_t cmdsize; char segname[16]; uint64_t vmaddr; uint64_t vmsize; uint64_t fileoff; uint64_t filesize; vm_prot_t maxprot; vm_prot_t initprot; uint32_t nsects; uint32_t flags; };
#define MH_MAGIC_64 0xfeedfacf
#define MH_PIE 0x200000
#define MH_ALLOW_STACK_EXECUTION 0x20000
#define LC_SEGMENT_64 0x19
