#!/usr/bin/env bash
# Helm gate H0-C: the kernel image boots in QEMU, runs Capstan code in 64-bit kernel mode,
# reports over the serial port and halts; and it fails closed in every case below.
#
# The image is built by the Capstan compiler alone (`capstanc native --kernel`): no C
# compiler, assembler, linker or third-party boot loader. QEMU loads it directly through its
# PVH note. Exit codes reach the harness through QEMU's isa-debug-exit device: QEMU exits
# with (code << 1) | 1, so a clean halt (code 0) is 1 and a failed run-time check (101) is 203.
#
# Exit status: 0 all cases passed; 1 a case failed; 3 QEMU, or a tool for the ARM case, is not
# installed (the caller reports the gate as deferred rather than passed).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
C="${CAPSTANC:-$ROOT/build/capstanc}"
QEMU="${QEMU:-qemu-system-x86_64}"
PY="python3 -I"
command -v "$QEMU" >/dev/null 2>&1 || { echo "qemu-system-x86_64 is not installed"; exit 3; }
[[ -x "$C" ]] || { echo "missing compiler $C (run make bootstrap)"; exit 1; }

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
fails=0
passed=0
fail() { echo "FAIL $1"; fails=$((fails + 1)); }
pass() { passed=$((passed + 1)); }

build() {  # build NAME SOURCE
    "$C" native --kernel -o "$tmp/$1.elf" --rt "$ROOT/lib/native/rt.cap" "$2" >"$tmp/$1.build" 2>&1 ||
        { cat "$tmp/$1.build"; fail "building $2"; return 1; }
}

# boot NAME CPU [MEMORY]: run the image with a 60 s bound; output capped at 64 KiB.
boot() {
    local status=0
    timeout 60 "$QEMU" -cpu "$2" -m "${3:-1G}" -no-reboot -display none -monitor none \
        -device isa-debug-exit,iobase=0xf4,iosize=4 -serial "file:$tmp/$1.serial" \
        -kernel "$tmp/$1.elf" </dev/null >"$tmp/$1.qemu" 2>&1 || status=$?
    head -c 65536 "$tmp/$1.serial" | tr -d '\r' >"$tmp/$1.out" 2>/dev/null || : >"$tmp/$1.out"
    echo "$status"
}

expect() {  # expect CASE STATUS WANT_STATUS TEXT...
    local name="$1" got="$2" want="$3"
    shift 3
    if [[ "$got" != "$want" ]]; then
        fail "$name: QEMU status $got, expected $want; serial output:"
        sed 's/^/    /' "$tmp/$name.out" | grep -a -v '^    $' | tail -8
        return
    fi
    for text in "$@"; do
        if ! grep -a -q -F -- "$text" "$tmp/$name.out"; then
            fail "$name: serial output lacks \"$text\""
            return
        fi
    done
    pass
}

# 1. The image: reproducible, a PVH note naming a 32-bit entry inside the first segment.
build helm "$ROOT/kernel/helm/main.cap" || exit 1
cp "$tmp/helm.elf" "$tmp/helm-first.elf"
build helm "$ROOT/kernel/helm/main.cap" || exit 1
if cmp -s "$tmp/helm.elf" "$tmp/helm-first.elf"; then pass; else fail "the kernel image is not reproducible"; fi
if out="$($PY - "$tmp/helm.elf" <<'PYEOF'
import struct, sys
d = open(sys.argv[1], "rb").read()
assert d[:4] == b"\x7fELF" and d[4] == 2 and struct.unpack_from("<H", d, 18)[0] == 62, "not an x86-64 ELF64"
phoff, = struct.unpack_from("<Q", d, 32)
n, = struct.unpack_from("<H", d, 56)
ph = [struct.unpack_from("<IIQQQQQQ", d, phoff + 56 * i) for i in range(n)]
loads = [p for p in ph if p[0] == 1]
notes = [p for p in ph if p[0] == 4]
assert len(loads) == 2 and len(notes) == 1, "expected two load segments and one note"
text, data = loads
assert text[1] == 5 and data[1] == 6, "segments must be r-x and rw-"
assert all(p[3] == p[4] for p in loads), "physical address must equal virtual address"
off = notes[0][2]
namesz, descsz, typ = struct.unpack_from("<III", d, off)
assert (namesz, descsz, typ) == (4, 4, 18) and d[off + 12:off + 16] == b"Xen\0", "not a PVH entry note"
entry, = struct.unpack_from("<I", d, off + 16)
assert text[3] <= entry < text[3] + text[5], "PVH entry outside the code segment"
assert data[3] + data[6] <= 0x1F800000, "data overlaps the kernel stack"
print("PVH entry %#x" % entry)
PYEOF
)"; then pass; else fail "image layout: $out"; fi
digest="$(sha256sum "$tmp/helm.elf" | cut -c1-16)"

