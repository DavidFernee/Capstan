#!/bin/sh
# Host service, fuzzer and developer preview. Linux x86-64, libEGL + libGLESv2.
set -eu
cd "$(dirname "$0")"; mkdir -p build; python3 tools/embed.py
W="-O2 -std=gnu11 -Wall -Wextra -Werror -Wno-misleading-indentation -fstack-protector-strong -D_FORTIFY_SOURCE=2 -fPIE -pie -Wl,-z,relro,-z,now"
cc $W -o build/k7-host host/k7_service.c host/k7_core.c host/k7_admit.c -lEGL -lGLESv2 -lm
cc -O1 -g -std=gnu11 -Wall -Wextra -fsanitize=address,undefined -fno-sanitize-recover=all -o build/fuzz-admit tests/fuzz_admit.c host/k7_admit.c
cc -O2 -std=gnu11 -Wno-misleading-indentation -o build/quick tests/quick.c host/k7_core.c host/k7_admit.c -lEGL -lGLESv2 -lm
