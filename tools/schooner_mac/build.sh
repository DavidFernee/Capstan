#!/bin/sh
# Make tools/schooner_mac/board.c, flash.c and window.c for an Apple Silicon Mac, on Linux, with clang, LLVM's linker and rcodesign
# (cargo install apple-codesign). No Apple tools or headers are used. The signature is ad hoc: it names nobody, and asks
# macOS for one thing, to run a virtual machine.
# Usage: build.sh OUTPUT [test]     with `test`, a board for tests/helm/mac.py, whose random numbers repeat
set -eu
here=$(cd "$(dirname "$0")" && pwd)
out=$1
more=
if [ "${2:-}" = test ]; then more=-DTEST_NUMBERS_THAT_REPEAT; fi
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
stub() { # name, where macOS has it, the symbols used
    printf -- '--- !tapi-tbd\ntbd-version: 4\ntargets: [ arm64-macos ]\ninstall-name: %s\nexports:\n  - targets: [ arm64-macos ]\n    symbols: [ %s ]\n...\n' "$2" "$3" > "$tmp/$1.tbd"
}
stub libSystem /usr/lib/libSystem.B.dylib "_open, _fcntl, _ftruncate, _pread, _pwrite, _read, _write, _lseek, _mmap, _alarm, _getentropy, _pthread_create, _pthread_detach, _pthread_set_qos_class_self_np, _mach_absolute_time, _mach_wait_until, _time, _localtime_r, _usleep, _sys_dcache_flush, _sys_icache_invalidate, __exit, _memcpy, _memcmp, _memset, _bzero, ___stack_chk_fail, ___stack_chk_guard, dyld_stub_binder"
stub Hypervisor /System/Library/Frameworks/Hypervisor.framework/Versions/A/Hypervisor "_hv_vm_create, _hv_vm_map, _hv_vcpu_create, _hv_vcpu_run, _hv_vcpu_get_reg, _hv_vcpu_set_reg, _hv_vcpu_get_sys_reg, _hv_vcpu_set_sys_reg, _hv_vcpu_set_pending_interrupt, _hv_vcpu_set_vtimer_mask, _hv_vcpu_get_vtimer_offset"
stub libobjc /usr/lib/libobjc.A.dylib "_objc_getClass, _sel_registerName, _objc_msgSend, _objc_autoreleasePoolPush, _objc_autoreleasePoolPop"
stub AppKit /System/Library/Frameworks/AppKit.framework/Versions/C/AppKit "_NSApplicationLoad"
stub CoreGraphics /System/Library/Frameworks/CoreGraphics.framework/Versions/A/CoreGraphics "_CGColorSpaceCreateDeviceRGB, _CGDataProviderCreateWithData, _CGImageCreate"
stub CoreFoundation /System/Library/Frameworks/CoreFoundation.framework/Versions/A/CoreFoundation "_CFRelease"
for part in board flash window; do
    clang --target=arm64-apple-macos13.0 -std=gnu11 -O2 -Wall -Wextra -Werror $more -fno-builtin -fstack-protector-strong -c -o "$tmp/$part.o" "$here/$part.c"
done
linker=$(command -v ld64.lld || command -v ld64.lld-18)
"$linker" -arch arm64 -platform_version macos 13.0 13.0 -pie -o "$tmp/board" "$tmp/board.o" "$tmp/flash.o" "$tmp/window.o" "$tmp"/*.tbd
rcodesign sign --code-signature-flags runtime --entitlements-xml-path "$here/entitlements.plist" "$tmp/board" "$out"
chmod 755 "$out"