# 2. The kernel boots, its self-tests pass, and it halts cleanly.
st="$(boot helm max)"
expect helm "$st" 1 "Helm H0-C: Capstan kernel code running in 64-bit kernel mode" \
    "Helm: self-tests passed (arithmetic, strings, lists, maps, collector)" "Helm: halting"
if grep -a -q "CWE" "$tmp/helm.out"; then fail "helm: a run-time check failed during boot"; fi

# 3. A failed run-time check stops the kernel with its message.
build overflow "$ROOT/tests/helm/overflow.cap" && {
    st="$(boot overflow max)"
    expect overflow "$st" 203 "integer overflow in * [CWE-190 prevented]"
    if grep -a -q "NOT caught" "$tmp/overflow.out"; then fail "overflow: execution continued after the check"; fi
}

# 4. Unbounded recursion stops at the stack limit, not past the end of the kernel stack.
build recursion "$ROOT/tests/helm/recursion.cap" && {
    st="$(boot recursion max)"
    expect recursion "$st" 203 "stack overflow, recursion too deep [CWE-674 prevented]"
}

# 5. A CPU without no-execute is refused before paging is enabled.
cp "$tmp/helm.elf" "$tmp/nonx.elf"
st="$(boot nonx qemu64,-nx)"
expect nonx "$st" 5 "Helm: this CPU lacks long mode or no-execute; halted"
# So is one that could not keep the kernel off a program's pages.
for lacks in smep smap; do
    cp "$tmp/helm.elf" "$tmp/no$lacks.elf"
    st="$(boot "no$lacks" "max,-$lacks")"
    expect "no$lacks" "$st" 5 "Helm: this CPU lacks SMEP or SMAP; halted"
    if grep -a -q "self-tests" "$tmp/no$lacks.out"; then fail "no$lacks: the kernel ran on such a processor"; fi
done

# So is one that would let a program find what the last one taught the branch predictor.
cp "$tmp/helm.elf" "$tmp/remembers.elf"
st="$(boot remembers max,-tcg-cpuid)"
expect remembers "$st" 5 "Helm: this CPU cannot clear its branch predictor; halted"
if grep -a -q "self-tests" "$tmp/remembers.out"; then fail "remembers: the kernel ran on such a processor"; fi

# 6. Without a hardware random generator the kernel refuses to run: it cannot put itself at a random place.
cp "$tmp/helm.elf" "$tmp/nornd.elf"
st="$(boot nornd max,-rdrand)"
expect nornd "$st" 5 "Helm: this CPU gives no random numbers; halted"

# 7. Too little memory for the layout: refused from the PVH memory map (H0-C1), before the
#    stack or the memory region is touched.
cp "$tmp/helm.elf" "$tmp/smallmem.elf"
st="$(boot smallmem max 512M)"
expect smallmem "$st" 9 "Helm: no PVH memory map with RAM from 4 MiB to 576 MiB; halted"
if grep -a -q "self-tests" "$tmp/smallmem.out"; then fail "smallmem: the kernel ran without enough memory"; fi

# 8. The memory region runs to the end of usable RAM (H0-C2): with 1 GiB, 100 MiB can be held
#    live; with 640 MiB the heap limit is smaller and the same program stops at it (CWE-400)
#    rather than running out of memory.
build bigheap "$ROOT/tests/helm/bigheap.cap" && {
    st="$(boot bigheap max 1G)"
    expect bigheap "$st" 1 "Helm: holding 100 MiB"
    cp "$tmp/bigheap.elf" "$tmp/bigheap640.elf"
    st="$(boot bigheap640 max 640M)"
    expect bigheap640 "$st" 203 "memory limit exceeded (raise it with CAPSTAN_MAX_HEAP) [CWE-400 prevented]"
}

