#!/bin/sh
# Many people at once: whole, dressed, and laid light. One line each on standard input: NUMBER WOMAN HOME OTHER (see programs/whole.cap), and for somebody at work a fifth, the set of colours of their uniform.
# WAYS, if set, is a folder of NUMBER.kfg, how each holds themselves, so that their sleeves hang (lay.py).
#   people.sh BUILT OUT < list       BUILT: what make.sh made. Gives OUT/NUMBER.klp and its two pictures; who is there already is left alone.
# About five minutes of one core and up to 6 GB each for the whole person, two at a time; then two minutes to lay them, one after another. OUT/whole keeps what they were laid from.
set -eu
H=$(cd "$(dirname "$0")" && pwd); B=$(cd "$1" && pwd); mkdir -p "$2/whole"; O=$(cd "$2" && pwd); export H B O CAPSTAN_MAX_HEAP="${CAPSTAN_MAX_HEAP:-6200000000}"; L=$(mktemp); trap 'rm -f "$L"' EXIT; grep -E '^[0-9]' > "$L"
xargs -P"${WORKERS:-2}" -L1 -a "$L" sh -c 'cd "$O/whole"; [ -s $1.kwn ] || { { [ -s $1.kfg ] || { "$B/whole" $1 $2 $3 $4 > $1.part && mv $1.part $1.kfg; }; } && body=$("$B/whole" $1 $2 $3 $4 body) && { [ -n "${5:-}" ] && "$B/uniform" $5 $body || "$B/packed" $1 800 $body 1000000; } > $1.cloth && mv $1.cloth $1.kwn || echo "$1: not made" >&2; }' one & all=$!
while :; do
    over=1; kill -0 $all 2>/dev/null && over=0
    while read -r n _; do if [ -s "$O/whole/$n.kwn" ] && [ ! -s "$O/$n.klp" ] && [ ! -e "$O/whole/$n.bad" ]; then python3 "$H/lay.py" "$O/whole/$n.kfg" "$O/whole/$n.kwn" "$O/$n" $([ -s "${WAYS:-}/$n.kfg" ] && echo "$WAYS/$n.kfg") 2> "$O/whole/$n.log" || { echo "$n: not laid" >&2; touch "$O/whole/$n.bad"; }; fi; done < "$L"
    [ $over = 0 ] || break; sleep 5
done
