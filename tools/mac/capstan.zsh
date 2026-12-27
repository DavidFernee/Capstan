#!/bin/zsh -f
# capstan on a Mac, as tools/mac/pack.py installs it: Capstan's everyday commands with what macOS ships with, so no
# Python, C compiler or developer tools. bin/capstan is the same front end for a checkout, which needs them.
#
#   capstan run   file.cap... [--release] [--strict] [-- program args]
#   capstan build file.cap... -o program [--release] [--strict]
#   capstan test  file.cap... [--release] [--strict]
#   capstan check file.cap... [--release] [--strict]
#   capstan fmt   file.cap... [--check]
#   capstan lsp
#   capstan version
emulate -R zsh
setopt no_unset no_glob no_nomatch pipe_fail

home=${0:A:h:h}
launch=$home/bin/capstan-launch
stop() { print -ru2 -- "capstan: $1"; exit 2 }

(( $# )) || stop "usage: capstan (run|build|test|check|fmt|lsp|version) file.cap... [-o program] [--release] [--strict]"
cmd=$1
shift
case $cmd in
  version|--version) exec $launch $home/libexec/capstanc --version ;;
  fmt) exec $launch $home/libexec/capstanfmt "$@" ;;
  lsp) exec $launch $home/libexec/capstan-lsp --stdlib $home/lib/std "$@" ;;
  run|build|test|check) ;;
  *) stop "$cmd is not one of the commands here: run, build, test, check, fmt, lsp, version" ;;
esac

typeset -a files flags given tests
out=
while (( $# )); do
  case $1 in
    -o) (( $# >= 2 )) && [[ -n $2 && $cmd == build ]] || stop "-o names the program that capstan build makes"
        out=$2; shift 2 ;;
    --release|--strict|--keep-checks) flags+=("$1"); shift ;;
    --) shift; [[ $cmd == run ]] || (( $# == 0 )) || stop "only capstan run takes a program's arguments"
        given=("$@"); break ;;
    -*) stop "there is no option $1" ;;
    *) files+=("$1"); shift ;;
  esac
done
(( $#files )) || stop "no .cap file was named"
[[ $cmd != build || -n $out ]] || stop "capstan build needs -o program"
[[ $cmd != test ]] || tests=(--tests)
[[ $cmd != check ]] || exec $launch $home/libexec/capstanc check --stdlib $home/lib/std "${(@)flags}" "${(@)files}"

# The program records each source's name for its messages, as a path beneath this directory, so that the same sources
# make the same program wherever they are.
here=$PWD:A
typeset -a sources
for file in "${(@)files}"; do
  [[ $file != $here/* ]] || file=${file#$here/}
  [[ $file != $PWD/* ]] || file=${file#$PWD/}
  [[ $file != /* ]] || stop "a source must be beneath the current directory: $file"
  while [[ $file == ./* ]]; do file=${file#./}; done
  sources+=("$file")
done

# mktemp makes a directory that only its owner can enter.
made=$(mktemp -d) || exit 1
trap 'rm -rf -- $made' EXIT
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM
$launch $home/libexec/capstanc native --macos "${(@)tests}" -o $made/program --rt $home/lib/native/rt.cap --stdlib $home/lib/std \
  --root $here "${(@)flags}" "${(@)sources}" || exit
chmod 755 $made/program || exit 1
if [[ $cmd == build ]]; then
  # A new file takes the old one's name: macOS remembers the signature of a file that it has run, and kills one that is
  # written over.
  mv -f -- $made/program "$out" || exit 1
  exit 0
fi
if [[ $cmd == test ]]; then
  # The program lists its tests, and runs the one whose number is in CAPSTAN_TEST: each in a process of its own.
  typeset -i i=0 failed=0
  unset CAPSTAN_TEST
  names=$($launch $made/program) || stop "the tests cannot be listed"
  for name in "${(@f)names}"; do
    if CAPSTAN_TEST=$i $launch $made/program; then print -r -- "  pass  $name"; else print -r -- "  FAIL  $name"; failed+=1; fi
    i+=1
  done
  print -- "$i test(s), $failed failed"
  exit $(( failed > 0 ))
fi
$launch $made/program "${(@)given}"