# 9. CPU exceptions are caught: an NMI delivered to a spinning kernel is reported, then halt.
build spin "$ROOT/tests/helm/spin.cap" && {
    st=0
    (sleep 3; echo nmi; sleep 3) | timeout 60 "$QEMU" -cpu max -m 1G -no-reboot -display none \
        -device isa-debug-exit,iobase=0xf4,iosize=4 -serial "file:$tmp/spin.serial" \
        -monitor stdio -kernel "$tmp/spin.elf" >"$tmp/spin.qemu" 2>&1 || st=$?
    head -c 65536 "$tmp/spin.serial" | tr -d '\r' >"$tmp/spin.out"
    expect spin "$st" 7 "Helm: CPU exception; halted"
}

# 10. At every start each part of the kernel is at another random place, nothing else is mapped, no page is
#     both writable and executable, and the processor's protections are on, by QEMU's own account.
if out="$($PY "$ROOT/tests/helm/kernel_places.py" "$tmp/helm.elf" x86 "$QEMU" 2>&1)"; then pass; else fail "the kernel's places: $out"; fi

# 11. The robot image starts from a checked plan and refuses an insecure one. Its eight programs run in
#     memory of their own and reach each other only through the kernel's messages. A planner overruns, a
#     network program tries every capability it has, and the controller crashes: the arm stays on time,
#     is lowered and stops. At the same time (12), hostile programs try what they may not do, and a simulated
#     robot meets something in the ground and has to leave it to a person (Mine Clearance).
$PY "$ROOT/tests/helm/robot.py" "$ROOT" "$C" x86 "$QEMU" >"$tmp/robot.out" 2>&1 &
robot=$!
$PY "$ROOT/tests/helm/isolation.py" "$ROOT" "$C" x86 "$QEMU" >"$tmp/isolation.out" 2>&1 &
isolation=$!
$PY "$ROOT/tests/helm/mine.py" "$ROOT" "$C" x86 "$QEMU" >"$tmp/mine.out" 2>&1 &
mine=$!
# At the same time (15), a program that uses Seachest, which tests the program that it is in, and spoiled copies of it.
$PY "$ROOT/tests/helm/seachest.py" "$ROOT" "$C" x86 "$QEMU" >"$tmp/seachest.out" 2>&1 &
seachest=$!
$PY "$ROOT/tests/helm/front.py" "$ROOT" "$C" x86 "$QEMU" >"$tmp/front.out" 2>&1 &
front=$!
$PY "$ROOT/tests/helm/windows.py" "$ROOT" "$C" x86 "$QEMU" >"$tmp/windows.out" 2>&1 &
windows=$!
$PY "$ROOT/tests/helm/screen.py" "$ROOT" "$C" x86 "$QEMU" >"$tmp/screen.out" 2>&1 &
screen=$!
$PY "$ROOT/tests/helm/gone.py" "$ROOT" "$C" x86 "$QEMU" >"$tmp/gone.out" 2>&1 &
gone=$!
$PY "$ROOT/tests/helm/again.py" "$ROOT" "$C" x86 "$QEMU" >"$tmp/again.out" 2>&1 &
again=$!
$PY "$ROOT/tests/helm/late.py" "$ROOT" "$C" x86 "$QEMU" >"$tmp/late.out" 2>&1 &
late=$!
$PY "$ROOT/tests/helm/visit.py" "$ROOT" "$C" x86 "$QEMU" >"$tmp/visit.out" 2>&1 &
visit=$!
# And (16) a program whose work is there after the power was cut, sealed, and that nobody else can reach.
$PY "$ROOT/tests/helm/storage.py" "$ROOT" "$C" x86 "$QEMU" >"$tmp/storage.out" 2>&1 &
storage=$!
if wait "$robot"; then pass; else fail "the robot: $(tail -25 "$tmp/robot.out")"; fi
if wait "$screen"; then pass; else fail "a program with a screen: $(tail -25 "$tmp/screen.out")"; fi
if wait "$late"; then pass; else fail "a service that does not answer: $(tail -25 "$tmp/late.out")"; fi
if wait "$again"; then pass; else fail "programs that are started again: $(tail -25 "$tmp/again.out")"; fi
if wait "$visit"; then pass; else fail "a program started afresh for each approval: $(tail -25 "$tmp/visit.out")"; fi
if wait "$gone"; then pass; else fail "services that stop while others wait: $(tail -25 "$tmp/gone.out")"; fi
if wait "$front"; then pass; else fail "more time for the app in front: $(tail -25 "$tmp/front.out")"; fi
if wait "$windows"; then pass; else fail "windows: $(tail -40 "$tmp/windows.out")"; fi
if wait "$mine"; then pass; else fail "Mine Clearance: $(tail -25 "$tmp/mine.out")"; fi
if wait "$seachest"; then pass; else fail "Seachest in a program: $(tail -25 "$tmp/seachest.out")"; fi
if wait "$isolation"; then pass; else fail "isolation: $(tail -25 "$tmp/isolation.out")"; fi
if wait "$storage"; then pass; else fail "storage: $(tail -25 "$tmp/storage.out")"; fi
#     The flash chips that the Mac's virtual machine keeps in a file (tools/schooner_mac/flash.c) are tried alone, on this machine.
if out="$($PY "$ROOT/tests/helm/flash_chip.py" "$ROOT" 2>&1)"; then pass; else fail "the Mac's flash chips: $out"; fi
if out="$($PY "$ROOT/tests/helm/board_cores.py" "$ROOT" 2>&1)"; then pass; else fail "the cores of the Mac's board: $out"; fi

