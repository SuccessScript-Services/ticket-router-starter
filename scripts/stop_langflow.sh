#!/bin/sh
# Stops every Langflow server started from this machine (the process is named "langflow.__main__ run").
pkill -f "langflow.__main__ run"
pkill -f "bin/langflow run"
for i in 1 2 3 4 5 6 7 8 9 10; do
  pgrep -f "langflow(\.__main__)? run" > /dev/null || { echo "Langflow stopped."; exit 0; }
  sleep 2
done
pkill -9 -f "langflow.__main__ run"
pkill -9 -f "bin/langflow run"
echo "Langflow stopped (forced)."
