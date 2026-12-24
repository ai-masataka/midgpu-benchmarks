#!/bin/bash
cd ~/note-llm-bench || exit 1
nohup bash -c '
for g in main ctx extra dl; do
  echo "=== GROUP $g $(date) ==="
  python3 ~/note-llm-bench/bench.py $g
  echo "=== GROUP $g DONE $(date) ==="
done
echo ALL_DONE
' > ~/note-llm-bench/all.log 2>&1 &
echo "started pid $!"
