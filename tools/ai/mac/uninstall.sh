#!/bin/bash
# Removes what tools/ai/mac/install.sh made outside ~/Capstan/capstan-ai, after stopping the runner.
BASE="$HOME/Capstan/capstan-ai"
touch "$BASE/STOP"
launchctl bootout "gui/$(id -u)/au.capstan.ai.runner" 2>/dev/null
pkill -f "$BASE/src/build/capstan-ai"
rm -f "$HOME/Library/LaunchAgents/au.capstan.ai.runner.plist"
rm -rf "$HOME/Desktop/Capstan AI.app" "$HOME/Desktop/Stop Capstan AI.app" "$HOME/Desktop/Start Capstan AI.app"
echo "removed; the runs and their weights are still in $BASE"
