# Methodology

This document is the reference for test conditions, prompts, and metric definitions.
It is maintained in English. Translations of the README summaries are AI translations; this document is not translated.

## What is measured

Each run measures, per model:

- **Load time (s)** — time from starting the llama.cpp server container to the model answering.
- **VRAM (GB)** — GPU memory used right after load, from `nvidia-smi`. Peak VRAM, max temperature, and max power during generation are also recorded in the raw JSON.
- **TTFT (s)** — time to first token: from sending the request to receiving the first streamed token. This is mostly prompt processing (prefill).
- **Decode speed (tok/s)** — generated tokens per second after the first token. This is what streaming output feels like.
- **Output text** — full output of every task, stored in the raw JSON, so quality claims can be checked.

Prefill and decode are reported separately, following the convention of llama.cpp's own `llama-bench` (pp = prompt processing, tg = text generation). A single combined tok/s number hides which phase is slow.

## Standard conditions

Unless a run report says otherwise:

| Item | Value |
|---|---|
| Runtime | llama.cpp server, Docker image `ghcr.io/ggml-org/llama.cpp:server-cuda` |
| GPU layers | All layers on GPU (`-ngl 999`) |
| Context | 8192 tokens |
| Parallel sequences | 1 (single user) |
| Chat template | `--jinja`, model default template |
| Temperature | 0 |
| Seed | 42 |
| Thinking | Disabled (`chat_template_kwargs: {"enable_thinking": false}`) |
| Warm-up | 1 request before measuring |
| Repetitions | 1 per task (see Limits) |

Record for every run: GPU model and VRAM, CPU, RAM, driver version if known, runtime name and version/build, model name, quantization, GGUF source (repository and file), context, parallel count, and date. If a version is not recorded, say so; do not guess.

Known gap in the 2026-12-24 run: the llama.cpp build number inside the Docker image was not recorded. Future runs must record it (for example `llama-server --version` output or the image digest).

## Tasks

Four tasks, sent as chat requests. Prompts are fixed across models within a run.

1. **English essay** (max 400 tokens)
   > Write an essay of about 400 words about the history of personal computers. Start directly with the essay, no preamble.
2. **Japanese summarization** (max 300 tokens)
   > 次の文章を3行、200字以内で要約してください。要約だけを出力してください。
   > (followed by a fixed ~700-character Japanese source text; full text is in `bench.py`)
3. **Japanese writing** (max 500 tokens)
   > note記事の冒頭文を300字程度で書いてください。テーマは「RTX 3060でローカルLLMを試したら、思ったより実用的だった」。読者は自宅PCでAIを動かすことに興味がある人です。冒頭文だけを出力してください。
   >
   > Note: the prompt wording mentions a note article because that was the original use case. In reports this task is called "Japanese writing". The prompt itself is kept unchanged so runs stay comparable.
4. **Python code generation** (max 600 tokens)
   > Pythonで、文字列のリストから重複を取り除き、最初に現れた順序を保ったまま返す関数 unique_in_order を書いてください。型ヒントと簡単なテストコードも付けてください。コードと短い説明だけを出力してください。

A separate **context-length test** measures TTFT and decode speed as prompt length grows (for example ~500 / 2,000 / 6,000 / 16,000 target tokens at context 32768). Prompt cache state (`cache_n` in llama.cpp timings) must be reported, because a warm cache makes TTFT look better than a cold prompt.

## Derived numbers

- **Average decode speed** in summary tables is the mean of the 4 task speeds. If a task produced empty output, it is excluded and the exclusion is stated.
- **"300 chars" estimate**: Japanese text is roughly 1.4–1.8 characters per token for these models. The estimate uses each model's measured characters-per-token on the writing task: `time ≈ TTFT + (300 / chars_per_token) / decode_tok_s`. It is an estimate for comparing models, not a measurement.

## Estimates vs measurements

- Rows for hardware that was not tested (for example 8GB or 16GB cards) are estimates from measured VRAM use. They are always labeled "estimate".
- Speed on an untested card depends on its memory bandwidth. VRAM fit does not imply the same tok/s.

## Limits

- **One run per task.** No variance or error bars. Numbers are approximate. For tighter numbers, repeat each task at least 3 times and report mean ± standard deviation, as `llama-bench` does by default (5 repetitions).
- **Thinking disabled.** Reasoning models behave differently with thinking on. Do not compare these numbers with thinking-on results.
- **Single user.** Parallel 1. Throughput under concurrent requests is a different measurement.
- **Load time depends on disk cache.** A model already in OS page cache loads faster. Load times across models in one run are not strictly comparable.
- **Co-resident GPU work changes results.** If another program (for example ComfyUI) is using VRAM on the same card, that is stated in the report. Splitting a model across two cards can evict co-resident work; check VRAM before and after.
- **Quality checks are manual and small.** Four short tasks do not rank models in general. Code output is checked for correctness on the one task; a correct-looking answer can still be wrong, as seen in the 2026-12-24 run.

## Data format

Per run, under `data/YYYY-MM-DD-<gpu>/`:

- `results-*.json` — raw records: conditions, per-task TTFT / decode tok/s / token counts / timings / full output, VRAM, temperature, power.
- `all.log` — console log of the run.
- `bench.py`, `run.sh` — the exact scripts used.
- `summary.csv` — one row per model: `date,model,quant,gpu_config,ctx,vram_gb,load_s,avg_decode_tok_s,ttft_summary_s,est_300chars_s,max_temp_c,max_power_w,notes`
- `context.csv` — context-length test rows, when run.

## References for this format

- llama.cpp `llama-bench` — pp/tg split, repetitions with mean ± σ, CSV/JSON export: https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/llama-bench/README.md
- geerlingguy/ai-benchmarks — per-system tables sorted by generation rate, peak power column, reproduction commands: https://github.com/geerlingguy/ai-benchmarks
- parsapp/rx9060xt-llm-benchmarks — hardware spec table, runtime build, pp512/tg128 with ± σ, raw JSON + consolidated CSV in `results/`: https://github.com/parsapp/rx9060xt-llm-benchmarks
- ray-project/llmperf-leaderboard — TTFT and output throughput as the two headline metrics, raw data folder: https://github.com/ray-project/llmperf-leaderboard
- creatie/local-llm-benchmark-rtx4090 (Hugging Face dataset) — measurement conditions table, GGUF sources, VRAM peak definition, power and Wh/1,000 tokens, summary.csv: https://huggingface.co/datasets/creatie/local-llm-benchmark-rtx4090
- nabe2030/gemma4-vs-qwen35-dgx-spark — model table with quantization, GGUF size, VRAM, source; known-issue section: https://github.com/nabe2030/gemma4-vs-qwen35-dgx-spark
