#!/bin/bash
# Capstan AI's unattended runner on the MacBook (tools/ai/mac/runner.sh).
#
# Runs the current week of the programme (tools/ai/mac/programme.txt) by itself, with no Claude
# session connected: training runs one round at a time, each round saving its weights, so a run
# carries on after the runner stops, the Mac restarts or it sleeps. Once a day it scores the
# exercises. After every round it rewrites dashboard.html.
#
# Limits: everything it reads and writes is under BASE (~/Capstan/capstan-ai); it opens no network
# connection; it uses at most (cores - 2) workers, and at most 4. It stops between rounds when
# BASE/STOP exists (the Stop app on the desktop makes it).
set -u
BASE="${CAPSTAN_AI_BASE:-$HOME/Capstan/capstan-ai}"
SRC="$BASE/src"
RUNS="$BASE/runs"
cd "$SRC" || exit 1
mkdir -p "$RUNS" "$BASE/exercises"

stamp() { date '+%Y-%m-%d %H:%M'; }
status() { printf '%s\n' "$(stamp)  $*" > "$BASE/status.txt"; dashboard; }
dashboard() { python3 -I -S "$SRC/bin/capstan-launch" "$SRC/build/capstan-ai-dashboard" "$BASE" >/dev/null 2>&1 || true; }

ncpu=$(sysctl -n hw.ncpu 2>/dev/null || echo 4)
workers=$((ncpu - 2)); (( workers > 4 )) && workers=4; (( workers < 1 )) && workers=1

# Week 1 (from tools/ai/mac/programme.txt): the stage 1a model, four runs, 16 rounds of 500,000 steps.
# name seed rate rounds steps
RUNS_WEEK1=$'lr6-s1 1 6 16 500000\nlr6-s2 2 6 16 500000\nlr7-s3 3 7 16 500000\nlr7-s4 4 7 16 500000'


train_worker() {
  local name=$1 seed=$2 rate=$3 rounds=$4 steps=$5 dir="$RUNS/$1"
  mkdir -p "$dir"
  while [[ ! -e "$BASE/STOP" ]]; do
    local done; done=$(grep -c ', held-out bits per byte:' "$dir/log.txt" 2>/dev/null || true); done=${done:-0}
    (( done >= rounds )) && { echo "$(stamp) finished: $rounds rounds" >> "$dir/log.txt"; break; }
    echo "$(stamp) round $((done + 1)) of $rounds starting" >> "$dir/log.txt"
    nice -n 10 "$SRC/bin/capstan-ai" train "$dir" 1 "$steps" "$((seed * 1000 + done))" "$SRC" "$rate" 2>&1 \
      | sed "s/^round 1 of 1, /round $((done + 1)): /; s/^/$(stamp) /" >> "$dir/log.txt"
    dashboard
  done
}

exercise_worker() {
  while [[ ! -e "$BASE/STOP" ]]; do
    local day; day=$(date +%Y-%m-%d)
    local dir="$BASE/exercises/$day"
    if [[ ! -e "$dir/log.txt" ]]; then
      mkdir -p "$dir"
      echo "$(stamp) exercises, our own model alone, 4 attempts each" >> "$dir/log.txt"
      nice -n 10 "$SRC/bin/capstan-ai" exercises 4 "$SRC/tests/ai-exercises" >> "$dir/log.txt" 2>&1
      echo "$(stamp) done" >> "$dir/log.txt"
      dashboard
    fi
    for _ in $(seq 60); do [[ -e "$BASE/STOP" ]] && break; sleep 60; done
  done
}

status "week 1 running: $workers training workers, exercises once a day"
i=0
while IFS=' ' read -r name seed rate rounds steps; do
  (( i >= workers )) && break
  train_worker "$name" "$seed" "$rate" "$rounds" "$steps" &
  i=$((i + 1))
done <<< "$RUNS_WEEK1"
exercise_worker &
wait
if [[ -e "$BASE/STOP" ]]; then status "stopped by the Stop app; open Start Capstan AI to carry on"; else status "week 1 finished; waiting for week 2's code"; fi
