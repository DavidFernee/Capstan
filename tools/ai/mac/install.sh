#!/bin/bash
# Installs Capstan AI's unattended runner and its desktop apps on the MacBook (tools/ai/mac/install.sh).
# Run from BASE/src after `make bootstrap`. BASE is ~/Capstan/capstan-ai.
#
# It builds the programs, writes BASE/programme.txt, and makes, outside BASE, only:
#   ~/Library/LaunchAgents/au.capstan.ai.runner.plist   starts the runner at login and after a crash
#   ~/Desktop/Capstan AI.app                          opens the dashboard
#   ~/Desktop/Stop Capstan AI.app                     stops the runner between rounds
#   ~/Desktop/Start Capstan AI.app                    starts it again
# tools/ai/mac/uninstall.sh removes all four.
set -euo pipefail
BASE="$HOME/Capstan/capstan-ai"
SRC="$BASE/src"
cd "$SRC"
bin/capstan build lib/std/text.cap tools/ai/mac/dashboard.cap -o build/capstan-ai-dashboard --release
bin/capstan build lib/std/num.cap lib/ai/corpus.cap lib/ai/model.cap tools/ai/train.cap -o build/capstan-ai-train --release
bin/capstan build lib/ai/corpus.cap lib/ai/fixed.cap lib/ai/ngram.cap lib/ai/generate.cap lib/ai/helper.cap tools/ai/capstan_ai.cap -o build/capstan-ai --release
cp tools/ai/mac/programme.txt "$BASE/programme.txt"
rm -f "$BASE/STOP"

PLIST="$HOME/Library/LaunchAgents/au.capstan.ai.runner.plist"
mkdir -p "$HOME/Library/LaunchAgents"
cat > "$PLIST" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>au.capstan.ai.runner</string>
  <key>ProgramArguments</key><array><string>/bin/bash</string><string>$SRC/tools/ai/mac/runner.sh</string></array>
  <key>WorkingDirectory</key><string>$SRC</string>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><dict><key>SuccessfulExit</key><false/></dict>
  <key>ProcessType</key><string>Background</string>
  <key>LowPriorityIO</key><true/>
  <key>StandardOutPath</key><string>$BASE/runner.log</string>
  <key>StandardErrorPath</key><string>$BASE/runner.log</string>
</dict></plist>
PL

osacompile -o "$HOME/Desktop/Capstan AI.app" -e "do shell script \"python3 -I -S '$SRC/bin/capstan-launch' '$SRC/build/capstan-ai-dashboard' '$BASE' >/dev/null 2>&1; open '$BASE/dashboard.html'\""
osacompile -o "$HOME/Desktop/Stop Capstan AI.app" -e "do shell script \"touch '$BASE/STOP'; launchctl bootout gui/\$(id -u)/au.capstan.ai.runner 2>/dev/null; pkill -f '$BASE/src/build/capstan-ai' ; true\"" -e "display dialog \"Capstan AI has stopped. Each run keeps its last saved round.\" buttons {\"OK\"} default button 1"
osacompile -o "$HOME/Desktop/Start Capstan AI.app" -e "do shell script \"rm -f '$BASE/STOP'; launchctl bootstrap gui/\$(id -u) '$PLIST' 2>/dev/null || launchctl kickstart -k gui/\$(id -u)/au.capstan.ai.runner; true\"" -e "display dialog \"Capstan AI is training. Open Capstan AI on the desktop to watch it.\" buttons {\"OK\"} default button 1"

launchctl bootout "gui/$(id -u)/au.capstan.ai.runner" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"
echo "installed; the runner is starting"
