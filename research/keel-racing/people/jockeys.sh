#!/bin/sh
# The jockeys, made from the newest shared people.     jockeys.sh TREE BUILT OUT [WHO...]
# TREE: a checkout of the branch that has everybody's newest people joined (claude/project-thread-e10wh9, #1419; made with 5687660ff). BUILT: this folder's build, after page.sh has made the
# horses and seats. OUT: where the page's files go. Two at a time unless WORKERS says otherwise; about 12 minutes each.
set -eu
R=$(cd "$(dirname "$0")/.." && pwd); T=$(cd "$1" && pwd); B=$(cd "$2" && pwd); mkdir -p "$3" "$B/men"; O=$(cd "$3" && pwd); shift 3
[ -x "$B/jockey_from" ] || (
    cd "$T"; mkdir -p build/racing; cp "$R/lib/perch.cap" "$R/programs/jockey_down.cap" build/racing/
    N=research/keel-athletes; . $N/sources.sh
    build/capstanc build --release --root . -o "$B/jockey_from.c" $(leaving "scenes sports three crowd feeling tape touch gait outline likeness holding" $LEAN_) build/racing/perch.cap build/racing/jockey_down.cap
    tools/capstan-cc -O2 -std=gnu11 -w -Iruntime "$B/jockey_from.c" -o "$B/jockey_from" -lm )
export B O R; [ $# -gt 0 ] || set -- $(seq 0 23)
printf '%s\n' "$@" | xargs -P"${WORKERS:-2}" -I{} sh -c '[ -s "$O/{}.bin" ] && exit 0; cd "$B/seats$(({}%3))"; "$B/jockey_from" {} > "$B/men/{}.txt" && python3 -W ignore "$R/web/riders.py" "$O/{}.bin" "$B/men/{}.txt" && { [ -n "${KEEP:-}" ] || rm "$B/men/{}.txt"; }; date'
