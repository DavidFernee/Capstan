#!/usr/bin/env bash
# Capstan vs hand-written C. Fails if any benchmark is slower than its limit.
#
# C backend: every benchmark has the limit MAX_RATIO (default 5.0), on wall time.
# Native backend (Linux x86-64 only; NATIVE=0 skips it): each benchmark is gated on the ratio of
# instruction counts, cachegrind Ir of the native program over Ir of the hand-written C program,
# which unlike wall time does not depend on the machine or its load. The limits are in
# bench/native-limits.tsv, one per benchmark and C compiler family (gcc, clang), each 5% above
# the ratio measured when it was set. They may only go down: they are tightened as the native
# optimisation stages land (docs/architecture/NATIVE-OPTIMISATION-TRACK.md), and
# bench/limits.py check, run by tests/run.sh, fails if one is raised.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CC="${CC:-cc}"; MAX_RATIO="${MAX_RATIO:-5.0}"
NATIVE="${NATIVE:-1}"
[[ "$(uname -s)" == "Linux" && "$(uname -m)" == "x86_64" ]] || NATIVE=0
if (( NATIVE )); then
  command -v valgrind >/dev/null || { echo "the native benchmark gate needs valgrind (cachegrind); install it, or set NATIVE=0 to skip the native backend"; exit 1; }
  if "$CC" --version 2>/dev/null | grep -qi clang; then CCFAM=clang
  elif "$CC" --version 2>/dev/null | grep -qiE 'gcc|free software foundation'; then CCFAM=gcc
  else echo "the native benchmark gate has limits for gcc and clang only; $CC is neither"; exit 1; fi
