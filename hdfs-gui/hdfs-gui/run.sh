#!/bin/bash
cd "$(dirname "$0")"
pkill -f "python3 app.py" 2>/dev/null
nohup python3 app.py > app.log 2>&1 &
sleep 2
echo "Open in browser: http://$(hostname -I | awk '{print $1}'):5000"
