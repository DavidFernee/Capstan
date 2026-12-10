#!/usr/bin/env bash
# Capstan vs hand-written C. Fails if any benchmark is slower than its limit.
#
# C backend: every benchmark has the limit MAX_RATIO (default 5.0).
# Native backend (Linux x86-64 only; NATIVE=0 skips it): each benchmark has its own limit,
# set at the ratio measured when the limit was last changed plus a margin for noisy
# machines (docs/architecture/RUNTIME-PERFORMANCE-V04.md, section 6). The native backend
# is 3 to 14 times slower than C today, by design of its first version (no register
# allocation, no use of the range analysis), so these limits catch regressions; they are
# not targets. Lower a limit when the native backend gets faster; never raise one to make
# a run pass.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CC="${CC:-cc}"; MAX_RATIO="${MAX_RATIO:-5.0}"
NATIVE="${NATIVE:-1}"
[[ "$(uname -s)" == "Linux" && "$(uname -m)" == "x86_64" ]] || NATIVE=0
# Native limits (wall-time ratio to C): 1.5 times the worst of two runs on 10 December 2026
# (x86-64 cloud machine, load average about 7), rounded up to a half; see the design note.
native_limit() {
  case "$1" in
    alloc) echo 7.0 ;;          # measured 4.36 and 4.49
    arrays) echo 8.0 ;;         # 5.26 and 4.13
    arrays_push) echo 9.0 ;;    # 5.41 and 5.96
    calls) echo 8.0 ;;          # 4.93 and 5.22
    fib) echo 7.0 ;;            # 4.36 and 4.57
    strings) echo 20.0 ;;       # 11.90 and 12.93
    *) echo 0 ;;   # a new benchmark has no native limit until one is measured and set here
  esac
}
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
best() { python3 -I -c 'import subprocess, sys, time
b = 1e9
for _ in range(3):
    s = time.perf_counter(); subprocess.run([sys.argv[1]], stdout=subprocess.DEVNULL, check=True); b = min(b, time.perf_counter() - s)
print(int(b * 1000))' "$1"; }
ratio() { awk -v a="$1" -v b="$2" 'BEGIN { printf "%.2f", (b > 0 ? a / b : 1) }'; }
printf '%-12s %10s %10s %8s' benchmark "C (ms)" "Capstan" ratio
(( NATIVE )) && printf ' %10s %8s %8s' "native" ratio limit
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
      printf ' %10s %8s %8s' "-" "-" "$lim"; line="$line  native build failed: $(head -1 "$tmp/$n.nerr")"; status=1
    else
      chmod +x "$tmp/$n.nat"
      if [[ "$("$tmp/$n.nat")" != "$("$tmp/$n.c.bin")" ]]; then
        printf ' %10s %8s %8s' "-" "-" "$lim"; line="$line  native output differs"; status=1
      else
        nk=$(best "$tmp/$n.nat"); nr=$(ratio "$nk" "$c")
        printf ' %10s %7sx %7sx' "$nk" "$nr" "$lim"
        if [[ "$lim" == 0 ]]; then line="$line  no native limit set for $n"; status=1
        elif awk -v r="$nr" -v m="$lim" 'BEGIN { exit !(r > m) }'; then line="$line  regression: native above ${lim}x"; status=1; fi
      fi
    fi
  fi
  printf '\n'
  [[ -z "$line" ]] || echo "$line"
done
exit $status
