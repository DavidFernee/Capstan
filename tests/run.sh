#!/usr/bin/env bash
# Capstan test suite.
#
#   tests/run.sh          standard run (about an hour and a half on four cores; CAPSTAN_SHARD=hol,
#                         hol2, native, rest or rest2 runs one of its five shards)
#   tests/run.sh --full   adds long fuzzing campaigns and the benchmark gate (in CI as shards
#                         linux1 to linux5 on Linux and macos1 to macos3 on macOS; see shard_parts)
#
# Sections:
#   spec         every area of docs/SPEC.md is covered by tagged tests
#   unit         runtime unit tests (published crypto vectors, collections, validators, GC)
#   reject       vulnerable programs that must not compile, each with its CWE
#   diagnostics  ordinary errors with their exact messages
#   snapshots    the complete output of every reject and diagnostics test (tests/snapshots.py)
#   recovery     every independent syntax error in a file is reported in one run
#   runtime      programs that must stop safely with the named CWE
#   ranges       checks the range analysis proves unnecessary: exact counts, and the same
#                output with --keep-checks
#   conformance  programs with expected output, checked three ways:
#                exact output, agreement with the independent stage-0 implementation,
#                and warning-free generated C (-Wall -Wextra -Werror)
#   portability  every conformance program and safety stop at -O0, -O2 and -O3, with each
#                C compiler available, behaves identically
#   crypto       the hash and password builtins (compiled to Seachest) and their scheme
#                tables; Seachest (lib/seachest/) services, error state, the primitive
#                inventory and the compiler's built-in copy of Seachest
#   gc           bounded memory under churn, integrity when collecting on every allocation
#   limits       pathological input (deep nesting) gives diagnostics, not crashes
#   cwe atlas    an attempt to write every code-level CWE in Capstan, with its verdict
#   cwe catalog  every CWE 5.0 weakness tested by the atlas or assessed in tests/cwe/catalogue.csv
#   fuzz         differential fuzzing (random programs) and mutation fuzzing (corrupted programs)
#   sanitizers   compiler and programs under AddressSanitizer + UndefinedBehaviorSanitizer
#   bootstrap    self-hosting fixpoint, the compiler's own --strict check, alternate C compiler
#   examples     example programs pass --release checks and their own tests
#   fmt          the formatter: expected layout, idempotence, house style, whitespace and corruption fuzzing
#   supply chain SBOM generation, the reproducibility report, the release verifier against good
#                and tampered releases, and the workflow hardening rules (tests/supply/)
#   lsp          the language server: the compiler's exact diagnostics for every test program, the
#                protocol and its errors, sanitizers, and fuzzing of JSON and framing
#   coverage     (--full) line coverage of compiler, formatter and runtime, with floors
#   mutation     (--full) injected compiler bugs must be caught by the suite
#   bench        (--full) speed against hand-written C, with a regression limit
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
C="$ROOT/build/capstanc"
# The test toolchain (CSOURCE-V0.2 section 12, option B): the only compiler that accepts the test
# options --privileged-tests and --seachest-tests. The production compiler $C refuses them.
CT="$ROOT/build/capstanc-test"
CC="${CC:-cc}"
FULL=0; [[ "${1:-}" == "--full" ]] && FULL=1
# Every Capstan program the suite builds from generated C is linked as bin/capstan and the Makefile
# link it, through tools/capstan-cc (decision 9 and the ruling on P2 of 20 December 2026): static-pie
# against musl on Linux, signed with the hardened runtime on macOS. A program linked any other way
# refuses to run (status 104), so there is no other way here either. CC names the C compiler the
# suite runs with: on Linux, musl-gcc stands for gcc and tools/musl-clang for clang
# (CAPSTAN_MUSL_CC, exported so that the Makefile's toolchain is linked the same way); on macOS,
# tools/capstan-cc runs CAPSTAN_CC. HOST_CC is CC itself, for the C harnesses that are not Capstan
# programs (the runtime's unit tests and their sanitized build, the platform check's unit tests).
HOST_CC="$CC"
musl_for() { case "$("$1" --version 2>&1)" in *clang*) echo "$ROOT/tools/musl-clang" ;; *) echo musl-gcc ;; esac; }
if [[ "$(uname -s)" == Linux ]]; then
  export CAPSTAN_MUSL_CC="${CAPSTAN_MUSL_CC:-$(musl_for "$HOST_CC")}"
else
  export CAPSTAN_CC="$HOST_CC"
fi
# Exported: the test scripts that build generated C take CC from the environment.
export CC="$ROOT/tools/capstan-cc"
# tools/capstan-cc adds the hardening flags itself (the stack protector, PIE, a non-executable
# stack, read-only relocations, and _FORTIFY_SOURCE: on Linux level 3 through the vendored
# fortify-headers, since musl has none of its own; on macOS the SDK's level 2).
CFLAGS="-O2 -std=gnu11 -w -I$ROOT/runtime"
WFLAGS="-O2 -std=gnu11 -Wall -Wextra -Werror -Wno-unused-function -Wno-unused-parameter -Wno-unused-variable -Wno-unused-but-set-variable -I$ROOT/runtime"
[[ "$($HOST_CC --version 2>&1)" == *clang* ]] && WFLAGS="$WFLAGS -Wno-parentheses-equality -Wno-gnu-statement-expression -Wno-gnu-auto-type"
# Sanitizers. A Capstan program cannot run under AddressSanitizer: ASan's runtime is a shared
# library loaded by the dynamic loader (and on Linux needs glibc), and a program started by a
# dynamic loader refuses to run (the ruling on P2). Capstan programs therefore run under
# UndefinedBehaviorSanitizer in trap mode (PSAN), which needs no runtime library, linked static as
# every program is: any undefined behaviour it checks for stops the program (SIGILL) instead of
# printing a report. The C harnesses that are not programs still run under ASan and UBSan (SAN).
SAN="-O1 -g -std=gnu11 -fstack-protector-strong -fPIE -w -fsanitize=address,undefined -fno-sanitize-recover=all -I$ROOT/runtime"
PSAN="-O1 -g -std=gnu11 -w -fsanitize=undefined -fsanitize-trap=undefined -fno-sanitize-recover=all -I$ROOT/runtime"
# cc_as ALT ARGS...: link a Capstan program as tools/capstan-cc does, with the C compiler ALT (gcc or
# clang) in place of CC: the portability and bootstrap sections' other compilers.
cc_as() { local alt="$1"; shift; CAPSTAN_MUSL_CC="$(musl_for "$alt")" CAPSTAN_CC="$alt" "$ROOT/tools/capstan-cc" "$@"; }
export ASAN_OPTIONS=detect_leaks=0:detect_stack_use_after_return=0
PY="python3 -I"
# Decision 18: a compiled program reaches the files and directories its command line names only
# through bin/capstan-launch, which opens them outside the program and passes them already open.
# build/capstanc and the other toolchain programs are wrappers that do this themselves; every
# other program the suite runs with arguments is run through LAUNCH (with --command-words 3 for
# a stage 0 program run as $PY prog.py).
LAUNCH=(python3 -I -S "$ROOT/bin/capstan-launch")
# launch_wrap EXE: a compiled program the suite hands on (a compiler built here, a tool): EXE becomes
# EXE.bin, and EXE a script that runs it through the launcher, as the Makefile's build/NAME are.
launch_wrap() {
  mv -f -- "$1" "$1.bin" && printf '#!/bin/sh\nexec python3 -I -S "%s" "%s.bin" "$@"\n' "$ROOT/bin/capstan-launch" "$1" >"$1" && chmod 755 -- "$1"
}
SRC=$(ls "$ROOT"/compiler/{ast,lexer,parser,checker,ranges,codegen,native,native_arm,native_schooner,native_schooner_arm,seachest_embed}.cap "$ROOT"/lib/seachest/sha256.cap "$ROOT"/compiler/{seachest_pin,privileged_pin}.cap "$ROOT"/build/privileged_table.cap "$ROOT"/compiler/authority_production.cap "$ROOT"/compiler/main.cap)
# The compiler reaches Seachest's internals (its loader pins Seachest's files by SHA-256 and its
# native backend seals Seachest's image) by its pinned text, with no option (PRIV_SEACHEST_INTERNAL).
SRCF="$SRC"
# The test compiler's sources: the test authority module and the test table (Makefile TEST_SRC).
TEST_SRC="$(sed -e "s|$ROOT/build/privileged_table.cap|$ROOT/build/privileged_table_test.cap|" -e "s|$ROOT/compiler/authority_production.cap|$ROOT/compiler/authority_test.cap|" <<<"$SRC")"
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
pass=0; fail=0
ok()  { pass=$((pass+1)); printf '  pass  %s\n' "$1"; }
bad() { fail=$((fail+1)); printf '  FAIL  %s: %s\n' "$1" "$2"; }
section() { echo; echo "== $1"; }
# A test's own compiler flags, from its `// flags:` line: --release, --strict, and
# --privileged-tests for the tests of what only the compiler's own modules may do (option A,
# docs/proposals/CSOURCE-V0.2.md section 12).
tflags() { sed -n 's|^// flags: ||p' "$1" | head -1; }
# The compiler for a test file: the test compiler if its flags hold a test option, else production.
cfor() { case " $(tflags "$1") " in *" --privileged-tests "*|*" --seachest-tests "*) echo "$CT" ;; *) echo "$C" ;; esac; }

# Shards. Every section is in one shard block (`if in_shard X; then  # shard X` ... `fi  # shard X`),
# and each block belongs to one part, X. A shard is a set of parts, listed in shard_parts below, and
# CAPSTAN_SHARD=<shard> runs the blocks of its parts, in the order they appear here. CI runs the
# suite as parallel jobs, one per shard, in three families, each of which divides the parts exactly
# (every part in one shard of the family):
#   - pull requests and pushes: hol, hol2, native, rest and rest2;
#   - a full run (tests/run.sh --full: the nightly, merge trains, a dispatch with full: true) on
#     Linux: linux1 to linux5, about an hour each;
#   - a full run on macOS, whose runners are scarce: macos1 to macos3.
# tests/unit/run_shards.py checks all of this, and that ci.yml runs each family where it should.
# The default, all, runs everything at once (releases and local runs).
shard_parts() {   # shard_parts NAME: the parts of shard NAME (one line per shard, in this exact form)
  case "$1" in
    hol) echo "hol" ;;
    hol2) echo "hol2" ;;
    native) echo "native native2" ;;
    rest) echo "rest" ;;
    rest2) echo "rest2 rest3 rest4 rest5" ;;
    linux1) echo "native2" ;;
    linux2) echo "hol hol2 native" ;;
    linux3) echo "rest rest2" ;;
    linux4) echo "rest3 rest4" ;;
    linux5) echo "rest5" ;;
    macos1) echo "rest4" ;;
    macos2) echo "rest2 rest3" ;;
    macos3) echo "rest hol hol2 native native2 rest5" ;;
    *) return 1 ;;
  esac
}
SHARD="${CAPSTAN_SHARD:-all}"
if [[ "$SHARD" == all ]]; then PARTS=""
elif ! PARTS="$(shard_parts "$SHARD")"; then
  echo "CAPSTAN_SHARD must be all or a shard that shard_parts lists (hol, hol2, native, rest, rest2, linux1 to linux5, macos1 to macos3), not $SHARD" >&2; exit 2
fi
in_shard() { [[ "$SHARD" == all || " $PARTS " == *" $1 "* ]]; }
# Generated reports (docs/CONFORMANCE.md, docs/CWE-ATLAS.md, docs/CWE-CATALOGUE.md) are regenerated
# by the merge train in its own mechanical commit, so pull requests leave them alone and never
# conflict over them. CAPSTAN_GENERATED=check (the default; trains, main, the nightly, releases and
# local runs) requires each to equal its generator's output. CAPSTAN_GENERATED=defer (ordinary pull
# requests, set by ci.yml) still runs every generator and every check it makes, and reports a
# difference from the committed file as deferred to the train instead of failing.
GENERATED="${CAPSTAN_GENERATED:-check}"
case "$GENERATED" in check|defer) ;; *) echo "CAPSTAN_GENERATED must be check or defer, not $GENERATED" >&2; exit 2 ;; esac
doc_current() {   # doc_current file label generator-output
  if git -C "$ROOT" diff --quiet -- "$1"; then ok "$3; generated $1 is current"
  elif [[ "$GENERATED" == defer ]]; then
    echo "  defer $1 differs from the generator's output; the merge train regenerates it, and trains and main check it"
    git -C "$ROOT" checkout -q -- "$1"
  else bad "$2 documentation drift" "$(git -C "$ROOT" diff -- "$1" | head -40)"; fi
}

# The HOL libraries (shards hol and hol2). Each is an independent `capstan test` run (it re-proves
# the libraries it imports), so they run in parallel, CAPSTAN_JOBS at a time (default: the number of
# CPUs), the longest first. They are the longest part of the suite, so two shards share them:
# hol_order lists every library once, the longest first, and hol_part 1 and hol_part 0 take
# alternate lines of that list, so each library is in exactly one part whatever is added to
# HOL_LIBS. CAPSTAN_SHARD=all runs them all at once, as before. tests/unit/run_shards.py checks
# that shard hol runs and reports part 1 and shard hol2 part 0.
HOL_LIBS=(rewrite:"rewriting (matching, instantiation, depth rewriting, beta)" classical:"classical logic (excluded middle derived from the choice axiom)" taut:"tautology checker" parse:"term parser with type inference" quant:"existential reasoning" nums:"natural numbers from the axiom of infinity: the Peano properties" arith:"arithmetic: addition and multiplication by recursion, their laws by induction" order:"order, predecessor and subtraction" pairs:"pairs: the product type, equality, FST and SND" div:"division with remainder, DIV and MOD" exp:"exponentiation and its laws" numeral:"binary numerals: 2 EXP 64 computed by proof" lemmas:"order lemmas, uniqueness of quotient and remainder" word:"64-bit words: modular addition and multiplication" wordlaws:"remainder laws; word addition and multiplication associate and distribute" wordcmp:"unsigned and signed word comparison" checked:"checked arithmetic: the overflow rules and their laws" int:"the integers: a new type of equivalence classes, its ring and order laws" sval:"signed values of words; checked +, - and * exact unless the true result is out of range" x64:"x86-64 add, sub and imul: OF is exactly overflow of the true result" arith_dp:"a proof-producing decision procedure for linear arithmetic over num" cap_sem:"the semantics of a Capstan subset: checked int expressions, assignment, if, while, return" x64cmp:"x86-64 cmp with setl/setle/sete is the true signed comparison" x64m:"an x86-64 machine model; the checked + - * blocks native code emits" compile_e:"the model compiler for expressions, with native.cap's templates" wordring:"group laws for 64-bit words" ce_correct:"correctness of the model compiler for every expression" fuel:"fuel monotonicity for statement execution" compile_s:"the model compiler for statements, with native.cap's templates" cs_correct:"correctness of the model compiler for every well-formed statement" fn_frame:"the function frame: prologue, epilogue and frame addresses" fn_correct:"correctness of the model compiler for a function" compile_c:"the model compiler with calls: stage 1's on every tree without calls" compile_sc:"the statement and function compilers with calls: stage 1's on every program without calls" call_frame:"calls on the machine model: the return slot survives the callee, and a call returns to the instruction after it" da:"definite assignment: an expression depends only on the variables it reads (callee locals start anywhere)" stack_budget:"the stack budget for calls: a callee entered below its caller's pushes has the rest of the budget" fn_ok:"the statements of theorems 4' to 6': the program in place (PROGAT), a callee's arguments (ARGST) and every function behaving as the semantics says (FNOK)" ce_calls:"theorem 4' with calls, case by case: the leaves (a literal, a variable read through the frame)" authority:"Schooner's start plan: authority that starts within each program's role stays there, and only the motion gate can reach the motors" facts:"matching rules to facts, and propositional consequence" authority_kernel:"Schooner's kernel keeps to the start plan: each operation, as kernel/helm/objects.cap writes it, is a step the plan proofs allow, nothing withdrawn comes back, and every system a plan starts is within its roles and stays there" motion_gate:"a stopped robot has no power or is lowered gently for at most ten seconds: every operation of the motion gate, read from its source, keeps to it, and only a reset starts the robot again" storage:"no two areas of the storage ever meet: whatever a program asks for, every word that is read, written or erased for it is in its own area" power_cut:"a power cut never spoils a save: after any step, done or cut off, the last finished save or the one being finished is there whole" front_time:"the program in front takes no time from another (every program keeps its own, whoever is in front)" across:"a question between processor cores arrives once and whole, and so does its answer" mine_clearance:"Mine Clearance keeps the ground round a find closed: every operation of the module, read from its source, keeps to it, and no order that it accepts brings the robot back until a person says that the find is dealt with" space:"Schooner keeps programs apart in memory: maps that pass the check share no page, nothing that can be written can be run, and no table is in reach (proved)" cores:"Schooner keeps the programs of two processor cores apart: they share no page but one that the program in front may only look at, or a device's that both plans name (proved)" home:"Schooner's own memory map: whenever a program has started, no page that the kernel can write is one that it can run, no program can use its memory, and its page tables are in no page that it can reach" cap_calls:"the semantics with calls (stage 2): it agrees with stage 1 on every program without calls" manifest:"the key-theorem manifest: specification closures, same-named definitions told apart" list:"lists: NIL and CONS distinct, CONS injective, induction" listrec:"list recursion, LENGTH and APPEND" cond:"the conditional and pair surjectivity" tree:"binary trees: LEAF and NODE distinct and injective, induction" treerec:"recursion on binary trees" expr:"expressions over 64-bit words and their evaluator" stack:"a verified compiler from expressions to a stack machine" stackv:"the verified compiler with variables" stmt:"verified compilation of assignment programs over a store" regs:"a verified compiler to a register machine" ccam:"a model of the single-frame scalar fragment of CCAM v0.1: the step rule of every instruction, stopped machines stay stopped" ccam_lower:"cap_sem related to CCAM v0.1 (RFC D3): every integer expression, lowered as ccam_lowering.cap lowers it, is simulated step for step" bytes:"little-endian bytes: the eight bytes of a word decode to it" bits:"bits: ODD, BITW for bitwise operations on k-bit words, its bound, and evaluation on numerals" word32:"32-bit words: SHA-256's operations, their bounds, and evaluation on numerals" sha256_spec:"SHA-256's functions and constants as FIPS 180-4 defines them, evaluated on numerals" x64enc_eval:"#871: the in-logic encoding of the model compiler's code for the pinned artifact's function is exactly the 217 bytes the production compiler emitted" sink_types:"the sink-types claim (SINK-TYPES-V0.1 section 5) for a core calculus: in a well-typed program every value that reaches a sink was made by a literal or by that sink type's constructor" sha256_compress:"SHA-256's message schedule and compression function: the schedule is FIPS 180-4's for every block; the first words and rounds of abc by evaluation" sha256_kat:"SHA-256 known answer: COMPRESS256 of the block of FIPS 180-4's abc from IV256 is the published digest, proved in the kernel" x64atomic:"x86-64 lock cmpxchg, lock xadd and xchg on a word of memory: what they store and return, and that nothing else changes" reach:"what a system can reach, and a property that no step loses" actor_credits:"actors: credits are conserved, so a mailbox never overflows (G2); an actor runs once at a time" actor_copy:"actors: a message is a separate copy of the same shape, and no heap refers into another (G1)" actor_hops:"actors: what one event can cause is bounded (G4)" actor_turns:"actors: one that is ready gets its turn (G3)" actor_replay:"actors: the same choices give the same run (G5)" halyard_laws:"Halyard: the laws of quotients, shifts and bits that the reading of its decoders uses" halyard_a:"Halyard: no decoder it covers can fail or fail to end on any file, part 1 of 4" halyard_b:"the same, part 2 of 4" halyard_c:"the same, part 3 of 4" halyard_d:"the same, part 4 of 4" net:"the network library: nothing sent to a machine can make it fail, or fail to end")
HOL_JOBS="${CAPSTAN_JOBS:-$(getconf _NPROCESSORS_ONLN 2>/dev/null || sysctl -n hw.ncpu 2>/dev/null || echo 2)}"
# macOS runners have 7 GB: at most two of the large libraries (~0.8 GB each, more on macOS) at once.
[[ -z "${CAPSTAN_JOBS:-}" && "$(uname -s)" == Darwin && "$HOL_JOBS" -gt 2 ]] && HOL_JOBS=2
HOL_FIRST=" x64enc_eval ccam_lower ce_calls fn_ok fn_correct cs_correct compile_sc compile_s ce_correct cap_calls compile_c da stack_budget call_frame fn_frame compile_e x64m authority_kernel motion_gate "
hol_order() { local lib n
  for lib in "${HOL_LIBS[@]}"; do n="${lib%%:*}"; [[ "$HOL_FIRST" != *" $n "* ]] || echo "$n"; done
  for lib in "${HOL_LIBS[@]}"; do n="${lib%%:*}"; [[ "$HOL_FIRST" == *" $n "* ]] || echo "$n"; done; }
hol_part() { hol_order | awk -v part="$1" 'NR % 2 == part'; }   # hol_part 1: lines 1, 3, 5...; hol_part 0: lines 2, 4, 6...
hol_run() {   # runs the libraries named on standard input
  mkdir -p "$tmp/holpar"
  xargs -P "$HOL_JOBS" -I{} bash -c 's=$SECONDS; "$1/bin/capstan" test "$1/lib/hol/$2_tests.cap" >"$3/$2.out" 2>&1; echo $? >"$3/$2.rc"; echo $((SECONDS-s)) >"$3/$2.secs"' _ "$ROOT" {} "$tmp/holpar"
}
hol_report() {   # hol_report part: one result per library of that part, in the order of HOL_LIBS, with the same pass condition as one at a time
  local lib name what out part times=""
  part=" $(hol_part "$1" | tr '\n' ' ')"
  for lib in "${HOL_LIBS[@]}"; do
    name="${lib%%:*}"; what="${lib#*:}"
    [[ "$part" == *" $name "* ]] || continue
    out="$(cat "$tmp/holpar/$name.out" 2>/dev/null)"
    if [[ "$(cat "$tmp/holpar/$name.rc" 2>/dev/null)" == 0 ]] && grep -q ', 0 failed' <<<"$out"; then
      ok "$what: $(tail -1 <<<"$out")"
    else bad "HOL $name" "$(grep -E 'FAIL|error|Killed' <<<"$out" | head -5)"; fi
    times="$times $name=$(cat "$tmp/holpar/$name.secs" 2>/dev/null || echo '?')"
  done
  echo "  time  HOL libraries, seconds each (for balancing the shards):$times"
}

[[ -x "$C" ]] || make -s -C "$ROOT" bootstrap
make -s -C "$ROOT" test-toolchain >/dev/null

if in_shard rest; then  # shard rest
section "agent instructions: AGENTS.md (Codex), CLAUDE.md (Claude) and .github/copilot-instructions.md (Copilot) are identical"
if cmp -s "$ROOT/AGENTS.md" "$ROOT/CLAUDE.md"; then ok "AGENTS.md and CLAUDE.md match"; else bad "AGENTS.md and CLAUDE.md differ; change all three together" "$(diff "$ROOT/AGENTS.md" "$ROOT/CLAUDE.md" | head -20)"; fi
if cmp -s "$ROOT/.github/copilot-instructions.md" "$ROOT/CLAUDE.md"; then ok ".github/copilot-instructions.md and CLAUDE.md match"; else bad ".github/copilot-instructions.md and CLAUDE.md differ; change all three together" "$(diff "$ROOT/.github/copilot-instructions.md" "$ROOT/CLAUDE.md" | head -20)"; fi

section "K0: complete CVE population, race patterns and kernel-specific memory projections"
if out="$($PY "$ROOT/tests/k0/check.py" 2>&1)"; then ok "$out"; else bad "K0 study checks" "$out"; fi

section "OS0: operating-system attack classes and Schooner closure mechanisms"
if out="$($PY "$ROOT/tests/os0/check.py" 2>&1)"; then ok "$out"; else bad "OS0 study checks" "$out"; fi

section "diagnostics: printing many of them takes linear time"
# 30,000 errors and 30,000 warnings in one file: each source excerpt is found through line starts
# indexed once, not by scanning the file from the top (which took minutes). The run must finish,
# summary line included, within 20 s: about 0.5 s is usual, and main before this took about 55 s.
# 30,000 declarations stay well inside the AST-node budget (MAX_TOTAL_AST_NODES).
if out="$($PY - "$C" "$tmp/many_diags.cap" <<'PYEOF' 2>&1
import subprocess, sys
capstanc, path = sys.argv[1], sys.argv[2]
with open(path, "w") as fh:
    fh.write("int main() {\n" + "".join('    string k%d = "AKIAIOSFODNN7EXAMPLE";\n' % i for i in range(30000)) + "    return 0;\n}\n")
try:
    r = subprocess.run([capstanc, "check", path], capture_output=True, text=True, timeout=20)
except subprocess.TimeoutExpired:
    sys.exit("did not finish within 20 s")
lines = r.stdout.splitlines() + r.stderr.splitlines()
errors = sum("error[CWE-798]" in l for l in lines)
warnings = sum("warning[" in l for l in lines)
if errors != 30000 or warnings < 30000 or "30000 error(s); no code generated" not in lines:
    sys.exit("expected 30000 CWE-798 errors, their warnings and the summary line; got %d errors, %d warnings" % (errors, warnings))
PYEOF
)"; then ok "60,000 diagnostics printed with their excerpts within 20 s"; else bad "many diagnostics" "$out"; fi

