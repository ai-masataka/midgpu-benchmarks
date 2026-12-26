#!/bin/bash
# MidGPU bench suite: Q4 vs Q8, thinking on, GPU1. Run on 211 from ~/
set -x
hostname; hostname -I
nvidia-smi --query-gpu=index,name,memory.used,memory.total --format=csv
ls ~/genai/models/gguf/
ls ~/note-llm-bench/dl/
mkdir -p ~/midgpu-bench-suite
cp -f ~/tasks.json ~/run_suite.py ~/midgpu-bench-suite/ 2>/dev/null
cd ~/midgpu-bench-suite || exit 1
Q8=$(ls ~/note-llm-bench/dl/ | grep -i 'Q8_0' | head -1)
echo "Q8 file: $Q8"
python3 run_suite.py --label "Qwen3.5-9B Q4_K_M" --model /models/Qwen3.5-9B-Q4_K_M.gguf --gpu device=1 --thinking on
python3 run_suite.py --label "Qwen3.5-9B Q8_0" --model "/models3/$Q8" --gpu device=1 --thinking on
ls -la ~/midgpu-bench-suite/
nvidia-smi --query-gpu=index,name,memory.used,memory.total --format=csv
echo ALL_DONE
