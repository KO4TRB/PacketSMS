#!/bin/bash
cd /home/ko4trb/aprs-chat
if ! pgrep -f "aprs-chat/app.py" > /dev/null; then
    /home/ko4trb/aprs-chat/venv/bin/python /home/ko4trb/aprs-chat/app.py > /home/ko4trb/aprs-chat/server.log 2>&1 &
    sleep 1.5
fi
chromium --app=http://localhost:5050 &
