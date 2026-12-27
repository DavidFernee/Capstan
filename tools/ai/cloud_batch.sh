#!/bin/bash
# One batch of week 1 in the cloud: one round on each run, in parallel. Weights are written on local
# disk (the shared project folder does not support the writer's safe replace) and copied to
# /mnt/project-files/ai/training/runs after each batch, from where a new container carries on.
BASE=/home/user/ai-training
KEEP=/mnt/project-files/ai/training
SRC=/home/user/Capstan
STEPS=${1:-250000}
mkdir -p "$BASE/runs" "$KEEP/runs"
for d in "$KEEP"/runs/*/; do [ -d "$d" ] && [ ! -d "$BASE/runs/$(basename "$d")" ] && cp -r "$d" "$BASE/runs/"; done
cd "$SRC" || exit 1
[ -x build/capstan-ai-train ] || bin/capstan build lib/std/num.cap lib/ai/corpus.cap lib/ai/model.cap tools/ai/train.cap -o build/capstan-ai-train --release
for spec in "lr6-s1 1 6" "lr6-s2 2 6" "lr7-s3 3 7" "lr7-s4 4 7"; do
  set -- $spec; name=$1; seed=$2; rate=$3; dir=$BASE/runs/$name; mkdir -p "$dir"
  (
    done=$(grep -c ', held-out bits per byte:' "$dir/log.txt" 2>/dev/null); done=${done:-0}
    if (( done < 32 )); then
      out=$(timeout 580 python3 -I -S bin/capstan-launch build/capstan-ai-train "$SRC" "$dir" 1 "$STEPS" $((seed*1000+done)) "$rate" 2>&1)
      echo "$out" | sed "s/^round 1 of 1, /round $((done+1)): /; s/^/$(date -u '+%Y-%m-%d %H:%M UTC') /" >> "$dir/log.txt"
    fi
  ) &
done
wait
for d in "$BASE"/runs/*/; do mkdir -p "$KEEP/runs/$(basename "$d")"; cp "$d"* "$KEEP/runs/$(basename "$d")/"; done
