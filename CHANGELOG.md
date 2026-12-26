# Changelog

Newest first. One entry per measurement run.

## 2026-12-25 — Bench suite v1: thinking on, 14 tasks

- Follow-up to the Q4 vs Q8 question: 14 machine-graded tasks (code 6, reasoning 3, Japanese long-form 2, English long-form 2, instruction following 1), thinking on, ctx16384, temperature 0, fixed seed.
- Qwen3.5-9B Q4_K_M: 2/14 at 54.1 tok/s (dual-GPU split: 2/14, 55.0 tok/s). Q8_0: 6/14 at 35.8 tok/s (dual: 6/14, 35.9 tok/s). Ornith-1.5-35B-A3B Q4_K_M (dual + CPU-MoE): 13/14 at 31.7 tok/s, fastest total time (259s).
- Most failures were empty outputs: thinking consumed the output token budget before an answer was produced. The score measures quantization quality plus thinking-length/output-budget fit.
- Splitting a model that already fits on one 12GB card across two GPUs did not speed it up.
- Data: [data/2026-12-25-bench-suite/](data/2026-12-25-bench-suite/) · Report (Japanese): [results/2026-12-25-bench-suite.md](results/2026-12-25-bench-suite.md)

## 2026-12-24 — License: MITNC-1.0

- Applied the MIT + NO CLAUDE License (MITNC-1.0, SPDX: `LicenseRef-MITNC-1.0`):
  MIT-equivalent freedom for everyone, except Anthropic, its affiliates, and its
  crawlers, training/evaluation pipelines, and internal research models.
  Source-available, not OSI-approved open source. See [LICENSE](LICENSE).

## 2026-12-24 — Clean re-run (ComfyUI not running)

- Re-measured 4 configs under the same conditions with ComfyUI not running (11:36–11:41 JST): Qwen3.5-9B Q4_K_M 55.1 tok/s at 5.4GB VRAM; Qwen3-14B Q4_K_M 35.3 tok/s at 9.7GB; Qwen3.8-27B Q4_0 split 3:7 20.0 tok/s at 4.8+11.0GB, split 1:1 20.1 tok/s at 7.7+8.1GB.
- Correction: the first run's 27B total of 22.8GB included about 6.9GB of co-resident ComfyUI. The clean total is 15.8GB. A single 16GB card might fit it with almost no headroom (estimate). Co-residency did not affect speed; the failure mode is VRAM contention evicting the co-resident process. ComfyUI stayed inactive (dead) and was not restarted.
- `summary.csv` gained a `condition` column (`coexist` for the first run, `clean` for this re-run) and 4 clean rows.
- Data: [results-clean.json](data/2026-12-24-rtx3060/results-clean.json) · [all-clean.log](data/2026-12-24-rtx3060/all-clean.log) · Report: [results/2026-12-24-rtx3060.md](results/2026-12-24-rtx3060.md)

## 2026-12-24 — RTX 3060 12GB, 10 models

- Measured 10 models on RTX 3060 12GB (single card, two-card split, CPU MoE offload) with llama.cpp server, context 8192, thinking disabled.
- Headline: Qwen3.5-9B Q4_K_M 55.5 tok/s at 5.6GB VRAM; Q8_0 36.3 tok/s at 8.7GB. 14B Q4 fits in 12GB at about 35 tok/s. 27B Q4_0 on two cards: 20.0 tok/s.
- Context-length test: Qwen3.5-9B at context 32768, prompt up to 18,117 tokens. Decode 51.0 tok/s, TTFT 6.93s (prompt cache partly active).
- Failures recorded: llm-jp-3-8x1.8b ignored summary instructions and leaked template tokens; lightblue-DeepSeek-R1-Distill-Qwen-7B-Japanese returned empty output on 2 of 4 tasks; Qwen3-14B and Qwen3-8B code output was incorrect; co-resident ComfyUI VRAM (about 6.9GB on GPU0) was gone after the 27B two-card run.
- Report: [results/2026-12-24-rtx3060.md](results/2026-12-24-rtx3060.md) · Data: [data/2026-12-24-rtx3060/](data/2026-12-24-rtx3060/)
