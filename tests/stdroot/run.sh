#!/usr/bin/env bash
# T1 std root: `import std "name";` reads <stdlib>/name.cap. Run by tests/run.sh as
#   tests/stdroot/run.sh ROOT TMP
# Prints one "ok ..." line per check, or "FAIL ..." and exits 1.
set -uo pipefail
ROOT="$1"; T="$2"; C="$ROOT/build/capstanc"; LIB="$ROOT/tests/stdroot/lib"; D="$ROOT/tests/stdroot"
# PY may be several words ("python3 -I"), so it is used unquoted.
CC="${CC:-cc}"; PY="${PY:-python3}"
fail=0
check() { if [[ "$2" == 0 ]]; then echo "ok $1"; else echo "FAIL $1"; echo "$3"; fail=1; fi; }

# 1. A program, a std module importing a std module and a relative helper, from the C build.
out=$("$C" build --strict --stdlib "$LIB" -o "$T/std.c" "$D/uses_std.cap" 2>&1) &&
  "$CC" -O2 -std=gnu11 -w -I"$ROOT/runtime" "$T/std.c" -o "$T/std" 2>&1 && got=$("$T/std")
check "import std resolves through --stdlib, std to std, and relative helpers (C backend)" \
  $([[ "${got:-}" == "HELLO, CAPSTAN!" ]]; echo $?) "$out ${got:-}"

# 2. The trailing slash is optional.
out=$("$C" check --stdlib "$LIB/" "$D/uses_std.cap" 2>&1)
check "--stdlib accepts a trailing '/'" $? "$out"

# 3. Stage 0 resolves the same imports to the same files.
out=$($PY "$ROOT/bootstrap/capstan0.py" --stdlib "$LIB" "$T/s0.py" "$D/uses_std.cap" 2>&1) && got0=$($PY "$T/s0.py")
check "stage 0 resolves import std the same way" $([[ "${got0:-}" == "HELLO, CAPSTAN!" ]]; echo $?) "$out ${got0:-}"

# 4. The native backend (Linux x86-64).
if [[ "$(uname -s)" == Linux && "$(uname -m)" == x86_64 ]]; then
  out=$("$C" native --stdlib "$LIB" --rt "$ROOT/lib/native/rt.cap" -o "$T/std-n" "$D/uses_std.cap" 2>&1) &&
    chmod 700 "$T/std-n" && gotn=$("$T/std-n")
  check "import std through the native backend" $([[ "${gotn:-}" == "HELLO, CAPSTAN!" ]]; echo $?) "$out ${gotn:-}"
fi

# 5. Refusals: a module name that could reach elsewhere, a capitalised one, no --stdlib, a
#    missing module, and --stdlib with no directory.
expect_err() {  # label, needle, command...
  local label="$1" needle="$2"; shift 2
  local o; o=$("$@" 2>&1); local rc=$?
  if [[ $rc -ne 0 && "$o" == *"$needle"* ]]; then echo "ok $label"; else echo "FAIL $label (exit $rc)"; echo "$o"; fail=1; fi
}
expect_err "a module name with '/' or '..' is refused (CWE-22)" "CWE-22" "$C" check --stdlib "$LIB" "$D/bad_name.cap"
expect_err "a capitalised module name is refused" "lowercase letters" "$C" check --stdlib "$LIB" "$D/bad_upper.cap"
expect_err "import std without --stdlib is an error, never a guess" "import std needs the standard library's directory" "$C" check "$D/uses_std.cap"
expect_err "a missing module is reported on its import" "cannot read imported file" "$C" check --stdlib "$LIB" "$D/missing.cap"
expect_err "--stdlib needs a directory" "--stdlib needs a directory" "$C" check "$D/uses_std.cap" --stdlib
expect_err "stage 0 refuses a bad module name too" "CWE-22" $PY "$ROOT/bootstrap/capstan0.py" --stdlib "$LIB" "$T/bad.py" "$D/bad_name.cap"

# 6. declassify: the library may (with a literal reason), a program may not, and a library file
#    listed directly rather than loaded through the std root may not either.
out=$("$C" build --release --strict --stdlib "$LIB" -o "$T/dc.c" "$D/uses_declassify.cap" 2>&1) &&
  "$CC" -O2 -std=gnu11 -w -I"$ROOT/runtime" "$T/dc.c" -o "$T/dc" 2>&1 && gotd=$("$T/dc")
check "declassify in a std module: trusted hex of untrusted bytes, accepted by --release --strict" \
  $([[ "${gotd:-}" == "417a00" && -z "$out" ]]; echo $?) "$out ${gotd:-}"
expect_err "a program cannot call declassify (CWE-20)" "declassify() is reserved for the standard library" "$C" check --stdlib "$LIB" "$D/program_declassify.cap"
expect_err "declassify needs a literal reason, even in the library" "needs its reason as a string literal" "$C" check --stdlib "$LIB" "$D/bad_reason.cap"
expect_err "a library file listed directly, not through the std root, cannot declassify" "declassify() is reserved" "$C" check "$LIB/hexer.cap" "$D/program_declassify.cap"
if [[ "$(uname -s)" == Linux && "$(uname -m)" == x86_64 ]]; then
  out=$("$C" native --stdlib "$LIB" --rt "$ROOT/lib/native/rt.cap" -o "$T/dc-n" "$D/uses_declassify.cap" 2>&1) &&
    chmod 700 "$T/dc-n" && gotdn=$("$T/dc-n")
  check "declassify through the native backend" $([[ "${gotdn:-}" == "417a00" ]]; echo $?) "$out ${gotdn:-}"
fi
out=$($PY "$ROOT/bootstrap/capstan0.py" --stdlib "$LIB" "$T/dc0.py" "$D/uses_declassify.cap" 2>&1) && gotd0=$($PY "$T/dc0.py")
check "stage 0 runs declassify the same way" $([[ "${gotd0:-}" == "417a00" ]]; echo $?) "$out ${gotd0:-}"

# 7. The environment cannot choose the library: nothing but --stdlib sets it.
out=$(CAPSTAN_STDLIB=/nonexistent STDLIB=/nonexistent "$C" check --stdlib "$LIB" "$D/uses_std.cap" 2>&1)
check "the environment does not change where the library is read from" $? "$out"

exit $fail
