# Builds one program with the Capstan compiler, whatever its size. Sourced by the libraries' check.sh, from the repository's top.
#   . research/keel/making.sh;  made OUT FILE...            OUT: the program, written into a folder that is there already. False, and why, if it does not build.
# A program is built whole. One past the compiler's limit on size is built again without what it never uses (keel-athletes/whittle.py), and if it is too large
# even so it goes through C, which has a little more room. `keel build` does the same. ONLY_C=1 goes through C from the start, for work where that is much quicker.
# Says so, and goes on, if the people here are out of date: whatever is made is then not to be shown as the newest.
[ -n "${CI:-}" ] || old_=$(research/keel/keel current 2>/dev/null) || case "$old_" in "OUT OF DATE"*) echo "$old_" >&2;; esac
in_native_() { build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$made_" "$@"; }
through_c_() { build/capstanc build --release -o "$made_.c" "$@" && tools/capstan-cc -O3 -std=gnu11 -w -Iruntime "$made_.c" -o "$made_" -lm; }
made() {
    made_=$1; shift; rm -f "$made_"
    if [ -n "${ONLY_C:-}" ]; then first_=through_c_; else first_=in_native_; fi
    said_=$($first_ "$@" 2>&1) && { chmod 700 "$made_"; return 0; }
    case "$said_" in *"AST-node limit"*|*"token budget"*) ;; *) echo "$made_: $said_"; return 1;; esac
    few_=$(python3 -I research/keel-athletes/whittle.py "$(dirname "$made_")/whittled/$(basename "$made_")" "$@") || return 1
    said_=$($first_ $few_ 2>&1) || said_=$(through_c_ $few_ 2>&1) || { echo "$made_: $said_"; return 1; }
    chmod 700 "$made_"
}
