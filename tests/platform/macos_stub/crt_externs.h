/* A stand-in for macOS's <crt_externs.h> (see mach-o/loader.h here): the one declaration the
   runtime uses, as the SDK declares it for 64-bit code. */
#pragma once
#include "mach-o/loader.h"
extern struct mach_header_64 *_NSGetMachExecuteHeader(void);
