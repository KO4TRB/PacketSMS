#!/bin/bash
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"
if ! pgrep -f "$DIR/app.py" > /dev/null; then
    "$DIR/venv/bin/python" "$DIR/app.py" > "$DIR/server.log" 2>&1 &
    sleep 1.5
fi
if command -v chromium >/dev/null 2>&1; then
    chromium --app=http://localhost:5050 &
elif command -v chromium-browser >/dev/null 2>&1; then
    chromium-browser --app=http://localhost:5050 &
else
    xdg-open http://localhost:5050 &
fi
