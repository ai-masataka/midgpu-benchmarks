# Contributing

Results from other GPUs are welcome. A submission is a new folder under `data/` plus a report under `results/`, following the existing layout.

## Required fields

Do not guess values you did not record. Write "not recorded" instead.

**Hardware**
- GPU model, VRAM, count
- CPU, RAM
- Driver version

**Model**
- Model name and quantization (for example Qwen3.5-9B, Q4_K_M)
- GGUF source: repository and file name, file size

**Runtime**
- Name and version/build (for example llama.cpp build number, Ollama version)
- Backend (CUDA / Vulkan / ROCm / Metal / CPU)
- GPU layers (`-ngl`), flash attention on/off
- Context length, parallel sequences
- Temperature, seed, thinking on/off

**Measurement**
- Prompts used (full text) and output token limits
- Repetitions per task. 3 or more preferred; report mean ± standard deviation when repeated.
- TTFT (s), decode speed (tok/s), prefill speed if available
- Load time (s)
- VRAM: after load and peak, with the measurement method (for example `nvidia-smi` sampling interval)
- Max temperature and power during generation, if available
- Full output text per task, in the raw JSON

**Honesty rules**
- Label estimates as estimates. VRAM fit on an untested card is an estimate, not a measurement.
- Report failures: models that did not fit, empty output, crashes, effects on co-resident GPU work.
- State co-resident GPU usage during the run (for example image generation using VRAM on the same card).
- State prompt cache state for long-context tests.

## Format

```
data/YYYY-MM-DD-<gpu>/
  summary.csv        one row per model, same columns as existing files
  results-*.json     raw records including full outputs
  all.log            run log
  bench.py / run.sh  scripts used (or equivalent)
results/YYYY-MM-DD-<gpu>.md
  conditions, results table, quality notes, failures and limits, link to data
```

`summary.csv` columns:
`date,model,quant,gpu_config,ctx,vram_gb,load_s,avg_decode_tok_s,ttft_summary_s,est_300chars_s,max_temp_c,max_power_w,notes`

Add new columns only at the end. Do not change the meaning of existing columns.

## License

By submitting, you agree that your contribution (data, reports, and scripts) is
provided under the [MIT + NO CLAUDE License (MITNC-1.0)](LICENSE)
(SPDX: `LicenseRef-MITNC-1.0`), the same license as this repository. Note that
this license excludes Anthropic, its affiliates, and its crawlers,
training/evaluation pipelines, and internal research models; it is
source-available, not OSI-approved open source.

## Language

Reports are written in plain English. README translations (Japanese, Simplified Chinese, Korean) are AI translations of the English README; if you update numbers, update all language versions or state the date of the latest result in each version.
