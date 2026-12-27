#!/bin/sh
# The people who come to the Cup, made into light figures by research/keel-people, in clothes that programs here choose (racewear.cap).
#   racegoers.sh TREE BUILT OUT < racegoers.txt
# TREE: a checkout of the branch that has everybody's newest people and clothes joined (claude/project-thread-e10wh9, #1419; made with 5687660ff). BUILT: where the programs go.
# KEEP=1 keeps what each was laid from, so that they can be laid again in a minute.
# racegoers.txt has a line each: NUMBER WOMAN HOME OTHER, as research/keel-people/people.sh has them. Two at a time, up to 6 GB each; about 8 minutes a person.
set -eu
H=$(cd "$(dirname "$0")" && pwd); T=$(cd "$1" && pwd); mkdir -p "$2" "$3/whole"; B=$(cd "$2" && pwd); O=$(cd "$3" && pwd); K="$T/research/keel-people"
[ -x "$B/whole" ] || "$K/make.sh" "$T" "$B"
[ -x "$B/racewear" ] || (
    cd "$T"; mkdir -p build/people; cp "$H/racewear.cap" build/people/
    N=research/keel-athletes; . $N/sources.sh; M=research/keel-modern; . $M/sources.sh
    build/capstanc build --strict --release --root . -o "$B/racewear.c" $(leaving moments $PACKED) build/people/racewear.cap
    tools/capstan-cc -O2 -std=gnu11 -w -Iruntime "$B/racewear.c" -o "$B/racewear" -lm )
export B O K CAPSTAN_MAX_HEAP="${CAPSTAN_MAX_HEAP:-6200000000}"
grep -E '^[0-9]' | xargs -P"${WORKERS:-2}" -L1 sh -c 'cd "$O/whole"; [ -s ../$1.klp ] && exit 0
    [ -s $1.kfg ] || { "$B/whole" $1 $2 $3 $4 > $1.part && mv $1.part $1.kfg; }
    body=$("$B/whole" $1 $2 $3 $4 body); "$B/racewear" $1 $body > $1.cloth && mv $1.cloth $1.kwn && python3 "$K/lay.py" $1.kfg $1.kwn ../$1 2> $1.log && { [ -n "${KEEP:-}" ] || rm -f $1.kfg $1.kwn; } || echo "$1: not made" >&2; date' one