# 13. The page tables themselves: a test program loads them and lets user-mode code try every page that is
#     not its own, on both processors.
missing=""
if "$ROOT/bin/capstan" run "$ROOT/kernel/helm/space_trace.cap" >"$tmp/space.trace" 2>"$tmp/space.err" &&
    QEMU="$QEMU" $PY "$ROOT/tests/helm/space.py" "$ROOT" "$tmp/space.trace" x86 >"$tmp/space.out" 2>&1; then
    pass
    status=0
    $PY "$ROOT/tests/helm/space.py" "$ROOT" "$tmp/space.trace" arm >"$tmp/space.out" 2>&1 || status=$?
    if (( status == 0 )); then pass
    elif (( status == 3 )); then missing="$(cat "$tmp/space.out")"
    else fail "programs' memory maps on ARM: $(tail -12 "$tmp/space.out")"; fi

    # 14. Schooner on a 64-bit ARM board: everything above again, and Capstan programs that must give the same
    #     results there as here.
    status=0
    $PY "$ROOT/tests/helm/arm.py" "$ROOT" "$C" >"$tmp/arm.out" 2>&1 || status=$?
    if (( status == 0 )); then
        pass
        tail -1 "$tmp/arm.out"
        if $PY "$ROOT/tests/helm/quick_code.py" "$ROOT" "$C" >"$tmp/made.out" 2>&1; then pass; else fail "made-up programs on ARM: $(tail -25 "$tmp/made.out")"; fi
        if $PY "$ROOT/tests/helm/mine.py" "$ROOT" "$C" arm >"$tmp/mine.out" 2>&1; then pass; else fail "Mine Clearance on ARM: $(tail -25 "$tmp/mine.out")"; fi
        if $PY "$ROOT/tests/helm/seachest.py" "$ROOT" "$C" arm >"$tmp/seachest.out" 2>&1; then pass; else fail "Seachest in a program on ARM: $(tail -25 "$tmp/seachest.out")"; fi
        if $PY "$ROOT/tests/helm/screen.py" "$ROOT" "$C" arm >"$tmp/screen.out" 2>&1; then pass; else fail "a program with a screen on ARM: $(tail -25 "$tmp/screen.out")"; fi
        # The desktop needs the files of the design, which come in a pull request of their own.
        if grep -qs draw_place_as "$ROOT/examples/shroud/schooner/pilot/host.cap"; then
            if $PY "$ROOT/tests/helm/desktop_quick.py" "$ROOT" "$C" "$ROOT/examples/shroud/schooner" >"$tmp/quick.out" 2>&1; then pass; else fail "the desktop on a slow processor: $(tail -60 "$tmp/quick.out")"; fi
        fi
        if $PY "$ROOT/tests/helm/front.py" "$ROOT" "$C" arm >"$tmp/front.out" 2>&1; then pass; else fail "more time for the app in front on ARM: $(tail -25 "$tmp/front.out")"; fi
        if $PY "$ROOT/tests/helm/windows.py" "$ROOT" "$C" arm >"$tmp/windows.out" 2>&1; then pass; else fail "windows on ARM: $(tail -40 "$tmp/windows.out")"; fi
        if $PY "$ROOT/tests/helm/cores.py" "$ROOT" "$C" >"$tmp/cores.out" 2>&1; then pass; else fail "two cores on ARM: $(tail -25 "$tmp/cores.out")"; fi
        if $PY "$ROOT/tests/helm/across.py" "$ROOT" "$C" >"$tmp/across.out" 2>&1; then pass; else fail "programs on two cores that ask each other: $(tail -25 "$tmp/across.out")"; fi
        if $PY "$ROOT/tests/helm/windows_cores.py" "$ROOT" "$C" >"$tmp/windows_cores.out" 2>&1; then pass; else fail "windows of programs on another core: $(tail -40 "$tmp/windows_cores.out")"; fi
        if $PY "$ROOT/tests/helm/again.py" "$ROOT" "$C" arm >"$tmp/again.out" 2>&1; then pass; else fail "programs that are started again, on ARM: $(tail -25 "$tmp/again.out")"; fi
        if $PY "$ROOT/tests/helm/late.py" "$ROOT" "$C" arm >"$tmp/late.out" 2>&1; then pass; else fail "a service that does not answer, on ARM: $(tail -25 "$tmp/late.out")"; fi
        if $PY "$ROOT/tests/helm/visit.py" "$ROOT" "$C" arm >"$tmp/visit.out" 2>&1; then pass; else fail "a program started afresh for each approval, on ARM: $(tail -25 "$tmp/visit.out")"; fi
        if $PY "$ROOT/tests/helm/gone.py" "$ROOT" "$C" arm >"$tmp/gone.out" 2>&1; then pass; else fail "services that stop while others wait, on ARM: $(tail -25 "$tmp/gone.out")"; fi
        if $PY "$ROOT/tests/helm/network.py" "$ROOT" "$C" >"$tmp/network.out" 2>&1; then pass; else fail "the network card on ARM: $(tail -25 "$tmp/network.out")"; fi
        if $PY "$ROOT/tests/helm/sound.py" "$ROOT" "$C" >"$tmp/sound.out" 2>&1; then pass; else fail "sound on ARM: $(tail -25 "$tmp/sound.out")"; fi
        if $PY "$ROOT/tests/helm/storage.py" "$ROOT" "$C" arm >"$tmp/storage.out" 2>&1; then pass; else fail "storage on ARM: $(tail -25 "$tmp/storage.out")"; fi
    elif (( status == 3 )); then missing="$(cat "$tmp/arm.out")"
    else fail "Schooner on ARM: $(tail -25 "$tmp/arm.out")"; fi
