#!/bin/zsh -f
# bin/capstan-launch for a Mac, which has no Python of its own but has zsh: run a Capstan program with the
# directories its command line names already open (decision 18). The rules, and what the program is given, are
# written at the top of bin/capstan-launch; tests/mac/launch.py holds the two against each other.
#
#   capstan-launch.zsh [--command-words N] PROGRAM [ARG...]
#
# Only zsh itself does the work: no other program is started before PROGRAM takes this one's place, with the same
# process number. Bytes are bytes here, whatever the locale (no_multibyte), and numbers have 64 bits.
emulate -R zsh
setopt no_multibyte no_unset no_glob no_nomatch

fail() { print -ru2 -- "capstan-launch: $1"; exit 126 }

typeset -i words=1
if [[ ${1-} == --command-words ]]; then
  [[ ${2-} == <1-16> ]] || fail "--command-words needs a count from 1 to 16"
  words=$2
  shift 2
fi
(( $# >= words )) || fail "usage: capstan-launch [--command-words N] PROGRAM [ARG...]"
typeset -a command args
command=("${(@)argv[1,words]}")
args=("${(@)argv[words+1,-1]}")

# SipHash-1-3 with key 0 of $1, as 16 hexadecimal digits in $digest. zsh shifts copies of the sign in from the left
# (>>), so each turn of a word masks them away.
digest=
siphash13() {
  local -i 10 v0=0x736f6d6570736575 v1=0x646f72616e646f6d v2=0x6c7967656e657261 v3=0x7465646279746573
  local -i 10 n=${#1} i k m rounds
  local data=$1 c=
  for (( i = 0; i <= n; i += 8 )); do
    m=0
    for (( k = 0; k < 8 && i + k < n; k++ )); do
      c=$data[i+k+1]
      (( m |= (#c & 255) << (8 * k) ))
    done
    (( i + 8 > n )) && (( m |= (n & 255) << 56 ))
    (( v3 ^= m ))
    _round
    (( v0 ^= m ))
  done
  (( v2 ^= 255 ))
  _round; _round; _round
  (( m = v0 ^ v1 ^ v2 ^ v3 ))
  digest=${(l:8::0:)$(( [##16] (m >> 32) & 0xffffffff ))}${(l:8::0:)$(( [##16] m & 0xffffffff ))}
}
_round() {
  (( v0 += v1, v1 = (v1 << 13) | ((v1 >> 51) & 0x1fff), v1 ^= v0, v0 = (v0 << 32) | ((v0 >> 32) & 0xffffffff) ))
  (( v2 += v3, v3 = (v3 << 16) | ((v3 >> 48) & 0xffff), v3 ^= v2 ))
  (( v0 += v3, v3 = (v3 << 21) | ((v3 >> 43) & 0x1fffff), v3 ^= v0 ))
  (( v2 += v1, v1 = (v1 << 17) | ((v1 >> 47) & 0x1ffff), v1 ^= v2, v2 = (v2 << 32) | ((v2 >> 32) & 0xffffffff) ))
}

# A standard stream that is closed is opened on /dev/null, so that no directory is passed in its place.
{ : <&0 } 2>/dev/null || exec 0<>/dev/null
{ : >&1 } 2>/dev/null || exec 1<>/dev/null
{ : >&2 } 2>/dev/null || exec 2<>/dev/null

typeset -A opened           # the text opened: its descriptor, or -1
typeset -i handle
open_directory() {
  if (( ${+opened[$1]} )); then handle=$opened[$1]; return; fi
  handle=-1
  # A name that begins with nothing special to `[[ -d`; the redirection takes any text as a name.
  if [[ -d $1 && -r $1 ]]; then
    local fd=
    { exec {fd}<$1 } 2>/dev/null || fd=
    [[ -n $fd ]] || fail "the directory cannot be opened, or there are too many to pass"
    (( fd > 2 )) || fail "a directory was opened below descriptor 3"
    handle=$fd
  fi
  opened[$1]=$handle
}

typeset -a entries
typeset -i i
text=
for (( i = 0; i < $#args; i++ )); do
  a=$args[i+1]
  text+="${#a}:$a"
  (( ${#a} > 0 && ${#a} <= 4096 )) || continue
  open_directory "$a"
  (( handle >= 0 )) && entries+=("$i:d:$handle")
  [[ $a == */ ]] && continue             # no last name: host_arg_parent gives none
  if [[ $a == */* ]]; then open_directory "${a%/*}/"; else open_directory .; fi
  (( handle >= 0 )) && entries+=("$i:p:$handle")
done
unset CAPSTAN_PREOPENS
if (( $#entries )); then
  siphash13 "$text"
  value="$$:${(L)digest};${(j:,:)entries}"
  (( ${#value} <= 65536 )) || fail "too many directories to pass (CAPSTAN_PREOPENS would be over 64 KiB)"
  export CAPSTAN_PREOPENS=$value
fi
# exec itself would end with another status
[[ $command[1] == */* && -x $command[1] && ! -d $command[1] || $command[1] != */* && -n ${commands[$command[1]]-} ]] || fail "cannot run $command[1]"
exec -- "${(@)command}" "${(@)args}"