section "lexer: a long literal takes linear time"
# String, interpolated-string and HTML literals of 2 MB, plain and made of escapes: the lexer
# decodes whole runs between escapes and joins them once. Appending byte by byte took time
# quadratic in the length (72 s for 800,000 bytes); each file must now check within 20 s (about
# 0.1 s is usual). tests/accept/long_literals.cap checks that the decoded bytes are right.
if out="$($PY - "$C" "$tmp/long_literal.cap" <<'PYEOF' 2>&1
import subprocess, sys
capstanc, path = sys.argv[1], sys.argv[2]
n = 2 * 1024 * 1024
cases = [
    ("plain string", 'int main() { string s = "%s"; return s.len() - s.len(); }' % ("x" * n)),
    ("string of escapes", 'int main() { string s = "%s"; return s.len() - s.len(); }' % ("\\n\\\\" * (n // 4))),
    ("interpolated string", 'int main() { int k = 1; string s = $"%s{k}%s"; return s.len() - s.len(); }' % ("y" * (n // 2), "\\t" * (n // 4))),
    ("HTML literal", 'int main() { Html<Flow> h = html"<p>%s</p>"; return 0; }' % ("z\\\\" * (n // 3))),
]
for name, source in cases:
    with open(path, "w") as fh:
        fh.write(source + "\n")
    try:
        r = subprocess.run([capstanc, "check", path], capture_output=True, text=True, timeout=20)
    except subprocess.TimeoutExpired:
        sys.exit("%s of %d bytes: did not finish within 20 s" % (name, n))
    if r.returncode != 0 or "error" in r.stdout + r.stderr:
        sys.exit("%s: check failed: %s" % (name, (r.stdout + r.stderr)[:300]))
PYEOF
)"; then ok "2 MB string, escape, interpolated and HTML literals each checked within 20 s"; else bad "long literals" "$out"; fi

# Numbering tables that two branches can both extend without a merge conflict: node and type kinds
# in the compiler, and host handle kinds, which the C and native runtimes must number alike.
if out="$($PY "$ROOT/tests/unit/const_tables.py" "$ROOT" 2>&1)"; then ok "$out"; else bad "const tables" "$out"; fi
# The benchmark gate's counter limits (bench/counter-limits.tsv) may only go down; the bench
# section (--full) measures against them, and these checks run on every pull request.
if out="$($PY "$ROOT/bench/limits.py" check 2>&1)"; then ok "$out"; else bad "benchmark counter limits" "$out"; fi
if out="$($PY "$ROOT/tests/unit/bench_limits.py" "$ROOT" 2>&1)"; then ok "$out"; else bad "benchmark counter limits refusals" "$out"; fi
if out="$($PY "$ROOT/tests/unit/bench_gate.py" "$ROOT" 2>&1)"; then ok "$out"; else bad "benchmark gate measurement refusals" "$out"; fi

section "HTML contexts (CWE-79): differential test against a WHATWG parser"
# Every Html join the checker accepts must put its escaped text where html5lib (a WHATWG-conformant
# parser) puts it in element text or a safe attribute. html5lib is not vendored: CI installs a pinned
# copy; without it the check is reported as not run, never as passed.
if $PY -c "import html5lib" 2>/dev/null; then
  if out="$($PY "$ROOT/tests/unit/html_context_oracle.py" "$C" 400 "${FUZZ_SEED:-1}" 2>&1)"; then ok "$(tail -1 <<<"$out")"; else bad "HTML context oracle" "$out"; fi
  # Typed HTML literals (docs/HTML-TYPED-TREE.md): every accepted literal's page parses without
  # error and builds exactly the elements written; with VNU_JAR set, vnu.jar also validates it.
  if out="$($PY "$ROOT/tests/unit/html_typed_oracle.py" "$C" "$ROOT/runtime" 200 "${FUZZ_SEED:-1}" 2>&1)"; then ok "$(tail -1 <<<"$out")"; else bad "typed HTML oracle" "$out"; fi
else
  echo "  not run: html5lib is not installed (pip install html5lib==1.1)"
fi

section "spec coverage: every language area has tests"
if [[ "$GENERATED" == defer ]]; then
  if out="$($PY "$ROOT/tests/spec_coverage.py" --check-coverage 2>&1)"; then ok "$(tail -1 <<<"$out")"; else bad "spec coverage" "$out"; fi
  if $PY "$ROOT/tests/spec_coverage.py" --check >/dev/null 2>&1; then ok "docs/CONFORMANCE.md is current"
  else echo "  defer docs/CONFORMANCE.md differs from the generator's output; the merge train regenerates it, and trains and main check it"; fi
elif out="$($PY "$ROOT/tests/spec_coverage.py" --check 2>&1)"; then ok "$(tail -1 <<<"$out")"; else bad "spec coverage" "$out"; fi
# SPEC.md's built-in signatures take as many arguments as the compiler accepts (they drifted once).
if out="$($PY "$ROOT/tests/spec_signatures.py" "$C" 2>&1)"; then ok "$out"; else bad "spec signatures" "$out"; fi
# Audited decoders (decision 10 of 13 December 2026): every pin matches its file, and the number of
# unmark() sites equals the reviewed ceiling (tests/unmark_ceiling.txt), so it cannot rise unseen.
if out="$($PY "$ROOT/scripts/decoder-pins.py" 2>&1)"; then ok "$out"; else bad "decoder pins" "$out"; fi
# No file is exempt from the labelled-values rules by its name or path, Seachest included.
if out="$($PY "$ROOT/tests/implicit_flow/exemptions.py" "$ROOT" 2>&1)"; then ok "$out"; else bad "implicit-flow exemptions" "$out"; fi
# Input rebuilt into a string is closed at the sinks (SINK-TYPES-V0.1, S6): every builtin that
# reaches outside refuses a computed string, or encodes it.
if out="$($PY "$ROOT/tests/implicit_flow/sinks.py" "$C" "$CT" "$ROOT" 2>&1)"; then ok "$out"; else bad "sinks take no computed string" "$out"; fi
# The nine reproducers of #991 and later routes: a byte of input keeps its label to every sink.
if out="$($PY "$ROOT/tests/implicit_flow/routes.py" "$C" "$ROOT" 2>&1)"; then ok "$out"; else bad "routes for a byte of input" "$out"; fi
if out="$($PY "$ROOT/tests/implicit_flow/ordinary.py" "$C" "$ROOT" "$CC" $WFLAGS 2>&1)"; then ok "$out"; else bad "ordinary programs that choose text" "$out"; fi
if out="$($PY "$ROOT/tests/implicit_flow/letters.py" "$C" "$CC" $WFLAGS 2>&1)"; then ok "$out"; else bad "letters beyond ASCII that input may choose" "$out"; fi
if out="$($PY "$ROOT/tests/implicit_flow/library.py" "$C" "$ROOT" 2>&1)"; then ok "$out"; else bad "the choice rule and the libraries" "$out"; fi
# An audited decoder gives what it reads with its label (I6).
if out="$($PY "$ROOT/tests/implicit_flow/decoders.py" "$ROOT" 2>&1)"; then ok "$out"; else bad "decoders keep labels" "$out"; fi
# Whole-program pins (decisions 10 and 16): the compiler carries the pins of its own sources and
# allows unmark(), and the decoder exemption, only in exactly that program. Programs that contain
# some or all of its files verbatim, plus anything else, get nothing.
wp="$tmp/wholepin"; mkdir -p "$wp/full" "$wp/part" "$wp/edit"
pins="$($PY -c 'import hashlib,sys;print(",".join(sorted(hashlib.sha256(open(f,"rb").read()).hexdigest() for f in sys.argv[1:])))' $SRC)"
if grep -qF "$pins" "$ROOT/build/stage3.c"; then ok "whole-program pins: the compiler carries the pins of exactly its own sources"
else bad "whole-program pins" "build/stage3.c does not carry the pins of the compiler's sources"; fi
# A native build links the runtime given with --rt; it is not one of the program's own files, so a
# native compiler also carries exactly the pins of the compiler's sources.
if "$C" native -o "$wp/n1" --rt "$ROOT/lib/native/rt.cap" $SRC >/dev/null 2>&1 && grep -qaF "$pins" "$wp/n1"; then ok "whole-program pins: a native compiler carries the pins of its sources, without the runtime"
else bad "whole-program pins (native)" "the native compiler does not carry the pins of the compiler's sources"; fi
cat > "$wp/attack.cap" <<'CAP'
export int strip(Tainted int x) { return unmark(x); }
CAP
for f in $SRC; do cp "$f" "$wp/full/"; done; cp "$wp/attack.cap" "$wp/full/"
wpmsg="allowed only in the compiler's own whole pinned program"
if out="$(cd "$wp/full" && "$C" check $(for f in $SRC; do basename "$f"; done) attack.cap 2>&1)"; then bad "whole-program pins: compiler sources plus one file" "accepted unmark()"
elif grep -qF "$wpmsg" <<<"$out"; then ok "whole-program pins: the compiler's sources verbatim plus one more file get no unmark()"
else bad "whole-program pins: compiler sources plus one file" "$(grep -m1 error <<<"$out")"; fi
cp "$ROOT/compiler/ast.cap" "$ROOT/compiler/lexer.cap" "$wp/attack.cap" "$wp/part/"
if out="$(cd "$wp/part" && "$C" check ast.cap lexer.cap attack.cap 2>&1)"; then bad "whole-program pins: verbatim lexer in another program" "accepted unmark()"
elif grep -qF "$wpmsg" <<<"$out"; then ok "whole-program pins: a program that includes the genuine lexer verbatim gets no unmark()"
else bad "whole-program pins: verbatim lexer in another program" "$(grep -m1 error <<<"$out")"; fi
for f in $SRC; do cp "$f" "$wp/edit/"; done; cat "$wp/attack.cap" >> "$wp/edit/main.cap"
if out="$(cd "$wp/edit" && "$C" check $(for f in $SRC; do basename "$f"; done) 2>&1)"; then bad "whole-program pins: an edited compiler" "accepted unmark()"
elif grep -qF "$wpmsg" <<<"$out"; then ok "whole-program pins: the compiler's own files with one of them edited get no unmark()"
else bad "whole-program pins: an edited compiler" "$(grep -m1 error <<<"$out")"; fi

# The stable-core specification (spec/): its grammar agrees with the lexer and recognises the test corpus.
if out="$($PY "$ROOT/tests/spec/grammar_test.py" "$C" 2>&1)"; then ok "$(tail -1 <<<"$out")"; else bad "spec grammar" "$out"; fi
if out="$($PY "$ROOT/tests/spec/examples_test.py" "$C" "$CC" "$ROOT/runtime" 2>&1)"; then ok "$(tail -1 <<<"$out")"; else bad "spec examples" "$out"; fi
if out="$($PY "$ROOT/tests/spec/site_test.py" 2>&1)"; then ok "$(tail -1 <<<"$out")"; else bad "spec site" "$out"; fi

section "Capstan-native verification: F1 compositional guarantee model"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/f1_guarantee_model.cap" 2>&1)"; then
  ok "data, selection and control provenance; confidentiality; context safety; authority, effects and bounded-resource composition"
else
  bad "F1 compositional guarantee model" "$out"
fi

section "Capstan-native verification: experimental bounded region heap model"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/ccam_heap.cap" 2>&1)"; then
  ok "CCAM region heap model: typed records, arrays, allocation limits and atomic rejection"
else
  bad "CCAM region heap model" "$out"
fi

section "Capstan-native verification: aggregate CCAM register/heap execution bridge"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/ccam_aggregate_machine.cap" 2>&1)"; then
  ok "typed aggregate registers, opaque arena references, records, arrays, field operations and step limits"
else
  bad "aggregate CCAM register/heap execution bridge" "$out"
fi

section "Capstan-native verification: candidate aggregate execution and validation"
for module in schema dispatch block flow transfer cfg fixedpoint calls frames nominal_call stack program nominal_conformance sealed_program_tests cursor branch executor invoke lower_register lower_operand lower_block lower_function lower_smoke source token character decimal scan lex parse_cursor precedence expression expression_parse statement declaration symbol typecheck scalar_ir scalar_lower scalar_eval driver bootstrap_smoke return_source byte_buffer u16 u32 u64 patch32 rel32 native_reg rex modrm movimm alu jump ret syscall exit_code padding elf_ident elf_header elf_segment elf_image native_smoke operator_stack expr_reduce checked_add checked_sub checked_mul checked_div arithmetic scalar_machine native_driver native_source_smoke expression_pipeline runtime_budget runtime_region runtime_align runtime_span runtime_copy runtime_zero runtime_smoke native_reloc native_link; do
  if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/ccam_aggregate_${module}.cap" 2>&1)"; then
    ok "aggregate candidate $module"
  else
    bad "aggregate candidate $module" "$out"
  fi
done

section "Candidate native arena reservation"
if out="$( "$ROOT/bin/capstan-test" test --privileged-tests "$ROOT/verification/ccam_aggregate_native_arena_reserve.cap" 2>&1)"; then
  ok "bounded native arena reservation emission"
  if [[ "$(uname -s)" == "Linux" && "$(uname -m)" == "x86_64" ]]; then
    if out="$($PY "$ROOT/tests/unit/native_aggregate_arena_reserve.py" "$ROOT/build/ccam-aggregate-arena-reserve.bin" 2>&1)"; then
      ok "freestanding native arena reservation executes and preserves cursor on rejection"
    else
      bad "native arena reservation execution" "$out"
    fi
  fi
else
  bad "bounded native arena reservation emission" "$out"
fi

section "Candidate native arena word access"
if out="$( "$ROOT/bin/capstan-test" test --privileged-tests "$ROOT/verification/ccam_aggregate_native_arena_slots.cap" 2>&1)"; then
  ok "checked native arena load/store emission"
  if [[ "$(uname -s)" == "Linux" && "$(uname -m)" == "x86_64" ]]; then
    if out="$($PY "$ROOT/tests/unit/native_aggregate_arena_slots.py" "$ROOT/build/ccam-aggregate-arena-slots.bin" 2>&1)"; then
      ok "native arena word access preserves backing on rejected operations"
    else
      bad "native arena word access execution" "$out"
    fi
  fi
else
  bad "checked native arena load/store emission" "$out"
fi

section "Candidate native arena lifecycle"
if out="$( "$ROOT/bin/capstan-test" test --privileged-tests "$ROOT/verification/ccam_aggregate_native_arena_lifecycle.cap" 2>&1)"; then
  ok "bounded native arena lifecycle emission"
  if [[ "$(uname -s)" == "Linux" && "$(uname -m)" == "x86_64" ]]; then
    if out="$($PY "$ROOT/tests/unit/native_aggregate_arena_lifecycle.py" "$ROOT/build/ccam-aggregate-arena-lifecycle.bin" 2>&1)"; then
      ok "native arena mapping, reservation, access and release composition"
    else
      bad "native arena lifecycle execution" "$out"
    fi
  fi
else
  bad "bounded native arena lifecycle emission" "$out"
fi

section "Candidate native scalar records"
if out="$( "$ROOT/bin/capstan-test" test --privileged-tests "$ROOT/verification/ccam_aggregate_native_scalar_record.cap" 2>&1)"; then
  ok "bounded native scalar record emission"
  if [[ "$(uname -s)" == "Linux" && "$(uname -m)" == "x86_64" ]]; then
    if out="$($PY "$ROOT/tests/unit/native_aggregate_scalar_record.py" "$ROOT/build/ccam-aggregate-native-scalar-record.bin" 2>&1)"; then
      ok "native scalar record allocation and checked field access"
    else
      bad "native scalar record execution" "$out"
    fi
  fi
else
  bad "bounded native scalar record emission" "$out"
fi

section "Candidate native record boundary membership"
if out="$( "$ROOT/bin/capstan-test" test --privileged-tests "$ROOT/verification/ccam_aggregate_native_record_boundary.cap" 2>&1)"; then
  ok "bounded native record membership guard emission"
  if [[ "$(uname -s)" == "Linux" && "$(uname -m)" == "x86_64" ]]; then
    if out="$($PY "$ROOT/tests/unit/native_aggregate_scalar_record.py" "$ROOT/build/ccam-aggregate-native-record-boundary.bin" --guarded 2>&1)"; then
      ok "native guarded record access rejects forged interior headers"
    else
      bad "native record boundary execution" "$out"
    fi
  fi
else
  bad "bounded native record membership guard emission" "$out"
fi

section "Candidate native indexed arena"
if out="$( "$ROOT/bin/capstan-test" test --privileged-tests "$ROOT/verification/ccam_aggregate_native_indexed_arena.cap" 2>&1)"; then
  ok "indexed arena allocation and membership emission"
  if [[ "$(uname -s)" == "Linux" && "$(uname -m)" == "x86_64" ]]; then
    if out="$($PY "$ROOT/tests/unit/native_aggregate_indexed_arena.py" "$ROOT/build/ccam-native-indexed-arena.bin" 2>&1)"; then
      ok "native indexed arena capacity and membership execution"
    else
      bad "native indexed arena execution" "$out"
    fi
  fi
else
  bad "indexed arena emission" "$out"
fi

section "Candidate native indexed arena lifecycle"
if out="$( "$ROOT/bin/capstan-test" test --privileged-tests "$ROOT/verification/ccam_aggregate_native_indexed_lifecycle.cap" "$ROOT/verification/ccam_aggregate_native_indexed_arena.cap" 2>&1)"; then
  ok "indexed arena lifecycle emission"
  if [[ "$(uname -s)" == "Linux" && "$(uname -m)" == "x86_64" ]]; then
    if out="$($PY "$ROOT/tests/unit/native_aggregate_indexed_lifecycle.py" "$ROOT/build/ccam-native-indexed-lifecycle.bin" "$ROOT/build/ccam-native-indexed-arena.bin" 2>&1)"; then
      ok "native indexed arena combined lifecycle and allocation"
    else
      bad "native indexed lifecycle execution" "$out"
    fi
  fi
else
  bad "indexed lifecycle emission" "$out"
fi

section "Candidate native indexed dynamic scalar lists"
if out="$( "$ROOT/bin/capstan-test" test --privileged-tests "$ROOT/verification/ccam_aggregate_native_indexed_dynamic_list.cap" "$ROOT/verification/ccam_aggregate_native_indexed_arena.cap" 2>&1)"; then
  ok "indexed dynamic scalar list emission"
  if [[ "$(uname -s)" == "Linux" && "$(uname -m)" == "x86_64" ]]; then
    if out="$($PY "$ROOT/tests/unit/native_aggregate_indexed_dynamic_list.py" "$ROOT/build/ccam-native-indexed-lifecycle.bin" "$ROOT/build/ccam-native-indexed-dynamic-list.bin" 2>&1)"; then
      ok "native indexed dynamic scalar list growth and mutation"
    else
      bad "indexed dynamic list execution" "$out"
    fi
  fi
else
  bad "indexed dynamic list emission" "$out"
fi

section "Candidate native borrowed-FD output"
if out="$( "$ROOT/bin/capstan-test" test --privileged-tests "$ROOT/verification/ccam_aggregate_native_borrowed_output.cap" 2>&1)"; then
  ok "bounded borrowed-FD output emission"
  if [[ "$(uname -s)" == "Linux" && "$(uname -m)" == "x86_64" ]]; then
    if out="$($PY "$ROOT/tests/unit/native_aggregate_borrowed_output.py" "$ROOT/build/ccam-native-borrowed-fd-output.bin" 2>&1)"; then
      ok "native borrowed-FD output boundary execution"
    else
      bad "native borrowed-FD output execution" "$out"
    fi
  fi
else
  bad "bounded borrowed-FD output emission" "$out"
fi

section "Candidate native borrowed-FD input"
if out="$( "$ROOT/bin/capstan-test" test --privileged-tests "$ROOT/verification/ccam_aggregate_native_borrowed_fd.cap" 2>&1)"; then
  ok "bounded borrowed-FD input emission"
  if [[ "$(uname -s)" == "Linux" && "$(uname -m)" == "x86_64" ]]; then
    if out="$($PY "$ROOT/tests/unit/native_aggregate_borrowed_fd.py" "$ROOT/build/ccam-native-borrowed-fd-read.bin" 2>&1)"; then
      ok "native borrowed-FD input boundary execution"
    else
      bad "native borrowed-FD input execution" "$out"
    fi
  fi
else
  bad "bounded borrowed-FD input emission" "$out"
fi

section "Candidate native taint validation"
if out="$( "$ROOT/bin/capstan-test" test --privileged-tests "$ROOT/verification/ccam_aggregate_native_taint_validation.cap" 2>&1)"; then
  ok "native taint validation emission"
  if [[ "$(uname -s)" == "Linux" && "$(uname -m)" == "x86_64" ]]; then
    if out="$($PY "$ROOT/tests/unit/native_aggregate_taint_validation.py" "$ROOT/build/ccam-native-taint-validation.bin" 2>&1)"; then
      ok "native taint validation differential and boundary execution"
    else
      bad "native taint validation execution" "$out"
    fi
  fi
else
  bad "native taint validation emission" "$out"
fi

section "Candidate native bounded log escaping"
if out="$( "$ROOT/bin/capstan-test" test --privileged-tests "$ROOT/verification/ccam_aggregate_native_log_escape.cap" 2>&1)"; then
  ok "native log escape emission"
  if [[ "$(uname -s)" == "Linux" && "$(uname -m)" == "x86_64" ]]; then
    if out="$($PY "$ROOT/tests/unit/native_aggregate_log_escape.py" "$ROOT/build/ccam-native-log-escape.bin" 2>&1)"; then
      ok "native log escape differential and boundary execution"
    else
      bad "native log escape execution" "$out"
    fi
  fi
else
  bad "native log escape emission" "$out"
fi

section "Candidate native bounded tainted slicing"
if out="$( "$ROOT/bin/capstan-test" test --privileged-tests "$ROOT/verification/ccam_aggregate_native_tainted_slice.cap" 2>&1)"; then
  ok "native tainted slice emission"
  if [[ "$(uname -s)" == "Linux" && "$(uname -m)" == "x86_64" ]]; then
    if out="$($PY "$ROOT/tests/unit/native_aggregate_tainted_slice.py" "$ROOT/build/ccam-native-tainted-slice.bin" 2>&1)"; then
      ok "native tainted slice differential and boundary execution"
    else
      bad "native tainted slice execution" "$out"
    fi
  fi
else
  bad "native tainted slice emission" "$out"
fi

section "Candidate native bounded tainted lists"
if out="$( "$ROOT/bin/capstan-test" test --privileged-tests "$ROOT/verification/ccam_aggregate_native_tainted_list.cap" 2>&1)"; then
  ok "native tainted list emission"
  if [[ "$(uname -s)" == "Linux" && "$(uname -m)" == "x86_64" ]]; then
    if out="$($PY "$ROOT/tests/unit/native_aggregate_tainted_list.py" "$ROOT/build/ccam-native-tainted-list.bin" 2>&1)"; then
      ok "native tainted list differential and boundary execution"
    else
      bad "native tainted list execution" "$out"
    fi
  fi
else
  bad "native tainted list emission" "$out"
fi

section "Candidate native nominal LogText bridge"
if out="$( "$ROOT/bin/capstan-test" test --privileged-tests "$ROOT/verification/ccam_aggregate_native_log_bridge.cap" 2>&1)"; then
  ok "native LogText bridge emission"
  if [[ "$(uname -s)" == "Linux" && "$(uname -m)" == "x86_64" ]]; then
    if out="$($PY "$ROOT/tests/unit/native_aggregate_log_bridge.py" "$ROOT/build/ccam-native-log-bridge.bin" 2>&1)"; then
      ok "native LogText bridge differential and boundary execution"
    else
      bad "native LogText bridge execution" "$out"
    fi
  fi
else
  bad "native LogText bridge emission" "$out"
fi

section "Candidate native bounded join"
if out="$( "$ROOT/bin/capstan-test" test --privileged-tests "$ROOT/verification/ccam_aggregate_native_join.cap" 2>&1)"; then
  ok "native join emission"
  if [[ "$(uname -s)" == "Linux" && "$(uname -m)" == "x86_64" ]]; then
    if out="$($PY "$ROOT/tests/unit/native_aggregate_join.py" "$ROOT/build/ccam-native-join.bin" 2>&1)"; then
      ok "native join differential and boundary execution"
    else
      bad "native join execution" "$out"
    fi
  fi
else
  bad "native join emission" "$out"
fi

section "Candidate native scalar string conversions"
if out="$( "$ROOT/bin/capstan-test" test --privileged-tests "$ROOT/verification/ccam_aggregate_native_string_conversion.cap" 2>&1)"; then
  ok "bounded native scalar string conversion emission"
  if [[ "$(uname -s)" == "Linux" && "$(uname -m)" == "x86_64" ]]; then
    if out="$($PY "$ROOT/tests/unit/native_aggregate_string_conversion.py" "$ROOT/build/ccam-native-string-conversion.bin" 2>&1)"; then
      ok "native scalar string conversion differential execution"
    else
      bad "native scalar string conversion execution" "$out"
    fi
  fi
else
  bad "bounded native scalar string conversion emission" "$out"
fi

section "Candidate native scalar lists"
if out="$( "$ROOT/bin/capstan-test" test --privileged-tests "$ROOT/verification/ccam_aggregate_native_scalar_list.cap" 2>&1)"; then
  ok "bounded native scalar list emission"
  if [[ "$(uname -s)" == "Linux" && "$(uname -m)" == "x86_64" ]]; then
    if out="$($PY "$ROOT/tests/unit/native_aggregate_scalar_list.py" "$ROOT/build/ccam-native-scalar-list.bin" 2>&1)"; then
      ok "native scalar list differential and boundary execution"
    else
      bad "native scalar list execution" "$out"
    fi
  fi
else
  bad "bounded native scalar list emission" "$out"
fi

section "Candidate native stdout"
if out="$( "$ROOT/bin/capstan-test" test --privileged-tests "$ROOT/verification/ccam_aggregate_native_stdout.cap" 2>&1)"; then
  ok "bounded native stdout emission"
  if [[ "$(uname -s)" == "Linux" && "$(uname -m)" == "x86_64" ]]; then
    if out="$($PY "$ROOT/tests/unit/native_aggregate_stdout.py" "$ROOT/build/ccam-native-stdout.bin" 2>&1)"; then
      ok "native stdout execution and failure behavior"
    else
      bad "native stdout execution" "$out"
    fi
  fi
else
  bad "bounded native stdout emission" "$out"
fi

section "Candidate native process argument capture"
if out="$( "$ROOT/bin/capstan-test" test --privileged-tests "$ROOT/verification/ccam_aggregate_native_process_argv.cap" 2>&1)"; then
  ok "bounded native process argv emission"
  if [[ "$(uname -s)" == "Linux" && "$(uname -m)" == "x86_64" ]]; then
    if out="$($PY "$ROOT/tests/unit/native_aggregate_process_argv.py" "$ROOT/build/ccam-native-process-argv.bin" 2>&1)"; then
      ok "native process argument capture execution"
    else
      bad "native process argv execution" "$out"
    fi
  fi
else
  bad "bounded native process argv emission" "$out"
fi

section "Candidate aggregate native CLI and full compiler admission probe"
if [[ "$(uname -s)" == "Linux" && "$(uname -m)" == "x86_64" ]]; then
  if out="$($PY "$ROOT/tests/unit/native_aggregate_cli.py" "$ROOT" 2>&1)"; then
    ok "candidate aggregate CLI and complete compiler admission probe (not S1)"
    printf '%s\n' "$out"
  else
    bad "candidate aggregate CLI and complete compiler admission probe" "$out"
  fi
  if out="$($PY "$ROOT/tests/unit/native_workspace_seachest.py" "$ROOT" 2>&1)"; then
    ok "scalar and aggregate workspace Seachest source rejection"
  else
    bad "native workspace Seachest source rejection" "$out"
  fi
fi

section "Candidate native scalar record CFG lowering"
if out="$( "$ROOT/bin/capstan-test" test --privileged-tests "$ROOT/compiler/ast.cap" "$ROOT/compiler/lexer.cap" "$ROOT/compiler/parser.cap" "$ROOT/compiler/checker.cap" "$ROOT/verification/ccam_aggregate_native_record_lowering_tests.cap" 2>&1)"; then
  ok "checked scalar record CFG to direct native ELF"
  if [[ "$(uname -s)" == "Linux" && "$(uname -m)" == "x86_64" ]]; then
    if out="$($PY "$ROOT/tests/unit/native_aggregate_record_lowering.py" "$ROOT/build" 2>&1)"; then
      ok "native record source loop and signed arithmetic ELF execution"
    else
      bad "candidate native record lowering execution" "$out"
    fi
  fi
else
  bad "checked native scalar record lowering" "$out"
fi

section "Checked production AST to candidate aggregate evaluator"
if out="$( "$ROOT/bin/capstan" test "$ROOT/compiler/ast.cap" "$ROOT/compiler/lexer.cap" "$ROOT/compiler/parser.cap" "$ROOT/compiler/checker.cap" "$ROOT/verification/ccam_aggregate_checked_source_tests.cap" 2>&1)"; then
  ok "checked aggregate source leaf lowering and sealed invocation"
else
  bad "checked aggregate source leaf lowering" "$out"
fi

section "Capstan-native verification: CCAM arithmetic, typed registers and single-frame evaluator"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/ccam_core.cap" "$ROOT/verification/ccam_core_tests.cap" 2>&1)"; then
  ok "CCAM checked arithmetic, typed registers and single-frame evaluator tests"
else
  bad "CCAM Capstan arithmetic, register validation and evaluator" "$out"
fi

section "Capstan-native verification: precise GC reachability and transactional sweep model"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/gc_model.cap" 2>&1)"; then
  ok "precise roots, transitive/cyclic reachability, pointer-free leaves, invalid graphs, bounded worklist and failure-atomic sweep model"
else
  bad "precise GC reachability and transactional sweep model" "$out"
fi
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/gc_generational_model.cap" 2>&1)"; then
  ok "generational model: invariant (I) and minor-collection safety on random mutator runs, missing barriers detected"
else
  bad "generational collection model" "$out"
fi

section "Capstan-native verification: GC handles and immutable object layouts"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/gc_handle_model.cap" 2>&1)"; then
  ok "heap-instance identity, generation checks, nominal descriptors and pointer-map validation"
else
  bad "GC handles and immutable object layouts" "$out"
fi

section "CCAM-SF-P generated Lean adapter freshness"
if out="$($PY "$ROOT/scripts/generate_ccam_sf_lean_vectors.py" --check 2>&1)"; then
  ok "$out"
else
  bad "CCAM-SF-P generated Lean adapter freshness" "$out"
fi

section "CCAM-SF-P corpus schema negative controls"
if out="$($PY "$ROOT/tests/test_ccam_sf_vector_schema.py" 2>&1)"; then
  ok "$out"
else
  bad "CCAM-SF-P corpus schema negative controls" "$out"
fi

section "CCAM-SF-P canonical vectors: strict corpus validation and concrete evaluator traces"
if out="$($PY "$ROOT/scripts/run-ccam-sf-vectors.py" 2>&1)"; then
  ok "$out"
else
  bad "CCAM-SF-P canonical vector conformance" "$out"
fi


section "Capstan-native verification: CCAM v0.2 scratch reservation arithmetic prototype"
if out="$( "$ROOT/tests/ccam_m.sh" test "$ROOT/verification/ccam_memory_reservation.cap" 2>&1)"; then
  ok "CCAM scratch reservation arithmetic, alignment, capacity and failure atomicity"
else
  bad "CCAM scratch reservation arithmetic prototype" "$out"
fi

section "Capstan-native verification: CCAM v0.2 scratch region lifecycle model"
if out="$( "$ROOT/tests/ccam_m.sh" test "$ROOT/verification/ccam_memory_region_model.cap" 2>&1)"; then
  ok "CCAM region admission, ownership, generation invalidation, bounded views and failure atomicity"
else
  bad "CCAM scratch region lifecycle model" "$out"
fi

section "Capstan-native verification: CCAM v0.2 bounded multi-region byte store"
if out="$( "$ROOT/tests/ccam_m.sh" test "$ROOT/verification/ccam_memory_store_model.cap" 2>&1)"; then
  ok "CCAM bounded region table, aggregate admission, byte storage, typed scalar access and lifecycle"
else
  bad "CCAM multi-region byte store model" "$out"
fi
if out="$($PY "$ROOT/tests/keel/ccam_memory_oracle.py" "$C" "$CC" $WFLAGS 2>&1)"; then
  ok "$out"
else
  bad "CCAM independent byte-store oracle" "$out"
fi

section "Capstan-native verification: CCAM v0.2 region-capability CFG lifecycle validator"
if out="$( "$ROOT/tests/ccam_m.sh" test "$ROOT/verification/ccam_memory_flow_validator.cap" 2>&1)"; then
  ok "CCAM bounded region lifecycle dataflow, linear overwrite, CFG joins and return checks"
else
  bad "CCAM region-capability CFG lifecycle validator" "$out"
fi

section "Capstan-native verification: CCAM v0.2 frame-unwind cleanup model"
if out="$( "$ROOT/tests/ccam_m.sh" test "$ROOT/verification/ccam_memory_unwind_model.cap" 2>&1)"; then
  ok "CCAM frame-exit cleanup, full-capacity wiping, owner isolation and failure-atomic accounting"
else
  bad "CCAM frame-unwind cleanup model" "$out"
fi

section "Capstan-native verification: CCAM multi-function calls and frames"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/ccam_calls.cap" "$ROOT/verification/ccam_initial_state_tests.cap" 2>&1)"; then
  ok "CCAM function validation, argument transfer, call depth and atomic returns"
else
  bad "CCAM multi-function evaluator" "$out"
fi

section "Capstan-native verification: CCAM v0.2-M validator (managed profile)"
if out="$( "$ROOT/tests/ccam_m.sh" test "$ROOT/verification/ccam_m.cap" "$ROOT/verification/ccam_m_validate_tests.cap" 2>&1)"; then
  ok "v0.2-M descriptors, register types, closed instructions, entry and manifest, undecided constructs rejected"
else
  bad "CCAM v0.2-M validator" "$out"
fi
for probe in validated resolved; do
  if out="$( "$ROOT/tests/ccam_m.sh" check "$ROOT/verification/ccam_m_forge_${probe}_probe.cap" 2>&1)"; then
    bad "v0.2-M ${probe} program opacity" "an importing module built or changed a ${probe} program"
  elif grep -qF "error[CAP-PRIVATE]" <<<"$out" && ! grep -F "error[" <<<"$out" | grep -qvF "error[CAP-PRIVATE]"; then
    ok "v0.2-M ${probe} program cannot be built, read or changed outside the validator"
  else
    bad "v0.2-M ${probe} program opacity" "$out"
  fi
done
if out="$($PY "$ROOT/tests/test_ccam_m_schema.py" 2>&1)"; then
  ok "v0.2-M closed schema agrees with the validator"
else
  bad "CCAM v0.2-M schema" "$out"
fi
if out="$($PY "$ROOT/tests/test_ccam_m_fragment.py" 2>&1)"; then
  ok "v0.2-M canonical fragment (G2-4c) reproduced by an independent encoder"
else
  bad "CCAM v0.2-M canonical fragment encoding" "$out"
fi
if out="$($PY "$ROOT/tests/test_ccam_m_production_boundary.py" 2>&1)"; then
  ok "v0.2-M production boundary (Q-M1 layer 1): no production module builds or loads a document"
else
  bad "CCAM v0.2-M production boundary" "$out"
fi
# CCAM migration plan step 2.1: checked source lowered to v0.2-M, each function in the module
# its file's text is (tools/ccam_modules.py), and the same outcomes as the v0.1 lowering.
if out="$($PY "$ROOT/tests/test_ccam_modules.py" 2>&1)"; then
  ok "v0.2-M module identities: a library file or pinned compiler module by its text, any other text no reserved module"
else
  bad "CCAM v0.2-M module identities" "$out"
fi
out2=""
if out="$( "$ROOT/tests/ccam_m.sh" test "$ROOT/compiler/ast.cap" "$ROOT/compiler/lexer.cap" "$ROOT/compiler/parser.cap" "$ROOT/compiler/checker.cap" "$ROOT/compiler/seachest_embed.cap" "$ROOT/lib/seachest/sha256.cap" "$ROOT/compiler/seachest_pin.cap" "$ROOT/verification/ccam_lowering_m.cap" "$ROOT/build/ccam_modules.cap" 2>&1)" &&
   out2="$( "$ROOT/tests/ccam_m.sh" test "$ROOT/compiler/ast.cap" "$ROOT/compiler/lexer.cap" "$ROOT/compiler/parser.cap" "$ROOT/compiler/checker.cap" "$ROOT/compiler/seachest_embed.cap" "$ROOT/lib/seachest/sha256.cap" "$ROOT/compiler/seachest_pin.cap" "$ROOT/verification/ccam_lowering_m.cap" "$ROOT/verification/ccam_lowering_m_reserved_tests.cap" "$ROOT/verification/fixtures/ccam_modules_fixture.cap" 2>&1)"; then
  ok "v0.2-M lowering (steps 2.1, 2.3): modules by text (a reserved one refused without its pin), exports, the v0.2-M validator, scalar programs lowered to v0.1's instructions and run as under v0.1 (M-SUB-01), strings and their diagnostics, gated builtins refused"
else
  bad "CCAM v0.2-M lowering" "$out${out2:-}"
fi
if out="$( "$ROOT/tests/ccam_m.sh" test "$ROOT/verification/ccam_m.cap" "$ROOT/verification/ccam_m_eval.cap" "$ROOT/verification/ccam_m_v01.cap" "$ROOT/verification/ccam_m_eval_tests.cap" 2>&1)"; then
  ok "v0.2-M evaluator: records, arrays, byte strings, optionals, effects and trace, heap envelope, determinism, v0.1 programs unchanged (M-SUB-01)"
else
  bad "CCAM v0.2-M evaluator" "$out"
fi
if out="$( "$ROOT/tests/ccam_m.sh" check "$ROOT/verification/ccam_m_forge_machine_probe.cap" 2>&1)"; then
  bad "v0.2-M machine opacity" "an importing module built or changed a machine"
elif grep -qF "error[CAP-PRIVATE]" <<<"$out" && ! grep -F "error[" <<<"$out" | grep -qvF "error[CAP-PRIVATE]"; then
  ok "v0.2-M machine cannot be built, read or changed outside the evaluator"
else
  bad "v0.2-M machine opacity" "$out"
fi
if out="$( "$ROOT/tests/ccam_m.sh" test "$ROOT/verification/ccam_m_heap_tests.cap" 2>&1)"; then
  ok "v0.2-M heap: collection unobservable (M-GC-01), envelope, wiping log, charge comparison between two programs"
else
  bad "CCAM v0.2-M heap and charges" "$out"
fi
# CCAM migration plan step 2.2: the evaluator against itself as it was before step 2.2 (the same
# outcomes, steps, peaks, heaps, wiping logs and traces on generated programs and the vectors,
# negative controls), and its speed against a floor; then the v0.2-M driver tools/ccam_m_eval.cap.
if out="$($PY "$ROOT/tests/ccam_m_eval_speed.py" 2>&1)"; then
  while IFS= read -r line; do ok "${line#pass  }"; done <<<"$out"
else
  bad "CCAM v0.2-M evaluator differential and speed (step 2.2)" "$out"
fi
if out="$($PY "$ROOT/tests/test_ccam_m_eval_driver.py" 2>&1)"; then
  while IFS= read -r line; do ok "${line#pass  }"; done <<<"$out"
else
  bad "CCAM v0.2-M driver (step 2.2)" "$out"
fi
# CCAM migration plan step 2.3: the one lowering emits the v0.1 lowering's instructions on the
# scalar subset (the v0.1 lowering's test programs and generated programs, negative controls).
if out="$($PY "$ROOT/tests/test_ccam_m_scalar_parity.py" 2>&1)"; then
  while IFS= read -r line; do ok "${line#pass  }"; done <<<"$out"
else
  bad "CCAM v0.2-M scalar parity (step 2.3)" "$out"
fi
# CCAM migration plan step 2.3: strings and their run-time checks in the one lowering, through
# the driver, against a build of each program (tests/accept, tests/runtime, generated programs),
# with negative controls and the gated builtins refused.
if out="$($PY "$ROOT/tests/test_ccam_m_strings.py" 2>&1)"; then
  while IFS= read -r line; do ok "${line#pass  }"; done <<<"$out"
else
  bad "CCAM v0.2-M strings and run-time checks (step 2.3)" "$out"
fi
if out="$( "$ROOT/tests/ccam_m.sh" test "$ROOT/verification/ccam_m_label_tests.cap" 2>&1)"; then
  ok "v0.2-M independent label checker (M-LABEL-01) and secret confinement and wiping (M-SECRET-01)"
else
  bad "CCAM v0.2-M labels and secrets" "$out"
fi
if out="$( "$ROOT/tests/ccam_m.sh" test "$ROOT/verification/ccam_m_choices_tests.cap" 2>&1)"; then
  while IFS= read -r line; do ok "${line#  pass  }"; done <<<"$(grep '^  pass  v0.2-M' <<<"$out")"
else
  bad "CCAM v0.2-M choices" "$out"
fi
if out="$( "$ROOT/tests/ccam_m.sh" test "$ROOT/verification/ccam_m_g1_tests.cap" 2>&1)"; then
  ok "v0.2-M amendment 1 group 1: variant groups (as_group, exhaustive match_tag), unbox, write-once globals"
else
  bad "CCAM v0.2-M amendment 1 group 1" "$out"
fi
if out="$( "$ROOT/tests/ccam_m.sh" test "$ROOT/verification/ccam_m_g2_restrict_tests.cap" 2>&1)"; then
  ok "v0.2-M amendment 1 G2-4a: construction and read restrictions derived from modules, opaque/linear attributes, private fields and private constants"
else
  bad "CCAM v0.2-M G2-4a restrictions" "$out"
fi
if out="$( "$ROOT/tests/ccam_m.sh" test "$ROOT/verification/ccam_m_g2_roles_tests.cap" 2>&1)"; then
  ok "v0.2-M amendment 1 G2-4b and G2-5: roles and grants, sensitive records, policies that do not act, ref_same"
else
  bad "CCAM v0.2-M G2-4b roles and grants" "$out"
fi
if out="$( "$ROOT/tests/ccam_m.sh" test "$ROOT/verification/ccam_m_g2_modules_tests.cap" 2>&1)"; then
  ok "v0.2-M amendment 1 G2-4c: module names, reserved modules refused unless pinned by content, canonical fragments"
else
  bad "CCAM v0.2-M G2-4c module pins" "$out"
fi
if out="$( "$ROOT/tests/ccam_m.sh" test "$ROOT/verification/ccam_m_g2_sinks_tests.cap" 2>&1)"; then
  ok "v0.2-M amendment 1 G2-6a: sink types are opaque immutable records declared only by pinned modules"
else
  bad "CCAM v0.2-M G2-6a sink types" "$out"
fi
if out="$( "$ROOT/tests/ccam_m.sh" test "$ROOT/verification/ccam_m_g2_linear_tests.cap" 2>&1)"; then
  ok "v0.2-M amendment 1 G2-14a: linear values released exactly once on every path (CWE-772, CWE-1341, CWE-672)"
else
  bad "CCAM v0.2-M G2-14a linearity" "$out"
fi
if out="$( "$ROOT/tests/ccam_m.sh" test "$ROOT/verification/ccam_m_g2_linear_b_tests.cap" 2>&1)"; then
  ok "v0.2-M amendment 1 G2-14b: linear fields moved out and back (open records), variant payloads, borrowed parameters"
else
  bad "CCAM v0.2-M G2-14b linear fields and borrowing" "$out"
fi
pins_vec="$ROOT/build/ccam_pins_vectors.cap"
if ! out="$($PY "$ROOT/tools/privileged_table.py" "$ROOT/build/ccam_pins_vectors_unused.cap" --compiler "$ROOT/compiler/main.cap" --seachest-tests "$ROOT/tests/seachest/api/api_test.cap" --seachest-test-services "$ROOT/tests/aldis/p4_kat.cap" --ccam-out "$pins_vec" --ccam-fragment-pins "$ROOT/tests/ccam/fragment-pins.txt" --ccam-test-toolchain 2>&1)"; then
  bad "CCAM v0.2-M G2-4c pinned-fragment table" "$out"
elif out="$( CCAM_PINS="$pins_vec" "$ROOT/tests/ccam_m.sh" test "$ROOT/verification/ccam_m_g2_pinned_tests.cap" 2>&1)"; then
  ok "v0.2-M amendment 1 G2-4c and G2-6a: a pinned module validates only with exactly its pinned fragment; its sink type is built only there"
else
  bad "CCAM v0.2-M G2-4c pinned fragments" "$out"
fi

section "Capstan-native verification: Bosun bounded storage kernel"
if out="$( "$ROOT/bin/capstan" test "$ROOT/lib/bosun/storage.cap" 2>&1)"; then
  ok "bounded regions, aggregate admission, independent flat oracle, typed bytes and reset semantics"
else
  bad "Bosun bounded storage kernel" "$out"
fi

section "std/core and std/collections: Result, Ordered, sorting, searching, Set and Queue (lib/std/)"
if out="$( "$ROOT/bin/capstan" test --strict "$ROOT/tests/std/collections_tests.cap" 2>&1)"; then
  ok "std/collections: $(tail -n 1 <<<"$out")"
else
  bad "std/collections tests" "$out"
fi
# Random set, queue and sort operations against a Python model; the native backend on Linux x86-64.
coll_native=""
if [[ "$(uname -s)" == Linux && "$(uname -m)" == x86_64 ]]; then coll_native="--native"; fi
# shellcheck disable=SC2086  # coll_native is empty or one word
if out="$(python3 -I "$ROOT/tests/std/collections_diff.py" "$ROOT" $coll_native 2>&1)"; then
  while IFS= read -r line; do ok "${line#pass  }"; done <<<"$out"
else
  bad "std/collections differential test" "$out"
fi

section "std/json: strict, bounded RFC 8259 / I-JSON parsing and writing (lib/std/)"
if out="$( "$ROOT/bin/capstan" test --strict "$ROOT/tests/std/json_tests.cap" 2>&1)"; then
  ok "std/json: $(tail -n 1 <<<"$out")"
else
  bad "std/json tests" "$out"
fi
# shellcheck disable=SC2086  # coll_native is empty or one word
if out="$(python3 -I "$ROOT/tests/std/json_diff.py" "$ROOT" $coll_native 2>&1)"; then
  while IFS= read -r line; do ok "${line#pass  }"; done <<<"$out"
else
  bad "std/json differential test" "$out"
fi

section "chronometer: monotonic clock, durations, deadlines and embargoes (lib/std/chronometer.cap)"
if out="$( "$ROOT/bin/capstan" test --strict "$ROOT/tests/chronometer/chronometer_tests.cap" 2>&1)"; then
  ok "chronometer: $(tail -n 1 <<<"$out")"
else
  bad "chronometer tests" "$out"
fi
# The same scenario from both backends, against the expected output. host_boot_clock() and
# host_wall_clock() are Linux only: elsewhere the scenario prints nothing about them.
chrono_expect="$ROOT/tests/chronometer/scenario.out"
if [[ "$(uname -s)" != Linux ]]; then
  grep -Ev '^host (boot clock|accrual|wall clock)' "$ROOT/tests/chronometer/scenario.out" >"$tmp/chrono.expect"
  chrono_expect="$tmp/chrono.expect"
fi
if "$C" build --strict --stdlib "$ROOT/lib/std" -o "$tmp/chrono.c" "$ROOT/tests/chronometer/scenario.cap" >"$tmp/chrono.log" 2>&1 &&
   $CC $WFLAGS "$tmp/chrono.c" -o "$tmp/chrono" >>"$tmp/chrono.log" 2>&1 &&
   "$tmp/chrono" >"$tmp/chrono.out" 2>&1 && cmp -s "$tmp/chrono.out" "$chrono_expect"; then
  ok "chronometer scenario (C backend) gives the expected output"
else
  bad "chronometer scenario (C backend)" "$(cat "$tmp/chrono.log"; diff "$chrono_expect" "$tmp/chrono.out" 2>&1)"
fi
if [[ "$(uname -s)" == Linux && "$(uname -m)" == x86_64 ]]; then
  if "$C" native -o "$tmp/chrono-n" --rt "$ROOT/lib/native/rt.cap" --stdlib "$ROOT/lib/std" "$ROOT/tests/chronometer/scenario.cap" >"$tmp/chrono-n.log" 2>&1 &&
     chmod 700 "$tmp/chrono-n" && "$tmp/chrono-n" >"$tmp/chrono-n.out" 2>&1 && cmp -s "$tmp/chrono-n.out" "$ROOT/tests/chronometer/scenario.out"; then
    ok "chronometer scenario (native backend, CLOCK_MONOTONIC by system call) gives the expected output"
  else
    bad "chronometer scenario (native backend)" "$(cat "$tmp/chrono-n.log"; diff "$ROOT/tests/chronometer/scenario.out" "$tmp/chrono-n.out" 2>&1)"
  fi
fi

section "watch: single-threaded event loop with timers, a bounded mailbox and cancellable scopes (lib/watch/)"
if out="$( "$ROOT/bin/capstan" test --strict "$ROOT/lib/std/chronometer.cap" "$ROOT/lib/watch/watch.cap" "$ROOT/tests/watch/watch_tests.cap" 2>&1)"; then
  ok "watch: $(tail -n 1 <<<"$out")"
else
  bad "watch tests" "$out"
fi
# The messenger-loop scenario runs on a test clock only, so both backends print it exactly.
if "$C" build --strict -o "$tmp/watch.c" "$ROOT/lib/std/chronometer.cap" "$ROOT/lib/watch/watch.cap" "$ROOT/tests/watch/scenario.cap" >"$tmp/watch.log" 2>&1 &&
   $CC $WFLAGS "$tmp/watch.c" -o "$tmp/watch" >>"$tmp/watch.log" 2>&1 &&
   "$tmp/watch" >"$tmp/watch.out" 2>&1 && cmp -s "$tmp/watch.out" "$ROOT/tests/watch/scenario.out"; then
  ok "watch scenario (C backend) gives the expected trace"
else
  bad "watch scenario (C backend)" "$(cat "$tmp/watch.log"; diff "$ROOT/tests/watch/scenario.out" "$tmp/watch.out" 2>&1)"
fi
if [[ "$(uname -s)" == Linux && "$(uname -m)" == x86_64 ]]; then
  if "$C" native -o "$tmp/watch-n" --rt "$ROOT/lib/native/rt.cap" "$ROOT/lib/std/chronometer.cap" "$ROOT/lib/watch/watch.cap" "$ROOT/tests/watch/scenario.cap" >"$tmp/watch-n.log" 2>&1 &&
     chmod 700 "$tmp/watch-n" && "$tmp/watch-n" >"$tmp/watch-n.out" 2>&1 && cmp -s "$tmp/watch-n.out" "$ROOT/tests/watch/scenario.out"; then
    ok "watch scenario (native backend) gives the expected trace"
  else
    bad "watch scenario (native backend)" "$(cat "$tmp/watch-n.log"; diff "$ROOT/tests/watch/scenario.out" "$tmp/watch-n.out" 2>&1)"
  fi
fi

section "std/utf8: strict UTF-8 validation, decoding, encoding, scrubbing and truncation (lib/std/)"
if out="$( "$ROOT/bin/capstan" test --strict "$ROOT/lib/std/utf8.cap" "$ROOT/tests/std/utf8_tests.cap" 2>&1)"; then
  ok "std/utf8: $(tail -n 1 <<<"$out")"
else
  bad "std/utf8 tests" "$out"
fi
# The same records through both backends, compared with Python's strict and replacing codecs.
# A plain word, not an array: macOS's bash 3.2 treats an empty array as unset under set -u.
std_native=""
if [[ "$(uname -s)" == Linux && "$(uname -m)" == x86_64 ]]; then std_native="--native"; fi
# shellcheck disable=SC2086  # std_native is empty or one word
if out="$(python3 -I "$ROOT/tests/std/utf8_diff.py" "$ROOT" $std_native 2>&1)"; then
  while IFS= read -r line; do ok "${line#pass  }"; done <<<"$out"
else
  bad "std/utf8 differential test" "$out"
fi

section "std/num: checked decimal and hexadecimal parsing and formatting (lib/std/, T4)"
if out="$( "$ROOT/bin/capstan" test --strict "$ROOT/lib/std/num.cap" "$ROOT/tests/std/num_tests.cap" 2>&1)"; then
  ok "std/num: $(tail -n 1 <<<"$out")"
else
  bad "std/num tests" "$out"
fi
# Parsing against validate_int()/validate_range(), formatting against int_to_str(), and both
# against Python, through both backends.
# shellcheck disable=SC2086  # std_native is empty or one word
if out="$(python3 -I "$ROOT/tests/std/num_diff.py" "$ROOT" $std_native 2>&1)"; then
  while IFS= read -r line; do ok "${line#pass  }"; done <<<"$out"
else
  bad "std/num differential test" "$out"
fi

section "std/text: byte-level search, split, trim and ASCII case mapping (lib/std/)"
if out="$( "$ROOT/bin/capstan" test --strict "$ROOT/lib/std/text.cap" "$ROOT/tests/std/text_tests.cap" 2>&1)"; then
  ok "std/text: $(tail -n 1 <<<"$out")"
else
  bad "std/text tests" "$out"
fi
# shellcheck disable=SC2086  # std_native is empty or one word
if out="$(python3 -I "$ROOT/tests/std/text_diff.py" "$ROOT" $std_native 2>&1)"; then
  while IFS= read -r line; do ok "${line#pass  }"; done <<<"$out"
else
  bad "std/text differential test" "$out"
fi

section "std/encoding: strict hexadecimal and RFC 4648 base64 (lib/std/)"
if out="$( "$ROOT/bin/capstan" test --strict "$ROOT/lib/std/encoding.cap" "$ROOT/tests/std/encoding_tests.cap" 2>&1)"; then
  ok "std/encoding: $(tail -n 1 <<<"$out")"
else
  bad "std/encoding tests" "$out"
fi
# shellcheck disable=SC2086  # std_native is empty or one word
if out="$(python3 -I "$ROOT/tests/std/encoding_diff.py" "$ROOT" $std_native 2>&1)"; then
  while IFS= read -r line; do ok "${line#pass  }"; done <<<"$out"
else
  bad "std/encoding differential test" "$out"
fi

section "std/regex: linear-time regular expressions, Pike VM, no backtracking (lib/std/, CWE-1333)"
if out="$( "$ROOT/bin/capstan" test --strict "$ROOT/lib/std/regex.cap" "$ROOT/tests/std/regex_tests.cap" 2>&1)"; then
  ok "std/regex: $(tail -n 1 <<<"$out")"
else
  bad "std/regex tests" "$out"
fi
# shellcheck disable=SC2086  # std_native is empty or one word
if out="$(python3 -I "$ROOT/tests/std/regex_diff.py" "$ROOT" $std_native 2>&1)"; then
  while IFS= read -r line; do ok "${line#pass  }"; done <<<"$out"
else
  bad "std/regex differential test" "$out"
fi

section "Capstan-native verification: Bosun transaction lifecycle and WAL model"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/bosuns_locker_protocol.cap" 2>&1)"; then
  ok "transaction typestate, cancellation boundary, recovery idempotence and WAL durability ordering"
else
  bad "Bosun transaction lifecycle and WAL model" "$out"
fi

section "Capstan-native verification: Bosun bounded WAL crash explorer"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/bosun_wal_crash_tests.cap" 2>&1)"; then
  ok "bounded crash images, acknowledged commits and retained WAL replay"
else
  bad "Bosun bounded WAL crash explorer" "$out"
fi

section "Capstan-native verification: Bosun bounded transaction-history oracle"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/bosuns_locker_history.cap" 2>&1)"; then
  ok "serial-order witnesses, real-time constraints, write-skew rejection and bounded inconclusive results"
else
  bad "Bosun bounded transaction-history oracle" "$out"
fi

section "Capstan-native verification: bounded concurrency reference machine"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/concurrency_model.cap" 2>&1)"; then
  ok "bounded task/channel transitions, ownership, cancellation, scope and resource invariants"
else
  bad "bounded concurrency reference machine" "$out"
fi

section "Capstan-native verification: actor reference machine (concurrency S2)"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/actor_machine.cap" 2>&1)"; then
  ok "credits, replies, budgets and heap reservations conserved, internal work ends, and each removed rule is caught"
else
  bad "actor reference machine" "$out"
fi

section "Capstan-native verification: how actor workers share the work (concurrency G3)"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/actor_scheduler.cap" 2>&1)"; then
  ok "no actor is run twice at once, no wake-up is lost and the program ends, with either runtime's rules, and each removed rule is caught"
else
  bad "actor scheduler machine" "$out"
fi

section "Capstan-native verification: Halyard single-owner resource admission"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/halyard_resource_actor.cap" 2>&1)"; then
  ok "bounded FIFO admission, serial resource accounting, failure atomicity and one-shot release"
else
  bad "Halyard resource actor model" "$out"
fi

section "Capstan-native verification: Halyard multidimensional resource admission"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/halyard_resource_vector_actor.cap" 2>&1)"; then
  ok "FIFO all-or-nothing vector admission, exact boundaries, rejection and one-shot release"
else
  bad "Halyard multidimensional resource actor model" "$out"
fi

section "Schooner S1: bounded capability revocation reference model"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/schooner_capability.cap" 2>&1)"; then
  ok "capability identity, rights attenuation, revocation epochs, generation checks and failure atomicity"
else
  bad "Schooner capability revocation model" "$out"
fi

section "Schooner S1: compositional resource-budget reference model"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/schooner_budget.cap" 2>&1)"; then
  ok "nested budget conservation, generation-bound leases, one-shot return and failure atomicity"
else
  bad "Schooner resource-budget model" "$out"
fi
section "Schooner S1: concurrent revocation and in-flight access interleavings"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/schooner_concurrency.cap" 2>&1)"; then
  ok "bounded schedules preserve admission, quiescence and reclamation invariants"
else
  bad "Schooner concurrency model" "$out"
fi

section "Helm: the processor schedule keeps every deadline it admits"
if out="$( "$ROOT/bin/capstan" test "$ROOT/kernel/helm/sched_tests.cap" 2>&1)"; then
  ok "random systems meet their admitted bounds, budgets are enforced and domains keep their time"
else
  bad "Helm processor schedule" "$out"
fi

section "Helm: kernel objects, capabilities and messages"
if out="$( "$ROOT/bin/capstan" test "$ROOT/kernel/helm/objects_tests.cap" 2>&1)"; then
  ok "memory, derived and withdrawn authority, messages, and long runs against an independent model"
else
  bad "Helm kernel objects" "$out"
fi
# The proofs rely on how a tool reads the kernel's source, so hold that reading against the kernel.
if "$ROOT/bin/capstan" run "$ROOT/kernel/helm/objects_trace.cap" >"$tmp/objects.trace" 2>"$tmp/objects.err" &&
   out="$($PY -I "$ROOT/tests/helm/kernel_ops.py" "$ROOT" "$tmp/objects.trace" 2>&1)"; then
  ok "$out"
else
  bad "Helm kernel objects: the terms the proofs are about" "$(head -5 "$tmp/objects.err"; tail -5 <<<"${out:-}")"
fi

section "Schooner: a system starts only from a secure plan"
if out="$( "$ROOT/bin/capstan" test "$ROOT/kernel/helm/attention_tests.cap" 2>&1)"; then
  ok "Schooner: a press counts for the approver only once its screen has been seen, and nothing is allowed without one"
else
  bad "Schooner: a press counts for the approver only once its screen has been seen" "$out"
fi
if out="$( "$ROOT/bin/capstan" test "$ROOT/kernel/helm/plan_tests.cap" 2>&1)"; then
  ok "every forbidden link refused, and no program reaches beyond its role"
else
  bad "Schooner start plan" "$out"
fi
if out="$( "$ROOT/bin/capstan" test "$ROOT/kernel/helm/reach_tests.cap" "$ROOT/kernel/helm/reach.cap" "$ROOT/lib/net/names.cap" "$ROOT/lib/net/wire.cap" 2>&1)"; then
  ok "a program reaches the sites its plan lists and no name that only looks like one; an approval is for one site, one program and one run"
else
  bad "Schooner: which site a program may reach" "$out"
fi
# The proof about systems that start relies on how a tool reads the check they pass.
if "$ROOT/bin/capstan" run "$ROOT/kernel/helm/plan_trace.cap" >"$tmp/plan.trace" 2>"$tmp/plan.err" &&
   out="$($PY -I "$ROOT/tests/helm/plan_check.py" "$ROOT" "$tmp/plan.trace" 2>&1)"; then
  ok "$out"
else
  bad "Schooner start plan: the terms the proofs are about" "$(head -5 "$tmp/plan.err"; tail -5 <<<"${out:-}")"
fi

section "Schooner: each program has its own memory"
if out="$( "$ROOT/bin/capstan" test "$ROOT/kernel/helm/space_tests.cap" 2>&1 &&
           "$ROOT/bin/capstan" test "$ROOT/kernel/helm/windows_tests.cap" 2>&1 &&
           "$ROOT/bin/capstan" test "$ROOT/kernel/helm/system_space_tests.cap" 2>&1)"; then
  ok "no page shared but a window with the desktop, none both written and run; places from chance; registers only for the motor driver"
else
  bad "Schooner memory maps" "$out"
fi
# The proof about memory maps relies on how a tool reads the check they pass.
if "$ROOT/bin/capstan" run "$ROOT/kernel/helm/space_check_trace.cap" >"$tmp/space_check.trace" 2>"$tmp/space_check.err" &&
   out="$($PY -I "$ROOT/tests/helm/space_check.py" "$ROOT" "$tmp/space_check.trace" 2>&1)"; then
  ok "$out"
else
  bad "Schooner memory maps: the terms the proofs are about" "$(head -5 "$tmp/space_check.err"; tail -5 <<<"${out:-}")"
fi
# tests/helm/boot.sh loads the page tables into an emulated processor.
# The same for the check that the kernel's own map passes before a program starts.
if "$ROOT/bin/capstan" run "$ROOT/kernel/helm/home_check_trace.cap" >"$tmp/home_check.trace" 2>"$tmp/home_check.err" &&
   out="$($PY -I "$ROOT/tests/helm/home_check.py" "$ROOT" "$tmp/home_check.trace" 2>&1)"; then
  ok "$out"
else
  bad "Schooner's own memory map: the terms the proof is about" "$(head -5 "$tmp/home_check.err"; tail -5 <<<"${out:-}")"
fi

section "Schooner: storage"
if out="$( "$ROOT/bin/capstan" test "$ROOT/kernel/storage/areas_tests.cap" 2>&1)"; then
  ok "a save survives a restart and a power cut at any step, and no owner reaches another's area"
else
  bad "Schooner storage areas" "$out"
fi

section "Schooner for robots: the motion gate"
if out="$( "$ROOT/bin/capstan" test "$ROOT/kernel/robot/motion_gate_tests.cap" 2>&1)"; then
  ok "leases, limits, emergency stop, safe lowering, sensor silence and long hostile runs"
else
  bad "Schooner motion gate" "$out"
fi
if out="$( "$ROOT/bin/capstan" test "$ROOT/kernel/robot/lowering_tests.cap" 2>&1)"; then
  ok "a robot that would fall is lowered to rest although programs lose rounds on the way"
else
  bad "Schooner stop controller" "$out"
fi
if out="$( "$ROOT/bin/capstan" test "$ROOT/kernel/robot/mine_clearance_tests.cap" 2>&1)"; then
  ok "Mine Clearance: a find from beginning to end, an attempt at each thing it forbids, and long hostile runs"
else
  bad "Mine Clearance" "$out"
fi
# The proof about a stopped robot relies on how a tool reads the gate's source.
if "$ROOT/bin/capstan" run "$ROOT/kernel/robot/motion_gate_trace.cap" >"$tmp/gate.trace" 2>"$tmp/gate.err" &&
   out="$($PY -I "$ROOT/tests/helm/gate_check.py" "$ROOT" "$tmp/gate.trace" 2>&1)"; then
  ok "$out"
else
  bad "Schooner motion gate: the terms the proof is about" "$(head -5 "$tmp/gate.err"; tail -5 <<<"${out:-}")"
fi
# And so does the one about the ground round a find.
if out="$($PY -I "$ROOT/tests/helm/clearance_check.py" "$ROOT" "$tmp/clearance_trace" 2>&1)"; then
  ok "$out"
else
  bad "Mine Clearance: the terms the proof is about" "$(tail -5 <<<"$out")"
fi

section "Capstan-native verification: finite protocol automata"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/protocol_automata.cap" 2>&1)"; then
  ok "finite protocol validation, deterministic transitions, reachability and acyclicity"
else
  bad "finite protocol automata" "$out"
fi

section "Capstan-native verification: concurrency protocol refinement"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/concurrency_protocol_refinement.cap" 2>&1)"; then
  ok "normal task/channel message transitions refine protocol ownership and resource contracts"
else
  bad "concurrency protocol refinement" "$out"
fi

section "Capstan-native verification: bounded concurrency transition graph"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/concurrency_transition_graph.cap" 2>&1)"; then
  ok "bounded explicit transition-graph reachability, deadlock witnesses and fail-closed state limits"
else
  bad "bounded concurrency transition graph" "$out"
fi

section "Capstan-native verification: generated concurrency transition graph"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/concurrency_generated_graph.cap" 2>&1)"; then
  ok "model-derived BFS, enabled-action enumeration, canonical state keys and fail-closed bounds"
else
  bad "generated concurrency transition graph" "$out"
fi

section "Capstan-native verification: generated channel-capacity graph"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/concurrency_generated_capacity_graph.cap" 2>&1)"; then
  ok "generated capacity-blocking graph, ownership invariants, wakeup and cancellation"
else
  bad "generated channel-capacity graph" "$out"
fi

section "Capstan-native verification: wait-for and deadlock classification"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/concurrency_wait_for.cap" 2>&1)"; then
  ok "typed join/event waits, terminal outcomes, environment quiescence and fail-closed deadlock classification"
else
  bad "wait-for and deadlock classification" "$out"
fi

section "Capstan-native verification: blocking receive and wakeup semantics"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/concurrency_blocking.cap" 2>&1)"; then
  ok "blocked receive, atomic waiter registration/wakeup, close, cancellation and stale-wakeup semantics"
else
  bad "blocking receive and wakeup semantics" "$out"
fi

section "Capstan-native verification: capacity-blocked send and wakeup semantics"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/concurrency_blocking_send.cap" 2>&1)"; then
  ok "capacity backpressure, producer wait registration, dequeue wakeup and cancellation semantics"
else
  bad "capacity-blocked send and wakeup semantics" "$out"
fi

section "Capstan-native verification: checked source to CCAM lowering"
if out="$( "$ROOT/bin/capstan" test "$ROOT/compiler/ast.cap" "$ROOT/compiler/lexer.cap" "$ROOT/compiler/parser.cap" "$ROOT/compiler/checker.cap" "$ROOT/verification/ccam_lowering.cap" 2>&1)"; then
  ok "checked scalar source lowers to validated CCAM and executes in the Capstan evaluator"
else
  bad "CCAM source-to-IR lowering" "$out"
fi
if out="$( "$ROOT/bin/capstan" test --strict "$ROOT/compiler/ast.cap" "$ROOT/tests/unit/ast_diagnostics.cap" 2>&1)"; then
  ok "compiler/ast.cap diagnostic helpers: source excerpts and HTML category joins"
else
  bad "compiler/ast.cap diagnostic helpers" "$out"
fi
# The sendable classification fails closed: a type kind, host type, struct kind or modifier that a
# later change adds before classifying it is NotSendable (tests/unit/sendable_fail_closed.cap).
if out="$( "$ROOT/bin/capstan" test --strict "$ROOT/compiler/ast.cap" "$ROOT/compiler/lexer.cap" "$ROOT/compiler/parser.cap" "$ROOT/compiler/checker.cap" "$ROOT/tests/unit/sendable_fail_closed.cap" 2>&1)" && grep -q ', 0 failed' <<<"$out"; then
  ok "sendable classification: what is not classified is NotSendable"
else
  bad "sendable classification fails closed" "$out"
fi

fi  # shard rest
if in_shard native; then  # shard native
section "Production native code-label fixups"
if out="$( "$ROOT/bin/capstan" test "$ROOT/compiler/ast.cap" "$ROOT/compiler/lexer.cap" "$ROOT/compiler/parser.cap" "$ROOT/compiler/checker.cap" "$ROOT/compiler/ranges.cap" "$ROOT/compiler/codegen.cap" "$ROOT/compiler/native.cap" "$ROOT/compiler/native_arm.cap" "$ROOT/compiler/native_schooner.cap" "$ROOT/compiler/native_schooner_arm.cap" "$ROOT/compiler/seachest_embed.cap" "$ROOT/lib/seachest/sha256.cap" "$ROOT/compiler/seachest_pin.cap" "$ROOT/compiler/privileged_pin.cap" "$ROOT/build/privileged_table.cap" "$ROOT/tests/native/rel32_fixups.cap" 2>&1)"; then
  ok "production rel32 boundaries and failure atomicity"
else
  bad "production rel32 fixups" "$out"
fi

section "Capstan-native verification: direct machine-code encoding"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/native_rel32.cap" "$ROOT/verification/native_register_encoding.cap" "$ROOT/verification/native_relocation.cap" "$ROOT/verification/native_binary_fields.cap" "$ROOT/verification/native_elf64.cap" "$ROOT/verification/native_exit_image.cap" "$ROOT/verification/native_link_model.cap" "$ROOT/verification/native_alu_encoding.cap" "$ROOT/verification/native_checked_alu.cap" "$ROOT/verification/native_mul_frame.cap" 2>&1)"; then
  ok "direct native machine-code and ELF encoding regression tests"
else
  bad "direct native machine-code and ELF encoding regression tests" "$out"
fi

section "Native backend: production rel32 fixup range and rejection"
if out="$( "$ROOT/bin/capstan" test $SRC "$ROOT/verification/native_backend_fixup.cap" 2>&1)"; then
  ok "production native fixups accept signed endpoints and reject out-of-range displacements atomically"
else
  bad "production native fixup range checks" "$out"
fi

if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/ccam_direct_elf_tests.cap" 2>&1)"; then
  ok "direct CCAM ELF validates branch joins and profile limits"
else
  bad "direct CCAM ELF profile validation" "$out"
fi
if [[ "$(uname -s)" == "Linux" && "$(uname -m)" == "x86_64" ]]; then
  if out="$($PY "$ROOT/tests/unit/native_direct_elf.py" "$ROOT/bin/capstan-test" 2>&1)"; then
    ok "direct CCAM ELF executes and preserves full-width results and arithmetic traps"
  else
    bad "direct CCAM ELF execution" "$out"
  fi
fi

section "Capstan-native verification: freestanding Linux x86-64 native backend"
if out="$( "$ROOT/bin/capstan" test "$ROOT/compiler/ast.cap" "$ROOT/compiler/lexer.cap" "$ROOT/compiler/parser.cap" "$ROOT/compiler/checker.cap" "$ROOT/verification/ccam_native_x64.cap" 2>&1)"; then
  ok "CCAM emits freestanding x86-64 assembly without C runtime references"
  if [[ "$(uname -s)" == "Linux" && "$(uname -m)" == "x86_64" ]]; then
    # Linked as bin/capstan links the assembler route: the ASLR and DEP start-up check
    # (runtime/capstan_startup_x64.s, decision 17) is the entry point, then _start.
    as --64 --defsym CAP_LINKED=1 "$ROOT/runtime/capstan_startup_x64.s" -o "$tmp/ccam_startup.o"
    native_run() {
      local name="$1" expected="$2"
      if as --64 "$ROOT/build/$name.s" -o "$tmp/$name.o" &&
         ld -z noexecstack -e cap_startup_entry -o "$tmp/$name" "$tmp/$name.o" "$tmp/ccam_startup.o"; then
        if readelf -l "$tmp/$name" | grep -q "INTERP"; then
          bad "freestanding $name runtime audit" "ELF unexpectedly has an interpreter"
        elif [[ -n "$(nm -u "$tmp/$name")" ]]; then
          bad "freestanding $name runtime audit" "ELF has undefined external symbols"
        else
          "$tmp/$name"
          local status=$?
          if [[ $status -eq $expected ]]; then
            ok "freestanding $name exits $expected with no interpreter or undefined symbols"
          else
            bad "freestanding $name exit status" "expected $expected, got $status"
          fi
        fi
      else
        bad "freestanding $name assembly/link" "GNU as or ld rejected generated assembly"
      fi
    }
    native_run ccam-native-x64 42
    native_run ccam-native-x64-loop 42
    native_run ccam-native-x64-recursion 42
    native_run ccam-native-x64-overflow 70
    native_run ccam-native-x64-divzero 71
    native_run ccam-native-x64-div-overflow 70
    native_run ccam-native-x64-rem-min 0
    native_run ccam-native-x64-step-limit 73
    native_run ccam-native-x64-depth-limit 74
    native_run ccam-native-x64-uninitialised 75
    native_run_output() {
      local name="$1" expected="$2" expected_bytes="$3" status
      if ! grep -Fq 'cmpq $-4, %rax' "$ROOT/build/$name.s" ||
         ! grep -Fq 'cmpq $64, %r8' "$ROOT/build/$name.s" ||
         ! grep -Fq 'cap_sigpipe_action' "$ROOT/build/$name.s" ||
         ! grep -Fq 'movq $13, %rax' "$ROOT/build/$name.s" ||
         ! grep -Fq 'cap_output_count' "$ROOT/build/$name.s"; then
        bad "freestanding $name adapter audit" "partial-write, bounded-EINTR, SIGPIPE or output-budget logic is missing"
        return
      fi
      if ! as --64 "$ROOT/build/$name.s" -o "$tmp/$name.o" ||
         ! ld -z noexecstack -e cap_startup_entry -o "$tmp/$name" "$tmp/$name.o" "$tmp/ccam_startup.o"; then
        bad "freestanding $name assembly/link" "GNU as or ld rejected generated assembly"
        return
      fi
      if readelf -l "$tmp/$name" | grep -q "INTERP"; then
        bad "freestanding $name runtime audit" "ELF unexpectedly has an interpreter"
        return
      fi
      if [[ -n "$(nm -u "$tmp/$name")" ]]; then
        bad "freestanding $name runtime audit" "ELF has undefined external symbols"
        return
      fi
      if "$tmp/$name" > "$tmp/$name.stdout"; then
        status=0
      else
        status=$?
      fi
      printf '%b' "$expected_bytes" > "$tmp/$name.expected"
      if [[ $status -eq $expected ]] && cmp -s "$tmp/$name.expected" "$tmp/$name.stdout"; then
        ok "freestanding $name emits exact bytes and exits $expected"
      else
        bad "freestanding $name output" "expected exit $expected and exact output bytes; got exit $status; actual bytes: $(od -An -v -tx1 "$tmp/$name.stdout")"
      fi
    }
    native_run_output ccam-native-x64-hello 0 'Hello, World!\n'
    native_run_output ccam-native-x64-output-bytes 0 'A\0\303\251B'
    native_run_output_limit() {
      local name="$1" expected="$2" status bytes pipe_status
      if ! as --64 "$ROOT/build/$name.s" -o "$tmp/$name.o" ||
         ! ld -z noexecstack -e cap_startup_entry -o "$tmp/$name" "$tmp/$name.o" "$tmp/ccam_startup.o"; then
        bad "freestanding $name assembly/link" "GNU as or ld rejected generated assembly"
        return
      fi
      if readelf -l "$tmp/$name" | grep -q "INTERP" ||
         [[ -n "$(nm -u "$tmp/$name")" ]]; then
        bad "freestanding $name runtime audit" "ELF interpreter or undefined symbol found"
        return
      fi
      if "$tmp/$name" > "$tmp/$name.stdout"; then
        status=0
      else
        status=$?
      fi
      bytes="$(wc -c < "$tmp/$name.stdout" | tr -d '[:space:]')"
      if [[ $status -eq $expected && "$bytes" == "1048576" ]]; then
        ok "freestanding $name stops at the exact 1 MiB output budget"
      else
        bad "freestanding $name output budget" "expected exit $expected and 1048576 bytes; got exit $status and $bytes bytes"
      fi
      if (set -o pipefail; "$tmp/$name" | head -c 0 >/dev/null); then
        pipe_status=0
      else
        pipe_status=$?
      fi
      if [[ $pipe_status -eq 77 ]]; then
        ok "freestanding $name converts broken stdout pipe into output-failure status"
      else
        bad "freestanding $name broken pipe" "expected output-failure status 77, got $pipe_status"
      fi
    }
    native_run_output_limit ccam-native-x64-output-limit 76
    if "$ROOT/bin/capstan" native --root "$ROOT" "$ROOT/tests/fixtures/native_return_42.cap" -o "$tmp/capstan-native-cli"; then
      "$tmp/capstan-native-cli"
      cli_status=$?
      if [[ $cli_status -eq 42 ]]; then
        ok "capstan native CLI builds and runs source with no C runtime in target ELF"
      else
        bad "capstan native CLI exit status" "expected 42, got $cli_status"
      fi
    else
      bad "capstan native CLI" "source-to-freestanding-ELF build failed"
    fi

    # The status (decision 3 of 14 December 2026): the assembler-backed `capstan native` stops with
    # CWE-681 and status 101 when main returns a value outside 0..255 (computed, so only the start-up
    # check sees it), refuses a literal one when compiling, and does not build exit(), which its CCAM
    # subset lacks. --direct and --direct-aggregate, whose images always exit 0, exist only in
    # capstan-test: the production CLI refuses them with status 2 and writes nothing.
    mkdir -p "$tmp/nstatus"; lsfail=""
    # INT_MAX too (from #1139's G2-17 vectors, which main's check made redundant otherwise).
    for v in "256:n = 256:101" "-1:n = 0 - 1:101" "2^32:n = 4294967296:101" "INT_MAX:n = 9223372036854775807:101" "255:n = 255:255" "0:n = 0:0"; do
      label="${v%%:*}"; rest="${v#*:}"; assign="${rest%%:*}"; want="${rest#*:}"
      printf 'int main() {\n    int n = 7;\n    for (int i = 0; i < 2; i += 1) { %s; }\n    println("before");\n    return n;\n}\n' "$assign" >"$tmp/nstatus/s.cap"
      rm -f "$tmp/nstatus/s"
      if ! "$ROOT/bin/capstan" native --root "$tmp/nstatus" "$tmp/nstatus/s.cap" -o "$tmp/nstatus/s" >"$tmp/nstatus/build.out" 2>&1; then lsfail="$lsfail $label:build"; continue; fi
      "$tmp/nstatus/s" >"$tmp/nstatus/out" 2>"$tmp/nstatus/err"; code=$?
      if [[ $code -ne $want || "$(cat "$tmp/nstatus/out")" != before ]]; then lsfail="$lsfail $label:status=$code"
      elif [[ $want -eq 101 ]] && ! grep -qxF "runtime check failed: main returned an exit status outside 0..255 [CWE-681 prevented]" "$tmp/nstatus/err"; then lsfail="$lsfail $label:message"
      elif [[ $want -ne 101 && -s "$tmp/nstatus/err" ]]; then lsfail="$lsfail $label:stderr"; fi
    done
    for bad_src in 'int main() { return 256; }' 'int main() { return -1; }' 'int main() { exit(7); return 0; }'; do
      printf '%s\n' "$bad_src" >"$tmp/nstatus/r.cap"; rm -f "$tmp/nstatus/r"
      if "$ROOT/bin/capstan" native --root "$tmp/nstatus" "$tmp/nstatus/r.cap" -o "$tmp/nstatus/r" >"$tmp/nstatus/r.out" 2>&1 || [[ -e "$tmp/nstatus/r" ]]; then lsfail="$lsfail refused($bad_src)"; fi
    done
    grep -q 'error\[CWE-681\]' <(printf 'int main() { return 256; }\n' >"$tmp/nstatus/r.cap"; "$ROOT/bin/capstan" native --root "$tmp/nstatus" "$tmp/nstatus/r.cap" -o "$tmp/nstatus/r" 2>&1) || lsfail="$lsfail literal:no-CWE-681"
    for mode in "--direct" "--direct --direct-aggregate" "--direct --direct-record"; do
      rm -f "$tmp/nstatus/d"
      "$ROOT/bin/capstan" native $mode --root "$tmp/nstatus" "$tmp/nstatus/s.cap" -o "$tmp/nstatus/d" >"$tmp/nstatus/d.out" 2>&1; code=$?
      if [[ $code -ne 2 || -e "$tmp/nstatus/d" ]] || ! grep -q "only in the test toolchain" "$tmp/nstatus/d.out"; then lsfail="$lsfail production($mode)=$code"; fi
    done
    if [[ -z "$lsfail" ]]; then
      ok "capstan native (assembler path): main returning 256, -1, 2^32 or INT_MAX stops with CWE-681 (status 101), 255 and 0 pass; literal statuses and exit() refused; --direct modes only in capstan-test"
    else bad "capstan native exit status" "wrong for:$lsfail"; fi

    if "$ROOT/bin/capstan" native --root "$ROOT" "$ROOT/tests/fixtures/native_reject_parent_import.cap" -o "$tmp/rejected-native" >"$tmp/native-import.out" 2>&1; then
      bad "native CLI import confinement" "parent-directory import was accepted"
    elif grep -q "relative .cap path without absolute or dot-segment traversal" "$tmp/native-import.out"; then
      ok "native CLI rejects lexical parent-directory import traversal"
    else
      bad "native CLI import confinement" "$(cat "$tmp/native-import.out")"
    fi
    if out="$($PY "$ROOT/tests/unit/native_seachest_loader.py" 2>&1)"; then
      ok "$out"
    else
      bad "native Seachest source pinning" "$out"
    fi
    if out="$($PY "$ROOT/tests/unit/seachest_membership.py" --native "$ROOT" 2>&1)"; then
      ok "$out"
    else
      bad "native Seachest membership is the pinned identity, not the path" "$out"
    fi

    native_workspace="$tmp/native-workspace"
    native_outside="$tmp/native-outside"
    mkdir -p "$native_workspace" "$native_outside"
    printf 'fn secret() -> int { return 42; }\n' > "$native_outside/secret.cap"
    printf 'import "linked/secret.cap";\nfn main() -> int { return 0; }\n' > "$native_workspace/main.cap"
    ln -s "$native_outside" "$native_workspace/linked"
    if "$ROOT/bin/capstan" native --root "$native_workspace" main.cap -o "$tmp/rejected-symlink-native" >"$tmp/native-symlink.out" 2>&1; then
      bad "native CLI symlink confinement" "import through a workspace symlink was accepted"
    elif grep -q "cannot read imported file" "$tmp/native-symlink.out"; then
      ok "native CLI rejects symlinked import components"
    else
      bad "native CLI symlink confinement" "$(cat "$tmp/native-symlink.out")"
    fi

    ln -s "$native_outside/secret.cap" "$native_workspace/file-link.cap"
    printf 'import "file-link.cap";\nfn main() -> int { return 0; }\n' > "$native_workspace/main-file-link.cap"
    if "$ROOT/bin/capstan" native --root "$native_workspace" main-file-link.cap -o "$tmp/rejected-file-symlink-native" >"$tmp/native-file-symlink.out" 2>&1; then
      bad "native CLI final-component symlink confinement" "import through a file symlink was accepted"
    elif grep -q "cannot read imported file" "$tmp/native-file-symlink.out"; then
      ok "native CLI rejects final-component symlinks"
    else
      bad "native CLI final-component symlink confinement" "$(cat "$tmp/native-file-symlink.out")"
    fi

    if out="$($PY "$ROOT/tests/unit/native_import_graph_budget.py" "$ROOT/bin/capstan" 2>&1)"; then
      ok "$out"
    else
      bad "native compiler import graph budgets" "$out"
    fi
  else
    ok "Linux x86-64 execution test skipped on non-Linux/non-x86-64 host"
  fi
else
  bad "CCAM native x86-64 backend" "$out"
fi

fi  # shard native
if in_shard rest; then  # shard rest
section "Helm H0-C: the kernel boots in QEMU, runs Capstan in kernel mode and halts"
# tests/helm/boot.sh exits 3 when QEMU is not installed: the gate is then reported as
# deferred, not passed. CI installs QEMU for this shard.
helm_status=0
out="$("$ROOT/tests/helm/boot.sh" 2>&1)" || helm_status=$?
if (( helm_status == 0 )); then ok "$(tail -1 <<<"$out")"
elif (( helm_status == 3 )); then echo "  defer Helm H0-C boot test: $out"
else bad "Helm H0-C boot" "$(tail -12 <<<"$out")"; fi

section "Capstan-native repository inventory"
inventory_report="$tmp/capstan-inventory.csv"
if out="$( "$ROOT/bin/capstan" test "$ROOT/tools/inventory.cap" 2>&1 &&
             "$ROOT/bin/capstan" run "$ROOT/tools/inventory.cap" -- --output "$inventory_report" "$ROOT/tools/inventory.cap" 2>&1)"; then
  if [[ -s "$inventory_report" ]] &&
      grep -Fq '"path","classification","language","lines","bytes","status"' "$inventory_report" &&
      grep -Fq '"SUMMARY"' "$inventory_report"; then
    ok "inventory purpose/language classification, binary detection, physical-line counting, summary and typed CSV output"
  else
    diagnostic="program ran but typed CSV report was absent or malformed"
    if [[ ! -e "$inventory_report" ]]; then
      diagnostic="$diagnostic: output file missing"
    elif [[ ! -s "$inventory_report" ]]; then
      diagnostic="$diagnostic: output file empty"
    else
      diagnostic="$diagnostic: first three lines and byte count:"
      diagnostic="$diagnostic $(wc -c < "$inventory_report") $(head -n 3 "$inventory_report")"
    fi
    bad "Capstan-native repository inventory" "$diagnostic; program output: $out"
  fi
else
  bad "Capstan-native repository inventory" "$out"
fi

if "$ROOT/bin/capstan" build --root "$ROOT" "$ROOT/tests/fixtures/native_return_42.cap" -o "$tmp/invalid-root-build" >"$tmp/native-root-command.out" 2>&1; then
  bad "native workspace option scope" "--root was accepted by the ordinary build command"
elif grep -q -- "--root is supported only by the native command" "$tmp/native-root-command.out"; then
  ok "native workspace root option is confined to the native CLI"
else
  bad "native workspace option scope" "$(cat "$tmp/native-root-command.out")"
fi

section "unit"
for opt in 0 2 3; do
  if "$CC" "-O$opt" -std=gnu11 -w -I"$ROOT/runtime" "$ROOT/tests/unit/test_runtime.c" -o "$tmp/unit_o$opt" &&
      out="$("$tmp/unit_o$opt")"; then
    ok "runtime unit tests at -O$opt ($out)"
  else
    bad "runtime unit tests at -O$opt" "$out"
  fi
done
# The verify build repeats, at every probe and step, the map checks that ordinary builds
# make once per operation (runtime/capstan_rt.h, cap_map_invariants_hold).
if "$CC" -O2 -std=gnu11 -w -DCAP_MAP_VERIFY=1 -I"$ROOT/runtime" "$ROOT/tests/unit/test_runtime.c" -o "$tmp/unit_verify" &&
    out="$("$tmp/unit_verify")"; then
  ok "runtime unit tests with CAP_MAP_VERIFY ($out)"
else
  bad "runtime unit tests with CAP_MAP_VERIFY" "$out"
fi
# ASLR and DEP are mandatory (decisions 4 and 5 of 15 December 2026): every program refuses to run,
# before main, with ASLR off, writable and executable memory, a loaded object without DEP, or (on
# Linux) a dynamic loader (runtime/capstan_platform.h). Each case it cannot set up here is printed as a skip with its reason.
if out="$($PY "$ROOT/tests/platform/aslr_dep.py" "$ROOT" "$C" "$HOST_CC" "$tmp/platform" 2>&1)"; then
  printf '%s\n' "$out" | grep -E '^  skip  ' || true
  ok "ASLR and DEP at start-up: $(tail -1 <<<"$out")"
else
  bad "ASLR and DEP at start-up" "$(grep -E 'FAIL' <<<"$out" | head -10)"
fi
# _FORTIFY_SOURCE in every program on Linux: the vendored fortify-headers match their pin, a fortified
# call past a known-size buffer stops a program linked by tools/capstan-cc, and generated C takes the
# fortified headers (tests/platform/fortify.py).
if out="$($PY "$ROOT/tests/platform/fortify.py" "$ROOT" "$C" "$tmp/fortify" 2>&1)"; then ok "$out"; else bad "_FORTIFY_SOURCE" "$out"; fi
# Each check, removed from a copy of the header, makes the harness fail.
if out="$($PY "$ROOT/tests/platform/mutate_checks.py" "$ROOT" "$HOST_CC" "$tmp/platform-mutations" 2>&1)"; then ok "$out"; else bad "ASLR and DEP check mutations" "$out"; fi
# The macOS part of the header compiles (against stand-ins for the Mach-O headers on Linux), with
# each C compiler here: a mistake in code that only the macOS runners compile shows on every run.
MACCS="$HOST_CC"; for alt in gcc clang; do command -v $alt >/dev/null && [[ "$alt" != "$HOST_CC" ]] && MACCS="$MACCS $alt"; done
if out="$($PY "$ROOT/tests/platform/macos_syntax.py" "$ROOT" $MACCS 2>&1)"; then ok "$out"; else bad "the macOS start-up check compiles" "$out"; fi
# The native runtime's checks on their own values, each shown necessary by removing it.
if out="$($PY "$ROOT/tests/platform/native_checks.py" "$ROOT" "$C" "$tmp/platform-native" 2>&1)"; then ok "$out"; else bad "native ASLR and DEP checks" "$out"; fi
# The CCAM routes (`capstan native` through the assembler, and --direct) start with the same check
# (runtime/capstan_startup_x64.s, decision 17): each check called directly and shown necessary, and
# the programs of both routes refused under setarch -R and with patched headers.
if "$HOST_CC" -O1 -std=gnu11 -w "$ROOT/tests/platform/test_ccam_startup.c" "$ROOT/runtime/capstan_startup_x64.s" -o "$tmp/test_ccam_startup" 2>"$tmp/test_ccam_startup.err" &&
    out="$("$tmp/test_ccam_startup" 2>&1)"; then ok "CCAM start-up check functions: $out"
elif [[ "$(uname -s)-$(uname -m)" != Linux-x86_64 ]]; then echo "  skip  CCAM start-up check: Linux x86-64 only"
else bad "CCAM start-up check functions" "$out$(cat "$tmp/test_ccam_startup.err")"; fi
if out="$($PY "$ROOT/tests/platform/mutate_ccam_startup.py" "$ROOT" "$HOST_CC" "$tmp/ccam-startup-mutations" 2>&1)"; then ok "$out"; else bad "CCAM start-up check mutations" "$out"; fi
if out="$($PY "$ROOT/tests/unit/ccam_startup_verify.py" 2>&1)"; then ok "$(tail -n 1 <<<"$out")"; else bad "ccam_startup verify (jump target, single wrap)" "$out"; fi
if out="$($PY "$ROOT/tests/platform/ccam_startup.py" "$ROOT" "$tmp/ccam-startup" 2>&1)"; then
  printf '%s\n' "$out" | grep -E '^  skip  ' || true
  ok "CCAM routes start with the ASLR and DEP check: $(tail -1 <<<"$out")"
else bad "CCAM routes start with the ASLR and DEP check" "$(grep -E 'FAIL' <<<"$out" | head -10)"; fi
if out="$($PY "$ROOT/tests/unit/escape_roundtrip.py" 2>&1)"; then ok "$out"; else bad "escape round trip" "$out"; fi
if out="$($PY "$ROOT/tests/unit/ranges_props.py" 2>&1)"; then ok "$out"; else bad "range properties" "$out"; fi
if out="$($PY "$ROOT/tests/unit/codegen_literal_order.py" "$C" "$tmp" 2>&1)"; then ok "$out"; else bad "literal operand sequencing" "$out"; fi
if out="$($PY "$ROOT/tests/unit/escape_log_agree.py" 2>&1)"; then ok "$out"; else bad "escape_log agreement" "$out"; fi
if out="$($PY "$ROOT/tests/unit/siphash_agree.py" 2>&1)"; then ok "$out"; else bad "siphash" "$out"; fi
if out="$($PY "$ROOT/tests/unit/no_listener_api.py" 2>&1)"; then ok "$out"; else bad "no listener API (assumption A2)" "$out"; fi
if out="$($PY "$ROOT/tests/unit/escape_json_agree.py" 2>&1)"; then ok "$out"; else bad "escape_json agreement" "$out"; fi
if out="$($PY "$ROOT/tests/unit/csource_tokens.py" "$CT" 3000 "${FUZZ_SEED:-1}" 2>&1)"; then ok "$(tail -1 <<<"$out")"; else bad "CSource tokens" "$out"; fi
if out="$($PY "$ROOT/tests/unit/emitter_prefixes.py" "$CC" 2>&1)"; then ok "$(tail -1 <<<"$out")"; else bad "emitter prefixes" "$out"; fi
# Option A (docs/proposals/CSOURCE-V0.2.md sections 11 and 12): the compiler's privileged modules
# are identified by content. proj/compiler/evil.cap and a one-byte change to codegen.cap are
# refused; the unchanged sources are privileged anywhere. Option B: the production compilers refuse
# the test options; the test compiler refuses them with --release and grants only the files named.
# The native compiler too, where it has been built.
PMN=""; [[ -x "$ROOT/build/capstanc-native" && "$ROOT/build/capstanc-native" -nt "$ROOT/build/privileged_table.cap" ]] && PMN="$ROOT/build/capstanc-native"
if out="$($PY "$ROOT/tests/unit/privileged_modules.py" "$ROOT" "$C" $PMN --test "$CT" 2>&1)"; then ok "$(tail -1 <<<"$out")"; else bad "privileged modules (option A)" "$out"; fi
# Option B: the production CLI and language server grant no test authority; the test toolchain does.
[[ -x "$ROOT/build/capstan-lsp" ]] || make -s -C "$ROOT" lsp
if out="$($PY "$ROOT/tests/unit/production_authority.py" "$ROOT" 2>&1)"; then ok "$(tail -1 <<<"$out")"; else bad "production authority (option B)" "$out"; fi
# The C vocabulary of CSource against the macros of the listed headers, live, in all 48
# configurations of GCC and Clang on this host: every macro of the vocabulary expands safely and
# no name of the headers is in the cv_ namespace (reviews rv13, rv15). Where it cannot run every
# configuration it says NOT CHECKED (status 2): a skip on a workstation, a failure in CI.
out="$($PY "$ROOT/tools/gen_c_macros.py" --check 2>&1)"; code=$?
if [[ $code -eq 0 ]]; then ok "$(tail -1 <<<"$out")"
elif [[ $code -eq 2 && -z "${CI:-}" ]]; then echo "  skip  $(tail -1 <<<"$out")"
else bad "C vocabulary" "$out"; fi
# Bytes and ByteBuffer: the C backend, stage 0 and (on Linux x86-64) the native backend against one model.
BYN=""; [[ "$(uname -s)" == Linux && "$(uname -m)" == x86_64 ]] && BYN="--native $ROOT/lib/native/rt.cap"
if out="$($PY "$ROOT/tests/unit/bytes_agree.py" "$C" 150 "${FUZZ_SEED:-1}" $BYN 2>&1)"; then ok "$(tail -1 <<<"$out")"; else bad "Bytes agreement" "$out"; fi
# Path names (SINK-TYPES-PATHS-V0.1, D4): the generated Unicode tables and validate_name() and
# validate_path() in the C runtime, stage 0, the compiler and (on Linux x86-64) the native runtime.
# Python's Unicode data must be the pinned UCD 15.1.0 (Python 3.13); CI names that interpreter.
if out="$("${CAPSTAN_UCD_PY:-python3}" -I "$ROOT/tests/unit/path_names_agree.py" "$ROOT" "$C" --native 2>&1 | tail -3)"; then ok "$out"; else bad "path names agreement" "$out"; fi
if out="$($PY "$ROOT/tests/unit/migrate_paths.py" "$ROOT" 2>&1 | tail -3)"; then ok "$out"; else bad "paths migration tool" "$out"; fi
if out="$($PY "$ROOT/tests/unit/path_second_line.py" "$ROOT" "$C" 2>&1)"; then ok "$out"; else bad "runtime second line behind RelPath" "$out"; fi
if out="$($PY "$ROOT/tests/unit/lint_table.py" 2>&1)"; then ok "$out"; else bad "lint table" "$out"; fi
if out="$($PY "$ROOT/tests/unit/grant_reference.py" 2>&1)"; then ok "$out"; else bad "grant reference semantics" "$out"; fi
if out="$($PY "$ROOT/tests/unit/assurance_freshness.py" 2>&1)"; then ok "$out"; else bad "assurance evidence freshness" "$out"; fi
if out="$($PY "$ROOT/tests/unit/cwe_attempt_records.py" 2>&1)"; then ok "$out"; else bad "CWE attempt-record JSON output" "$out"; fi
if out="$($PY "$ROOT/tests/unit/run_shards.py" --self-test 2>&1)"; then ok "$out"; else bad "test shards" "$out"; fi
# The merge-train tests need PyYAML (tools/merge_train/requirements.txt); CI installs it into a
# virtual environment and names its interpreter here.
MT_PY="${CAPSTAN_MERGE_TRAIN_PY:-python3} -I"
if out="$($MT_PY "$ROOT/tests/unit/merge_train_tests.py" 2>&1)" && grep -q '^OK' <<<"$out"; then ok "merge train tool: $(grep '^Ran ' <<<"$out")"; else bad "merge train tool" "$(tail -20 <<<"$out")"; fi
if out="$($PY "$ROOT/scripts/changelog.py" check 2>&1)"; then ok "$out"; else bad "changelog fragments" "$out"; fi
if out="$($PY "$ROOT/tests/unit/changelog_tests.py" 2>&1)" && grep -q '^OK' <<<"$out"; then ok "changelog fragment tool: $(grep '^Ran ' <<<"$out")"; else bad "changelog fragment tool" "$(tail -20 <<<"$out")"; fi
section "private struct fields: module boundary and factory invariants"
if "$C" test -o "$tmp/private_fields.c" "$ROOT/tests/unit/private_fields/tests.cap" >"$tmp/log" 2>&1 \
   && "$CC" $CFLAGS "$tmp/private_fields.c" -o "$tmp/private_fields" >>"$tmp/log" 2>&1 \
   && "$tmp/private_fields" >"$tmp/private_fields.out" 2>&1 \
   && grep -q "5 test(s), 0 failed" "$tmp/private_fields.out"; then
  ok "private fields: defining-module construction/read/write and external public API"
else
  bad "private field encapsulation" "$(tail -8 "$tmp/log"; tail -8 "$tmp/private_fields.out" 2>/dev/null)"
fi
# C3: the sign-in proofs fixture is one file in two places (accept and reject tests import it).
if cmp -s "$ROOT/tests/reject/auth/factors.cap" "$ROOT/tests/accept/lib/auth_factors.cap"; then
  ok "sign-in proofs fixture identical for the accept and reject tests (C3)"
else bad "C3 fixture" "tests/reject/auth/factors.cap and tests/accept/lib/auth_factors.cap differ"; fi

section "experimental region heap: opaque state and reference boundaries"
if out="$("$C" build -o "$tmp/ccam_heap_opaque_probe.c" "$ROOT/verification/ccam_heap_opaque_probe.cap" 2>&1)"; then
  bad "region heap state opacity" "external module read the private arena identity"
elif grep -qF "private field 'identity' of CCAMHeap" <<<"$out"; then
  ok "region heap identity is inaccessible to importing modules"
else
  bad "region heap state opacity" "$out"
fi
if out="$("$C" build -o "$tmp/ccam_heap_ref_opaque_probe.c" "$ROOT/verification/ccam_heap_ref_opaque_probe.cap" 2>&1)"; then
  bad "region heap reference opacity" "external module constructed a CCAMHeapRef"
elif grep -qi "opaque" <<<"$out"; then
  ok "region heap references cannot be constructed by importing modules"
else
  bad "region heap reference opacity" "$out"
fi
if out="$("$C" build -o "$tmp/ccam_heap_ref_inspect_probe.c" "$ROOT/verification/ccam_heap_ref_inspect_probe.cap" 2>&1)"; then
  bad "region heap reference representation privacy" "external module inspected a CCAMHeapRef field"
elif grep -qF "private field 'object_id' of CCAMHeapRef" <<<"$out"; then
  ok "region heap reference representation is inaccessible to importing modules"
else
  bad "region heap reference representation privacy" "$out"
fi

section "experimental region heap: cross-arena reference rejection"
if "$C" build -o "$tmp/ccam_heap_cross_arena.c" "$ROOT/verification/ccam_heap_cross_arena.cap" >"$tmp/log" 2>&1 &&
   "$CC" $WFLAGS "$tmp/ccam_heap_cross_arena.c" -o "$tmp/ccam_heap_cross_arena" 2>>"$tmp/log"; then
  err="$("$tmp/ccam_heap_cross_arena" 2>&1)"; code=$?
  if [[ $code -eq 101 ]] && grep -qF "CWE-639" <<<"$err"; then
    ok "region heap rejects a reference issued by another arena"
  else
    bad "region heap cross-arena reference" "exit $code: $err"
  fi
else
  bad "region heap cross-arena build" "$(head -3 "$tmp/log")"
fi

section "experimental region heap: tainted cross-arena rejection"
for operation in len type; do
  probe="ccam_heap_tainted_cross_arena_${operation}"
  if "$C" build -o "$tmp/$probe.c" "$ROOT/verification/$probe.cap" >"$tmp/log" 2>&1 &&
     "$CC" $WFLAGS "$tmp/$probe.c" -o "$tmp/$probe" 2>>"$tmp/log"; then
    err="$("$tmp/$probe" 2>&1)"; code=$?
    if [[ $code -eq 101 ]] && grep -qF "CWE-639" <<<"$err"; then
      ok "tainted cross-arena $operation rejects a foreign reference"
    else
      bad "tainted cross-arena $operation" "exit $code: $err"
    fi
  else
    bad "tainted cross-arena $operation build" "$(head -3 "$tmp/log")"
  fi
done

expect_reject() {   # dir label
  for f in "$ROOT"/tests/$1/*.cap; do
    local n="$1/$(basename "$f")" want flags out code
    want="$(sed -n 's|^// expect: ||p' "$f" | head -1)"
    flags="$(sed -n 's|^// flags: ||p' "$f" | head -1)"
    out="$("$(cfor "$f")" build -o "$tmp/x.c" $flags "$f" 2>&1)"; code=$?
    if [[ $code -eq 0 ]]; then bad "$n" "compiled, expected: $want"
    elif [[ $code -ne 1 ]]; then bad "$n" "compiler exited $code"
    elif grep -qF -- "$want" <<<"$out"; then ok "$n  ($want)"
    else bad "$n" "expected '$want', got: $(head -1 <<<"$out")"; fi
  done
}
section "reject: vulnerabilities rejected at compile time"; expect_reject reject
section "diagnostics: ordinary errors"; expect_reject diagnostics
section "snapshots: the complete output of every reject and diagnostics test"
# Each test's `// expect:` line names one message; its .err file holds all the compiler prints
# for it, so an added, dropped or reworded second message fails too (tests/snapshots.py).
if out="$($PY "$ROOT/tests/snapshots.py" check "$C" 2>&1)"; then ok "$(tail -1 <<<"$out")"; else bad "snapshots" "$out"; fi

section "stage 0 refuses what the compiler refuses: calls of policies and policies as values (decision 4)"
# Stage 0 has no checker, but a call of a policy or a policy used as a value would run in the
# first compiler it builds; it refuses each of these reject tests before generating any code.
for f in "$ROOT"/tests/reject/policy_call*.cap "$ROOT"/tests/reject/policy_as_value*.cap "$ROOT"/tests/reject/public_policy_calls_policy.cap; do
  n="reject/$(basename "$f")"
  # Stage 0 skips tests (it builds the first compiler, which has none), so a call in one never runs there.
  [[ "$n" == reject/policy_call_in_test.cap ]] && continue
  if out="$($PY "$ROOT/bootstrap/capstan0.py" "$tmp/s0r.py" "$f" 2>&1)"; then bad "$n" "stage 0 translated it"
  elif grep -qF -- "error[CWE-862]: policy '" <<<"$out" || grep -qF -- "is private to" <<<"$out"; then ok "$n  (stage 0: $(tail -1 <<<"$out" | sed 's|^[^ ]* ||' | cut -c1-60)...)"
  else bad "$n" "stage 0: $(tail -1 <<<"$out")"; fi
done

section "policy witnesses: the compiler's evaluation of denial tests agrees with the built tests (CWE-863)"
# Every build is refused unless the compiler has itself evaluated an assert_denied for every
# policy and found it denied (compiler/checker.cap, "witnesses of refusal"). The guarantee rests
# on that evaluation agreeing with the program, so each verdict is compared with the test
# program built from the same file: where the compiler finds every assert_denied denied, every
# test passes; where it finds one granted, that test fails when run. A file the compiler refuses
# cannot be built as it is, so its policies are rewritten as functions first
# (tests/fuzz/policy_functions.py), which computes the same decisions.
for f in "$ROOT/tests/accept/policy_witness.cap" "$ROOT/tests/accept/policy_witness_order.cap" "$ROOT/tests/accept/policy_witness_after_access.cap" "$ROOT/tests/accept/policy_witness_optional.cap"; do
  n="accept/$(basename "$f")"; want="$(grep -c '^test ' "$f")"
  if "$C" check --release "$f" >"$tmp/log" 2>&1 && "$C" test -o "$tmp/pw.c" "$f" >>"$tmp/log" 2>&1 && "$CC" $CFLAGS "$tmp/pw.c" -o "$tmp/pw" \
     && "$tmp/pw" >"$tmp/pwout" 2>&1 && grep -q "^$want test(s), 0 failed" "$tmp/pwout"; then ok "$n: every denial the compiler found is a test that passes"
  else bad "policy witnesses ($n)" "$(tail -3 "$tmp/log" "$tmp/pwout" 2>/dev/null | tr '\n' ' ')"; fi
done
for f in "$ROOT"/tests/reject/witness_granted_*.cap; do
  n="reject/$(basename "$f")"
  out="$("$C" check "$f" 2>&1)"; code=$?
  if [[ $code -ne 1 ]] || ! grep -qF "error[CWE-863]: this assert_denied fails" <<<"$out"; then bad "$n" "without --release the failing denial should be an error too: $(head -1 <<<"$out")"; continue; fi
  if ! $PY "$ROOT/tests/fuzz/policy_functions.py" "$f" "$tmp/wg.cap" 2>"$tmp/log" || ! "$C" test -o "$tmp/wg.c" "$tmp/wg.cap" >>"$tmp/log" 2>&1 || ! "$CC" $CFLAGS "$tmp/wg.c" -o "$tmp/wg"; then bad "$n" "test program did not build: $(head -1 "$tmp/log")"; continue; fi
  out="$("$tmp/wg" 2>/dev/null)"; code=$?
  if [[ $code -eq 1 ]] && grep -q "FAIL  denied" <<<"$out"; then ok "$n  (the compiler finds the request granted; the built test fails)"
  else bad "$n" "the compiler says this assert_denied fails, but the built test gave exit $code: $(tail -1 <<<"$out")"; fi
done
# Not being able to tell is not acceptance: refused in every build (with --release in the reject
# section, and here without it).
for f in "$ROOT"/tests/reject/witness_unevaluated_*.cap; do
  n="reject/$(basename "$f")"
  out="$("$C" check "$f" 2>&1)"; code=$?
  if [[ $code -eq 1 ]] && grep -qF "error[CWE-863]: policy 'CanRead' is not shown to refuse a request" <<<"$out"; then ok "$n  (an error without --release too)"
  else bad "$n" "exit $code: $(head -1 <<<"$out")"; fi
done
# Decisions of 10 December 2026: a policy or access clause that can never refuse is refused in
# every build, and a public policy is refused in a release build, allowed only on routes and
# always noted for audit. Each reject test below is refused both without and with --release.
for f in "$ROOT"/tests/reject/policy_tautology_*.cap "$ROOT"/tests/reject/access_tautology_*.cap "$ROOT"/tests/reject/access_unshown_*.cap \
         "$ROOT"/tests/reject/public_policy_*.cap "$ROOT"/tests/reject/witness_const_*.cap "$ROOT"/tests/reject/policy_untested*.cap; do
  n="reject/$(basename "$f")"; want="$(sed -n 's|^// expect: ||p' "$f" | head -1)"
  out="$("$C" check "$f" 2>&1)"; code=$?; rout="$("$C" check --release "$f" 2>&1)"; rcode=$?
  if [[ $code -eq 1 && $rcode -eq 1 ]] && grep -qF -- "$want" <<<"$out" && grep -qF -- "$want" <<<"$rout"; then ok "$n  (refused with and without --release)"
  else bad "$n" "exit $code, --release exit $rcode: $(head -1 <<<"$out")"; fi
done
f="$ROOT/tests/reject/release_public_policy.cap"
out="$("$C" check "$f" 2>&1)"; code=$?
if [[ $code -eq 0 ]] && grep -qF "warning[AUDIT]: public policy 'Anyone' grants every request" <<<"$out"; then ok "public policy on a route: an audit note without --release (the reject section refuses it with --release)"
else bad "public policy audit note" "exit $code: $(head -2 <<<"$out")"; fi
# An access clause the compiler shows able to refuse is accepted: it constructs a request the
# clause refuses. Each clause below can refuse; each needs the construction, not just a
# refusing outcome (a difference of ints, an enum other than the one compared, a map entry).
f="$ROOT/tests/accept/access_witness.cap"
if "$C" check --release "$f" >"$tmp/log" 2>&1; then ok "accept/access_witness.cap: every clause is shown to refuse a constructed request"
else bad "access witnesses" "$(head -3 "$tmp/log")"; fi
# Deciding whether a policy can refuse takes bounded time, and running out of budget is an error
# (tests/unit/policy_budget.py, which says why).
if out="$($PY "$ROOT/tests/unit/policy_budget.py" "$C" "$tmp/chain.cap" 10 2>&1)"; then ok "policies with 40 chained locals or calls, and 30 policies that spend the compilation's budget, are decided or refused within 10 s"; else bad "policy analysis budget" "$out"; fi
# A diagnostics or reject test that says `// stage0: refuses` is refused by stage 0 too, with a
# message of its own and not a Python traceback: what the lexer and the parser refuse, stage 0
# refuses, and so does what it can see without types (a variable with a written function type
# named like a function or builtin, CWE-694). Its message must contain the test's expected
# message, without the position, `error:`/`error[ID]:` and `, found '...'` the compiler adds; where
# stage 0 words it differently, `// stage0: refuses: <text>` gives the text to look for instead.
s0n=0; s0bad=0
for f in $(grep -l '^// stage0: refuses' "$ROOT"/tests/diagnostics/*.cap "$ROOT"/tests/reject/*.cap); do
  s0msg="$(sed -n 's|^// stage0: refuses: ||p' "$f" | head -1)"
  [[ -n "$s0msg" ]] || s0msg="$(sed -n 's|^// expect: ||p' "$f" | head -1 | sed -E "s/^([0-9]+:[0-9]+: )?error(\[[A-Z]+-[0-9A-Z]+\])?: //; s/, found '[^']*'\$//")"
  out="$($PY "$ROOT/bootstrap/capstan0.py" "$tmp/d0.py" "$f" 2>&1)"; code=$?
  if [[ $code -eq 1 ]] && ! grep -q 'Traceback' <<<"$out" && [[ -n "$s0msg" ]] && grep -qF -- "$s0msg" <<<"$out"; then s0n=$((s0n+1))
  else s0bad=1; bad "${f#$ROOT/tests/}" "stage 0: exit $code, expected '$s0msg': $(tail -1 <<<"$out")"; fi
done
(( s0bad )) || ok "stage 0 refuses the $s0n programs marked for it"
# A reject test that says `// expect-stage0: <text>` is one stage 0 cannot refuse, having no types
# (a binding of if (let ...) or of a case that holds a function): the program it translates must
# stop with exit code 101 and that text before it can do what the compiler refused.
for f in $(grep -l '^// expect-stage0: ' "$ROOT"/tests/reject/*.cap); do
  s0want="$(sed -n 's|^// expect-stage0: ||p' "$f" | head -1)"
  err="$($PY "$ROOT/bootstrap/capstan0.py" "$tmp/rj0.py" "$f" 2>&1 && $PY "$tmp/rj0.py" 2>&1 >/dev/null)"; code=$?
  if [[ $code -eq 101 ]] && grep -qF -- "$s0want" <<<"$err"; then ok "${f#$ROOT/tests/}  (stage 0 stops: $s0want)"; else bad "${f#$ROOT/tests/}" "stage 0: exit $code: $err"; fi
done

# Concurrency A6: the blocks effect. Which builtins and functions may wait, from
# `capstanc check --blocks`, against the table's `// blocks:` comments and the class of every builtin.
section "blocks: what may wait, through calls, closures, generics, methods and policies (concurrency A6)"
if out="$($PY "$ROOT/tests/blocks/run.py" "$C" "$ROOT/tests/blocks/builtins.txt" "$ROOT/tests/blocks/table.cap" 2>&1)"; then ok "$out"; else bad "blocks effect" "$out"; fi
# Negative control: a builtin whose recorded class differs is caught.
sed 's/^read_line: blocks$/read_line: does not block/' "$ROOT/tests/blocks/builtins.txt" >"$tmp/builtins.txt"
if out="$($PY "$ROOT/tests/blocks/run.py" "$C" "$tmp/builtins.txt" "$ROOT/tests/blocks/table.cap" 2>&1)"; then bad "blocks effect" "a changed builtin class was not caught"
elif grep -qF "builtin classes differ" <<<"$out"; then ok "blocks: a builtin's changed class is caught"
else bad "blocks effect" "$out"; fi
if out="$("$C" build -o "$tmp/x.c" --blocks "$ROOT/tests/blocks/table.cap" 2>&1)"; then bad "blocks effect" "--blocks accepted outside check"
elif grep -qF -- "--blocks applies to check only" <<<"$out"; then ok "--blocks applies to check only"
else bad "blocks effect" "$out"; fi
# A9's rule through its entry point, check_no_blocking: a function that may wait is refused as an
# actor's behaviour and accepted as actor Main's constructor, which runs before any other actor.
if out="$("$C" check --blocks-as-actor through "$ROOT/tests/blocks/table.cap" 2>&1)"; then bad "blocks effect" "through() accepted as an actor's behaviour"
elif grep -qF "error[CWE-833]: function through (checked as the behaviour of an actor) may block: through(), which calls asks(), which calls read_line() at" <<<"$out"; then ok "blocks: a behaviour that may wait is refused (CWE-833)"
else bad "blocks effect" "$out"; fi
if out="$("$C" check --blocks-as-main-new through "$ROOT/tests/blocks/table.cap" 2>&1)" && [[ -z "$out" ]]; then ok "blocks: actor Main's constructor may wait"
else bad "blocks effect" "Main's constructor refused: $out"; fi
if out="$("$C" check --blocks-as-actor closure_free "$ROOT/tests/blocks/table.cap" 2>&1)" && [[ -z "$out" ]]; then ok "blocks: a behaviour that never waits is accepted"
else bad "blocks effect" "closure_free() refused: $out"; fi
# No actor, actor Main included, may read a constant that can hold a function value: code other
# than the initialiser can store a closure into it (a List push, a struct field assignment).
for f in escape_list escape_struct; do
  for how in actor main-new; do
    if out="$("$C" check --blocks-as-$how behave "$ROOT/tests/blocks/$f.cap" 2>&1)"; then bad "blocks effect" "$f.cap: behave() accepted (--blocks-as-$how)"
    elif grep -qF "error[CWE-567]: function behave (checked as" <<<"$out" && grep -qF "may read a constant that can hold a function value" <<<"$out"; then ok "blocks: $f.cap, reading a function-holding constant is refused (--blocks-as-$how)"
    else bad "blocks effect" "$f.cap: $out"; fi
  done
done
# Actor Main's constructor may wait itself, but no closure it creates, directly or through a call,
# may block (a behaviour could run it later).
for fn in ctor_keeps ctor_through; do
  if out="$("$C" check --blocks-as-main-new $fn "$ROOT/tests/blocks/main_constructor.cap" 2>&1)"; then bad "blocks effect" "$fn accepted as actor Main's constructor"
  elif grep -qF "error[CWE-833]: function $fn (checked as actor Main's constructor) creates a closure at" <<<"$out"; then ok "blocks: actor Main's constructor creating a closure that may block is refused ($fn)"
  else bad "blocks effect" "$fn: $out"; fi
done
if out="$("$C" check --blocks-as-main-new ctor_waits "$ROOT/tests/blocks/main_constructor.cap" 2>&1)" && [[ -z "$out" ]]; then ok "blocks: actor Main's constructor may itself wait"
else bad "blocks effect" "ctor_waits refused: $out"; fi
# A chain of more than six calls ends with ", and so on"; a function the program lacks is reported.
if out="$("$C" check --blocks-as-actor deep_wait "$ROOT/tests/blocks/long_chains.cap" 2>&1)"; then bad "blocks effect" "deep_wait() accepted as an actor's behaviour"
elif grep -qF "which calls w7(), and so on; an actor must never wait" <<<"$out"; then ok "blocks: a long chain of calls to a wait is cut short (and so on)"
else bad "blocks effect" "$out"; fi
if out="$("$C" check --blocks-as-actor deep_read "$ROOT/tests/blocks/long_chains.cap" 2>&1)"; then bad "blocks effect" "deep_read() accepted as an actor's behaviour"
elif grep -qF "which calls r7(), and so on); any code can store a closure into it" <<<"$out"; then ok "blocks: a long chain of calls to a function-holding constant (an enum payload) is cut short"
else bad "blocks effect" "$out"; fi
if out="$("$C" check --blocks-as-actor reads_plain "$ROOT/tests/blocks/long_chains.cap" 2>&1)" && [[ -z "$out" ]]; then ok "blocks: a behaviour reading constants that can hold no function value is accepted"
else bad "blocks effect" "reads_plain() refused: $out"; fi
if out="$("$C" check --blocks-as-actor nosuch "$ROOT/tests/blocks/table.cap" 2>&1)"; then bad "blocks effect" "a missing function was accepted"
elif grep -qF -- "--blocks-as-actor: the program has no function 'nosuch'" <<<"$out"; then ok "blocks: a function the program lacks is reported"
else bad "blocks effect" "$out"; fi
if out="$("$C" check --blocks-as-main-new nosuch "$ROOT/tests/blocks/table.cap" 2>&1)"; then bad "blocks effect" "a missing function was accepted (--blocks-as-main-new)"
elif grep -qF -- "--blocks-as-main-new: the program has no function 'nosuch'" <<<"$out"; then ok "blocks: a function the program lacks is reported under the flag that named it"
else bad "blocks effect" "$out"; fi
if out="$("$C" check --blocks --sendable "$ROOT/tests/blocks/table.cap" 2>&1)"; then bad "blocks effect" "two query flags accepted"
elif grep -qF "only one query flag at a time" <<<"$out"; then ok "blocks: only one query flag at a time"
else bad "blocks effect" "$out"; fi
# Concurrency A8 to A11: actors, one program for each rule, built by both backends.
section "actors: what an actor may declare, hold, run, read, send and spawn (concurrency A8 to A11)"
if out="$($PY "$ROOT/tests/actors/run.py" "$C" 2>&1)"; then ok "$out"; else bad "actor declarations" "$out"; fi
# Concurrency P4: actors on one worker, with seeds, and against the reference machine (S2).
if out="$(HOST_CC="$HOST_CC" $PY "$ROOT/tests/actors/running.py" "$C" 2>&1)"; then ok "$out"; else bad "actor programs" "$out"; fi
# Concurrency P7: every small program, races, collections, many seeds, and each reservation refused in turn.
ACTOR_STRESS=""; (( FULL )) && ACTOR_STRESS="--long"
if out="$(HOST_CC="$HOST_CC" $PY "$ROOT/tests/actors/stress.py" "$C" $ACTOR_STRESS 2>&1)"; then ok "$out"; else bad "actors under stress" "$out"; fi
if out="$($PY "$ROOT/bootstrap/capstan0.py" "$tmp/x.py" "$ROOT/tests/actors/accept.cap" 2>&1)"; then bad "actor declarations" "stage 0 accepted an actor"
elif grep -qF "stage 0 does not support actors" <<<"$out"; then ok "stage 0 refuses actors"
else bad "actor declarations" "stage 0: $out"; fi
# Concurrency A4: the sendable class of every type kind (Static, Copy, Move, NotSendable), from
# `capstanc check --sendable`, against the table's `// sendable:` comments.
section "sendable: the classification of every type kind (concurrency A4)"
if out="$($PY "$ROOT/tests/sendable/run.py" "$C" "$ROOT/tests/sendable/table.cap" 2>&1)"; then ok "$out"; else bad "sendable classification" "$out"; fi
if out="$($PY "$ROOT/tests/sendable/run.py" "$C" "$ROOT/tests/sendable/seachest/probe.cap" "$ROOT"/lib/seachest/*.cap 2>&1)"; then ok "$out (Seachest's types)"; else bad "sendable classification of Seachest's types" "$out"; fi
if out="$("$C" build -o "$tmp/x.c" --sendable "$ROOT/tests/sendable/table.cap" 2>&1)"; then bad "sendable" "--sendable accepted outside check"
elif grep -qF -- "--sendable applies to check only" <<<"$out"; then ok "--sendable applies to check only"
else bad "sendable" "$out"; fi
# Concurrency A5: constants confined. Which constants are not Static and which functions may read
# them, from `capstanc check --const-reads`, against the table's `// const-reads:` comments.
section "constants confined: the summaries of reads of constants that are not Static (concurrency A5)"
if out="$($PY "$ROOT/tests/confined/run.py" "$C" "$ROOT/tests/confined/table.cap" 2>&1)"; then ok "$out"; else bad "constants confined" "$out"; fi
# Negative control: a changed row is caught.
sed 's|// const-reads: direct() reads TABLE$|// const-reads: direct() reads NAMES|' "$ROOT/tests/confined/table.cap" >"$tmp/confined.cap"
if out="$($PY "$ROOT/tests/confined/run.py" "$C" "$tmp/confined.cap" 2>&1)"; then bad "constants confined" "a changed row was not caught"
elif grep -qF "summaries differ" <<<"$out"; then ok "constants confined: a changed row is caught"
else bad "constants confined" "$out"; fi
if out="$("$C" check --const-reads-as-actor hashes "$ROOT/tests/confined/table.cap" 2>&1)" && [[ -z "$out" ]]; then ok "constants confined: an actor may use the hash builtins (Seachest's constants are Static)"
else bad "constants confined" "hashes() refused: $out"; fi
if out="$("$C" build -o "$tmp/x.c" --const-reads "$ROOT/tests/confined/table.cap" 2>&1)"; then bad "constants confined" "--const-reads accepted outside check"
elif grep -qF -- "--const-reads applies to check only" <<<"$out"; then ok "--const-reads applies to check only"
else bad "constants confined" "$out"; fi
# A9's rule through its entry point, check_confined_constants, applied to one function as if it
# were the behaviour of an actor other than actor Main: refused with the chain, or accepted.
if out="$("$C" check --const-reads-as-actor deeper "$ROOT/tests/confined/table.cap" 2>&1)"; then bad "constants confined" "deeper() accepted as an actor's behaviour"
elif [[ "$(grep -c 'error\[CWE-567\]' <<<"$out")" == 2 ]] && grep -qF "function deeper (checked as the behaviour of an actor other than actor Main) may read constant 'TABLE'" <<<"$out" \
  && grep -qF "through deeper(), which calls through(), which calls direct(), which reads constant 'TABLE' at" <<<"$out" && grep -qF "may read constant 'ORIGIN'" <<<"$out"; then ok "constants confined: a behaviour reading confined constants through calls is refused (CWE-567)"
else bad "constants confined" "$out"; fi
if out="$("$C" check --const-reads-as-actor statics "$ROOT/tests/confined/table.cap" 2>&1)" && [[ -z "$out" ]]; then ok "constants confined: a behaviour reading only Static constants is accepted"
else bad "constants confined" "statics() refused: $out"; fi
if out="$("$C" check --const-reads-as-actor nosuch "$ROOT/tests/confined/table.cap" 2>&1)"; then bad "constants confined" "a missing function was accepted"
elif grep -qF -- "--const-reads-as-actor: the program has no function 'nosuch'" <<<"$out"; then ok "constants confined: a function the program lacks is reported"
else bad "constants confined" "$out"; fi
if out="$("$C" check --const-reads --sendable "$ROOT/tests/confined/table.cap" 2>&1)"; then bad "constants confined" "two query flags accepted"
elif grep -qF "only one query flag at a time" <<<"$out"; then ok "only one query flag at a time"
else bad "constants confined" "$out"; fi

section "recovery: every independent syntax error reported in one run"
for f in "$ROOT"/tests/recovery/*.cap; do
  n="recovery/$(basename "$f")"
  sed -n 's|^// error: ||p' "$f" >"$tmp/want"
  out="$("$C" check "$f" 2>&1)"; code=$?
  grep -o '^[^ ]*:[0-9]*:[0-9]*: error: .*' <<<"$out" | sed 's|^.*\.cap:||; s|error: ||' >"$tmp/got"
  if [[ $code -ne 1 ]]; then bad "$n" "compiler exited $code"
  elif diff -q "$tmp/want" "$tmp/got" >/dev/null; then ok "$n  ($(wc -l <"$tmp/want" | tr -d ' ') errors)"
  else bad "$n" "errors differ: $(diff "$tmp/want" "$tmp/got" | head -3 | tr '\n' ' ')"; fi
done
# A file with very many errors stops after 50 syntax errors (bounded output, CWE-400).
for i in $(seq 1 80); do echo "int f$i() { return ; ; }"; done | sed 's/return ;/return +;/' >"$tmp/many.cap"
got=$("$C" check "$tmp/many.cap" 2>&1 | grep -c ': error: ')
if [[ $got -eq 50 ]]; then ok "recovery: 80 broken functions give exactly 50 errors"; else bad "recovery: error limit" "got $got errors"; fi
{ echo "int main() {"; for i in $(seq 1 80); do echo "  int x$i = +;"; done; echo "  return 0;"; echo "}"; } >"$tmp/many2.cap"
got=$("$C" check "$tmp/many2.cap" 2>&1 | grep -c ': error: ')
if [[ $got -eq 50 ]]; then ok "recovery: 80 broken statements in one block give exactly 50 errors"; else bad "recovery: error limit in a block" "got $got errors"; fi
{ echo "int main() { return"; for i in $(seq 1 1100); do printf '('; done; echo " 1; }"; echo "int f() { return +; }"; } >"$tmp/deep.cap"
got=$("$C" check "$tmp/deep.cap" 2>&1 | grep -c ': error: ')
if [[ $got -eq 1 ]]; then ok "recovery: too-deep nesting stops parsing with one error"; else bad "recovery: nesting is fatal" "got $got errors"; fi

section "runtime: safe stops (generated C warning-free; these programs recurse or loop on purpose)"
for f in "$ROOT"/tests/runtime/*.cap; do
  n="runtime/$(basename "$f")"
  want="$(sed -n 's|^// expect-runtime: ||p' "$f" | head -1)"
  envs="$(sed -n 's|^// env: ||p' "$f" | head -1)"
  if ! "$(cfor "$f")" build -o "$tmp/r.c" $(tflags "$f") "$f" >"$tmp/log" 2>&1; then bad "$n" "did not compile: $(head -1 "$tmp/log")"; continue; fi
  "$CC" $WFLAGS -Wno-infinite-recursion -Wno-for-loop-analysis "$tmp/r.c" -o "$tmp/r" 2>"$tmp/cc" || { bad "$n" "generated C has warnings or does not compile: $(head -2 "$tmp/cc")"; continue; }
  err="$(env $envs "$tmp/r" 2>&1 >/dev/null)"; code=$?
  if [[ $code -eq 101 ]] && grep -qF -- "$want" <<<"$err"; then ok "$n  ($want)"; else bad "$n" "exit $code: $err"; fi
  # A test that also says `// expect-stage0: <text>` must stop the same way under stage 0:
  # exit code 101 and that text (the CWE identifier) in the message.
  s0want="$(sed -n 's|^// expect-stage0: ||p' "$f" | head -1)"
  if [[ -n "$s0want" ]]; then
    err="$($PY "$ROOT/bootstrap/capstan0.py" "$tmp/rs0.py" "$f" 2>&1 && $PY "$tmp/rs0.py" 2>&1 >/dev/null)"; code=$?
    if [[ $code -eq 101 ]] && grep -qF -- "$s0want" <<<"$err"; then ok "$n  (stage 0: $s0want)"; else bad "$n" "stage 0: exit $code: $err"; fi
  fi
done
# What the program printed before a stop reaches a pipe (fully buffered output), however it
# stops: the stack guard's signal handler writes it out too, with write(2) alone.
oas_want="$(printf 'audit: about to process request 42\npartial line')"
if "$C" build -o "$tmp/oas.c" "$ROOT/tests/native/output_at_stop.cap" >"$tmp/log" 2>&1 && "$CC" $WFLAGS -Wno-infinite-recursion "$tmp/oas.c" -o "$tmp/oas" 2>"$tmp/cc"; then
  oasfail=""
  for m in recursion:101 bounds:101 exit:7 heap:101 none:3; do
    got="$(CAPSTAN_MAX_HEAP=4M "$tmp/oas" ${m%:*} 2>/dev/null | cat; echo "/${PIPESTATUS[0]}")"
    [[ "$got" == "$oas_want/${m#*:}" ]] || oasfail="$oasfail ${m%:*}"
  done
  if [[ -z "$oasfail" ]]; then ok "output printed before a stop is written out: stack overflow, bounds check, exit(), heap limit, return"
  else bad "output before a stop" "lost or wrong status for:$oasfail"; fi
else bad "output before a stop" "tests/native/output_at_stop.cap did not build: $(head -2 "$tmp/log" "$tmp/cc" 2>/dev/null)"; fi

# The status a program reports (decision 3 of 14 December 2026): 0..255 reaches the environment
# unchanged, from exit() or from main's result; any other value stops the program with CWE-681
# and status 101 instead of reporting its low 8 bits (256 as success, -1 as 255). The C build and
# stage 0; the native section compares the native build with the C build on the same runs.
if "$C" build -o "$tmp/xst.c" "$ROOT/tests/native/exit_status.cap" >"$tmp/log" 2>&1 && "$CC" $WFLAGS "$tmp/xst.c" -o "$tmp/xst" 2>"$tmp/cc" &&
   $PY "$ROOT/bootstrap/capstan0.py" "$tmp/xst0.py" "$ROOT/tests/native/exit_status.cap" >"$tmp/log" 2>&1; then
  xfail=""
  for m in exit return; do for v in 0:0 255:255 256:101 -1:101 4294967296:101 9223372036854775807:101; do
    val="${v%%:*}"; want="${v#*:}"
    for how in c s0; do
      if [[ $how == c ]]; then err="$("$tmp/xst" "$m" "$val" 2>&1 >/dev/null)"; code=$?
      else err="$($PY "$tmp/xst0.py" "$m" "$val" 2>&1 >/dev/null)"; code=$?; fi
      if [[ $code -ne $want ]]; then xfail="$xfail $how:$m($val)=$code"
      elif [[ $want -eq 101 ]] && ! grep -qF -- "[CWE-681 prevented]" <<<"$err"; then xfail="$xfail $how:$m($val):no-CWE-681"
      elif [[ $want -ne 101 && -n "$err" ]]; then xfail="$xfail $how:$m($val):stderr"; fi
    done
  done; done
  if [[ -z "$xfail" ]]; then ok "exit status: 0 and 255 reach the environment; 256, -1, 2^32 and INT_MAX stop with CWE-681 (status 101), from exit() and from main, in C and stage 0"
  else bad "exit status" "wrong status or message for:$xfail"; fi
else bad "exit status" "tests/native/exit_status.cap did not build: $(head -2 "$tmp/log" "$tmp/cc" 2>/dev/null)"; fi

section "ranges: run-time checks proved unnecessary"
for f in $(grep -l '^// expect-proved: ' "$ROOT"/tests/*/*.cap); do
  n="${f#$ROOT/tests/}"; want="$(sed -n 's|^// expect-proved: ||p' "$f" | head -1)"
  "$C" build -o "$tmp/rg.c" "$f" >/dev/null 2>&1 && "$C" build --keep-checks -o "$tmp/rk.c" "$f" >/dev/null 2>&1 || { bad "$n" "did not compile"; continue; }
  got=$(grep -o 'cap_[a-z_]*_proved(' "$tmp/rg.c" | wc -l | tr -d ' '); kept=$(grep -o 'cap_[a-z_]*_proved(' "$tmp/rk.c" | wc -l | tr -d ' ')
  "$CC" $CFLAGS "$tmp/rg.c" -o "$tmp/rg" && "$CC" $CFLAGS "$tmp/rk.c" -o "$tmp/rk"
  if [[ "$got" == "$want" && "$kept" == 0 ]] && cmp -s <("$tmp/rg" 2>&1; echo "exit $?") <("$tmp/rk" 2>&1; echo "exit $?"); then ok "$n  ($got checks proved; same result with --keep-checks)"
  else bad "$n" "proved $got, expected $want; --keep-checks still proved $kept"; fi
done
"$C" build -o "$tmp/self_rg.c" $SRCF && proved=$(grep -o 'cap_[a-z_]*_proved(' "$tmp/self_rg.c" | wc -l | tr -d ' ')
total=$(grep -oE 'cap_(add|sub|mul|div|mod|neg|list_get|list_set|blist_get|blist_set|str_at)(_proved)?\(' "$tmp/self_rg.c" | wc -l | tr -d ' ')
ok "the compiler's own code: $proved of $total checks proved unnecessary"

section "conformance: output, stage-0 agreement, warning-free C"
for f in "$ROOT"/tests/accept/*.cap "$ROOT"/tests/gc/*.cap; do
  n="${f#$ROOT/tests/}"
  aflags="$(sed -n 's|^// flags: ||p' "$f" | head -1)"
  if ! "$(cfor "$f")" build -o "$tmp/a.c" $aflags "$f" >"$tmp/log" 2>&1; then bad "$n" "$(head -3 "$tmp/log")"; continue; fi
  if ! "$CC" $WFLAGS "$tmp/a.c" -o "$tmp/a" 2>"$tmp/cc"; then bad "$n" "generated C has warnings: $(head -3 "$tmp/cc")"; continue; fi
  "$tmp/a" >"$tmp/native" 2>/dev/null
  if ! diff -u "${f%.cap}.out" "$tmp/native" >"$tmp/diff"; then bad "$n" "output differs"; cat "$tmp/diff"; continue; fi
  $PY "$ROOT/bootstrap/capstan0.py" "$tmp/s0.py" "$f" && $PY "$tmp/s0.py" >"$tmp/s0" 2>/dev/null
  if [[ "$n" == accept/untrusted.cap ]] || cmp -s "$tmp/native" "$tmp/s0"; then ok "$n"; else bad "$n" "stage 0 disagrees"; diff "$tmp/native" "$tmp/s0" | head; fi
done

section "portability: optimisation levels and C compilers"
COMPILERS="$HOST_CC"; for alt in gcc clang; do command -v $alt >/dev/null && [[ "$(readlink -f "$(command -v $alt)")" != "$(readlink -f "$(command -v $HOST_CC)")" ]] && COMPILERS="$COMPILERS $alt"; done
pfail=0; pn=0
for f in "$ROOT"/tests/accept/*.cap "$ROOT"/tests/gc/integrity.cap "$ROOT"/tests/runtime/*.cap; do
  "$(cfor "$f")" build -o "$tmp/p.c" $(tflags "$f") "$f" >/dev/null 2>&1 || continue
  envs="$(sed -n 's|^// env: ||p' "$f" | head -1)"; ref=""
  for cc in $COMPILERS; do for o in -O0 -O2 -O3; do
    if ! cc_as "$cc" $o -std=gnu11 -w -I"$ROOT/runtime" "$tmp/p.c" -o "$tmp/p" 2>/dev/null; then bad "${f#$ROOT/tests/}" "$cc $o: C compile failed"; pfail=1; continue; fi
    got="$(env $envs "$tmp/p" 2>&1; echo "exit $?")"
    if [[ -z "$ref" ]]; then ref="$got"; elif [[ "$got" != "$ref" ]]; then bad "${f#$ROOT/tests/}" "$cc $o behaves differently"; pfail=1; fi
  done; done
  pn=$((pn+1))
done
(( pfail )) || ok "$pn programs behave identically at -O0, -O2 and -O3 with: $COMPILERS"

fi  # shard rest
if in_shard hol; then  # shard hol
section "HOL proof kernel: inference rules, refusals and unforgeable theorems"
if out="$("$ROOT/bin/capstan" test "$ROOT/lib/hol/kernel_tests.cap" 2>&1)" && grep -q ', 0 failed' <<<"$out"; then
  ok "$(tail -1 <<<"$out"): derivations succeed and every unsound step is refused"
else bad "HOL kernel" "$(grep -E 'FAIL|error' <<<"$out" | head -5)"; fi
if out="$("$ROOT/bin/capstan" test "$ROOT/lib/hol/bool_tests.cap" 2>&1)" && grep -q ', 0 failed' <<<"$out"; then
  ok "basic logic (lib/hol/bool.cap) $(tail -1 <<<"$out"): derived rules, and a first theorem proved from scratch"
else bad "HOL basic logic" "$(grep -E 'FAIL|error' <<<"$out" | head -5)"; fi
# This shard's libraries (with CAPSTAN_SHARD=all, every library, in one parallel batch; shard hol2
# then reports the rest).
if [[ "$SHARD" == all ]]; then hol_order | hol_run; else hol_part 1 | hol_run; fi
hol_report 1
# A theorem can come only from the kernel's rules: code outside lib/hol/kernel.cap cannot
# construct a Thm, or read or change the fields of a Thm, HolTerm or HolType.
mkdir -p "$tmp/hol"; cp "$ROOT/lib/hol/kernel.cap" "$tmp/hol/"
printf 'import "kernel.cap";\nint main() {\n    Thm bad = new Thm{hyps: new List<HolTerm>(), concl: hol_mk_var("F", hol_ty_bool())};\n    println(hol_thm_string(bad));\n    return 0;\n}\n' > "$tmp/hol/forge_new.cap"
printf 'import "kernel.cap";\nint main() {\n    if (let th = hol_assume(hol_mk_var("p", hol_ty_bool()))) { th.hyps.clear(); println(hol_thm_string(th)); }\n    return 0;\n}\n' > "$tmp/hol/forge_hyps.cap"
printf 'import "kernel.cap";\nint main() {\n    if (let th = hol_refl(hol_mk_var("p", hol_ty_bool()))) { HolTerm c = hol_concl(th); c.name = "q"; println(hol_thm_string(th)); }\n    return 0;\n}\n' > "$tmp/hol/forge_term.cap"
hfail=0
printf 'import "kernel.cap";\nint main() {\n    if (let th = hol_refl(hol_mk_var("p", hol_ty_bool()))) { th.why = none; println(hol_thm_string(th)); }\n    return 0;\n}\n' > "$tmp/hol/forge_why.cap"
printf 'import "kernel.cap";\nint main() {\n    if (let th = hol_refl(hol_mk_var("p", hol_ty_bool()))) { if (let w = th.why) { w.rule = 7; } }\n    return 0;\n}\n' > "$tmp/hol/forge_proof.cap"
printf 'import "kernel.cap";\nint main() {\n    RawTm r = new RawTm{t: hol_mk_var("p", hol_ty_bool())};\n    println(raw_name(r));\n    return 0;\n}\n' > "$tmp/hol/forge_raw.cap"
printf 'import "kernel.cap";\nint main() {\n    RawTm r = hol_raw(hol_mk_var("p", hol_ty_bool()));\n    HolTerm t = r.t;\n    t.name = "q";\n    return 0;\n}\n' > "$tmp/hol/forge_raw_t.cap"
# The kernel's own unchecked constructors (k_mk_thm and the rest) build theorems and terms without
# any rule's checks, so calling one from another file must be refused too: k_mk_thm([], F) is |- F.
printf 'import "kernel.cap";\nint main() {\n    Thm bad = k_mk_thm(new List<HolTerm>(), hol_mk_var("F", hol_ty_bool()));\n    println(hol_thm_string(bad));\n    return 0;\n}\n' > "$tmp/hol/forge_k_thm.cap"
printf 'import "kernel.cap";\nint main() {\n    Thm bad = k_mk_thm_w(new List<HolTerm>(), hol_mk_var("F", hol_ty_bool()), none);\n    println(hol_thm_string(bad));\n    return 0;\n}\n' > "$tmp/hol/forge_k_thm_w.cap"
printf 'import "kernel.cap";\nint main() {\n    HolTerm p = hol_mk_var("p", hol_ty_bool());\n    HolTerm ill = k_mk_comb_unchecked(p, p, hol_ty_bool());\n    println(hol_tm_string(ill));\n    return 0;\n}\n' > "$tmp/hol/forge_k_comb.cap"
printf 'import "kernel.cap";\nint main() {\n    HolTerm loose = k_mk_bnd(0, hol_ty_bool());\n    println(hol_tm_string(loose));\n    return 0;\n}\n' > "$tmp/hol/forge_k_bnd.cap"
printf 'import "kernel.cap";\nint main() {\n    HolTerm fake = k_mk_const_node("=", hol_ty_bool(), hol_ty_bool(), none, none, 0, none);\n    println(hol_tm_string(fake));\n    return 0;\n}\n' > "$tmp/hol/forge_k_const.cap"
printf 'import "kernel.cap";\nint main() {\n    HolTerm open_body = k_mk_abs_node("x", hol_ty_bool(), hol_mk_var("p", hol_ty_bool()));\n    println(hol_tm_string(open_body));\n    return 0;\n}\n' > "$tmp/hol/forge_k_abs.cap"
for f in forge_new forge_hyps forge_term forge_why forge_proof forge_raw forge_raw_t forge_k_thm forge_k_thm_w forge_k_comb forge_k_bnd forge_k_const forge_k_abs; do
  if "$C" check "$tmp/hol/$f.cap" >"$tmp/hol/$f.out" 2>&1 || ! grep -q 'CAP-PRIVATE' "$tmp/hol/$f.out"; then bad "HOL kernel" "$f was not refused with CAP-PRIVATE"; hfail=1; fi
done
# The kernel's interface is its hol_ and raw_ functions and nothing else. Every other top-level
# function must be private to the file: marked `private` while declarations are visible by default,
# and never `export`ed once they are private by default (V0.5 section 6). A helper added later
# without that is caught here, whichever rule the compiler is applying.
if grep -q '^export ' "$ROOT/lib/hol/kernel.cap"; then
  kopen="$(grep -E '^export [A-Za-z][A-Za-z<>?]* [a-z_0-9]+\(' "$ROOT/lib/hol/kernel.cap" | grep -vE '^export [A-Za-z][A-Za-z<>?]* (hol|raw)_[a-z_0-9]*\(' || true)"
else
  kopen="$(grep -E '^[A-Za-z][A-Za-z<>?]* [a-z_0-9]+\(' "$ROOT/lib/hol/kernel.cap" | grep -vE '^[A-Za-z][A-Za-z<>?]* (hol|raw)_[a-z_0-9]*\(' || true)"
fi
if [[ -n "$kopen" ]]; then bad "HOL kernel" "internal functions callable from other files: $(sed -E 's/\(.*//; s/.* //' <<<"$kopen" | tr '\n' ' ')"; hfail=1; fi
(( hfail )) || ok "theorems cannot be forged: constructing a Thm, reaching into a Thm, its proof record, a HolTerm or the raw term view, or calling one of the kernel's unchecked constructors is refused (CAP-PRIVATE), and only hol_ and raw_ functions leave the kernel"
# Library-by-library replay seals every theorem a theory keeps; the sealing functions are
# generated from the theory structs, so they must match them (and type-check).
if $PY "$ROOT/tools/hol_seal_gen.py" "$ROOT" --check >"$tmp/sealgen.out" 2>&1 && "$C" check "$ROOT/lib/hol/seal_gen.cap" >>"$tmp/sealgen.out" 2>&1; then
  ok "lib/hol/seal_gen.cap matches the theory structs (tools/hol_seal_gen.py) and type-checks"
else bad "HOL replay" "$(head -3 "$tmp/sealgen.out")"; fi
# The terms the kernel proofs are about are read from the kernel's source by a tool.
if out="$($PY -I "$ROOT/tools/hol_kernel_ops.py" "$ROOT" --check 2>&1)"; then ok "$out (tools/hol_kernel_ops.py)"
else bad "HOL terms of the kernel's operations" "$out"; fi
if out="$($PY -I "$ROOT/tools/hol_plan_check.py" "$ROOT" --check 2>&1)"; then ok "$out, and a system starts in no other way (tools/hol_plan_check.py)"
else bad "HOL terms of the start's check" "$out"; fi
if out="$($PY -I "$ROOT/tools/hol_gate_ops.py" "$ROOT" --check 2>&1)"; then ok "$out, and no motor is driven in any other way (tools/hol_gate_ops.py)"
else bad "HOL terms of the motion gate" "$out"; fi
if out="$($PY -I "$ROOT/tools/hol_clearance_ops.py" "$ROOT" --check 2>&1)"; then ok "$out, and no order reaches the gate that was not judged (tools/hol_clearance_ops.py)"
else bad "HOL terms of the Mine Clearance module" "$out"; fi
if out="$($PY -I "$ROOT/tools/hol_storage_check.py" "$ROOT" --check 2>&1)"; then ok "$out, and the chip is reached for an area, and a save written, in no other way (tools/hol_storage_check.py)"
else bad "HOL terms of the storage areas" "$out"; fi
if out="$($PY -I "$ROOT/tools/hol_space_check.py" "$ROOT" --check 2>&1)"; then ok "$out, and no program runs in any other map (tools/hol_space_check.py)"
else bad "HOL terms of the memory maps' check" "$out"; fi
if out="$($PY -I "$ROOT/tools/hol_sched_check.py" "$ROOT" --check 2>&1)"; then ok "$out (tools/hol_sched_check.py)"
else bad "the scheduler that the theorem about time is about" "$out"; fi
if out="$($PY -I "$ROOT/tools/hol_box_check.py" "$ROOT" --check 2>&1)"; then ok "$out (tools/hol_box_check.py)"
else bad "the questions between cores that the theorem is about" "$out"; fi
if out="$($PY -I "$ROOT/tools/hol_home_check.py" "$ROOT" --check 2>&1)"; then ok "$out, and no program starts before it passes (tools/hol_home_check.py)"
else bad "HOL terms of the check of the kernel's own map" "$out"; fi
# The key-theorem manifest (RFC D4): the pinned closures are in generated form and the readers'
# page is what they give. fn_correct's tests and the replay compare them with the theorems.
if $PY "$ROOT/tools/hol_key_theorems.py" "$ROOT" --check >"$tmp/keythm.out" 2>&1; then
  ok "the key-theorem manifest (docs/architecture/KEY-THEOREMS.md) matches the pinned closures (lib/hol/key_theorems.cap)"
else bad "HOL key theorems" "$(head -3 "$tmp/keythm.out")"; fi

fi  # shard hol
if in_shard hol2; then  # shard hol2
section "HOL proof libraries (the other half) and independent replay"
[[ "$SHARD" == all ]] || hol_part 0 | hol_run
hol_report 0
# Independent replay: in a copy of lib/hol with proof logging on, proofs are written out
# (lib/hol/serialise.cap) and re-derived by a checker that shares no code with the kernel
# (lib/hol/replay.cap), which must also reject a tampered step and a wrong statement.
rm -rf "$tmp/hollog"; cp -r "$ROOT/lib/hol" "$tmp/hollog"
sed -i.bak 's/^const bool K_LOG = false;/const bool K_LOG = true;/' "$tmp/hollog/kernel.cap"
if ! grep -q '^const bool K_LOG = true;' "$tmp/hollog/kernel.cap"; then
  bad "HOL replay" "could not switch proof logging on in the copy"
elif out="$("$ROOT/bin/capstan" test "$tmp/hollog/replay_tests.cap" 2>&1)" && grep -q ', 0 failed' <<<"$out"; then
  ok "independent replay: logged proofs re-derived by a separate checker, tampered proofs rejected: $(tail -1 <<<"$out")"
else bad "HOL replay" "$(grep -E 'FAIL|error' <<<"$out" | head -5)"; fi
# Names in the proof format: the serialiser must refuse a name the checker would not read back as
# itself (empty, or with a space, a control byte or DEL), and still write ordinary names.
if grep -q '^const bool K_LOG = true;' "$tmp/hollog/kernel.cap"; then
  if out="$("$ROOT/bin/capstan" test "$tmp/hollog/replay_names_tests.cap" 2>&1)" && grep -q ', 0 failed' <<<"$out"; then
    ok "proof format names: a name the checker would read back differently is refused by the serialiser, ordinary names replay: $(tail -1 <<<"$out")"
  else bad "HOL replay (names in the proof format)" "$(grep -E 'FAIL|error' <<<"$out" | head -5)"; fi
fi
# The statement the checker derived is the kernel's theorem: written out by the checker from its own
# nodes and by lib/hol/thm_stmt.cap from the kernel's read-only views, not through the serialiser,
# and compared byte for byte. A proof file that states another derivable theorem must be caught.
if grep -q '^const bool K_LOG = true;' "$tmp/hollog/kernel.cap"; then
  if out="$("$ROOT/bin/capstan" test "$tmp/hollog/replay_bind_tests.cap" 2>&1)" && grep -q ', 0 failed' <<<"$out"; then
    ok "replayed statements are the kernel's: compared without the serialiser, and a file stating another derivable theorem is caught: $(tail -1 <<<"$out")"
  else bad "HOL replay (the statement is the kernel's)" "$(grep -E 'FAIL|error' <<<"$out" | head -5)"; fi
fi
if grep -q '^const bool K_LOG = true;' "$tmp/hollog/kernel.cap"; then
  if out="$("$ROOT/bin/capstan" test "$tmp/hollog/replay_sval_tests.cap" 2>&1)" && grep -q ', 0 failed' <<<"$out"; then
    ok "independent replay: checked subtraction stated with true integers (and through it checked addition) re-derived by the separate checker"
  else bad "HOL replay (checked arithmetic)" "$(grep -E 'FAIL|error|Killed' <<<"$out" | head -5)"; fi
fi
if grep -q '^const bool K_LOG = true;' "$tmp/hollog/kernel.cap"; then
  if out="$("$ROOT/bin/capstan" test "$tmp/hollog/replay_authority_tests.cap" 2>&1)" && grep -q ', 0 failed' <<<"$out"; then
    ok "independent replay: Schooner's authority theorems re-derived by the separate checker"
  else bad "HOL replay (Schooner's authority)" "$(grep -E 'FAIL|error|Killed' <<<"$out" | head -5)"; fi
  if out="$("$ROOT/bin/capstan" test "$tmp/hollog/replay_authority_kernel_tests.cap" 2>&1)" && grep -q ', 0 failed' <<<"$out"; then
    ok "independent replay: that the kernel's operations keep to the plan, re-derived by the separate checker"
  else bad "HOL replay (the kernel's operations)" "$(grep -E 'FAIL|error|Killed' <<<"$out" | head -5)"; fi
  if out="$("$ROOT/bin/capstan" test "$tmp/hollog/replay_plan_start_tests.cap" 2>&1)" && grep -q ', 0 failed' <<<"$out"; then
    ok "independent replay: that a system which starts is safe, whatever its plan, re-derived by the separate checker"
  else bad "HOL replay (a system that starts)" "$(grep -E 'FAIL|error|Killed' <<<"$out" | head -5)"; fi
  if out="$("$ROOT/bin/capstan" test "$tmp/hollog/replay_plan_robot_tests.cap" 2>&1)" && grep -q ', 0 failed' <<<"$out"; then
    ok "independent replay: that a robot starts with its safety parts, and that only the motor driver has the motors' registers, re-derived by the separate checker"
  else bad "HOL replay (a robot's parts)" "$(grep -E 'FAIL|error|Killed' <<<"$out" | head -5)"; fi
  if out="$("$ROOT/bin/capstan" test "$tmp/hollog/replay_plan_windows_tests.cap" 2>&1)" && grep -q ', 0 failed' <<<"$out"; then
    ok "independent replay: that only an app sends on the door for windows, with its own badge, and only the desktop hears it, re-derived by the separate checker"
  else bad "HOL replay (the door for windows)" "$(grep -E 'FAIL|error|Killed' <<<"$out" | head -5)"; fi
  if out="$("$ROOT/bin/capstan" test "$tmp/hollog/replay_plan_network_tests.cap" 2>&1)" && grep -q ', 0 failed' <<<"$out"; then
    ok "independent replay: that only the network program can ask the network card's program, which can only answer, re-derived by the separate checker"
  else bad "HOL replay (the network card)" "$(grep -E 'FAIL|error|Killed' <<<"$out" | head -5)"; fi
  if out="$("$ROOT/bin/capstan" test "$tmp/hollog/replay_motion_gate_tests.cap" 2>&1)" && grep -q ', 0 failed' <<<"$out"; then
    ok "independent replay: that a stopped robot has no power or is lowered gently, re-derived by the separate checker"
  else bad "HOL replay (the motion gate)" "$(grep -E 'FAIL|error|Killed' <<<"$out" | head -5)"; fi
  if out="$("$ROOT/bin/capstan" test "$tmp/hollog/replay_mine_clearance_tests.cap" 2>&1)" && grep -q ', 0 failed' <<<"$out"; then
    ok "independent replay: that no order brings a robot back to a find, re-derived by the separate checker"
  else bad "HOL replay (Mine Clearance)" "$(grep -E 'FAIL|error|Killed' <<<"$out" | head -5)"; fi
  if out="$("$ROOT/bin/capstan" test "$tmp/hollog/replay_storage_tests.cap" 2>&1)" && grep -q ', 0 failed' <<<"$out"; then
    ok "independent replay: that no two areas of the storage ever meet, re-derived by the separate checker"
  else bad "HOL replay (storage)" "$(grep -E 'FAIL|error|Killed' <<<"$out" | head -5)"; fi
  if out="$("$ROOT/bin/capstan" test "$tmp/hollog/replay_power_cut_tests.cap" 2>&1)" && grep -q ', 0 failed' <<<"$out"; then
    ok "independent replay: that a power cut never spoils a save, re-derived by the separate checker"
  else bad "HOL replay (a power cut)" "$(grep -E 'FAIL|error|Killed' <<<"$out" | head -5)"; fi
  if out="$("$ROOT/bin/capstan" test "$tmp/hollog/replay_front_time_tests.cap" 2>&1)" && grep -q ', 0 failed' <<<"$out"; then
    ok "independent replay: that every program keeps its own time, whoever is in front, re-derived by the separate checker"
  else bad "HOL replay (the program in front)" "$(grep -E 'FAIL|error|Killed' <<<"$out" | head -5)"; fi
  if out="$("$ROOT/bin/capstan" test "$tmp/hollog/replay_across_tests.cap" 2>&1)" && grep -q ', 0 failed' <<<"$out"; then
    ok "independent replay: that a question between processor cores arrives once and whole, re-derived by the separate checker"
  else bad "HOL replay (questions between cores)" "$(grep -E 'FAIL|error|Killed' <<<"$out" | head -5)"; fi
  if out="$("$ROOT/bin/capstan" test "$tmp/hollog/replay_space_tests.cap" 2>&1)" && grep -q ', 0 failed' <<<"$out"; then
    ok "independent replay: that memory maps give each program its own parts and nobody a table, re-derived by the separate checker"
  else bad "HOL replay (memory maps)" "$(grep -E 'FAIL|error|Killed' <<<"$out" | head -5)"; fi
  if out="$("$ROOT/bin/capstan" test "$tmp/hollog/replay_space_apart_tests.cap" 2>&1)" && grep -q ', 0 failed' <<<"$out"; then
    ok "independent replay: that memory maps keep two programs apart, and that nothing that can be written can be run, re-derived by the separate checker"
  else bad "HOL replay (memory maps of two programs)" "$(grep -E 'FAIL|error|Killed' <<<"$out" | head -5)"; fi
  if out="$("$ROOT/bin/capstan" test "$tmp/hollog/replay_cores_tests.cap" 2>&1)" && grep -q ', 0 failed' <<<"$out"; then
    ok "independent replay: that the programs of two processor cores share no memory but a window that is only looked at, re-derived by the separate checker"
  else bad "HOL replay (programs on two cores)" "$(grep -E 'FAIL|error|Killed' <<<"$out" | head -5)"; fi
  if out="$("$ROOT/bin/capstan" test "$tmp/hollog/replay_home_tests.cap" 2>&1)" && grep -q ', 0 failed' <<<"$out"; then
    ok "independent replay: that the kernel cannot write what it can run, re-derived by the separate checker"
  else bad "HOL replay (the kernel's own memory map)" "$(grep -E 'FAIL|error|Killed' <<<"$out" | head -5)"; fi
fi
# Forged proofs, written by hand and given to the checker alone (no kernel, no logging): a term with
# a loose bound variable used as a term (a 40-line file proved |- q before this was refused), a
# bound variable of another type than its binder's, two defined types whose names and arguments
# spelt one lookup key, numbers with leading zeros, empty lines, and a refusal line with control
# bytes. Each has a control that differs in the one thing at fault and is accepted.
if out="$("$ROOT/bin/capstan" test "$ROOT/lib/hol/replay_forge_tests.cap" 2>&1)" && grep -q ', 0 failed' <<<"$out"; then
  ok "independent replay: forged proofs are rejected (terms must be closed, bound variables have their binder's type, different types are different nodes): $(tail -1 <<<"$out")"
else bad "HOL replay (forged proofs)" "$(grep -E 'FAIL|error' <<<"$out" | head -5)"; fi
# What the checker holds can be changed only by the checker: code outside lib/hol/replay.cap cannot
# read, build or change a theorem, an entry or a node in it, nor call its rules, and code outside
# lib/hol/checkpoint.cap cannot replace a Checkpoint's checker. (Dropping the hypothesis of a
# checked `p |- p` this way gave `|- p` to every later proof that cited it.)
mkdir -p "$tmp/holrp"; cp "$ROOT/lib/hol/"*.cap "$tmp/holrp/"
rp_pre='import "replay.cap";\nint main() {\n    Replay st = replay_new();\n    List<string> g = new List<string>();\n    g.push("T 1 B bool"); g.push("M 1 v p 1"); g.push("S 1 6 0 0 1"); g.push("F 1"); g.push("C 1"); g.push("H 1");\n    println(replay_cert(st, g, "assume_p"));\n'
printf "$rp_pre"'    st.cert_thms[0].hyps = new List<int>();\n    return 0;\n}\n' > "$tmp/holrp/forge_rp_hyps.cap"
printf "$rp_pre"'    st.certs.set("q", 0);\n    return 0;\n}\n' > "$tmp/holrp/forge_rp_certs.cap"
printf "$rp_pre"'    RThm t = new RThm{hyps: new List<int>(), concl: 1};\n    return 0;\n}\n' > "$tmp/holrp/forge_rp_new.cap"
printf "$rp_pre"'    st.tmn[1].lz = 0;\n    return 0;\n}\n' > "$tmp/holrp/forge_rp_node.cap"
printf "$rp_pre"'    st.defs.clear();\n    return 0;\n}\n' > "$tmp/holrp/forge_rp_defs.cap"
printf "$rp_pre"'    if (let t = step(st, 15, none, none, new List<string>())) { println("a step"); }\n    return 0;\n}\n' > "$tmp/holrp/forge_rp_step.cap"
printf "$rp_pre"'    println(int_to_str(bound(st, 0, 1)));\n    return 0;\n}\n' > "$tmp/holrp/forge_rp_bound.cap"
printf "$rp_pre"'    println(int_to_str(mk_tm(st, 0, "q", 1, 0, 0, 0, 0, 0)));\n    return 0;\n}\n' > "$tmp/holrp/forge_rp_mk_tm.cap"
printf 'import "checkpoint.cap";\nint main() {\n    Checkpoint c = checkpoint_new();\n    c.rp = replay_new();\n    return 0;\n}\n' > "$tmp/holrp/forge_cp_rp.cap"
printf 'import "checkpoint.cap";\nint main() {\n    Checkpoint c = checkpoint_new();\n    c.failures.clear();\n    return 0;\n}\n' > "$tmp/holrp/forge_cp_failures.cap"
rpfail=0
for f in forge_rp_hyps forge_rp_certs forge_rp_new forge_rp_node forge_rp_defs forge_rp_step forge_rp_bound forge_rp_mk_tm forge_cp_rp forge_cp_failures; do
  if "$C" check "$tmp/holrp/$f.cap" >"$tmp/holrp/$f.out" 2>&1 || ! grep -q 'CAP-PRIVATE' "$tmp/holrp/$f.out"; then bad "HOL replay" "$f was not refused with CAP-PRIVATE"; rpfail=1; fi
done
# The checker's interface is its replay_ functions and nothing else (as the kernel's is hol_ and raw_).
rpopen="$(grep -E '^export [A-Za-z][A-Za-z<>?]* [a-z_0-9]+\(' "$ROOT/lib/hol/replay.cap" | grep -vE '^export [A-Za-z][A-Za-z<>?]* replay_[a-z_0-9]*\(' || true)"
if [[ -n "$rpopen" ]]; then bad "HOL replay" "internal functions callable from other files: $(sed -E 's/\(.*//; s/.* //' <<<"$rpopen" | tr '\n' ' ')"; rpfail=1; fi
if grep -E '^export struct ' "$ROOT/lib/hol/replay.cap" "$ROOT/lib/hol/checkpoint.cap" >/dev/null; then bad "HOL replay" "a struct of the checker or of checkpoint.cap is not opaque"; rpfail=1; fi
(( rpfail )) || ok "what the checker holds cannot be changed from another file: reaching into a checker, a theorem, a node, an entry or a Checkpoint, building a theorem, or calling a rule or a node constructor is refused (CAP-PRIVATE), and only replay_ functions leave the checker"
# The end-to-end slice (theorems 1 to 6), replayed library by library within its budget (RFC D5):
# every theorem the theories keep is re-derived by the separate checker and sealed before the next
# library's proofs begin. Long, so in the full run (nightly and for releases).
if (( FULL )) && grep -q '^const bool K_LOG = true;' "$tmp/hollog/kernel.cap"; then
  if out="$($PY "$ROOT/tests/hol_replay_budget.py" "$ROOT/bin/capstan" "$tmp/hollog/replay_slice_tests.cap" 6 40 2>&1)"; then
    ok "independent replay of theorems 1 to 6, library by library: $(head -1 <<<"$out"); $(grep '^replay theorem 6' <<<"$out" | sed 's/^replay theorem 6: //')"
  else bad "HOL replay (the end-to-end slice)" "$(head -6 <<<"$out")"; fi
  # The correspondence between cap_sem and CCAM v0.1 (RFC D3) replays the same way, in its own
  # process: about 5 minutes with a 3 GB peak when it was added.
  if out="$($PY "$ROOT/tests/hol_replay_budget.py" "$ROOT/bin/capstan" "$tmp/hollog/replay_ccam_tests.cap" 4 15 2>&1)"; then
    ok "independent replay of the CCAM v0.1 correspondence (integer expressions), library by library: $(head -1 <<<"$out"); $(grep '^replay the lowering' <<<"$out" | sed 's/^replay the lowering and its simulation theorem: //')"
  else bad "HOL replay (the CCAM v0.1 correspondence)" "$(head -6 <<<"$out")"; fi
fi

fi  # shard hol2
if in_shard native2; then  # shard native2
section "native backend: x86-64 executables with no C compiler, differential against the C backend"
# compiler/native.cap. Each program is built by both backends; standard output,
# standard error and status must be identical. Programs using what the native
# backend does not support yet are refused with a diagnostic (counted, never guessed).
if [[ "$(uname -s)" == Linux && "$(uname -m)" == x86_64 ]]; then
  NRT="$ROOT/lib/native/rt.cap"
  STYLED_NATIVE=$(cd "$ROOT" && grep -L '^// fmt: off' compiler/*.cap tools/*.cap lib/*.cap lib/shroud/*.cap examples/*.cap 2>/dev/null)
  native_pair() {   # native_pair name file.cap... : builds $tmp/name.c and $tmp/name.n
    local name="$1"; shift
    # NPC: the compiler (cfor: the test compiler for a file with a test option), else production.
    "${NPC:-$C}" build -o "$tmp/$name.gen.c" "$@" >/dev/null 2>&1 && "$CC" $CFLAGS "$tmp/$name.gen.c" -o "$tmp/$name.c" 2>/dev/null &&
      "${NPC:-$C}" native -o "$tmp/$name.n" --rt "$NRT" "$@" >"$tmp/$name.nerr" 2>&1 && chmod +x "$tmp/$name.n"
  }
  native_same() {   # native_same name [env...] -- args... : run both, compare all three channels
    local name="$1"; shift; local envs=(); while [[ $# -gt 0 && "$1" != "--" ]]; do envs+=("$1"); shift; done; [[ $# -gt 0 ]] && shift
    (cd "$tmp" && env ${envs[@]+"${envs[@]}"} timeout 60 "${LAUNCH[@]}" "./$name.c" "$@" >"$name.co" 2>"$name.ce" </dev/null; echo "status $?" >>"$name.ce")
    (cd "$tmp" && env ${envs[@]+"${envs[@]}"} timeout 60 "${LAUNCH[@]}" "./$name.n" "$@" >"$name.no" 2>"$name.ne" </dev/null; echo "status $?" >>"$name.ne")
    cmp -s "$tmp/$name.co" "$tmp/$name.no" && cmp -s "$tmp/$name.ce" "$tmp/$name.ne"
  }
  nall=0; nnat=0; nfail=0; nrefused=0
  for f in "$ROOT"/tests/accept/*.cap "$ROOT"/tests/runtime/*.cap "$ROOT"/tests/gc/*.cap "$ROOT"/examples/*.cap; do
    "$(cfor "$f")" check $(tflags "$f") "$f" >/dev/null 2>&1 || continue
    nall=$((nall+1))
    if ! NPC="$(cfor "$f")" native_pair conf $(tflags "$f") "$f"; then
      if grep -q "the native backend does not support" "$tmp/conf.nerr"; then nrefused=$((nrefused+1)); continue; fi
      bad "native ${f#$ROOT/}" "build failed: $(head -2 "$tmp/conf.nerr")"; nfail=1; continue
    fi
    nnat=$((nnat+1))
    envs="$(sed -n 's|^// env: ||p' "$f" | head -1)"
    native_same conf $envs -- || { bad "native ${f#$ROOT/}" "differs from the C build"; nfail=1; }
  done
  (( nfail )) || ok "$nnat of $nall conformance programs and examples compile natively and behave identically ($nrefused refused with a diagnostic)"
  (( nrefused == 0 )) || bad "N6" "$nrefused conformance programs are still refused natively"
  if native_pair feat "$ROOT/tests/native/features.cap" && native_same feat --; then ok "language features identical"; else bad "native features" "differs"; fi
  if native_pair maps "$ROOT/tests/native/maps.cap" && native_same maps --; then ok "maps, list insert/remove/sort/clear and write_file identical"; else bad "native maps" "differs"; fi
  cfail=0
  if native_pair chk "$ROOT/tests/native/checks.cap"; then
    for i in $(seq 0 18); do native_same chk -- "$i" || { bad "native check $i" "message, CWE or status differs"; cfail=1; }; done
  else bad "native checks" "build failed"; cfail=1; fi
  (( cfail )) || ok "all 18 run-time checks stop with the C backend's message, CWE and status"
  # The status a program reports (decision 3 of 14 December 2026): the native build agrees with
  # the C build (output, message and status) for 0, 255, 256, -1, 2^32 and INT_MAX, from exit()
  # and from main's result; the runtime section checks the C build's statuses themselves.
  xfail=0
  if native_pair xst "$ROOT/tests/native/exit_status.cap"; then
    for m in exit return; do for v in 0 255 256 -1 4294967296 9223372036854775807; do
      native_same xst -- "$m" "$v" || { bad "native exit status: $m $v" "message, CWE or status differs from the C build"; xfail=1; }
    done; done
  else bad "native exit status" "build failed: $(head -2 "$tmp/xst.nerr" 2>/dev/null)"; xfail=1; fi
  (( xfail )) || ok "exit status: exit() and main's result stop with CWE-681 outside 0..255, as in the C build"
  if out="$($PY "$ROOT/tests/unit/native_path_names.py" "$ROOT" 2>&1)"; then ok "$out"; else bad "native executables independent of the checkout location (#877)" "$out"; fi
  if "$C" native -o "$tmp/unsup" --rt "$NRT" "$ROOT/tests/native/unsupported.cap" >"$tmp/unsup.err" 2>&1 || [[ -e "$tmp/unsup" ]] || ! grep -q "internal to the native runtime" "$tmp/unsup.err"; then
    bad "native refusal" "a program calling the runtime's raw memory access was not refused"
  else ok "programs cannot call the native runtime's internal functions (CWE-284): refused, no executable"; fi
  # Frame bound (CWE-121): the prologue checks only a frame's top against the stack limit, so a
  # frame must fit in the margin below it. 8192 words exactly is accepted and runs; one more is refused.
  nx_frame() {   # nx_frame n file : a function with n + 1 slots and one temporary
    { echo "int f() {"; echo "    int v0 = 0;"; for i in $(seq 1 "$1"); do echo "    int _v$i = $i;"; done
      echo "    return v0 + 7;"; echo "}"; echo "void main() { println(int_to_str(f())); }"; } >"$2"
  }
  nx_frame 8190 "$tmp/frame_ok.cap"; nx_frame 8191 "$tmp/frame_big.cap"
  rm -f "$tmp/frame_big"
  if "$C" native -o "$tmp/frame_ok" --rt "$NRT" "$tmp/frame_ok.cap" >"$tmp/frame_ok.err" 2>&1 && chmod +x "$tmp/frame_ok" &&
     [[ "$("$tmp/frame_ok")" == 7 ]] &&
     ! "$C" native -o "$tmp/frame_big" --rt "$NRT" "$tmp/frame_big.cap" >"$tmp/frame_big.err" 2>&1 && [[ ! -e "$tmp/frame_big" ]] &&
     grep -q 'error\[CWE-121\]: this function needs 8193 words' "$tmp/frame_big.err"; then
    ok "a frame of 8192 words runs natively; 8193 is refused at compile time (CWE-121), no executable"
  else bad "native frame bound" "$(head -2 "$tmp/frame_big.err")"; fi
  # Secrets and the crypto builtins: hashes identical, records made by either build verify
  # in the other, and both agree on malformed records.
  if native_pair cry "$ROOT/lib/std/text.cap" "$ROOT/tests/native/crypto.cap"; then
    (head -c 2000 /dev/urandom; cat "$ROOT/compiler/lexer.cap") >"$tmp/cry.in"
    cfail=0
    native_same cry -- hash "$tmp/cry.in" || { bad "native hash" "differs from the C build"; cfail=1; }
    native_same cry -- records || { bad "native password records" "parsing differs from the C build"; cfail=1; }
    nrec="$("$tmp/cry.n" make "correct horse")"; crec="$("$tmp/cry.c" make "correct horse")"
    [[ "$("$tmp/cry.c" verify "correct horse" "$nrec")" == "true false" && "$("$tmp/cry.c" verify "Correct horse" "$nrec")" == "false false" ]] || { bad "native hash_password" "C build does not verify the native record"; cfail=1; }
    [[ "$("$tmp/cry.n" verify "correct horse" "$crec")" == "true false" ]] || { bad "native verify_password" "native build does not verify the C record"; cfail=1; }
    (( cfail )) || ok "crypto: hashes identical; password records made by each build verify in the other; malformed records agree"
  else bad "native crypto" "build failed"; fi
  # Milestone N1: the compiler's own lexer, compiled natively, on every source file.
  if native_pair lex "$ROOT/tests/native/lexdump.cap" "$ROOT/compiler/ast.cap" "$ROOT/compiler/lexer.cap"; then
    lfail=0; lfiles=0
    mapfile -t CAPS < <(cd "$ROOT" && git ls-files '*.cap' 2>/dev/null || find . -name '*.cap' | sed 's|^\./||' | sort)
    for ((b = 0; b < ${#CAPS[@]}; b += 40)); do
      batch=("${CAPS[@]:b:40}"); lfiles=$((lfiles + ${#batch[@]}))
      (cd "$ROOT" && native_same lex -- "${batch[@]/#/$ROOT/}") || { bad "native lexer" "differs on files $b.."; lfail=1; break; }
    done
    (( lfail )) || ok "N1: compiler/lexer.cap compiled natively lexes all $lfiles repository sources exactly as the C build"
    if (( FULL )); then
      mkdir -p "$tmp/lexfuzz"
      if $PY - "$tmp/lexfuzz" "${FUZZ_SEED:-$RANDOM}" "$ROOT"/compiler/*.cap "$ROOT"/lib/shroud/*.cap <<'PYEOF'
import random, sys
out, seed, files = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
r = random.Random(seed); n = 0
for p in files[:40]:
    b = open(p, "rb").read()[:20000]
    for _ in range(4):
        c = bytearray(b)
        for _ in range(r.randrange(1, 40)):
            at = r.randrange(max(1, len(c))); op = r.randrange(4)
            if op == 0 and c: del c[min(at, len(c) - 1)]
            elif op == 1: c.insert(at, r.choice(b'"\'\\{}$/*\n\t#@`\x00\x1b\xc3\xe2\x80\xae\xff'))
            elif op == 2 and c: c[min(at, len(c) - 1)] = r.randrange(256)
            else: c[at:at] = b'"${' if r.random() < .5 else b"'\\u"
        open(f"{out}/f{n:04d}.cap", "wb").write(c); n += 1
PYEOF
      then
        ffail=0; mapfile -t FZ < <(ls "$tmp"/lexfuzz/*.cap)
        for ((b = 0; b < ${#FZ[@]}; b += 30)); do native_same lex -- "${FZ[@]:b:30}" || { bad "native lexer fuzz" "differs (seed ${FUZZ_SEED:-random})"; ffail=1; break; }; done
        (( ffail )) || ok "N1: ${#FZ[@]} corrupted sources give identical tokens and diagnostics"
      else bad "native lexer fuzz" "could not generate inputs"; fi
    fi
  else bad "native lexer" "build failed: $(head -3 "$tmp/lex.nerr")"; fi
  # Standard input and files: the io conformance programs against their expected output.
  iofail=0
  for f in "$ROOT"/tests/io/*.cap; do
    d1="$(mktemp -d)"
    if "$(cfor "$f")" native -o "$tmp/io.n" --rt "$NRT" $(tflags "$f") "$f" >/dev/null 2>&1 && chmod +x "$tmp/io.n" && "${LAUNCH[@]}" "$tmp/io.n" "$d1" <"${f%.cap}.in" >"$tmp/io.nout" 2>&1 && cmp -s "${f%.cap}.out" "$tmp/io.nout"; then :; else bad "native io/$(basename "$f")" "differs from the expected output"; iofail=1; fi
    rm -rf "$d1"
  done
  (( iofail )) || ok "standard input, read_line, read_bytes and files: the io programs give their expected output"
  # The tools, compiled natively, against their own test drivers.
  if "$C" native -o "$tmp/lsp.n" --rt "$NRT" "$ROOT"/compiler/{ast,lexer,parser,checker,ranges,codegen,seachest_embed}.cap "$ROOT/lib/seachest/sha256.cap" "$ROOT/compiler/seachest_pin.cap" "$ROOT/compiler/privileged_pin.cap" "$ROOT/build/privileged_table.cap" "$ROOT/compiler/authority_production.cap" "$ROOT/tools/lsp.cap" >"$tmp/lspn.err" 2>&1 && chmod +x "$tmp/lsp.n" &&
     out="$($PY "$ROOT/tests/lsp/sessions.py" "$tmp/lsp.n" 2>&1)" && out2="$($PY "$ROOT/tests/lsp/fuzz.py" "$tmp/lsp.n" 40 "${FUZZ_SEED:-$RANDOM}" 2>&1)"; then
    ok "native language server: $out; fuzzed sessions clean"
  else bad "native language server" "${out:-} ${out2:-} $(head -2 "$tmp/lspn.err")"; fi
  if "$C" native -o "$tmp/fmt.n" --rt "$NRT" "$ROOT/tools/fmt.cap" >/dev/null 2>&1 && chmod +x "$tmp/fmt.n" &&
     launch_wrap "$tmp/fmt.n" && out="$(cd "$ROOT" && $PY tests/fmt/perturb.py "$tmp/fmt.n" 2 "${FUZZ_SEED:-$RANDOM}" $STYLED_NATIVE 2>&1)"; then
    ok "native formatter: $out"
  else bad "native formatter" "${out:-build failed}"; fi
  # Milestone N5: the precise collector. Collecting at every allocation, every program
  # must still behave exactly as its C build: a missing root would free a live object.
  # CAPSTAN_GC_VERIFY quarantines every freed block (never reused, filled with a
  # pattern), so a missed root also stops the program with a CWE-416 check when a later
  # collection reaches the block, or shows as the pattern in its output.
  sfail=0; sn=0
  for f in "$ROOT"/tests/accept/*.cap "$ROOT"/tests/runtime/*.cap "$ROOT"/tests/gc/integrity.cap "$ROOT"/examples/*.cap \
           "$ROOT"/tests/native/features.cap; do
    grep -qE '^// env: .*CAPSTAN_(GC_STRESS|MAX_HEAP)' "$f" && continue
    NPC="$(cfor "$f")" native_pair gcs $(tflags "$f") "$f" 2>/dev/null || continue
    sn=$((sn+1))
    native_same gcs CAPSTAN_GC_STRESS=1 CAPSTAN_GC_VERIFY=1 -- || { bad "N5 ${f#$ROOT/}" "differs when collecting at every allocation with freed blocks quarantined"; sfail=1; }
  done
  (( sfail )) || ok "N5: $sn programs collect at every allocation with every freed block quarantined (CAPSTAN_GC_STRESS=1 CAPSTAN_GC_VERIFY=1) and behave exactly as their C builds"
  # Fault injection: with the call records or the frame descriptors removed from a real
  # executable, the verification mode must detect the lost roots.
  vfail=0
  if "$C" native -o "$tmp/vf.n" --map "$tmp/vf.sym" --rt "$NRT" "$ROOT/tests/native/features.cap" >/dev/null 2>&1 && chmod +x "$tmp/vf.n" &&
     (cd "$tmp" && CAPSTAN_GC_STRESS=1 CAPSTAN_GC_VERIFY=1 ./vf.n >vf.out 2>&1; echo "status $?" >>vf.out); then
    for how in records frames; do
      if $PY "$ROOT/tests/native/strip_roots.py" "$tmp/vf.n" "$tmp/vf.$how" "$how" "$tmp/vf.sym" >/dev/null && chmod +x "$tmp/vf.$how"; then
        (cd "$tmp" && CAPSTAN_GC_STRESS=1 CAPSTAN_GC_VERIFY=1 timeout 60 "./vf.$how" >"vf.$how.out" 2>&1; echo "status $?" >>"vf.$how.out")
        if cmp -s "$tmp/vf.out" "$tmp/vf.$how.out"; then bad "N5 verify" "lost roots ($how removed) went undetected"; vfail=1; fi
      else bad "N5 verify" "could not remove the $how"; vfail=1; fi
    done
    grep -q "collector freed a reachable object" "$tmp/vf.records.out" ||
      { bad "N5 verify" "removed call records were not reported as a freed reachable object"; vfail=1; }
  else bad "N5 verify" "features.cap failed under CAPSTAN_GC_VERIFY"; vfail=1; fi
  (( vfail )) || ok "N5: executables with their call records or frame descriptors removed are detected by CAPSTAN_GC_VERIFY"
  if native_pair churn "$ROOT/tests/gc/churn.cap" && (cd "$tmp" && CAPSTAN_MAX_HEAP=16M ./churn.n >churn.out 2>&1) && grep -q '^checksum ' "$tmp/churn.out"; then
    ok "N5: about 1 GB of garbage collected within a 16 MiB heap (tests/gc/churn.cap)"
  else bad "N5 churn" "garbage not reclaimed within 16 MiB: $(head -2 "$tmp/churn.out" 2>/dev/null)"; fi
  # Near a heap limit the collector keeps the top of the heap free: a 6 MiB block allocated late,
  # with 10 MiB live in small blocks up to the top, still fits within 28 MiB.
  if native_pair headroom "$ROOT/tests/native/heap_headroom.cap" && (cd "$tmp" && CAPSTAN_MAX_HEAP=28M ./headroom.n >headroom.out 2>&1) &&
     grep -q ' big 6291456$' "$tmp/headroom.out" && (cd "$tmp" && ./headroom.c) | cmp -s - "$tmp/headroom.out"; then
    ok "N5: a 6 MiB block fits late in a run with 10 MiB live, within a 28 MiB heap (tests/native/heap_headroom.cap)"
  else bad "N5 headroom" "a late large block did not fit within 28 MiB: $(head -2 "$tmp/headroom.out" 2>/dev/null)"; fi
  # CAPSTAN_GC_STATS at exit when the heap has grown to its limit: the statistics line is
  # still written and the status is the program's own (it was "out of memory", status 102).
  # The heap reported is never above the peak, and the peak never above the limit.
  if native_pair statlim "$ROOT/tests/native/stats_at_limit.cap"; then
    slfail=""
    for lim in 2M 3M; do
      (cd "$tmp" && CAPSTAN_GC_STATS=1 CAPSTAN_MAX_HEAP=$lim ./statlim.n >statlim.out 2>statlim.err); slcode=$?
      slheap="$(sed -n 's/^gc: collections=[0-9]* .* heap=\([0-9]*\) peak_heap=[0-9]*$/\1/p' "$tmp/statlim.err")"
      slpeak="$(sed -n 's/^gc: collections=[0-9]* .* peak_heap=\([0-9]*\)$/\1/p' "$tmp/statlim.err")"
      if [[ $slcode -ne 0 || "$(wc -l <"$tmp/statlim.err")" -ne 1 || -z "$slheap" || -z "$slpeak" ]] ||
         (( slheap > slpeak || slpeak > ${lim%M} * 1048576 )) || ! (cd "$tmp" && ./statlim.c) | cmp -s - "$tmp/statlim.out"; then
        slfail="$lim: status $slcode: $(head -2 "$tmp/statlim.err" 2>/dev/null)"; break
      fi
    done
    if [[ -z "$slfail" ]]; then ok "N5: statistics at exit with the heap at its limit, 2 MiB and 3 MiB (tests/native/stats_at_limit.cap)"
    else bad "N5 statistics at the heap limit" "$slfail"; fi
  else bad "N5 statistics at the heap limit" "tests/native/stats_at_limit.cap did not build"; fi
  # What the program printed before a stop reaches a pipe, natively too, for every way of
  # stopping (the stack limit's stop did not write it out), and all three channels agree.
  if native_pair oasn "$ROOT/tests/native/output_at_stop.cap"; then
    oasfail=""
    for m in recursion:101 bounds:101 exit:7 heap:101 none:3; do
      got="$(CAPSTAN_MAX_HEAP=4M "$tmp/oasn.n" ${m%:*} 2>/dev/null | cat; echo "/${PIPESTATUS[0]}")"
      [[ "$got" == "$(printf 'audit: about to process request 42\npartial line')/${m#*:}" ]] && native_same oasn CAPSTAN_MAX_HEAP=4M -- ${m%:*} || oasfail="$oasfail ${m%:*}"
    done
    if [[ -z "$oasfail" ]]; then ok "native: output printed before a stop is written out (stack overflow, bounds check, exit(), heap limit, return), as the C build's"
    else bad "native output before a stop" "lost, or differs from the C build, for:$oasfail"; fi
  else bad "native output before a stop" "tests/native/output_at_stop.cap did not build"; fi
  # The heap limit and the address space: the same message and status from both runtimes.
  # A limit of one byte still runs a program that allocates nothing (the runtime's own
  # buffers are not the program's heap: every limit below 132 KiB failed at start-up), and
  # exceeding any limit is CWE-400. Running out of address space (ulimit -v) before the
  # limit is reached is "out of memory", status 102, never the limit's message, including
  # when start-up could only reserve part of the limit.
  if native_pair hlim "$ROOT/tests/native/heap_limits.cap" && native_pair hidle "$ROOT/tests/native/heap_limits_idle.cap"; then
    hlfail=""
    hl_run() {   # hl_run exe address-space-KiB-or-0 limit-or-- : "status|stderr|stdout"
      local exe="$1" as="$2" lim="$3"
      ( [[ "$as" == 0 ]] || ulimit -v "$as"; [[ "$lim" == - ]] || export CAPSTAN_MAX_HEAP="$lim"
        out="$(cd "$tmp" && timeout 120 "./$exe" 2>"$tmp/$exe.hle")"; echo "$?|$(cat "$tmp/$exe.hle")|$out" )
    }
    hl_case() {  # hl_case program want-status want-stderr-fragment address-space limit
      local c n; c="$(hl_run $1.c $4 $5)"; n="$(hl_run $1.n $4 $5)"
      [[ "$c" == "$n" && "$c" == "$2|"*"$3"*"|start" ]] || hlfail="$hlfail [$1 $4 $5: C '${c:0:70}' native '${n:0:70}']"
    }
    for lim in 1 4K 100K 131K 140K 4M; do
      hl_case hidle 0 "" 0 $lim
      hl_case hlim 101 "memory limit exceeded (raise it with CAPSTAN_MAX_HEAP) [CWE-400 prevented]" 0 $lim
    done
    hl_case hidle 0 "" 20000 -
    hl_case hidle 0 "" 2000000 -
    hl_case hlim 102 "capstan: out of memory" 20000 -
    hl_case hlim 102 "capstan: out of memory" 100000 -
    hl_case hlim 102 "capstan: out of memory" 20000 32M
    hl_case hlim 101 "[CWE-400 prevented]" 300000 32M
    if [[ -z "$hlfail" ]]; then ok "heap limit and address space: C and native give the same message and status (limits from 1 byte; out of address space is status 102, never CWE-400)"
    else bad "heap limit and address space" "$hlfail"; fi
  else bad "heap limit and address space" "tests/native/heap_limits.cap did not build"; fi
  # escape_log, escape_html and read_line build their result from slices of the input, not
  # from one string a byte: the native runtime against the C runtime on adversarial input,
  # and a megabyte of control bytes within a 32 MiB heap.
  if native_pair escag "$ROOT/tests/native/escapes_agree.cap"; then
    if out="$($PY "$ROOT/tests/native/escapes_agree.py" "$tmp/escag.c" "$tmp/escag.n" "$tmp/escag-work" 2>&1)"; then ok "$out"; else bad "native escapes and read_line" "$out"; fi
  else bad "native escapes and read_line" "tests/native/escapes_agree.cap did not build: $(head -2 "$tmp/escag.nerr")"; fi
  # Map.remove takes constant time: emptying a 200,000-key map twice, key by key, finishes
  # in seconds on both backends (each removal was linear in the map's size, CWE-407: hours).
  if native_pair mapall "$ROOT/tests/native/map_remove_all.cap"; then
    mrc="$(cd "$tmp" && timeout 60 ./mapall.c 2>&1; echo "status $?")"; mrn="$(cd "$tmp" && timeout 120 ./mapall.n 2>&1; echo "status $?")"
    if [[ "$mrc" == "$mrn" && "$mrc" == 200000\ 0$'\n'400000\ *\ 0$'\n'status\ 0 ]]; then
      ok "Map.remove: 400,000 removals from a 200,000-key map within the time limit, C and native agree (tests/native/map_remove_all.cap)"
    else bad "Map.remove scaling" "C: $(tr '\n' ' ' <<<"$mrc") native: $(tr '\n' ' ' <<<"$mrn")"; fi
  else bad "Map.remove scaling" "tests/native/map_remove_all.cap did not build"; fi
  # Map.remove in a map that was once large: 400,000 set-and-remove pairs in a map emptied
  # of 200,000 keys finish in seconds on both backends (each pair was linear in the map's
  # peak size, CWE-407: minutes), and the keys keep their insertion order as the index
  # shrinks and grows again.
  if native_pair mappeak "$ROOT/tests/native/map_remove_after_peak.cap"; then
    mpc="$(cd "$tmp" && timeout 30 ./mappeak.c 2>&1; echo "status $?")"; mpn="$(cd "$tmp" && timeout 60 ./mappeak.n 2>&1; echo "status $?")"
    if [[ "$mpc" == "$mpn" && "$mpc" == "$(cat "$ROOT/tests/native/map_remove_after_peak.out")"$'\n'"status 0" ]]; then
      ok "Map.remove: 400,000 set-and-remove pairs in a map emptied of 200,000 keys within the time limit, C and native agree (tests/native/map_remove_after_peak.cap)"
    else bad "Map.remove after a peak" "C: $(tr '\n' ' ' <<<"$mpc" | cut -c1-300) native: $(tr '\n' ' ' <<<"$mpn" | cut -c1-300)"; fi
  else bad "Map.remove after a peak" "tests/native/map_remove_after_peak.cap did not build"; fi
  # The collector's raw memory accesses are checked: confined to the checked accessors,
  # and planted collector bugs stop the program instead of corrupting memory.
  if out="$($PY "$ROOT/tests/native/checked_collector.py" "$ROOT" "$C" "$tmp/checked-collector" 2>&1)"; then
    ok "native collector: $out"
  else bad "native collector checked memory" "$out"; fi
  # Concurrency N1: the atomic operations of the actor runtime, which nothing uses yet.
  if out="$($PY "$ROOT/tests/native/atomic.py" "$ROOT" "$C" "$tmp/atomic" 2>&1)"; then ok "native $out"; else bad "native atomic operations" "$out"; fi
  # Concurrency N2: a heap for each actor.
  if out="$($PY "$ROOT/tests/native/actor_heaps.py" "$ROOT" "$C" "$tmp/actor-heaps" 2>&1)"; then ok "native $out"; else bad "native actor heaps" "$out"; fi
  # Concurrency N4: the order of memory accesses that native actors on several threads rely on.
  if out="$(HOST_CC="$HOST_CC" $PY "$ROOT/tests/native/litmus.py" "$ROOT" "$tmp/litmus" 2>&1)"; then ok "$out"; else bad "native memory order" "$out"; fi
  # Concurrency N3 and N4: actors run natively, on one thread and on several, and do what they do in C (tests/net/actors.py has the network).
  if out="$($PY "$ROOT/tests/native/actors.py" "$ROOT" "$C" "$tmp/native-actors" 2>&1)"; then ok "native $out"; else bad "native actors" "$out"; fi
  if out="$($PY "$ROOT/tests/net/actors.py" --native "$C" "$CT" 2>&1)"; then ok "$out"; else bad "native net actors" "$out"; fi
  # Generational collection (docs/architecture/GENERATIONAL-GC.md): GC programs under the
  # verification mode, and one native barrier removed at a time must be stopped by it.
  ngenok=1
  for prog in generational integrity grant_roots; do
    if native_pair "ngen_$prog" "$ROOT/tests/gc/$prog.cap"; then
      for st in 1 3 50; do
        (cd "$tmp" && CAPSTAN_GC_STRESS=$st CAPSTAN_GC_GEN_VERIFY=1 timeout 120 "./ngen_$prog.n" 2>"ngen.err") | diff -q - "$ROOT/tests/gc/$prog.out" >/dev/null || { ngenok=0; bad "native generational verify $prog stress $st" "$(tail -2 "$tmp/ngen.err")"; }
      done
    else ngenok=0; bad "native generational verify" "tests/gc/$prog.cap did not build"; fi
  done
  (( ngenok )) && ok "native verification mode: GC programs pass with every minor collection checked (stress 1, 3, 50)"
  if out="$($PY "$ROOT/tests/gc/gen_verify_native.py" "$CT" "$CC" 2>&1)"; then ok "$out"; else bad "native generational fault injection" "$out"; fi
  if out="$($PY "$ROOT/tests/gc/gen_policy_native.py" "$C" 2>&1)"; then ok "$out"; else bad "native generational policy" "$out"; fi
  # The collector's placement near the limit must not make other programs need a larger heap
  # to help the compiler fit (review of #1163).
  if out="$($PY "$ROOT/tests/gc/heap_minimum.py" "$C" 2>&1)"; then ok "$out"; else bad "native minimum heaps" "$out"; fi
  # Every block the native allocator makes is at least RT_MIN_BLOCK bytes (emit_alloc's clamp).
  if out="$($PY "$ROOT/tests/native/alloc_min_block.py" "$ROOT" 2>&1)"; then ok "$out"; else bad "native allocator minimum block" "$out"; fi
  # share_types (compiler/ast.cap) is sound only while nothing after checking writes a Type.
  if out="$($PY "$ROOT/tests/unit/types_after_check.py" "$ROOT" "$CT" 2>&1)"; then ok "$out"; else bad "types after checking" "$out"; fi
  # Run-time state starts zero whatever the executable file holds (review of #821).
  if out="$($PY "$ROOT/tests/native/runtime_words.py" "$ROOT" "$C" 2>&1)"; then
    ok "$out"
  else bad "native run-time words" "$out"; fi
  # Milestones N2-N4: the whole compiler, compiled natively.
  if "$C" native -o "$tmp/capn1" --rt "$NRT" $SRCF >"$tmp/capn.err" 2>&1 && chmod +x "$tmp/capn1" && launch_wrap "$tmp/capn1" &&
     "$C" native -o "$tmp/capn1t" --rt "$NRT" $TEST_SRC >>"$tmp/capn.err" 2>&1 && chmod +x "$tmp/capn1t" && launch_wrap "$tmp/capn1t"; then
    # N2: the same diagnostics, status and generated C as the C-built compiler on every source.
    n2runs=0; n2fail=0
    for f in "$ROOT"/tests/accept/*.cap "$ROOT"/tests/reject/*.cap "$ROOT"/tests/diagnostics/*.cap "$ROOT"/tests/runtime/*.cap \
             "$ROOT"/tests/recovery/*.cap "$ROOT"/examples/*.cap "$ROOT"/lib/*.cap "$ROOT"/lib/shroud/*.cap "$ROOT"/tools/*.cap; do
      [[ -f "$f" ]] || continue
      for mode in check build; do
        n2runs=$((n2runs+1)); rm -f "$tmp/n2c.c" "$tmp/n2n.c"
        # A file with a test option: the test compilers, C-built and native (option B).
        n2c="$C"; n2n="$tmp/capn1"; [[ "$(cfor "$f")" == "$CT" ]] && { n2c="$CT"; n2n="$tmp/capn1t"; }
        "$n2c" $mode -o "$tmp/n2c.c" $(tflags "$f") "$f" >"$tmp/n2c.out" 2>&1; cs=$?
        "$n2n" $mode -o "$tmp/n2n.c" $(tflags "$f") "$f" >"$tmp/n2n.out" 2>&1; ns=$?
        if [[ $cs != $ns ]] || ! cmp -s "$tmp/n2c.out" "$tmp/n2n.out" || { [[ -f "$tmp/n2c.c" ]] && ! cmp -s "$tmp/n2c.c" "$tmp/n2n.c"; }; then
          bad "N2 ${f#$ROOT/} ($mode)" "the native compiler differs from the C-built compiler"; n2fail=1
        fi
      done
    done
    (( n2fail )) || ok "N2: the natively compiled compiler matches the C-built one on $n2runs check/build runs (diagnostics, status, generated C)"
    # Option A in the natively compiled compiler: the same privileges, decided by the same content.
    if out="$($PY "$ROOT/tests/unit/privileged_modules.py" "$ROOT" "$tmp/capn1" --test "$tmp/capn1t" 2>&1)"; then ok "native: $(tail -1 <<<"$out")"; else bad "native privileged modules (option A)" "$out"; fi
    # N3: it compiles its own source to C byte-identical with the C-built compiler's.
    if "$tmp/capn1" build -o "$tmp/capn-stage.c" $SRCF >/dev/null 2>&1 && "$C" build -o "$tmp/capc-stage.c" $SRCF >/dev/null 2>&1 && cmp -s "$tmp/capn-stage.c" "$tmp/capc-stage.c"; then
      ok "N3: the native compiler compiles itself to C identical to the C-built compiler's"
    else bad "N3" "native compiler's C output for its own source differs"; fi
    # N5: the compiler with every freed block quarantined (CAPSTAN_GC_VERIFY): a missed
    # root anywhere in a full self-compilation would stop it or change its output.
    VSTRESS=""; (( FULL )) && VSTRESS="CAPSTAN_GC_STRESS=20000"
    if env CAPSTAN_GC_VERIFY=1 $VSTRESS CAPSTAN_MAX_HEAP=2G "$tmp/capn1" build -o "$tmp/capn-verify.c" $SRCF >/dev/null 2>&1 && cmp -s "$tmp/capn-verify.c" "$tmp/capc-stage.c"; then
      ok "N5: the native compiler compiles itself with every freed block quarantined${VSTRESS:+ ($VSTRESS)}, output identical"
    else bad "N5 compiler verify" "differs or stops under CAPSTAN_GC_VERIFY"; fi
    # N5: the same, within a 64 MiB heap, and (with --full) collecting every 500 allocations.
    if CAPSTAN_GC_STATS=1 CAPSTAN_MAX_HEAP=64M "$tmp/capn1" build -o "$tmp/capn-small.c" $SRCF >/dev/null 2>"$tmp/capn-small.err" && cmp -s "$tmp/capn-small.c" "$tmp/capc-stage.c"; then
      # The peak is reported so that the headroom left under the limit is visible in every run.
      n5peak="$(sed -n 's/.* peak_heap=\([0-9]*\).*/\1/p' "$tmp/capn-small.err" | tail -1)"
      ok "N5: the native compiler compiles itself within a 64 MiB heap (peak $(( ${n5peak:-0} / 1048576 )) MiB), output identical"
    else bad "N5 compiler heap" "the native compiler does not compile itself within 64 MiB"; fi
    # Generational collection: the native compiler compiles itself with every minor
    # collection checked (invariant (I) and a full mark), and with generations off.
    GSTRESS=""; (( FULL )) && GSTRESS="CAPSTAN_GC_STRESS=20000"
    if env CAPSTAN_GC_GEN_VERIFY=1 $GSTRESS "$tmp/capn1" build -o "$tmp/capn-genv.c" $SRCF >/dev/null 2>"$tmp/capn-genv.err" && cmp -s "$tmp/capn-genv.c" "$tmp/capc-stage.c"; then
      ok "native compiler compiles itself with every minor collection verified${GSTRESS:+ ($GSTRESS)}, output identical"
    else bad "native generational verify" "$(tail -2 "$tmp/capn-genv.err")"; fi
    if CAPSTAN_GC_GEN=0 "$tmp/capn1" build -o "$tmp/capn-nogen.c" $SRCF >/dev/null 2>&1 && cmp -s "$tmp/capn-nogen.c" "$tmp/capc-stage.c"; then
      ok "native compiler output identical with generational collection off"
    else bad "native CAPSTAN_GC_GEN=0" "output differs"; fi
    ngpeak="$(CAPSTAN_GC_GEN=0 CAPSTAN_GC_STATS=1 "$tmp/capn1" build -o "$tmp/capn-gp.c" $SRCF 2>&1 >/dev/null | sed -n 's/.* peak_heap=\([0-9]*\).*/\1/p' | tail -1)"
    if [[ -z "$ngpeak" ]]; then bad "native generational heap limit" "no peak_heap from the full-collection self-compile"
    elif ! CAPSTAN_GC_GEN=0 CAPSTAN_MAX_HEAP="$ngpeak" "$tmp/capn1" build -o "$tmp/capn-gl0.c" $SRCF >/dev/null 2>"$tmp/capn-gl0.err"; then
      bad "native generational heap limit" "limit $ngpeak: full collections alone (CAPSTAN_GC_GEN=0) stopped: $(tail -1 "$tmp/capn-gl0.err")"
    elif ! CAPSTAN_MAX_HEAP="$ngpeak" "$tmp/capn1" build -o "$tmp/capn-gl1.c" $SRCF >/dev/null 2>"$tmp/capn-gl1.err"; then
      bad "native generational heap limit" "limit $ngpeak: generational collection stopped: $(tail -1 "$tmp/capn-gl1.err")"
    elif ! cmp -s "$tmp/capn-gl1.c" "$tmp/capc-stage.c"; then
      bad "native generational heap limit" "limit $ngpeak: output differs from the C-built compiler's"
    else
      ok "native: generational collection fits the compiler within its full-collection peak heap ($(( ngpeak / 1048576 )) MiB)"
    fi
    if (( FULL )); then
      if CAPSTAN_GC_STRESS=500 "$tmp/capn1" build -o "$tmp/capn-stress.c" $SRCF >/dev/null 2>&1 && cmp -s "$tmp/capn-stress.c" "$tmp/capc-stage.c"; then
        ok "N5: the native compiler compiles itself collecting every 500 allocations, output identical"
      else bad "N5 compiler stress" "output differs under CAPSTAN_GC_STRESS=500"; fi
    fi
    # Native against CCAM, the reference machine of the native compiler RFC: random
    # programs in the CCAM scalar subset must give the same output, the same 64-bit
    # results and the same traps. Negative control: an evaluator that flips one output
    # bit must be caught.
    CCAM_N=1000; (( FULL )) && CCAM_N=20000
    if "$C" build -o "$tmp/ccev.c" "$ROOT/compiler/ast.cap" "$ROOT/compiler/lexer.cap" "$ROOT/compiler/parser.cap" \
         "$ROOT/compiler/checker.cap" "$ROOT/verification/ccam_core.cap" "$ROOT/verification/ccam_calls.cap" \
         "$ROOT/verification/ccam_lowering.cap" "$ROOT/tools/ccam_eval.cap" >/dev/null 2>&1 &&
       "$CC" $CFLAGS "$tmp/ccev.c" -o "$tmp/ccev" 2>/dev/null && launch_wrap "$tmp/ccev"; then
      if out="$($PY "$ROOT/tests/native/ccam_fuzz.py" "$tmp/ccev" "$C" "$NRT" "$CCAM_N" "${CAPSTAN_FUZZ_SEED:-1}" 2>&1)"; then
        printf '#!/bin/sh\n"%s" "$@" | sed "0,/1/s//0/"\n' "$tmp/ccev" > "$tmp/ccev-wrong"; chmod +x "$tmp/ccev-wrong"
        if $PY "$ROOT/tests/native/ccam_fuzz.py" "$tmp/ccev-wrong" "$C" "$NRT" 30 1 >/dev/null 2>&1; then
          bad "native vs CCAM" "a deliberately wrong evaluator was not detected"
        else ok "native vs CCAM: $(printf '%s' "$out" | tail -1)"; fi
      else bad "native vs CCAM" "$(printf '%s' "$out" | grep -v '^ \|^$' | head -8)"; fi
    else bad "native vs CCAM" "the CCAM evaluator driver failed to build"; fi
    # Independent image validation (tools/native_check.cap): permissions, layout, entry and
    # collector metadata of the executables just built, and negative controls.
    if "$C" build -o "$tmp/nchk.c" "$ROOT/tools/native_check.cap" >/dev/null 2>&1 && "$CC" $CFLAGS "$tmp/nchk.c" -o "$tmp/nchk" 2>/dev/null && launch_wrap "$tmp/nchk" &&
       "$C" native -o "$tmp/capnm" --map "$tmp/capnm.sym" --rt "$NRT" $SRCF >/dev/null 2>&1; then
      vfail=0
      out="$("$tmp/nchk" "$tmp/capnm" "$tmp/capnm.sym" 2>&1)" || { bad "native_check" "rejects the native compiler: $out"; vfail=1; }
      for exe in "$tmp"/feat.n "$tmp"/maps.n "$tmp"/lex.n "$tmp"/cry.n "$tmp"/lsp.n "$tmp"/fmt.n.bin; do
        [[ -f "$exe" ]] && { "$tmp/nchk" "$exe" >/dev/null 2>&1 || { bad "native_check" "rejects $(basename "$exe")"; vfail=1; }; }
      done
      # Negative controls: writable code, executable stack, entry outside the code, and a
      # safepoint that does not follow a call must each be rejected.
      for patch in "68:07" "180:07" "24:00" "safepoint"; do
        cp "$tmp/capnm" "$tmp/capnm.bad"
        $PY - "$tmp/capnm.bad" "$patch" <<'PYEOF' || true
import sys, struct
p, how = sys.argv[1], sys.argv[2]
b = bytearray(open(p, "rb").read())
if how == "safepoint":
    data_off = struct.unpack_from("<Q", b, 120 + 8)[0]
    table = struct.unpack_from("<Q", b, data_off + 4816)[0] - 0x10000000
    ret = struct.unpack_from("<Q", b, data_off + table)[0]
    struct.pack_into("<Q", b, data_off + table, ret + 1)
else:
    off, val = how.split(":")
    b[int(off)] = int(val, 16)
open(p, "wb").write(b)
PYEOF
        if "$tmp/nchk" "$tmp/capnm.bad" >/dev/null 2>&1; then bad "native_check" "accepted a tampered executable ($patch)"; vfail=1; fi
      done
      (( vfail )) || ok "native_check independently validates the native executables (${out#ok: }); tampered images are rejected"
    else bad "native_check" "build failed"; fi
    # N4: the native compiler compiles itself natively, and that reproduces itself exactly.
    if "$tmp/capn1" native -o "$tmp/capn2" --rt "$NRT" $SRCF >/dev/null 2>&1 && chmod +x "$tmp/capn2" && launch_wrap "$tmp/capn2" &&
       "$tmp/capn2" native -o "$tmp/capn3" --rt "$NRT" $SRCF >/dev/null 2>&1 && cmp -s "$tmp/capn1.bin" "$tmp/capn2.bin" && cmp -s "$tmp/capn2.bin" "$tmp/capn3"; then
      ok "N4: native fixpoint: the compiler rebuilds itself with no C compiler, assembler, linker or C library ($(wc -c < "$tmp/capn3") bytes)"
    else bad "N4" "the native compiler does not reproduce itself exactly"; fi
    if [[ -f "$ROOT/build/stage1.py" ]] && "${LAUNCH[@]}" --command-words 2 python3 "$ROOT/build/stage1.py" native -o "$tmp/capn0" --rt "$NRT" $SRCF >/dev/null 2>&1 && cmp -s "$tmp/capn0" "$tmp/capn1.bin"; then
      ok "N4: the Python seed emits the native compiler directly, identical to the fixpoint (a bootstrap with no C compiler at any step)"
    else bad "N4 seed" "stage 1 under Python does not produce the native fixpoint"; fi
  else bad "native compiler" "the compiler does not compile natively: $(head -3 "$tmp/capn.err")"; fi
else
  echo "  skip  native backend tests run on Linux x86-64"
fi

# The model in lib/hol/x64.cap is of the instructions this backend emits for checked +, - and *:
# add/sub/imul rax, rcx, then jno over the overflow panic. Check the bytes are exactly those.
if [[ "$(uname -s)" == Linux && "$(uname -m)" == x86_64 ]]; then
  mkdir -p "$tmp/x64"
  printf 'int add(int a, int b) { return a + b; }\nint sub(int a, int b) { return a - b; }\nint mul(int a, int b) { return a * b; }\nint main() {\n    println(int_to_str(add(2, 3) + sub(9, 4) + mul(6, 7)));\n    return 0;\n}\n' > "$tmp/x64/ck.cap"
  if "$C" native -o "$tmp/x64/ck" --rt "$ROOT/lib/native/rt.cap" "$tmp/x64/ck.cap" >/dev/null 2>&1 && chmod +x "$tmp/x64/ck" && [[ "$("$tmp/x64/ck")" == 52 ]] &&
     $PY - "$tmp/x64/ck" <<'PYEOF'
import sys
b = open(sys.argv[1], "rb").read()
jno = bytes([0x0F, 0x81])
need = [bytes([0x48, 0x01, 0xC8]) + jno, bytes([0x48, 0x29, 0xC8]) + jno, bytes([0x48, 0x0F, 0xAF, 0xC1]) + jno]
sys.exit(0 if all(p in b for p in need) else 1)
PYEOF
  then ok "native checked +, - and * are add/sub/imul rax, rcx then jno, the instructions modelled in lib/hol/x64.cap"
  else bad "native checked arithmetic" "the emitted bytes for checked +, - or * are not the modelled add/sub/imul rax, rcx; jno"; fi
fi
# Theorem 7 of docs/architecture/E2E-SLICE.md, by translation validation: for each program in
# tests/native/e2e/, the bytes native.cap emits for f equal the model compiler's code for f, proved in
# the HOL kernel by lib/hol/e2e_model.cap and encoded as native.cap encodes it.
if [[ "$(uname -s)" == Linux && "$(uname -m)" == x86_64 ]]; then
  mkdir -p "$tmp/e2e"
  if out="$($PY "$ROOT/tests/native/e2e_tv.py" "$ROOT" "$C" "$ROOT/lib/native/rt.cap" "$tmp/e2e" 2>&1)"; then
    ok "native code for the end-to-end corpus equals the proved model compiler's ($(grep -c 'bytes equal' <<<"$out") functions, byte for byte)"
  else bad "end-to-end translation validation" "$(grep -v 'bytes equal' <<<"$out" | head -5)"; fi
fi

fi  # shard native2
if in_shard native; then  # shard native
section "native concurrency challenge: Watch inventory workload against an independent FIFO model (tests/concurrency_challenge/)"
# GPT's challenge (verify.py says what it shows and what it does not: a single-threaded, cooperative
# workload, no parallel or data-race claim). Every pull request runs --quick: the exhaustive
# four-action traces, seeded campaigns, collector settings, generated C, malformed command lines and
# seven compiled mutants. --full (the nightly and merge trains) adds a million submissions and four
# concurrent processes. The natively built compiler is the one N2-N4 above built (capn1), else one
# built here.
if [[ "$(uname -s)" == Linux && "$(uname -m)" == x86_64 ]]; then
  ccn="$tmp/capn1"
  if [[ ! -x "$ccn" ]]; then
    ccn="$tmp/cc-native"
    "$C" native -o "$ccn" --rt "$ROOT/lib/native/rt.cap" $SRCF >"$tmp/cc-native.err" 2>&1 && chmod +x "$ccn" && launch_wrap "$ccn" || ccn=""
  fi
  ccq=(--quick); (( FULL )) && ccq=()
  if [[ -z "$ccn" ]]; then bad "native concurrency challenge" "the native compiler did not build: $(head -3 "$tmp/cc-native.err")"
  elif out="$($PY "$ROOT/tests/concurrency_challenge/verify.py" ${ccq[@]+"${ccq[@]}"} --native-compiler "$ccn" --compiler "$C" 2>&1)"; then
    ok "native concurrency challenge${ccq:+ (quick)}: $(tail -1 <<<"$out" | sed 's/^ALL CHALLENGE CHECKS PASSED: //')"
  else bad "native concurrency challenge" "$(tail -20 <<<"$out")"; fi
else
  echo "  skip  native concurrency challenge runs on Linux x86-64"
fi

fi  # shard native
if in_shard rest; then  # shard rest
section "io: standard input and files, native and stage 0"
for f in "$ROOT"/tests/io/*.cap; do
  n="io/$(basename "$f")"; in="${f%.cap}.in"; d1="$(mktemp -d)"; d2="$(mktemp -d)"
  if ! "$(cfor "$f")" build -o "$tmp/io.c" $(tflags "$f") "$f" >"$tmp/log" 2>&1 || ! "$CC" $WFLAGS "$tmp/io.c" -o "$tmp/io" 2>>"$tmp/log"; then bad "$n" "$(head -3 "$tmp/log")"; continue; fi
  "${LAUNCH[@]}" "$tmp/io" "$d1" <"$in" >"$tmp/io.native" 2>&1; c1=$?
  $PY "$ROOT/bootstrap/capstan0.py" "$tmp/io0.py" "$f" && "${LAUNCH[@]}" --command-words 3 $PY "$tmp/io0.py" "$d2" <"$in" >"$tmp/io.s0" 2>&1; c2=$?
  if [[ $c1 -ne 0 ]] || ! diff -u "${f%.cap}.out" "$tmp/io.native" >"$tmp/diff"; then bad "$n" "exit $c1"; cat "$tmp/diff"
  elif [[ $c2 -ne 0 ]] || ! cmp -s "$tmp/io.native" "$tmp/io.s0"; then bad "$n" "stage 0 disagrees"; diff "$tmp/io.native" "$tmp/io.s0" | head
  else ok "$n (expected output; stage 0 agrees)"; fi
  rm -rf "$d1" "$d2"
done
if out="$($PY "$ROOT/tests/unit/stdio_interactive.py" "$C" "$CC" $WFLAGS 2>&1)"; then ok "$out"; else bad "io: conversation over a pipe" "$out"; fi
if out="$($PY "$ROOT/tests/unit/read_file_bounds.py" "$C" "$CC" $WFLAGS 2>&1)"; then ok "$out"; else bad "io: read_file bounds" "$out"; fi
if out="$($PY "$ROOT/tests/unit/read_line_eof.py" "$C" "$CC" $WFLAGS 2>&1)"; then ok "$out"; else bad "io: read_line exact-limit EOF" "$out"; fi
if out="$($PY "$ROOT/tests/unit/input_api_bounds.py" "$C" "$CC" $WFLAGS 2>&1)"; then ok "$out"; else bad "io: explicit input API bounds" "$out"; fi
if out="$($PY "$ROOT/tests/unit/import_graph_budget.py" "$C" 2>&1)"; then ok "$out"; else bad "compiler: import graph budgets" "$out"; fi
if out="$($PY "$ROOT/tests/unit/stage0_import_graph_budget.py" "$ROOT/bootstrap/capstan0.py" 2>&1)"; then ok "$out"; else bad "bootstrap: stage-0 import graph budgets" "$out"; fi
if out="$($PY "$ROOT/tests/unit/seachest_membership.py" "$ROOT" "$C" "$CC" $WFLAGS 2>&1)"; then ok "$out"; else bad "Seachest membership is the pinned identity, not the path" "$out"; fi

section "crypto: the hash and password builtins, compiled to Seachest"
# Hash and password scheme tables: identical in the three runtimes, no entry below the
# floor; a simulated upgrade (new scheme first, old one kept, then retired) and records
# forged at costs not in the table, in the C build and, on Linux x86-64, the native one.
PWN=""; [[ "$(uname -s)" == Linux && "$(uname -m)" == x86_64 ]] && PWN="--native"
if out="$($PY "$ROOT/tests/crypto/password_schemes.py" "$ROOT" "$CT" "$CC" "$tmp/pwschemes" $PWN 2>&1)"; then ok "$out"; else bad "password schemes" "$out"; fi
if out="$($PY "$ROOT/tests/crypto/builtins_reference.py" "$C" "$CC" "$tmp/builtinsref" $PWN 2>&1)"; then ok "$out"; else bad "builtins against hashlib" "$out"; fi

fi  # shard rest
if in_shard rest2; then  # shard rest2
section "Seachest: the cryptographic module's services, error state and boundary"
if out="$($PY "$ROOT/tests/seachest/check.py" "$CT" "$CC" $WFLAGS 2>&1)"; then ok "$out"; else bad "seachest" "$out"; fi
if out="$($PY "$ROOT/tests/unit/seachest_builtins_integrity.py" "$C" "$CC" $WFLAGS 2>&1)"; then ok "seachest builtins integrity: $out"; else bad "seachest builtins integrity" "$out"; fi
if out="$($PY "$ROOT/tests/seachest/inventory.py" "$ROOT" 2>&1)"; then ok "$out"; else bad "seachest inventory" "$out"; fi
if out="$($PY "$ROOT/tools/seachest/embed.py" --check 2>&1)"; then ok "$out"; else bad "seachest embedded copy" "$out"; fi
if out="$($PY "$ROOT/tests/unit/seachest_acvp_verdicts.py" 2>&1)"; then ok "$out"; else bad "seachest ACVP verdict handling" "$out"; fi
if out="$($PY "$ROOT/tests/unit/artifact_evidence_record.py" "$ROOT" 2>&1)"; then ok "$out"; else bad "#871 evidence record" "$out"; fi
# Each Seachest algorithm stage has its own tests/seachest/<stage>/check.py, run with the same
# arguments as check.py above.
for sc in "$ROOT"/tests/seachest/*/check.py; do
  [[ -f "$sc" ]] || continue
  scn="$(basename "$(dirname "$sc")")"
  if out="$($PY "$sc" "$CT" "$CC" $WFLAGS 2>&1)"; then ok "$out"; else bad "seachest $scn" "$out"; fi
done

section "Keel: bounded exact geometry predicates against Python arbitrary-precision integers"
if out="$($PY "$ROOT/tests/keel/check.py" "$C" "$CC" $WFLAGS 2>&1)"; then
  ok "$out"
else bad "Keel exact geometry predicates" "$out"; fi

section "Keel: bounded exact triangle-mesh validation and topology incidence"
if out="$($PY "$ROOT/tests/keel/mesh_check.py" "$C" "$CC" $WFLAGS 2>&1)"; then
  ok "$out"
else bad "Keel triangle mesh validation" "$out"; fi

section "shroud: the GUI library against exact areas, fontTools, Python's UTF-8 decoder, zlib and golden frames"
if out="$($PY "$ROOT/tests/shroud/check.py" "$C" "$CC" $WFLAGS 2>&1)"; then
  ok "$(head -1 <<<"$out")"; tail -n +2 <<<"$out" | sed 's/^/      /'
else bad "shroud" "$out"; fi
if out="$($PY "$ROOT/tests/shroud/check_frame_budget.py" "$C" "$CC" $WFLAGS 2>&1)"; then ok "$out"; else bad "shroud frame text budget" "$out"; fi
if out="$($PY "$ROOT/tests/shroud/check_text_byte_limit.py" "$C" "$CC" $WFLAGS 2>&1)"; then ok "$out"; else bad "shroud text byte limit" "$out"; fi
if out="$($PY "$ROOT/tests/shroud/check_a11y_utf8_budget.py" "$C" "$CC" $WFLAGS 2>&1)"; then ok "$out"; else bad "shroud accessibility UTF-8 budget" "$out"; fi
if out="$($PY "$ROOT/tests/shroud/check_frame_line_budget.py" "$C" "$CC" $WFLAGS 2>&1)"; then ok "$out"; else bad "shroud frame line budget" "$out"; fi
if out="$($PY "$ROOT/tests/shroud/check_png_budget.py" "$CT" "$CC" $WFLAGS 2>&1)"; then ok "$out"; else bad "shroud PNG export budget" "$out"; fi
if out="$($PY "$ROOT/tests/shroud/gpu_backend_model.py" 2>&1)"; then ok "$out"; else bad "shroud GPU backend contract model" "$out"; fi
WL_STRESS=""; (( FULL )) && WL_STRESS="--gc-stress"
if out="$($PY "$ROOT/tests/shroud/wayland_host.py" $WL_STRESS "$C" "$CC" $WFLAGS 2>&1)"; then ok "$(tr '\n' ';' <<<"$out")"; else bad "shroud Wayland host" "$out"; fi
if out="$($PY "$ROOT/tests/shroud/inbound_fd.py" "$C" "$CC" $WFLAGS 2>&1)"; then ok "$out"; else bad "shroud inbound descriptors" "$out"; fi
if out="$($PY "$ROOT/tests/shroud/check_xkb.py" "$C" "$CC" $WFLAGS 2>&1)"; then ok "shroud keyboard: $out"; else bad "shroud keyboard (XKB)" "$out"; fi
if out="$($PY "$ROOT/tests/shroud/check_compose.py" "$C" "$CC" $WFLAGS 2>&1)"; then ok "shroud dead keys and Compose: $out"; else bad "shroud Compose" "$out"; fi
printf 'int main(void) { return 0; }\n' > "$tmp/san.c"
if "$CC" $PSAN "$tmp/san.c" -o "$tmp/san" 2>/dev/null; then
  if out="$($PY "$ROOT/tests/shroud/check.py" "$C" "$CC" $PSAN 2>&1)"; then ok "shroud under UBSan (trap mode), damaged fonts included: no traps"; else bad "shroud (sanitizers)" "$out"; fi
  if out="$($PY "$ROOT/tests/shroud/check_frame_budget.py" "$C" "$CC" $PSAN 2>&1)"; then ok "shroud frame text budget under UBSan (trap mode): $out"; else bad "shroud frame text budget (sanitizers)" "$out"; fi
  if out="$($PY "$ROOT/tests/shroud/check_frame_line_budget.py" "$C" "$CC" $PSAN 2>&1)"; then ok "shroud frame line budget under UBSan (trap mode): $out"; else bad "shroud frame line budget (sanitizers)" "$out"; fi
  if out="$($PY "$ROOT/tests/shroud/check_png_budget.py" "$CT" "$CC" $PSAN 2>&1)"; then ok "shroud PNG export budget under UBSan (trap mode): $out"; else bad "shroud PNG export budget (sanitizers)" "$out"; fi
  if out="$($PY "$ROOT/tests/shroud/wayland_host.py" "$C" "$CC" $PSAN 2>&1)"; then ok "shroud Wayland host under UBSan (trap mode): no traps"; else bad "shroud Wayland host (sanitizers)" "$out"; fi
  if out="$($PY "$ROOT/tests/shroud/check_xkb.py" "$C" "$CC" $PSAN 2>&1)"; then ok "shroud keyboard under UBSan (trap mode), hostile keymaps included: no traps"; else bad "shroud keyboard (sanitizers)" "$out"; fi
  if out="$($PY "$ROOT/tests/shroud/check_compose.py" "$C" "$CC" $PSAN 2>&1)"; then ok "shroud dead keys and Compose under UBSan (trap mode): no traps"; else bad "shroud Compose (sanitizers)" "$out"; fi
else
  echo "  skip  UBSan in trap mode not available for $HOST_CC"
fi

section "net: capability-scoped TCP and UDP clients and authenticated datagrams against local peers, IPv6 first, IPv4 only in a --net-ipv4 build"
if out="$($PY "$ROOT/tests/net/tcp_client.py" "$CT" "$CC" $WFLAGS 2>&1)"; then ok "$out"; else bad "net TCP client" "$out"; fi
if out="$($PY "$ROOT/tests/net/udp_client.py" "$CT" "$CC" $WFLAGS 2>&1)"; then ok "$out"; else bad "net UDP" "$out"; fi
if out="$($PY "$ROOT/tests/net/sealed.py" "$C" "$CC" $WFLAGS 2>&1)"; then ok "$out"; else bad "net sealed datagrams" "$out"; fi
if out="$($PY "$ROOT/tests/net/actors.py" "$C" "$CT" "$CC" $WFLAGS 2>&1)"; then ok "$out"; else bad "net actors" "$out"; fi
if out="$($PY "$ROOT/tests/net/address.py" "$C" "$CC" $WFLAGS 2>&1)"; then ok "$out"; else bad "net addresses" "$out"; fi
if "$CC" $PSAN "$tmp/san.c" -o "$tmp/san" 2>/dev/null; then
  if out="$($PY "$ROOT/tests/net/tcp_client.py" "$CT" "$CC" $PSAN 2>&1)"; then ok "net TCP client under UBSan (trap mode): no traps"; else bad "net TCP client (sanitizers)" "$out"; fi
  if out="$($PY "$ROOT/tests/net/udp_client.py" "$CT" "$CC" $PSAN 2>&1)"; then ok "net UDP under UBSan (trap mode): no traps"; else bad "net UDP (sanitizers)" "$out"; fi
  if out="$($PY "$ROOT/tests/net/sealed.py" "$C" "$CC" $PSAN 2>&1)"; then ok "net sealed datagrams under UBSan (trap mode): no traps"; else bad "net sealed datagrams (sanitizers)" "$out"; fi
  if out="$($PY "$ROOT/tests/net/actors.py" "$C" "$CT" "$CC" $PSAN 2>&1)"; then ok "net actors under UBSan (trap mode): no traps"; else bad "net actors (sanitizers)" "$out"; fi
  if out="$($PY "$ROOT/tests/net/address.py" "$C" "$CC" $PSAN 2>&1)"; then ok "net addresses under UBSan (trap mode): no traps"; else bad "net addresses (sanitizers)" "$out"; fi
fi

section "shackle: FIDO2 and U2F (CBOR, COSE, authenticator data, client data, relying-party verification)"
if out="$($PY "$ROOT/tests/shackle/check_cbor.py" "$C" "$CC" $WFLAGS 2>&1)"; then ok "shackle CBOR: $out"; else bad "shackle CBOR" "$out"; fi
if "$C" test --strict -o "$tmp/cbor_acc.c" "$ROOT/lib/shackle/cbor.cap" "$ROOT/tests/shackle/cbor_accessors.cap" >"$tmp/log" 2>&1 \
   && "$CC" $CFLAGS "$tmp/cbor_acc.c" -o "$tmp/cbor_acc" && "$tmp/cbor_acc" >>"$tmp/log" 2>&1; then
  ok "shackle CBOR: checked accessors give none for a missing key, another kind or a failed document; the encoder stays within the decoder's budgets"
else bad "shackle CBOR accessors" "$(tail -3 "$tmp/log")"; fi
if out="$($PY "$ROOT/tests/shackle/check_sh2.py" "$C" "$CC" $WFLAGS 2>&1)"; then ok "shackle parsers: $out"; else bad "shackle parsers" "$out"; fi
if out="$($PY "$ROOT/tests/shackle/check_verify.py" "$C" "$CC" $WFLAGS 2>&1)"; then ok "shackle verification: $out"; else bad "shackle verification" "$out"; fi
if "$C" test --strict -o "$tmp/sign_count.c" "$ROOT/lib/seachest/api.cap" "$ROOT"/lib/shackle/*.cap "$ROOT/tests/shackle/verify_sign_count.cap" >"$tmp/log" 2>&1 \
   && "$CC" $CFLAGS "$tmp/sign_count.c" -o "$tmp/sign_count" && "$tmp/sign_count" >>"$tmp/log" 2>&1; then
  ok "shackle verification: the sign-count rule (WebAuthn L3 7.2 step 21), applied only after a valid signature"
else bad "shackle sign count" "$(tail -3 "$tmp/log")"; fi
if "$CC" $PSAN "$tmp/san.c" -o "$tmp/san" 2>/dev/null; then
  if out="$($PY "$ROOT/tests/shackle/check_cbor.py" "$C" "$CC" $PSAN 2>&1)"; then ok "shackle CBOR under UBSan (trap mode), mutations included: no traps"; else bad "shackle CBOR (sanitizers)" "$out"; fi
  if out="$($PY "$ROOT/tests/shackle/check_sh2.py" "$C" "$CC" $PSAN 2>&1)"; then ok "shackle parsers under UBSan (trap mode), mutations included: no traps"; else bad "shackle parsers (sanitizers)" "$out"; fi
  if out="$($PY "$ROOT/tests/shackle/check_verify.py" "$C" "$CC" $PSAN 2>&1)"; then ok "shackle verification under UBSan (trap mode), mutations included: no traps"; else bad "shackle verification (sanitizers)" "$out"; fi
fi

section "aldis: the messenger's P4 handshake and P5 ratchet (lib/aldis/)"
if out="$($PY "$ROOT/tests/aldis/check.py" "$ROOT/bin/capstan-test" 2>&1)"; then ok "$out"; else bad "aldis" "$out"; fi

section "schooner: signing in with a phone, both ends (lib/schooner/phone.cap)"
SCHOONER_PHONE=("$ROOT/lib/seachest/api.cap" "$ROOT/lib/schooner/phone.cap")
if "$C" test --strict -o "$tmp/phone.c" "${SCHOONER_PHONE[@]}" "$ROOT/tests/schooner/phone_test.cap" >"$tmp/log" 2>&1 \
   && "$CC" $WFLAGS "$tmp/phone.c" -o "$tmp/phone" >>"$tmp/log" 2>&1 && "$tmp/phone" >>"$tmp/log" 2>&1; then
  ok "schooner phone sign-in: a phone is added and signs in; replayed, redirected, altered and forged messages are refused"
else bad "schooner phone sign-in" "$(tail -5 "$tmp/log")"; fi
if "$CC" $PSAN "$tmp/phone.c" -o "$tmp/phone_san" >"$tmp/log" 2>&1 && "$tmp/phone_san" >>"$tmp/log" 2>&1; then
  ok "schooner phone sign-in under UBSan (trap mode): no traps"
else bad "schooner phone sign-in (sanitizers)" "$(tail -5 "$tmp/log")"; fi
if "$C" build --strict -o "$tmp/phone_forged.c" "${SCHOONER_PHONE[@]}" "$ROOT/tests/schooner/forged_proof.cap" >"$tmp/log" 2>&1; then
  bad "schooner phone sign-in" "a program made its own proof of sign-in"
elif grep -q 'CAP-PRIVATE.*PhoneSignedIn may be constructed only within its defining module' "$tmp/log"; then
  ok "schooner phone sign-in: a program cannot make its own proof of sign-in (does not compile)"
else bad "schooner phone sign-in" "$(tail -5 "$tmp/log")"; fi
SCHOONER_APPROVER=("${SCHOONER_PHONE[@]}" "$ROOT/lib/schooner/scan_code.cap" "$ROOT/lib/schooner/approver.cap")
if "$C" test --strict -o "$tmp/approver.c" "${SCHOONER_APPROVER[@]}" "$ROOT/tests/schooner/approver_test.cap" >"$tmp/log" 2>&1 \
   && "$CC" $WFLAGS "$tmp/approver.c" -o "$tmp/approver" >>"$tmp/log" 2>&1 && "$tmp/approver" >>"$tmp/log" 2>&1; then
  ok "schooner approver: an administrator's phone opens the one site shown, once; a taken-over desktop gets no approval"
else bad "schooner approver" "$(tail -5 "$tmp/log")"; fi
if "$CC" $PSAN "$tmp/approver.c" -o "$tmp/approver_san" >"$tmp/log" 2>&1 && "$tmp/approver_san" >>"$tmp/log" 2>&1; then
  ok "schooner approver under UBSan (trap mode): no traps"
else bad "schooner approver (sanitizers)" "$(tail -5 "$tmp/log")"; fi
if "$C" build --strict -o "$tmp/approver_forged.c" "${SCHOONER_APPROVER[@]}" "$ROOT/tests/schooner/forged_grant.cap" >"$tmp/log" 2>&1; then
  bad "schooner approver" "a program made its own approval"
elif grep -q 'CAP-PRIVATE.*ApproverGrant may be constructed only within its defining module' "$tmp/log"; then
  ok "schooner approver: a program cannot make its own approval (does not compile)"
else bad "schooner approver" "$(tail -5 "$tmp/log")"; fi
if "$C" test --strict -o "$tmp/scan.c" "$ROOT/lib/schooner/scan_code.cap" "$ROOT/tests/schooner/scan_code_test.cap" >"$tmp/log" 2>&1 \
   && "$CC" $PSAN "$tmp/scan.c" -o "$tmp/scan" >>"$tmp/log" 2>&1 && "$tmp/scan" >>"$tmp/log" 2>&1; then
  ok "schooner approver: the code for a phone's camera is the one that two other encoders make"
else bad "schooner approver (code for a camera)" "$(tail -5 "$tmp/log")"; fi
if "$C" build --strict -o "$tmp/seen.c" "$ROOT"/lib/shroud/{geom,color,ttf,path,raster,png}.cap "$ROOT"/lib/schooner/{scan_code,approver_screen}.cap "$ROOT/tests/schooner/approver_screen_test.cap" >"$tmp/log" 2>&1 \
   && "$CC" $WFLAGS "$tmp/seen.c" -o "$tmp/seen" >>"$tmp/log" 2>&1 && (cd "$ROOT" && "$tmp/seen") >>"$tmp/log" 2>&1; then
  ok "schooner approver: its picture has the whole code and the whole name of the site, and its buttons are where they are drawn"
else bad "schooner approver (picture)" "$(tail -5 "$tmp/log")"; fi
if out="$($PY "$ROOT/tests/schooner/phone_model.py" 2>&1)"; then ok "schooner phone sign-in, attack search on a model: $out"; else bad "schooner phone sign-in (attack search)" "$out"; fi

section "net: the proof that nothing sent to a machine can make lib/net fail"
# As for Halyard below (docs/net/SECURITY-PROOF.md): the HOL shards prove the statements that today's text gives.
if out="$($PY -I "$ROOT/tools/hol_net_check.py" --check 2>&1)"; then ok "$out"; else bad "net proof" "$(head -5 <<<"$out")"; fi
if out="$($PY -I "$ROOT/tests/hol_net_mutants.py" 2>&1)"; then ok "The network library's proof: $out"; else bad "net proof mutants" "$(head -5 <<<"$out")"; fi
if out="$( "$ROOT/bin/capstan" check "$ROOT/lib/seachest/api.cap" "$ROOT/lib/std/text.cap" "$ROOT/lib/shroud/host_errors.cap" "$ROOT"/lib/net/{net_errors,wire,names,tls_keys,certificate,tls,http,https,roots}.cap "$ROOT/examples/net/fetch.cap" 2>&1)"; then ok "examples/net/fetch.cap: a page over HTTPS compiles"; else bad "examples/net/fetch.cap" "$out"; fi

section "halyard: Capstan-native Media Core, Shanty and Deadeye"
# The proof that no file can make a decoder fail (docs/media/SECURITY-PROOF.md): the statements the
# HOL shards prove are the ones today's decoders give, and a decoder broken on purpose gives none.
if out="$($PY -I "$ROOT/tools/hol_halyard_check.py" --check 2>&1)"; then ok "$out"; else bad "halyard proof" "$(head -5 <<<"$out")"; fi
if out="$($PY -I "$ROOT/tests/hol_halyard_mutants.py" 2>&1)"; then ok "Halyard's proof: $out"; else bad "halyard proof mutants" "$(head -5 <<<"$out")"; fi
for media_file in "$ROOT/lib/halyard/core.cap" "$ROOT/lib/halyard/shanty.cap" "$ROOT/lib/halyard/deadeye.cap" "$ROOT/lib/halyard/mp4.cap" "$ROOT/lib/halyard/mp4_tables.cap" "$ROOT/lib/halyard/mp4_sample_entries.cap" "$ROOT/lib/halyard/mp4_tracks.cap" "$ROOT/lib/halyard/png_read.cap" "$ROOT/lib/halyard/jpeg_read.cap" "$ROOT/lib/halyard/gif_read.cap" "$ROOT/lib/halyard/still.cap" "$ROOT/lib/halyard/flac_read.cap" "$ROOT/lib/halyard/rebuild.cap" "$ROOT/lib/halyard/vp9_read.cap" "$ROOT/lib/halyard/webm_read.cap" "$ROOT/lib/halyard/film.cap"; do
  media_name="${media_file#$ROOT/}"
  if out="$( "$ROOT/bin/capstan" test "$media_file" 2>&1)"; then
    ok "$media_name ($out)"
  else
    bad "$media_name" "$out"
  fi
done

section "gc"
"$C" build -o "$tmp/churn.c" "$ROOT/tests/gc/churn.cap" >/dev/null && "$CC" $CFLAGS "$tmp/churn.c" -o "$tmp/churn"
stats="$(CAPSTAN_GC_STATS=1 "$tmp/churn" 2>&1 >/dev/null)"
peak=$(sed -n 's/.*peak_heap=\([0-9]*\).*/\1/p' <<<"$stats"); total=$(sed -n 's/.*total_allocated=\([0-9]*\).*/\1/p' <<<"$stats")
if [[ -n "$peak" ]] && (( peak < 64 * 1024 * 1024 && total > 500 * 1024 * 1024 )); then ok "churn: $((total/1048576)) MB allocated, peak heap $((peak/1048576)) MB"
else bad "churn" "$stats"; fi
"$C" build -o "$tmp/integ.c" "$ROOT/tests/gc/integrity.cap" >/dev/null && "$CC" $CFLAGS "$tmp/integ.c" -o "$tmp/integ"
if CAPSTAN_GC_STRESS=1 "$tmp/integ" | diff -q - "$ROOT/tests/gc/integrity.out" >/dev/null; then ok "integrity with a collection on every allocation"; else bad "integrity" "values changed under GC stress"; fi
"$C" build -o "$tmp/grant_roots.c" "$ROOT/tests/gc/grant_roots.cap" >/dev/null && "$CC" $CFLAGS "$tmp/grant_roots.c" -o "$tmp/grant_roots"
if CAPSTAN_GC_STRESS=1 "$tmp/grant_roots" | diff -q - "$ROOT/tests/gc/grant_roots.out" >/dev/null; then ok "grant and policy arguments remain rooted under GC stress"; else bad "grant GC roots" "grant or policy arguments did not survive collection"; fi
if CAPSTAN_GC_STRESS=1000 "$C" build -o "$tmp/gcself.c" $SRCF && "$C" build -o "$tmp/self.c" $SRCF && cmp -s "$tmp/gcself.c" "$tmp/self.c"; then ok "compiler output identical under GC stress"; else bad "gc self-compile" "output differs"; fi
# Generational collection (docs/architecture/GENERATIONAL-GC.md): every store site is barriered
# or classified, verification mode passes on the suite's GC programs and the compiler, and it
# stops builds with one barrier removed.
if out="$($PY "$ROOT/tests/gc/barrier_sites.py" --compiler "$C" 2>&1)"; then ok "$out"; else bad "write-barrier sites" "$out"; fi
"$C" build -o "$tmp/gen.c" "$ROOT/tests/gc/generational.cap" >/dev/null && "$CC" $CFLAGS "$tmp/gen.c" -o "$tmp/gen"
genok=1
for st in 1 3 50; do
  for prog in gen:generational integ:integrity grant_roots:grant_roots; do
    CAPSTAN_GC_STRESS=$st CAPSTAN_GC_GEN_VERIFY=1 "$tmp/${prog%%:*}" 2>"$tmp/genv.err" | diff -q - "$ROOT/tests/gc/${prog#*:}.out" >/dev/null || { genok=0; bad "generational verify ${prog#*:} stress $st" "$(tail -2 "$tmp/genv.err")"; }
  done
done
(( genok )) && ok "verification mode: GC programs pass with a minor collection checked against a full one (stress 1, 3, 50)"
if out="$($PY "$ROOT/tests/gc/gen_verify.py" "$C" "$ROOT/runtime" "$CC" 2>&1)"; then ok "$out"; else bad "generational fault injection" "$out"; fi
if CAPSTAN_GC_STRESS=1000 CAPSTAN_GC_GEN_VERIFY=1 "$C" build -o "$tmp/genself.c" $SRCF 2>"$tmp/genself.err" && cmp -s "$tmp/genself.c" "$tmp/self.c"; then ok "compiler output identical with every minor collection verified"; else bad "generational self-compile" "$(tail -2 "$tmp/genself.err")"; fi
if CAPSTAN_GC_GEN=0 "$C" build -o "$tmp/nogen.c" $SRCF && cmp -s "$tmp/nogen.c" "$tmp/self.c"; then ok "compiler output identical with generational collection off"; else bad "CAPSTAN_GC_GEN=0 self-compile" "output differs"; fi
# A program that fits under a heap limit with full collections fits with generations too:
# the compiler, at exactly the peak heap of its full-collection self-compile.
# The full-collection run is not exactly repeatable: the stack is scanned conservatively, so
# what a stale word keeps alive depends on the address layout (ASLR), and a few kilobytes more
# or less move collections. A run at the limit may then need a collection there, which must be
# able to give back the empty pages it keeps (cap_gc_release_spares_for, GENERATIONAL-GC.md
# section 3). Each step reports its own failure.
genpeak="$(CAPSTAN_GC_GEN=0 CAPSTAN_GC_STATS=1 "$C" build -o "$tmp/genpeak.c" $SRCF 2>&1 >/dev/null | sed -n 's/.* peak_heap=\([0-9]*\).*/\1/p')"
if [[ -z "$genpeak" ]]; then bad "generational heap limit" "no peak_heap from the full-collection self-compile"
elif ! CAPSTAN_GC_GEN=0 CAPSTAN_MAX_HEAP="$genpeak" "$C" build -o "$tmp/genlim0.c" $SRCF >/dev/null 2>"$tmp/genlim0.err"; then
  bad "generational heap limit" "limit $genpeak: full collections alone (CAPSTAN_GC_GEN=0) stopped: $(tail -1 "$tmp/genlim0.err")"
elif ! CAPSTAN_MAX_HEAP="$genpeak" "$C" build -o "$tmp/genlim1.c" $SRCF >/dev/null 2>"$tmp/genlim1.err"; then
  bad "generational heap limit" "limit $genpeak: generational collection stopped: $(tail -1 "$tmp/genlim1.err")"
elif ! cmp -s "$tmp/genlim1.c" "$tmp/self.c"; then
  bad "generational heap limit" "limit $genpeak: output differs from the compiler's own"
else
  ok "generational collection fits the compiler within its full-collection peak heap ($(( genpeak / 1048576 )) MiB)"
fi

fi  # shard rest2
if in_shard rest3; then  # shard rest3
section "limits"
$PY -c "n=100000; open('$tmp/deep.cap','w').write('int main() { return ' + '('*n + '1' + ')'*n + '; }\n')"
$PY -c "n=1000; open('$tmp/blocks.cap','w').write('int main() { ' + 'if (true) { '*n + '}'*n + ' return 0; }\n')"
$PY -c "open('$tmp/long.cap','w').write('int main() { return ' + ' + '.join(['1']*50000) + '; }\n')"
$PY -c "n=100000; open('$tmp/types.cap','w').write('List<'*n + 'int' + '>'*n + ' f() { return f(); }\nint main() { return 0; }\n')"
for t in deep blocks long types; do
  out="$("$C" check "$tmp/$t.cap" 2>&1)"; code=$?
  if [[ $code -eq 1 ]] && grep -q "CWE-674" <<<"$out"; then ok "$t nesting gives a diagnostic"; else bad "$t nesting" "exit $code"; fi
done
# Interpolated strings nested in each other's holes: a diagnostic from the compiler and from
# stage 0 (which used to die with a RecursionError).
$PY -c "n=3000; open('$tmp/interp.cap','w').write('int main() { println(' + '\$\"{'*n + '1' + '}\"'*n + '); return 0; }\n')"
out="$("$C" check "$tmp/interp.cap" 2>&1)"; code=$?
if [[ $code -eq 1 ]] && grep -q "CWE-674" <<<"$out"; then ok "interpolation nesting gives a diagnostic"; else bad "interpolation nesting" "exit $code"; fi
out="$($PY "$ROOT/bootstrap/capstan0.py" "$tmp/interp0.py" "$tmp/interp.cap" 2>&1)"; code=$?
if [[ $code -eq 1 ]] && grep -q "CWE-674" <<<"$out" && ! grep -q Traceback <<<"$out"; then ok "interpolation nesting gives a diagnostic in stage 0"; else bad "interpolation nesting (stage 0)" "exit $code: $(tail -1 <<<"$out")"; fi
$PY -c "open('$tmp/wide.cap','w').write('int main() {\n' + ''.join('    int _v%d = %d;\n' % (i, i) for i in range(20000)) + '    return _v19999 - 19999;\n}\n')"
if "$C" build -o "$tmp/wide.c" "$tmp/wide.cap" && "$CC" -O0 -std=gnu11 -w -I"$ROOT/runtime" "$tmp/wide.c" -o "$tmp/wide" && "$tmp/wide"; then ok "20,000-statement function"; else bad "wide" "failed"; fi
# What the compiler accepts at its nesting limit, GCC and Clang accept too (Clang refuses C more than
# 256 brackets deep unless tools/capstan-cc raises its limits).
if out="$($PY "$ROOT/tests/unit/deep_nesting.py" "$ROOT" "$C" "$tmp/deep-nesting" 2>&1)"; then ok "$out"; else bad "nesting at the limit" "$out"; fi

section "cwe atlas: red-team attempt for every code-level CWE"
if out="$($PY "$ROOT/tests/cwe/atlas.py" 2>&1)"; then ok "$(tail -1 <<<"$out")"; else bad "cwe atlas" "$out"; fi

section "fuzz"
DIFF_N=60; MUT_N=3000; (( FULL )) && { DIFF_N=1000; MUT_N=50000; }
if out="$($PY "$ROOT/tests/fuzz/gen.py" $DIFF_N "${FUZZ_SEED:-$RANDOM}" 2>&1)"; then ok "$out"; else bad "differential fuzz" "$out"; fi
if out="$($PY "$ROOT/tests/fuzz/mutate.py" $MUT_N "${FUZZ_SEED:-$RANDOM}" 2>&1)"; then ok "$out"; else bad "mutation fuzz" "$out"; fi
# Policy witnesses (CWE-863): the compiler's own evaluation of assert_denied against the built tests.
WIT_N=5; (( FULL )) && WIT_N=200
if out="$($PY "$ROOT/tests/fuzz/witness.py" $WIT_N "${FUZZ_SEED:-$RANDOM}" 2>&1)"; then ok "$out"; else bad "witness fuzz" "$out"; fi

fi  # shard rest3
if in_shard rest4; then  # shard rest4
section "sanitizers"
# Capstan programs (the compiler, the conformance programs, the examples, the formatter, and in
# their own sections shroud, net, shackle and the language server) run under UBSan in trap mode,
# linked static as every program is (PSAN, above), and the compiler, the conformance programs and
# the examples again with the collector's verify mode (CAPSTAN_GC_VERIFY=1); the runtime's C unit
# tests, which are not a program, under ASan and UBSan, including the paths those programs take
# through the runtime (tests/unit/test_runtime.c, test_program_paths_*).
"$C" build -o "$tmp/ref.c" $SRCF    # reference output for this checkout's paths
printf 'int main(void) { return 0; }\n' > "$tmp/san.c"
if "$HOST_CC" $SAN "$tmp/san.c" -o "$tmp/hsan" 2>/dev/null; then
  "$HOST_CC" $SAN "$ROOT/tests/unit/test_runtime.c" -o "$tmp/unit_san" && "$tmp/unit_san" >/dev/null && ok "runtime unit tests under ASan+UBSan" || bad "unit sanitized" "failed"
else
  echo "  skip  ASan not available for $HOST_CC"
fi
# Heaps on several threads (concurrency P6): no memory is shared without a lock (CWE-362).
if "$HOST_CC" -fsanitize=thread "$tmp/san.c" -o "$tmp/htsan" 2>/dev/null && "$tmp/htsan" 2>/dev/null; then
  if out="$("$HOST_CC" -g -O1 -std=gnu11 -w -fsanitize=thread -DCAP_THREADS_ONLY -I"$ROOT/runtime" "$ROOT/tests/unit/test_runtime.c" -o "$tmp/threads" 2>&1 && TSAN_OPTIONS=halt_on_error=1 "$tmp/threads" 2>&1)"; then
    ok "heaps on threads under ThreadSanitizer"
  else bad "heaps on threads" "$(head -30 <<<"$out")"; fi
else
  echo "  skip  ThreadSanitizer not available for $HOST_CC"
fi
if "$CC" $PSAN "$ROOT/build/stage3.c" -o "$tmp/san" 2>/dev/null; then
  if CAPSTAN_GC_STRESS=3000 "${LAUNCH[@]}" "$tmp/san" build -o "$tmp/san.c" $SRCF && cmp -s "$tmp/san.c" "$tmp/ref.c"; then ok "compiler under UBSan (trap mode, with GC stress) reproduces itself"; else bad "sanitized compiler" "failed"; fi
  sanfail=0
  for f in "$ROOT"/tests/accept/*.cap "$ROOT"/examples/*.cap "$ROOT"/tests/gc/integrity.cap; do
    "$(cfor "$f")" build -o "$tmp/s.c" $(tflags "$f") "$f" >/dev/null 2>&1 && "$CC" $PSAN "$tmp/s.c" -o "$tmp/s" && CAPSTAN_GC_STRESS=50 "$tmp/s" >/dev/null 2>"$tmp/serr" || { sanfail=1; bad "sanitized $(basename "$f")" "$(tail -3 "$tmp/serr")"; }
  done
  (( sanfail )) || ok "all conformance programs and examples clean under UBSan (trap mode) with GC stress"
  # In place of AddressSanitizer's use-after-free checks, which no static program can have: the
  # collector's verify mode (CAPSTAN_GC_VERIFY=1, runtime/capstan_gc.h) poisons every freed block
  # and never reuses it, and stops (CWE-416) if one is written after it was freed. A read after
  # free reads the poison, so each program must behave exactly as it does without the mode.
  # macOS has no timeout(1): perl's alarm stops a program the same way (status 142, not 124,
  # but both runs of a program are limited alike, so they still compare).
  if command -v timeout >/dev/null 2>&1; then vlimit() { timeout "$@"; }
  else vlimit() { perl -e 'alarm shift; exec @ARGV or exit 127' "$@"; }; fi
  vfail=0; vn=0
  for f in "$ROOT"/tests/accept/*.cap "$ROOT"/examples/*.cap "$ROOT"/tests/gc/integrity.cap; do
    "$(cfor "$f")" build -o "$tmp/v.c" $(tflags "$f") "$f" >/dev/null 2>&1 && "$CC" $PSAN "$tmp/v.c" -o "$tmp/v" || { vfail=1; bad "verify-mode build $(basename "$f")" "failed"; continue; }
    (cd "$tmp" && CAPSTAN_GC_STRESS=50 vlimit 120 ./v </dev/null >v.plain 2>&1; echo "status $?" >>v.plain)
    (cd "$tmp" && CAPSTAN_GC_STRESS=50 CAPSTAN_GC_VERIFY=1 vlimit 120 ./v </dev/null >v.quar 2>&1; echo "status $?" >>v.quar)
    if cmp -s "$tmp/v.plain" "$tmp/v.quar"; then vn=$((vn+1)); else vfail=1; bad "verify mode $(basename "$f")" "$(diff "$tmp/v.plain" "$tmp/v.quar" | head -4)"; fi
  done
  (( vfail )) || ok "$vn conformance programs and examples behave identically with every freed block quarantined (CAPSTAN_GC_VERIFY=1, a collection every 50 allocations) under UBSan (trap mode)"
  if CAPSTAN_GC_VERIFY=1 "${LAUNCH[@]}" "$tmp/san" build -o "$tmp/sanv.c" $SRCF && cmp -s "$tmp/sanv.c" "$tmp/ref.c"; then ok "compiler under UBSan (trap mode) with every freed block quarantined (CAPSTAN_GC_VERIFY=1) reproduces itself"; else bad "compiler in verify mode" "failed"; fi
  "$C" build -o "$tmp/fmtsan.c" "$ROOT/tools/fmt.cap" >/dev/null 2>&1 && "$CC" $PSAN "$tmp/fmtsan.c" -o "$tmp/fmtsan" && cp "$ROOT/tests/fmt/layout.cap" $SRC "$tmp/" 2>/dev/null
  if CAPSTAN_GC_STRESS=200 "${LAUNCH[@]}" "$tmp/fmtsan" "$tmp/layout.cap" "$tmp"/{ast,lexer,parser,checker,ranges,codegen,main}.cap && cmp -s "$tmp/layout.cap" "$ROOT/tests/fmt/layout.fmt"; then ok "formatter clean under UBSan (trap mode) with GC stress"; else bad "sanitized formatter" "failed"; fi
else
  echo "  skip  UBSan in trap mode not available for $HOST_CC"
fi

section "bootstrap"
if "$C" build -o "$tmp/self.c" $SRCF && "$CC" $CFLAGS "$tmp/self.c" -o "$tmp/self" && "${LAUNCH[@]}" "$tmp/self" build -o "$tmp/self2.c" $SRCF && cmp -s "$tmp/self.c" "$tmp/self2.c"; then ok "compiler reproduces itself byte for byte"; else bad "fixpoint" "self-compilation differs"; fi
if "$C" check --strict --release $SRCF >"$tmp/log" 2>&1; then ok "compiler passes its own --strict --release checks"; else bad "strict" "$(head -3 "$tmp/log")"; fi
if "$CC" $WFLAGS "$ROOT/build/stage3.c" -o "$tmp/werror" 2>"$tmp/cc"; then ok "compiler's generated C is warning-free"; else bad "compiler -Werror" "$(head -3 "$tmp/cc")"; fi
for alt in clang gcc; do
  command -v $alt >/dev/null && [[ "$($alt --version 2>&1)" != "$($HOST_CC --version 2>&1)" ]] || continue
  if cc_as $alt $CFLAGS "$ROOT/build/stage3.c" -o "$tmp/alt" && "${LAUNCH[@]}" "$tmp/alt" build -o "$tmp/alt.c" $SRCF && cmp -s "$tmp/alt.c" "$tmp/ref.c"; then ok "compiler built with $alt reproduces itself"; else bad "$alt" "differs"; fi
done
rm -f "$tmp/s0.py"; $PY "$ROOT/bootstrap/capstan0.py" "$tmp/s1.py" $SRC && "${LAUNCH[@]}" --command-words 3 $PY "$tmp/s1.py" build -o "$tmp/s1.c" $SRCF && cmp -s "$tmp/s1.c" "$tmp/ref.c" \
  && ok "stage 0 still bootstraps to the identical compiler" || bad "stage 0 bootstrap" "differs"

section "examples"
for f in "$ROOT"/examples/*.cap; do
  n="examples/$(basename "$f")"
  if "$C" check --release "$f" >"$tmp/log" 2>&1 && "$C" test -o "$tmp/t.c" "$f" >>"$tmp/log" 2>&1 \
     && "$CC" $CFLAGS "$tmp/t.c" -o "$tmp/t" && "$tmp/t" >>"$tmp/log" 2>&1; then ok "$n (release check + its tests)"
  else bad "$n" "$(tail -3 "$tmp/log")"; fi
done
cat > "$tmp/failing.cap" <<'CAP'
test "passes" { assert(1 + 1 == 2); }
test "fails" { assert(1 + 1 == 3); }
test "still runs after a failure" { assert(true); }
CAP
"$C" test -o "$tmp/f.c" "$tmp/failing.cap" >/dev/null && "$CC" $CFLAGS "$tmp/f.c" -o "$tmp/f"
out="$("$tmp/f" 2>/dev/null)"; code=$?
if [[ $code -eq 1 ]] && grep -q "FAIL  fails" <<<"$out" && grep -q "pass  still runs" <<<"$out" && grep -q "3 test(s), 1 failed" <<<"$out"; then ok "test runner reports failures and keeps going"
else bad "test runner" "exit $code: $out"; fi

section "fmt"
F="$ROOT/build/capstanfmt"
if "$C" build -o "$tmp/fmt.c" "$ROOT/tools/fmt.cap" >"$tmp/log" 2>&1 && "$CC" $WFLAGS "$tmp/fmt.c" -o "$F.bin" 2>>"$tmp/log"; then
  if [[ ! -s "$tmp/log" ]]; then ok "formatter builds with no warnings; warning-free C"
  else bad "fmt build" "$(head -3 "$tmp/log")"; fi
else bad "fmt build" "$(head -3 "$tmp/log")"; fi
for f in "$ROOT"/tests/fmt/*.cap; do
  n="fmt/$(basename "$f")"; cp "$f" "$tmp/f.cap"
  if "$F" "$tmp/f.cap" && diff -u "${f%.cap}.fmt" "$tmp/f.cap" >"$tmp/diff"; then
    if "$F" --check "$tmp/f.cap" >/dev/null; then ok "$n (expected layout, idempotent)"; else bad "$n" "not idempotent"; fi
  else bad "$n" "layout differs"; cat "$tmp/diff"; fi
done
# Every source file in the repository follows the house style, except the diagnostics
# and recovery tests (their columns and lexical errors are what they test), formatter inputs and
# files marked `// fmt: off` (a lexical test that needs tabs and CRLF).
STYLED=$(cd "$ROOT" && grep -L '^// fmt: off' compiler/*.cap tools/*.cap lib/*.cap lib/std/*.cap lib/shroud/*.cap lib/shackle/*.cap lib/schooner/*.cap lib/aldis/*.cap lib/net/*.cap examples/*.cap examples/shroud/*.cap bench/*.cap lib/seachest/*.cap tests/{accept,actors,reject,runtime,gc,io,crypto,seachest,shroud,shackle,schooner,aldis,net,std,chronometer}/*.cap 2>/dev/null)
if out="$(cd "$ROOT" && "$F" --check $STYLED)"; then
  ok "$(wc -w <<<"$STYLED") repository sources are formatted"
else
  # Show the formatter rewrite so house-style failures are actionable in CI.
  while IFS= read -r f; do
    [[ -f "$f" ]] || continue
    cp "$f" "$tmp/house-style.before"
    if "$F" "$tmp/house-style.before" >/dev/null 2>&1; then
      if ! cmp -s "$f" "$tmp/house-style.before"; then
        diff -u --label "$f" --label "$f (formatter output)" "$f" "$tmp/house-style.before" || true
      fi
    fi
  done <<< "$out"
  bad "house style" "run bin/capstan fmt on: $out"
fi
cp "$ROOT/tests/fmt/layout.cap" "$tmp/bad.cap"; printf 'int main() { return 0 @ 1; }\n' > "$tmp/lexerr.cap"; cp "$tmp/lexerr.cap" "$tmp/lexerr.keep"
"$F" --check "$tmp/bad.cap" >/dev/null; c1=$?; "$F" "$tmp/lexerr.cap" >/dev/null; c2=$?
if [[ $c1 -eq 1 && $c2 -eq 2 ]] && cmp -s "$tmp/lexerr.cap" "$tmp/lexerr.keep" && cmp -s "$tmp/bad.cap" "$ROOT/tests/fmt/layout.cap"; then ok "--check changes nothing and exits 1; unscannable files are refused and left alone"
else bad "fmt modes" "check exit $c1, refuse exit $c2"; fi
FMT_N=3; COR_N=2; (( FULL )) && { FMT_N=30; COR_N=20; }
if out="$(cd "$ROOT" && $PY tests/fmt/perturb.py "$F" $FMT_N "${FUZZ_SEED:-$RANDOM}" $STYLED 2>&1)"; then ok "$out"; else bad "fmt whitespace fuzz" "$out"; fi
if out="$(cd "$ROOT" && $PY tests/fmt/perturb.py --corrupt "$F" $COR_N "${FUZZ_SEED:-$RANDOM}" $STYLED 2>&1)"; then ok "$out"; else bad "fmt corruption fuzz" "$out"; fi

section "supply chain: SBOM, reproducibility report, release verifier, workflow hardening"
if out="$("$ROOT/tests/supply/test_supply.sh" 2>&1)"; then ok "$(tail -1 <<<"$out")"; grep '^  pass' <<<"$out" | sed 's/^  pass  /      /'
else bad "supply chain" "$(grep -A3 'FAIL' <<<"$out" | head -8)"; fi

section "CWE red-team atlas"
if out="$(CAPSTANC="$C" CC="$CC" $PY "$ROOT/tests/cwe/atlas.py" --write-doc 2>&1)"; then
  doc_current docs/CWE-ATLAS.md "CWE atlas" "$out"
else
  bad "CWE red-team atlas" "$out"
fi

section "CWE catalogue: every CWE 5.0 weakness tested or assessed"
if out="$($PY "$ROOT/tests/cwe/catalogue.py" --write-doc 2>&1)"; then
  doc_current docs/CWE-CATALOGUE.md "CWE catalogue" "$out"
else
  bad "CWE catalogue" "$out"
fi

section "T1: the std import root (import std \"name\"; with --stdlib), C and native backends and stage 0"
mkdir -p "$tmp/stdroot"
if out="$(PY="$PY" CC="$CC" bash "$ROOT/tests/stdroot/run.sh" "$ROOT" "$tmp/stdroot" 2>&1)"; then
  while IFS= read -r line; do ok "${line#ok }"; done <<<"$out"
else
  bad "std import root" "$out"
fi

section "std/fs host operations: directory capabilities (C and native backends, stage 0)"
case "$(uname -s)" in
Linux)
  if out="$($PY "$ROOT/tests/fs/fs_ops.py" "$ROOT" 2>&1)"; then ok "${out#pass  }"; else bad "std/fs host operations" "$out"; fi
  if out="$($PY "$ROOT/tests/fs/fs_ops.py" "$ROOT" --sanitize 2>&1)"; then ok "${out#pass  }"; else bad "std/fs host operations (sanitizers)" "$out"; fi
  if [[ "$(uname -m)" == x86_64 ]]; then
    if out="$($PY "$ROOT/tests/fs/fs_ops.py" "$ROOT" --native 2>&1)"; then ok "${out#pass  }"; else bad "std/fs host operations (native backend)" "$out"; fi
  fi
  if out="$($PY "$ROOT/tests/fs/fs_ops.py" "$ROOT" --big 2>&1)"; then ok "${out#pass  }"; else bad "std/fs large listing" "$out"; fi
  # -DCAP_FS_FORCE_WALK: kept from when Linux resolved with openat2; the walk is now the only
  # resolution on every platform (the exact-name rule needs each component), so these repeat it.
  if out="$($PY "$ROOT/tests/fs/fs_ops.py" "$ROOT" --walk 2>&1)"; then ok "${out#pass  }"; else bad "std/fs host operations (component-wise resolution)" "$out"; fi
  if out="$($PY "$ROOT/tests/fs/fs_ops.py" "$ROOT" --walk --no-rename2 2>&1)"; then ok "${out#pass  } (hard-link fallback for a new file; no exchange, so write without create is refused, -15)"; else bad "std/fs host operations (no renameat2)" "$out"; fi
  if out="$($PY "$ROOT/tests/fs/fs_ops.py" "$ROOT" --walk --sanitize 2>&1)"; then ok "${out#pass  }"; else bad "std/fs host operations (component-wise resolution, sanitizers)" "$out"; fi
  if out="$($PY "$ROOT/tests/fs/fs_ops.py" "$ROOT" --walk --big 2>&1)"; then ok "${out#pass  }"; else bad "std/fs large listing (component-wise resolution)" "$out"; fi
  # Faults made from outside the program (seccomp, /dev/full, a mount namespace without
  # /dev/urandom): the runtime's status for each, or its stop. A fault that cannot be set up fails.
  # The programs are linked as every program is ($CC); the seccomp launcher, a C harness that needs
  # the kernel's headers, which musl's include path lacks, with $HOST_CC.
  if out="$(CAPSTAN_HOST_CC="$HOST_CC" $PY "$ROOT/tests/unit/runtime_faults.py" "$ROOT" "$C" "$CC" $CFLAGS 2>&1)"; then ok "${out#pass  }"; else bad "runtime faults" "$out"; fi
  ;;
Darwin)
  # The C runtime resolves names one component at a time (cap_fs_walk), as on Linux.
  if out="$($PY "$ROOT/tests/fs/fs_ops.py" "$ROOT" 2>&1)"; then ok "${out#pass  }"; else bad "std/fs host operations" "$out"; fi
  if out="$($PY "$ROOT/tests/fs/fs_ops.py" "$ROOT" --sanitize 2>&1)"; then ok "${out#pass  }"; else bad "std/fs host operations (sanitizers)" "$out"; fi
  if out="$($PY "$ROOT/tests/fs/fs_ops.py" "$ROOT" --big 2>&1)"; then ok "${out#pass  }"; else bad "std/fs large listing" "$out"; fi
  ;;
*)
  # Elsewhere host_directory() gives none (no confinement implemented); check exactly that.
  if out="$($PY "$ROOT/tests/fs/fs_ops.py" "$ROOT" --expect-unsupported 2>&1)"; then ok "${out#pass  }"; else bad "std/fs host operations (unsupported platform)" "$out"; fi
  ;;
esac
case "$(uname -s)" in
Linux|Darwin)
  if out="$($PY "$ROOT/tests/fs/fs_ops.py" "$ROOT" --stage0 2>&1)"; then ok "${out#pass  }"; else bad "std/fs host operations (stage 0)" "$out"; fi
  if out="$($PY "$ROOT/tests/fs/fs_escape.py" "$ROOT" 2>&1)"; then ok "${out#pass  }"; else bad "directory capability escapes" "$out"; fi
  # The root issuers and the exact-name rule (SINK-TYPES-PATHS-V0.1, C16).
  if out="$($PY "$ROOT/tests/fs/fs_names.py" "$ROOT" 2>&1)"; then ok "${out#pass  }"; else bad "root issuers and exact names" "$out"; fi
  # Set-ID programs get no operator root; a 0711 directory is passed through as nobody.
  if out="$($PY "$ROOT/tests/fs/fs_privilege.py" "$ROOT" 2>&1)"; then ok "${out#pass  }"; else bad "root issuers under changed privilege" "$out"; fi
  # Decision 18: directories reach programs only as descriptors their launcher opened.
  if out="$($PY "$ROOT/tests/fs/fs_launch.py" "$ROOT" 2>&1)"; then ok "${out#pass  }"; else bad "preopened directories" "$out"; fi
  ;;
esac
# No runtime opens a path from the command line (decision 18): the runtimes' source, on every platform.
if out="$($PY "$ROOT/tests/unit/no_path_opens.py" "$ROOT" 2>&1)"; then ok "${out#pass  }"; else bad "no path opens from the command line" "$out"; fi

section "environment capabilities (C and native backends, stage 0)"
case "$(uname -s)" in
Linux)
  envnat=""; [[ "$(uname -m)" == x86_64 ]] && envnat="--native"
  if out="$($PY "$ROOT/tests/env/env_ops.py" "$ROOT" $envnat 2>&1)"; then ok "${out#pass  }"; else bad "environment capabilities" "$out"; fi
  ;;
Darwin)
  if out="$($PY "$ROOT/tests/env/env_ops.py" "$ROOT" 2>&1)"; then ok "${out#pass  }"; else bad "environment capabilities" "$out"; fi
  ;;
esac

section "lsp"
L="$ROOT/build/capstan-lsp"
LSP_SRC="$(ls "$ROOT"/compiler/{ast,lexer,parser,checker,ranges,codegen,seachest_embed}.cap) $ROOT/lib/seachest/sha256.cap $ROOT/compiler/seachest_pin.cap $ROOT/compiler/privileged_pin.cap $ROOT/build/privileged_table.cap $ROOT/compiler/authority_production.cap $ROOT/tools/lsp.cap"
if "$C" build -o "$tmp/lsp.c" $LSP_SRC >"$tmp/log" 2>&1 && "$CC" $WFLAGS "$tmp/lsp.c" -o "$L.bin" 2>>"$tmp/log"; then
  if [[ ! -s "$tmp/log" ]]; then ok "language server builds with no warnings and no trust(); warning-free C"; else bad "lsp build" "$(head -3 "$tmp/log")"; fi
else bad "lsp build" "$(head -3 "$tmp/log")"; fi
if out="$($PY "$ROOT/tests/lsp/sessions.py" "$L" 2>&1)"; then ok "$out"; else bad "lsp sessions" "$out"; fi
if out="$($PY "$ROOT/tests/stdroot/lsp_std.py" "$L" "$ROOT" 2>&1)"; then ok "${out#ok }"; else bad "lsp: import std" "$out"; fi
if out="$($PY "$ROOT/tests/lsp/seachest.py" "$L" "$ROOT" 2>&1)"; then ok "${out#ok }"; else bad "lsp: Seachest membership" "$out"; fi
LSP_N=40; (( FULL )) && LSP_N=1000
if out="$($PY "$ROOT/tests/lsp/fuzz.py" "$L" $LSP_N "${FUZZ_SEED:-$RANDOM}" 2>&1)"; then ok "$out"; else bad "lsp fuzz" "$out"; fi
if "$CC" $PSAN "$tmp/lsp.c" -o "$tmp/lspsan" 2>/dev/null; then
  out2=""
  if out="$(CAPSTAN_GC_STRESS=200 $PY "$ROOT/tests/lsp/sessions.py" "$tmp/lspsan" 2>&1)" && out2="$(CAPSTAN_GC_STRESS=200 $PY "$ROOT/tests/lsp/fuzz.py" "$tmp/lspsan" 20 "${FUZZ_SEED:-$RANDOM}" 2>&1)"; then
    ok "language server clean under UBSan (trap mode) with GC stress (sessions and fuzzing)"
  else bad "sanitized language server" "$out $out2"; fi
else
  echo "  skip  UBSan in trap mode not available for $HOST_CC"
fi

fi  # shard rest4
if in_shard rest5; then  # shard rest5
if (( FULL )); then
  section "coverage"
  if [[ "$(uname)" != Linux ]] || ! command -v gcov >/dev/null || ! command -v gcc >/dev/null; then echo "  skip  coverage and compiler mutation run on Linux with gcc and gcov"
  elif out="$($PY "$ROOT/tests/coverage.py" --check 2>&1)"; then ok "$(tail -1 <<<"$out")"; echo "$out" | grep '%' | sed 's/^/      /'; else bad "coverage" "$(tail -3 <<<"$out")"; fi

  section "compiler mutation"
  if [[ "$(uname)" != Linux ]]; then echo "  skip  (Linux only)"
  elif out="$($PY "$ROOT/tests/mutate_compiler.py" "${MUTANTS:-24}" "${FUZZ_SEED:-$RANDOM}" compiler/ranges.cap compiler/checker.cap compiler/lexer.cap compiler/parser.cap compiler/codegen.cap 2>&1)"; then ok "$(tail -1 <<<"$out")"
  else bad "compiler mutation" "$(grep SURVIVED <<<"$out" | head -5; tail -1 <<<"$out")"; fi

  section "bench"
  # Capstan's own counters, gated; timed runs, reported (no valgrind: decision 12 of 15 December 2026).
  if out="$("$ROOT/bench/run.sh" 2>&1)"; then ok "benchmark counters within their limits"; echo "$out" | sed 's/^/        /'; else bad "bench" "$out"; fi
fi

section "Capstan-native verification: exact x86-64 emitter encodings and relocations"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/ccam_research_native_x86_encoding_tests.cap" 2>&1)"; then
  ok "exact REX/ModRM/SIB encodings, branches, calls, stack frame and relocation boundaries"
else
  bad "CCAM exact x86-64 emitter verification" "$out"
fi

section "Capstan-native verification: arithmetic expression compilation pipeline"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/ccam_aggregate_expression_tests.cap" 2>&1)"; then
  ok "expression precedence, parentheses, division-by-zero and malformed-input rejection"
else
  bad "CCAM aggregate expression compilation pipeline" "$out"
fi

section "Capstan-native verification: expression variable bindings"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/ccam_aggregate_expression_variables_tests.cap" 2>&1)"; then
  ok "variable lookup, arithmetic binding, duplicate rejection and binding bounds"
else
  bad "CCAM expression variable bindings" "$out"
fi

section "Capstan-native verification: assignment-program execution"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/ccam_aggregate_assignment_program_tests.cap" 2>&1)"; then
  ok "assignment updates, variable reads, malformed assignment and final expression"
else
  bad "CCAM assignment-program execution" "$out"
fi

section "Capstan-native verification: bounded control-flow machine"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/ccam_aggregate_control_machine_tests.cap" 2>&1)"; then
  ok "summation loop, bounded execution fuel, branch validation and arithmetic failure"
else
  bad "CCAM bounded control-flow machine" "$out"
fi

section "Capstan-native verification: control-flow instruction builder"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/ccam_aggregate_control_builder_tests.cap" 2>&1)"; then
  ok "builder loop emission, branch patching and invalid operand rejection"
else
  bad "CCAM control-flow instruction builder" "$out"
fi

section "Capstan-native verification: CCAM arithmetic, typed registers and single-frame evaluator"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/ccam_core.cap" "$ROOT/verification/ccam_core_tests.cap" 2>&1)"; then
  ok "CCAM checked arithmetic, typed registers and single-frame evaluator tests"
else
  bad "CCAM Capstan arithmetic, register validation and evaluator" "$out"
fi

section "Capstan-native verification: precise GC reachability and transactional sweep model"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/gc_model.cap" 2>&1)"; then
  ok "precise roots, transitive/cyclic reachability, pointer-free leaves, invalid graphs, bounded worklist and failure-atomic sweep model"
else
  bad "precise GC reachability and transactional sweep model" "$out"
fi

section "Capstan-native verification: GC handles and immutable object layouts"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/gc_handle_model.cap" 2>&1)"; then
  ok "heap-instance identity, generation checks, nominal descriptors and pointer-map validation"
else
  bad "GC handles and immutable object layouts" "$out"
fi


echo
section "Capstan-native verification: bounded linear-scan register allocation"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/ccam_aggregate_linear_scan_allocator_tests.cap" 2>&1)"; then
  ok "linear-scan interval reuse, register pressure, spills and input validation"
else
  bad "CCAM linear-scan register allocator" "$out"
fi
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/ccam_aggregate_scalar_register_allocation_tests.cap" 2>&1)"; then
  ok "scalar IR live-interval derivation and allocation"
else
  bad "CCAM scalar IR register allocation" "$out"
fi
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/ccam_aggregate_register_allocation_validator_tests.cap" 2>&1)"; then
  ok "independent register allocation collision and spill validation"
else
  bad "CCAM register allocation validator" "$out"
fi

section "Capstan-native verification: aligned stack-frame and spill-slot layout"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/ccam_aggregate_stack_frame_layout_tests.cap" 2>&1)"; then
  ok "spill-slot offsets, stack alignment, bounds and allocator integration"
else
  bad "CCAM stack-frame layout" "$out"
fi

section "Capstan-native verification: x86-64 spill loads and stores"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/ccam_research_native_x86_spill_memory_tests.cap" 2>&1)"; then
  ok "RBP-relative spill load/store disp8 and disp32 encodings"
else
  bad "CCAM x86-64 spill memory encoding" "$out"
fi

section "Capstan-native verification: allocator spill lowering"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/ccam_aggregate_spill_lowering_tests.cap" 2>&1)"; then
  ok "allocator spill assignments lower to validated RBP-relative loads and stores"
else
  bad "CCAM spill lowering" "$out"
fi

section "Capstan-native verification: x86-64 scalar arithmetic encodings"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/ccam_research_native_x86_scalar_ops_tests.cap" 2>&1)"; then
  ok "ADD/SUB/IMUL and signed MOV-immediate encodings"
else
  bad "CCAM x86-64 scalar arithmetic encodings" "$out"
fi

section "Capstan-native verification: scalar IR to x86-64 lowering"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/ccam_aggregate_scalar_native_emit_tests.cap" 2>&1)"; then
  ok "scalar constants, add/subtract/multiply and explicit unsupported-operation rejection"
else
  bad "CCAM scalar native lowering" "$out"
fi


section "Capstan-native verification: 80-module research batch integration and adversarial boundaries"
if out="$( "$ROOT/bin/capstan" test "$ROOT/verification/ccam_research_batch_80_tests.cap" 2>&1)"; then
  ok "80 research modules compile together; expression, AST, IR, arithmetic, UTF-8 and x86-64 boundary tests"
else
  bad "80-module research batch integration" "$out"
fi

section "capstan debug and capstan profile: ASLR and DEP left on, the launcher in between"
# Decision 12 of 15 December 2026: the tools fit the rule. The exact command lines are checked
# everywhere; where gdb (or lldb) is installed, programs also run under it. In CI on Linux gdb is
# installed (ci.yml), and its absence fails the check.
if out="$($PY "$ROOT/tests/tools/debug_profile.py" "$ROOT" 2>&1)"; then
  grep '^skip' <<<"$out" | sed 's/^/  /' || true; ok "$(tail -1 <<<"$out")"
else bad "capstan debug and profile" "$out"; fi

section "demos: every demo checks under --strict; Windward, Purser and The Last Albatross run headless"
# The demo, file and library list mirrors demos/run.sh; keep the two in step. Only the three whose check mode needs no
# display, network, image tools or media encoder run here; the rest are built and checked.
for d in "windward windward.cap" "horizon Horizon.cap lib/keel/mesh.cap" "last-light LastLight.cap lib/keel/mesh.cap" \
         "purser Purser.cap" "aldis Aldis.cap" "chartroom Chartroom.cap"; do
  read -r dname dfile dlib <<<"$d"
  if out="$("$C" check --strict --stdlib "$ROOT/lib/std" "$ROOT"/lib/shroud/*.cap ${dlib:+"$ROOT/$dlib"} "$ROOT/demos/$dname/$dfile" 2>&1)"; then ok "demo $dname checks under --strict"
  else bad "demo $dname checks under --strict" "$out"; fi
done
if out="$("$C" check --strict "$ROOT/demos/last-albatross/Film.cap" 2>&1)"; then ok "demo last-albatross checks under --strict"
else bad "demo last-albatross checks under --strict" "$out"; fi
if [[ "$(uname -s)" == "Linux" ]]; then
  for d in windward purser last-albatross; do
    if out="$(cd "$ROOT" && bash demos/run.sh "$d" check 2>&1)"; then ok "demo $d runs headless (demos/run.sh $d check)"
    else bad "demo $d runs headless" "$out"; fi
  done
fi

fi  # shard rest5
echo "$pass passed, $fail failed$([[ "$SHARD" != all ]] && echo " (shard $SHARD)")"
[[ $fail -eq 0 ]]
