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
# Instructions executed by a program (cachegrind Ir), its output discarded.
irefs() { valgrind --tool=cachegrind --cache-sim=no --cachegrind-out-file=/dev/null "$1" 2>&1 >/dev/null |
  awk '/I[ ]+refs:/ { gsub(",", "", $NF); print $NF }' || true; }
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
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
    lim="$(native_limit "$n")"
    if ! "$ROOT/build/capstanc" native --rt "$ROOT/lib/native/rt.cap" -o "$tmp/$n.nat" "$f" >"$tmp/$n.nerr" 2>&1; then
      printf ' %14s %14s %8s %7sx' "-" "-" "-" "$lim"; line="$line  native build failed: $(head -1 "$tmp/$n.nerr")"; status=1
    else
      chmod +x "$tmp/$n.nat"
      if [[ "$("$tmp/$n.nat")" != "$("$tmp/$n.c.bin")" ]]; then
        printf ' %14s %14s %8s %7sx' "-" "-" "-" "$lim"; line="$line  native output differs"; status=1
      else
        ci=$(irefs "$tmp/$n.c.bin"); ni=$(irefs "$tmp/$n.nat")
        if [[ ! "$ci" =~ ^[0-9]+$ || ! "$ni" =~ ^[0-9]+$ || "$ci" == 0 ]]; then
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
