"""runtime/capstan_platform.h's macOS part compiles, on every host.

Pull-request CI runs Linux only, so a mistake in the header's __APPLE__ part would first show on
the merge train's macOS run (it did once: s->why in cap_platform_image). This compiles the header,
with the program entry, as macOS would see it: __APPLE__ defined and __linux__ not, against the
stand-in Mach headers in tests/platform/macos_stub (only what the header uses, with Apple's layouts
and values), with -Wall -Wextra -Werror and every C compiler given. On macOS it also compiles it
against the real SDK headers.

Usage: python3 -I tests/platform/macos_syntax.py ROOT CC...
"""
import os, subprocess, sys

ROOT, compilers = sys.argv[1], sys.argv[2:]
if not compilers:
    sys.exit("usage: macos_syntax.py ROOT CC...: no C compiler given")
SOURCE = '#include "capstan_platform.h"\nCAP_PROGRAM_ENTRY\nint main(void) { return 0; }\n'
fails, runs = [], 0
for cc in compilers:
    configs = [["-U__linux__", "-U__linux", "-Ulinux", "-D__APPLE__", "-I" + os.path.join(ROOT, "tests", "platform", "macos_stub")]]
    if sys.platform == "darwin":
        configs = [[]]
    for extra in configs:
        r = subprocess.run([cc, "-fsyntax-only", "-std=gnu11", "-Wall", "-Wextra", "-Werror", "-Wno-unused-function"] + extra +
                           ["-I" + os.path.join(ROOT, "runtime"), "-x", "c", "-"], input=SOURCE, capture_output=True, text=True)
        runs += 1
        if r.returncode != 0:
            fails.append("%s %s: %s" % (cc, " ".join(extra[:4]), r.stderr.strip()[:800]))
for f in fails:
    print("FAIL " + f)
if fails:
    sys.exit(1)
print("runtime/capstan_platform.h's macOS part compiles with %d compiler configuration(s)%s" %
      (runs, "" if sys.platform == "darwin" else ", against stand-in Mach headers"))
