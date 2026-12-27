#!/bin/zsh -f
# The check that only a Mac can make: tests/mac/bundle.py packs this with a program that says hello, the compiler, its
# sources and the tests, and what each test must say. Nothing but what macOS ships with is used, nothing outside this
# folder is written, and the only network is this machine's own (127.0.0.1 and ::1).
#
#   ./on_a_mac.zsh [TIMES]   each step says whether it passed; it stops at a step that the next ones need. What several
#                            threads do at once is run TIMES times (20)
emulate -R zsh
cd -- "${0:A:h}" || exit 1
export LC_ALL=C
unset CAPSTAN_MAX_HEAP
mkdir -p out
capstanc() { ./bin/capstan-launch.zsh ./capstanc "$@" }

# One test, for step 6, which runs several at a time.
one() {
  local name=$1 made=out/${1//\//_}
  capstanc native --macos -o $made --rt lib/native/rt.cap tests/$name >$made.log 2>&1 || { print -r -- "   FAIL $name: $(head -c 300 $made.log)"; return; }
  chmod 755 $made
  if [[ $name == runtime/heap_limit.cap ]]; then export CAPSTAN_MAX_HEAP=64M; fi
  ./$made </dev/null >$made.said 2>&1
  local code=$?
  { print -- "ended with $code"; sort $made.said } >$made.log
  if cmp -s $made.log expected/${name//\//_}; then print -- "ok"; else print -r -- "   FAIL $name: $(diff $made.log expected/${name//\//_} | head -c 600)"; fi
  rm -f $made $made.said
}
if [[ ${1-} == --one ]]; then one $2; exit; fi

typeset -i failed=0 times=${1:-20}

print -- "macOS $(sw_vers -productVersion) $(uname -m), $(sysctl -n hw.ncpu) cores"
print -- "1. the file, as codesign reads it"
codesign -dvv hello 2>&1 | grep -E 'Identifier|CodeDirectory|Signature' | sed 's/^/   /'
if codesign --verify --strict hello 2>&1 && codesign --verify --strict capstanc 2>&1; then print -- "   pass"; else print -- "   FAIL"; failed+=1; fi

print -- "2. hello"
said=$(./hello 2>&1); code=$?
if [[ $said == "hello from Capstan" && $code == 7 ]]; then print -- "   pass"; else print -r -- "   FAIL: ended with $code and said: $said"; exit 1; fi

print -- "3. a changed file is not run"
cp hello out/changed
printf 'X' | dd of=out/changed bs=1 seek=20000 conv=notrunc 2>/dev/null
said=$( (./out/changed) 2>&1 ); code=$?
if [[ $code == 137 ]]; then print -- "   pass (killed)"; else print -r -- "   FAIL: ended with $code and said: $said"; failed+=1; fi

print -- "4. the compiler"
said=$(capstanc check tests/hello.cap 2>&1); code=$?
if (( code == 0 )); then print -- "   pass"; else print -r -- "   FAIL: ended with $code and said: $said"; exit 1; fi

print -- "5. the compiler compiles itself"
sources=(${(f)"$(<sources)"})
time (capstanc native --macos -o out/capstanc --rt lib/native/rt.cap $sources) || { print -- "   FAIL"; exit 1; }
if cmp capstanc out/capstanc; then print -- "   pass: the very same file, $(shasum -a 256 out/capstanc | cut -c1-16)"; else print -- "   FAIL: another file"; failed+=1; fi

print -- "6. the language's tests, each built and run here"
results=$(print -l -- expected/*(:t) | sed 's/_/\//' | xargs -P 6 -n 1 ./on_a_mac.zsh --one)
print -r -- "$results" | grep -v '^ok$'
passed=$(print -r -- "$results" | grep -c '^ok$')
all=$(print -l -- expected/*(:t) | wc -l)
print -- "   $((passed)) of $((all)) pass"
(( passed == all )) || failed+=1

print -- "7. the order of memory accesses that threads rely on"
for i in 1 2 3 4 5; do
  said=$(./litmus 2>&1); code=$?
  print -r -- "   ${said//$'\n'/, }"
  case $code in
    (0) print -- "   pass" ;;
    (4) print -- "   FAIL: the threads never showed the order that the processor may choose, so this says nothing"; failed+=1 ;;
    (*) print -- "   FAIL: ended with $code"; failed+=1 ;;
  esac
done

print -- "8. actors and the network, $times times"
if (cd more && perl run.pl $times | sed 's/^/   /'; exit $pipestatus[1]); then print -- "   pass"; else print -- "   FAIL"; failed+=1; fi

print -- "9. shared memory, and a window for four seconds"
for f in shared*(*); do
  said=$(./$f 2>&1); code=$?
  if [[ $said == 0 && $code == 0 ]]; then print -- "   pass: $f"; else print -r -- "   FAIL: $f ended with $code and said: $said"; failed+=1; fi
done
said=$(./window --exit-after 4000 2>&1); code=$?
print -r -- "   ${said//$'\n'/, }"
if [[ $code == 0 && $said == *"frames "[1-9]* ]]; then print -- "   pass, if you saw it"; else print -- "   FAIL: ended with $code"; failed+=1; fi

print -- "faults: $failed"
exit $(( failed > 0 ))