else
    fail "programs' memory maps: $(tail -12 "$tmp/space.err" "$tmp/space.out" 2>&1)"
fi

if (( fails > 0 )); then
    echo "Helm H0-C: $fails case(s) failed, $passed passed"
    exit 1
fi
if [[ -n "$missing" ]]; then
    echo "Schooner on ARM was not tried ($missing); the other $passed checks pass"
    exit 3
fi
echo "Helm H0-C: image $digest... boots in QEMU, runs Capstan in kernel mode and halts; $passed checks pass (reproducible image, PVH layout, clean boot, CWE-190 and CWE-674 stops, no-NX, no-RDRAND and too-little-memory refusals, a heap sized from the memory map, exception handler, a kernel at random places with no writable executable page, a robot whose programs each run in memory of their own, Mine Clearance's rules kept through a find, a program that draws on its own screen only, an app in front that gets more time and takes none from the other, windows that only their app can write and only the desktop can read, hostile programs kept in, a program that uses Seachest and spoiled copies that may not, saved work that survives a power cut and that nobody else can read, page tables that keep programs apart on x86-64 and on 64-bit ARM; the same kernel, robots and hostile programs on 64-bit ARM, and there a kernel on each of two cores, programs on both that ask each other, and one program alone with the network card, and sound that comes out as it was given)"
