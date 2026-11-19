#!/bin/bash
# Keeps the Discord bot Kopi running in the background, or stops it.
# Usage: scripts/kopi.sh on | off | status
#
# "on" asks macOS to start scripts/chat_bot.py now and every time you log in,
# and to start it again 30 seconds after it stops for any reason (a crash, no
# network). It runs under your own user account and needs no password.
set -euo pipefail

project="$(cd "$(dirname "$0")/.." && pwd)"
label="local.ai-workspace.kopi"
# The log lives outside Documents: macOS would not let the background job open a
# new file there, and stopped it before it started.
log="$HOME/Library/Logs/ai-workspace/kopi.log"
plist="$HOME/Library/LaunchAgents/$label.plist"
target="gui/$(id -u)"

case "${1:-}" in
on)
    uv="$(command -v uv)"
    mkdir -p "$HOME/Library/LaunchAgents" "$(dirname "$log")"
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
        <string>scripts/chat_bot.py</string>
    </array>
    <key>WorkingDirectory</key>
    <string>$project</string>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>ThrottleInterval</key>
    <integer>30</integer>
    <key>EnvironmentVariables</key>
    <dict>
        <key>PATH</key>
        <string>$(dirname "$uv"):/usr/bin:/bin</string>
        <key>PYTHONUNBUFFERED</key>
        <string>1</string>
    </dict>
    <key>StandardOutPath</key>
    <string>$log</string>
    <key>StandardErrorPath</key>
    <string>$log</string>
</dict>
</plist>
EOF
    launchctl bootout "$target/$label" 2>/dev/null || true
    launchctl bootstrap "$target" "$plist"
    echo "Kopi is on. Its log is $log"
    ;;
off)
    launchctl bootout "$target/$label" 2>/dev/null || true
    rm -f "$plist"
    echo "Kopi is off."
    ;;
status)
    if launchctl print "$target/$label" >/dev/null 2>&1; then
        echo "Kopi is on."
    else
        echo "Kopi is off."
    fi
    ;;
*)
    echo "Usage: scripts/kopi.sh on | off | status"
    exit 1
    ;;
esac
