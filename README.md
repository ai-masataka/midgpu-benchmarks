# MidGPU Benchmarks

[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](https://github.com/the-shop/mitnc/blob/main/LICENSE)

Measured speed, VRAM use, and output quality of local LLMs on consumer GPUs.
Raw data, scripts, and test conditions are published for every run, so anyone can reproduce or compare.

**Languages:** English (this file) · [日本語](README.ja.md) · [简体中文](README.zh-CN.md) · [한국어](README.ko.md)

> Note: The non-English READMEs are AI translations of this file. Numbers and conditions are identical; if wording differs, this English version is the reference.

## Follow-up: thinking on, 14 tasks, Q4 vs Q8 (2026-12-25)

Re-ran Qwen3.5-9B with thinking enabled on 14 machine-graded tasks (code 6, reasoning 3, Japanese long-form 2, English long-form 2, instruction following 1; ctx 16384, temperature 0).

| Model | Config | Score | Decode | Total time |
|---|---|---|---|---|
| Qwen3.5-9B Q4_K_M | 3060 ×1 | 2/14 | 54.1 tok/s | 646s |
| Qwen3.5-9B Q4_K_M | 3060 ×2, split 1:1 | 2/14 | 55.0 tok/s | 635s |
| Qwen3.5-9B Q8_0 | 3060 ×1 | 6/14 | 35.8 tok/s | 902s |
| Qwen3.5-9B Q8_0 | 3060 ×2, split 1:1 | 6/14 | 35.9 tok/s | 898s |
| Ornith-1.5-35B-A3B Q4_K_M | 3060 ×2 + CPU MoE | 13/14 | 31.7 tok/s | 259s |

Most failures were empty answers: thinking consumed the output token limit before the answer started. Splitting a model that fits on one card across two cards did not make it faster. The MoE model finished fastest and scored highest; its only failure was the Japanese summarization task (empty output).

Full report: [results/2026-12-25-bench-suite.md](results/2026-12-25-bench-suite.md) · Raw data: [data/2026-12-25-bench-suite/](data/2026-12-25-bench-suite/) · Task set: [bench-suite/](bench-suite/)

## RTX 3060 12GB, 10 models (2026-12-24)

One RTX 3060 12GB runs a 9B model at Q4_K_M at about 55 tok/s. That is faster than reading speed, and enough for summarization, drafting, and simple code generation.
A 14B model also fits in 12GB, at about 35 tok/s. A 27B model needs two 3060s and runs at about 20 tok/s.

The largest effect was quantization. The same Qwen3.5-9B ran at 55.5 tok/s (Q4_K_M, 5.6GB VRAM) and 36.3 tok/s (Q8_0, 8.7GB VRAM). On a 12GB card, Q4 is the better default. Output quality on these short tasks was hard to distinguish.

Full report: [results/2026-12-24-rtx3060.md](results/2026-12-24-rtx3060.md) · Raw data: [data/2026-12-24-rtx3060/](data/2026-12-24-rtx3060/)

### Which models fit in which VRAM

Measured on RTX 3060 12GB (single card and two cards). The 8GB and 16GB rows are estimates from measured VRAM use, not measurements on those cards.

| VRAM | Models | Speed | Good for |
|---|---|---|---|
| 8GB (estimate) | gemma-4-E4B Q4_0 (3.4GB), Qwen3.5-9B Q4_K_M (5.6GB), Qwen3-8B Q4_K_M (6.0GB) | 55–79 tok/s on a 3060; depends on the card's memory bandwidth | Summarization, drafting, chat |
| 12GB (measured) | Above, plus Qwen3-14B Q4_K_M (9.9GB), qwen2.5-coder-14b Q4_K_M (10.1GB), Qwen3.5-9B Q8_0 (8.7GB) | ~35 tok/s (14B), ~55 tok/s (9B Q4) | Daily use, including code generation |
| 16GB (estimate) | 14B Q4 with headroom. 27B Q4_0 used 15.8GB total in the clean two-card run, so it may fit on a single 16GB card, with almost no headroom (estimate) | Not measured | Longer context |
| 24GB as 2×12GB (measured) | Qwen3.8-27B Q4_0, tensor-split 3:7 (clean: 4.8GB + 11.0GB) or 1:1 (7.7GB + 8.1GB) | ~20 tok/s | Trying large models; too slow for daily use |
| CPU offload, MoE (measured) | Ornith-1.5-35B-A3B Q4_K_M, experts on CPU (`--cpu-moe`), 2.7GB VRAM total | ~37 tok/s, TTFT 1.1–2.0s | Large MoE models on small VRAM |

Warning: the 27B two-card run started while ComfyUI was using about 6.9GB on GPU0. After the run, that VRAM was gone (215MiB used). Splitting a model across two cards and running image generation on one of them at the same time does not work in practice.

### Clean re-run (ComfyUI not running, 2026-12-24 11:36–11:41 JST)

Same conditions, re-measured with ComfyUI not running. ComfyUI itself stayed inactive (dead) and was not restarted.

| Model | Config | VRAM | Decode | TTFT (summary) | Coexist run |
|---|---|---|---|---|---|
| Qwen3.5-9B Q4_K_M | 3060 ×1 (GPU0) | 5.4GB | 55.1 tok/s | 0.37s | 55.5 tok/s on GPU1 |
| Qwen3-14B Q4_K_M | 3060 ×1 (GPU0) | 9.7GB | 35.3 tok/s | 0.52s | 35.5 tok/s |
| Qwen3.8-27B Q4_0 | 3060 ×2, split 3:7 | 4.8+11.0GB | 20.0 tok/s | 1.07s | 20.0 tok/s; 22.8GB total included about 6.9GB of ComfyUI |
| Qwen3.8-27B Q4_0 | 3060 ×2, split 1:1 | 7.7+8.1GB | 20.1 tok/s | 1.06s | — |

Co-residency did not slow generation down. The problem is VRAM contention: the co-resident process gets evicted. The clean 27B total is 15.8GB, not 22.8GB. Raw data: [results-clean.json](data/2026-12-24-rtx3060/results-clean.json) · [all-clean.log](data/2026-12-24-rtx3060/all-clean.log)

### All models measured

Decode speed is the mean of 4 tasks. TTFT is for the Japanese summarization task. VRAM is measured right after model load. "300 chars" is an estimate of the time to generate 300 Japanese characters, derived from each model's measured characters-per-token on the writing task.

| Model | Config | VRAM | Load | Decode | TTFT | 300 chars |
|---|---|---|---|---|---|---|
| gemma-4-E4B-it Q4_0 | 3060 ×1 | 3.4GB | 13.4s | 78.5 tok/s | 0.18s | ~2.2s |
| Qwen3.5-9B Q4_K_M | 3060 ×1 | 5.6GB | 22.4s | 55.5 tok/s | 0.36s | ~3.3s |
| Qwen3-8B Q4_K_M | 3060 ×1 | 6.0GB | 3.5s | 62.2 tok/s | 0.31s | ~3.4s |
| Qwen3.5-9B Q8_0 | 3060 ×1 | 8.7GB | 56.8s | 36.3 tok/s | 0.42s | ~4.7s |
| Qwen3-14B Q4_K_M | 3060 ×1 | 9.9GB | 52.8s | 35.5 tok/s | 0.51s | ~6.3s |
| qwen2.5-coder-14b Q4_K_M | 3060 ×1 | 10.1GB | 8.8s | 34.5 tok/s | 0.54s | ~6.0s |
| Qwen3.8-27B Q4_0 | 3060 ×2, split 3:7 | 11.7+11.1GB | 53.4s | 20.0 tok/s | 1.05s | ~9.1s |
| Ornith-1.5-35B-A3B Q4_K_M | 3060 ×2 + CPU MoE | 1.2+1.5GB | 15.5s | 37.1 tok/s | 2.02s | ~5.9s |
| llm-jp-3-8x1.8b Q4_K_S | 3060 ×1 | 7.0GB | 5.7s | 144.1 tok/s | 0.18s | ~1.2s |
| lightblue-DeepSeek-R1-Distill-Qwen-7B-Japanese Q4_0 | 3060 ×1 | 4.8GB | 5.0s | 145.4 tok/s* | n/a* | ~4.6s* |

\* Empty output on 2 of 4 tasks. Average is over the remaining 2 tasks. See the full report.

Machine-readable version: [data/2026-12-24-rtx3060/summary.csv](data/2026-12-24-rtx3060/summary.csv)

## Test conditions (summary)

- Hardware: RTX 3060 12GB ×2, Threadripper 1950X (16 cores), 60GB RAM
- Runtime: llama.cpp server (Docker image `ghcr.io/ggml-org/llama.cpp:server-cuda`), all layers on GPU (`-ngl 999`), context 8192, parallel 1, `--jinja`
- Generation: temperature 0, seed 42, thinking disabled (`enable_thinking=false`)
- Tasks (1 run each, after 1 warm-up): English essay (~400 words), Japanese summarization (3 lines, ≤200 chars), Japanese writing (~300 chars), Python function generation
- Recorded: TTFT, decode tok/s, load time, VRAM, max temperature and power during generation
- Date: 2026-12-24 07:58–08:10 JST; clean re-run 11:36–11:41 JST

These numbers are with thinking disabled. With reasoning mode on, perceived latency is different.
Each task was run once, so treat the numbers as approximate, not as averages with error bars.

Details, prompts, and metric definitions: [docs/methodology.md](docs/methodology.md)

## Reproduce

The exact script and raw output of the 2026-12-24 run are in [data/2026-12-24-rtx3060/](data/2026-12-24-rtx3060/) (`bench.py`, `run.sh`, `results-*.json`, `all.log`, `all-clean.log`).
`bench.py` starts a llama.cpp server container per model and sends the 4 tasks over HTTP. Model paths at the top of the script need to be adjusted to your machine.

## Repository layout

```
README.md / README.ja.md / README.zh-CN.md / README.ko.md   Overview per language
docs/methodology.md        Test conditions, prompts, metric definitions, limits
docs/design.md             Repository design and publishing workflow (Japanese)
results/YYYY-MM-DD-<gpu>.md   Full report per run
data/YYYY-MM-DD-<gpu>/     Raw JSON, log, script, summary.csv per run
CONTRIBUTING.md            How to submit results from other hardware
CHANGELOG.md               Run history
```

## Contributing

Results from other GPUs are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for the required fields.

## License

[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](https://github.com/the-shop/mitnc/blob/main/LICENSE)

This repository is licensed under the [MIT + NO CLAUDE License (MITNC-1.0)](LICENSE)
(SPDX: `LicenseRef-MITNC-1.0`). Everyone gets MIT-equivalent freedom to use, copy,
modify, and redistribute the work — except Anthropic, its affiliates, and its
crawlers, training/evaluation pipelines, and internal research models, which are
excluded. Because it excludes a named party, this is a source-available license,
not an OSI-approved open-source license.

## Contact

Questions or corrections: [@ai_masataka on X](https://x.com/ai_masataka).