fi
native_limit() { python3 -I "$ROOT/bench/limits.py" get "$1" "$CCFAM"; }
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
# Instructions executed by program $1 under cachegrind (Ir). The count is printed only if the
# program exits with status 0 and prints exactly the expected output in file $2; otherwise the
# reason goes to standard error and irefs fails, so a crash under valgrind is never measured.
irefs() {
  local rc=0
  valgrind --tool=cachegrind --cache-sim=no --cachegrind-out-file=/dev/null --log-file="$tmp/vg.log" \
    "$1" >"$tmp/vg.out" 2>/dev/null || rc=$?
  if (( rc != 0 )); then echo "exit status $rc under valgrind" >&2; return 1; fi
  if ! cmp -s "$tmp/vg.out" "$2"; then echo "output under valgrind is not the expected output" >&2; return 1; fi
  awk '/I[ ]+refs:/ { gsub(",", "", $NF); print $NF }' "$tmp/vg.log"
}
# The gate checks itself first: a program that crashes, exits non-zero or prints the wrong
# output under valgrind must not yield a count.
irefs_self_test() {
  local mode ok=1 out
  printf '1\n' >"$tmp/st.expected"
  cat >"$tmp/st.c" <<'C'
#include <stdio.h>
int main(void) {
    volatile int *p = 0;
    puts(MODE == 2 ? "2" : "1");
    fflush(stdout);
    if (MODE == 1) return *p;      /* a segmentation fault after the expected output */
    return MODE == 3 ? 3 : 0;
}
C
  for mode in 0 1 2 3; do
    "$CC" -O0 -w -DMODE=$mode "$tmp/st.c" -o "$tmp/st$mode" || { echo "irefs self-test: cannot build"; return 1; }
    if out="$(irefs "$tmp/st$mode" "$tmp/st.expected" 2>/dev/null)"; then
      [[ "$mode" == 0 && "$out" =~ ^[0-9]+$ ]] || { echo "irefs self-test: mode $mode gave a count ($out)"; ok=0; }
    else
      [[ "$mode" != 0 ]] || { echo "irefs self-test: a correct program gave no count"; ok=0; }
    fi
  done
  (( ok ))
}
if (( NATIVE )); then irefs_self_test || exit 1; fi
best() { python3 -I -c 'import subprocess, sys, time
b = 1e9
for _ in range(3):
    s = time.perf_counter(); subprocess.run([sys.argv[1]], stdout=subprocess.DEVNULL, check=True); b = min(b, time.perf_counter() - s)
print(int(b * 1000))' "$1"; }
ratio() { awk -v a="$1" -v b="$2" 'BEGIN { printf "%.2f", (b > 0 ? a / b : 1) }'; }
printf '%-12s %10s %10s %8s' benchmark "C (ms)" "Capstan" ratio
(( NATIVE )) && printf ' %14s %14s %8s %8s' "C Ir" "native Ir" "Ir ratio" "limit"
printf '\n'
status=0
for f in "$ROOT"/bench/*.cap; do
  n="$(basename "$f" .cap)"
  "$ROOT/build/capstanc" build -o "$tmp/$n.c" "$f" >/dev/null
  "$CC" -O2 -std=gnu11 -w -I"$ROOT/runtime" "$tmp/$n.c" -o "$tmp/$n.cap.bin"
  "$CC" -O2 -w "$ROOT/bench/$n.c" -o "$tmp/$n.c.bin"
  [[ "$("$tmp/$n.cap.bin")" == "$("$tmp/$n.c.bin")" ]] || { echo "$n: outputs differ"; status=1; continue; }
  c=$(best "$tmp/$n.c.bin"); k=$(best "$tmp/$n.cap.bin")
  r=$(ratio "$k" "$c")
  printf '%-12s %10s %10s %7sx' "$n" "$c" "$k" "$r"
  line=""
  awk -v r="$r" -v m="$MAX_RATIO" 'BEGIN { exit !(r > m) }' && { line="$line  regression: C backend above ${MAX_RATIO}x"; status=1; }
  if (( NATIVE )); then
    lim="$(native_limit "$n")" || lim=0
    if ! "$ROOT/build/capstanc" native --rt "$ROOT/lib/native/rt.cap" -o "$tmp/$n.nat" "$f" >"$tmp/$n.nerr" 2>&1; then
      printf ' %14s %14s %8s %7sx' "-" "-" "-" "$lim"; line="$line  native build failed: $(head -1 "$tmp/$n.nerr")"; status=1
    else
      chmod +x "$tmp/$n.nat"
      if [[ "$("$tmp/$n.nat")" != "$("$tmp/$n.c.bin")" ]]; then
        printf ' %14s %14s %8s %7sx' "-" "-" "-" "$lim"; line="$line  native output differs"; status=1
      else
        "$tmp/$n.c.bin" >"$tmp/$n.expected"
        ci="" ni=""
        if ! ci=$(irefs "$tmp/$n.c.bin" "$tmp/$n.expected" 2>"$tmp/why") ||
           ! ni=$(irefs "$tmp/$n.nat" "$tmp/$n.expected" 2>"$tmp/why"); then
          printf ' %14s %14s %8s %7sx' "-" "-" "-" "$lim"; line="$line  no instruction count: $(head -1 "$tmp/why")"; status=1
        elif [[ ! "$ci" =~ ^[0-9]+$ || ! "$ni" =~ ^[0-9]+$ || "$ci" == 0 ]]; then
          printf ' %14s %14s %8s %7sx' "-" "-" "-" "$lim"; line="$line  cachegrind gave no instruction count"; status=1
        else
          nr=$(awk -v a="$ni" -v b="$ci" 'BEGIN { printf "%.3f", a / b }')
          printf ' %14s %14s %7sx %7sx' "$ci" "$ni" "$nr" "$lim"
          if [[ "$lim" == 0 ]]; then line="$line  no native limit set for $n ($CCFAM) in bench/native-limits.tsv"; status=1
          elif awk -v r="$nr" -v m="$lim" 'BEGIN { exit !(r > m) }'; then line="$line  regression: native above ${lim}x C in instructions"; status=1; fi
        fi
      fi
    fi
  fi
  printf '\n'
  [[ -z "$line" ]] || echo "$line"
done
exit $status
