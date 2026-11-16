#!/bin/bash
# Turns the automatic daily digest on or off.
# Usage: scripts/schedule.sh on | off | status
#
# "on" asks macOS to start scripts/run_daily.py at the top of every hour while this
# Mac is awake. An hour missed during sleep is caught up when the Mac wakes.
# The job runs under your own user account and needs no password.
set -euo pipefail

project="$(cd "$(dirname "$0")/.." && pwd)"
label="local.ai-workspace.digest"
plist="$HOME/Library/LaunchAgents/$label.plist"
target="gui/$(id -u)"

case "${1:-}" in
on)
    uv="$(command -v uv)"
    mkdir -p "$HOME/Library/LaunchAgents" "$project/data/logs"
    cat >"$plist" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>$label</string>
    <key>ProgramArguments</key>
    <array>
        <string>$uv</string>
        <string>run</string>
        <string>scripts/run_daily.py</string>
    </array>
    <key>WorkingDirectory</key>
    <string>$project</string>
    <key>StartCalendarInterval</key>
    <dict>
        <key>Minute</key>
        <integer>0</integer>
    </dict>
    <key>RunAtLoad</key>
    <true/>
    <key>EnvironmentVariables</key>
    <dict>
        <key>PATH</key>
        <string>$(dirname "$uv"):/usr/bin:/bin</string>
        <key>PYTHONUNBUFFERED</key>
        <string>1</string>
    </dict>
    <key>StandardOutPath</key>
    <string>$project/data/logs/daily.log</string>
    <key>StandardErrorPath</key>
    <string>$project/data/logs/daily.log</string>
</dict>
</plist>
EOF
    launchctl bootout "$target/$label" 2>/dev/null || true
    launchctl bootstrap "$target" "$plist"
    echo "The daily digest is on. Its log is data/logs/daily.log"
    ;;
off)
    launchctl bootout "$target/$label" 2>/dev/null || true
    rm -f "$plist"
    echo "The daily digest is off."
    ;;
status)
    if launchctl print "$target/$label" >/dev/null 2>&1; then
        echo "The daily digest is on."
    else
        echo "The daily digest is off."
    fi
    ;;
*)
    echo "Usage: scripts/schedule.sh on | off | status"
    exit 1
    ;;
esac
