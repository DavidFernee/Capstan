#!/bin/bash
# Installs Capstan AI's unattended runner and its desktop apps on the MacBook (tools/ai/mac/install.sh).
# BASE is ~/Capstan/capstan-ai. Put this branch's source in BASE/src (the public tarball from GitHub,
# untarred and renamed), then run `bash BASE/src/tools/ai/mac/install.sh`. It needs no developer
# tools: the programs are built by Capstan's own Mac compiler, which the "Compile Capstan natively
# for Apple Silicon Macs" work keeps in BASE/mac-native/capstan-mac (CAPSTAN_MAC overrides it). That
# folder is only read; the programs and the launcher go into BASE/bin.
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
MAC="${CAPSTAN_MAC:-$BASE/mac-native/capstan-mac}"
BIN="$BASE/bin"
mkdir -p "$BIN"
cp "$MAC/bin/capstan-launch.zsh" "$BIN/capstan-launch.zsh"
chmod 755 "$BIN/capstan-launch.zsh"
# The newest Mac toolchain (round3/home, with bin/capstan) builds programs about twice as fast as the
# first compiler; it is used when present (CAPSTAN_MAC_HOME overrides it).
HOME_TC="${CAPSTAN_MAC_HOME:-$BASE/mac-native/round3/home}"
build() { # OUT FILES...
  local out=$1; shift
  if [[ -x "$HOME_TC/bin/capstan" ]]; then
    "$HOME_TC/bin/capstan" build "$@" -o "$BIN/$out" --release
  else
    (cd "$MAC" && ./bin/capstan-launch.zsh ./capstanc native --macos --release --stdlib "$SRC/lib/std" \
       -o "$BIN/$out" --rt lib/native/rt.cap "$@")
  fi
  chmod 755 "$BIN/$out"
}
build capstan-ai-dashboard "$SRC/lib/std/text.cap" "$SRC/tools/ai/mac/dashboard.cap"
build capstan-ai-train "$SRC/lib/std/num.cap" "$SRC/lib/ai/corpus.cap" "$SRC/lib/ai/model.cap" "$SRC/tools/ai/train.cap"
cd "$SRC"
cp tools/ai/mac/programme.txt "$BASE/programme.txt"
rm -f "$BASE/STOP"

PLIST="$HOME/Library/LaunchAgents/au.capstan.ai.runner.plist"
# ProcessType Standard, not Background: macOS runs Background jobs on the efficiency cores only, where
# round 1 of week 1 took over three times as long as on the performance cores. The workers still run
# at nice 10, so anything David runs comes first.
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
  <key>ProcessType</key><string>Standard</string>
  <key>LowPriorityIO</key><true/>
  <key>StandardOutPath</key><string>$BASE/runner.log</string>
  <key>StandardErrorPath</key><string>$BASE/runner.log</string>
</dict></plist>
PL

osacompile -o "$HOME/Desktop/Capstan AI.app" -e "do shell script \"'$BIN/capstan-launch.zsh' '$BIN/capstan-ai-dashboard' '$BASE' >/dev/null 2>&1; open '$BASE/dashboard.html'\""
osacompile -o "$HOME/Desktop/Stop Capstan AI.app" -e "do shell script \"touch '$BASE/STOP'; launchctl bootout gui/\$(id -u)/au.capstan.ai.runner 2>/dev/null; pkill -f '$BIN/capstan-ai' ; true\"" -e "display dialog \"Capstan AI has stopped. Each run keeps its last saved round.\" buttons {\"OK\"} default button 1"
osacompile -o "$HOME/Desktop/Start Capstan AI.app" -e "do shell script \"rm -f '$BASE/STOP'; launchctl bootstrap gui/\$(id -u) '$PLIST' 2>/dev/null || launchctl kickstart -k gui/\$(id -u)/au.capstan.ai.runner; true\"" -e "display dialog \"Capstan AI is training. Open Capstan AI on the desktop to watch it.\" buttons {\"OK\"} default button 1"

launchctl bootout "gui/$(id -u)/au.capstan.ai.runner" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"
echo "installed; the runner is starting"
