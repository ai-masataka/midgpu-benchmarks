# 本地 LLM 基准测试

[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](https://github.com/the-shop/mitnc/blob/main/LICENSE)

在消费级 GPU 上运行本地 LLM 时的速度、显存占用和输出质量的实测记录。
每次运行都会公开原始数据、脚本和测试条件，便于复现和比较。

**语言:** [English](README.md) · [日本語](README.ja.md) · 简体中文（本文件） · [한국어](README.ko.md)

> 注: 本文件为 AI 翻译，原文为英文版 README.md。数字和条件在所有语言版本中一致；如表述有差异，以英文版为准。

## 最新结果：RTX 3060 12GB，10 个模型（2026-12-24）

一块 RTX 3060 12GB 可以以约 55 tok/s 运行 9B 模型的 Q4_K_M 量化版本。这一速度快于阅读速度，足以用于摘要、写作和简单的代码生成。
14B 模型也能装进 12GB，速度约 35 tok/s。27B 模型需要两块 3060，速度约 20 tok/s。

影响最大的因素是量化。同一个 Qwen3.5-9B，Q4_K_M 为 55.5 tok/s（显存 5.6GB），Q8_0 为 36.3 tok/s（显存 8.7GB）。在 12GB 显卡上，Q4 是更好的默认选择。在这些短任务上，输出质量的差异几乎无法区分。

完整报告：[results/2026-12-24-rtx3060.md](results/2026-12-24-rtx3060.md) · 原始数据：[data/2026-12-24-rtx3060/](data/2026-12-24-rtx3060/)

### 各显存容量可运行的模型

实测硬件为 RTX 3060 12GB（单卡和双卡）。8GB 和 16GB 两行是根据实测显存占用推算的，并非在该类显卡上的实测。

| 显存 | 模型 | 速度 | 适用场景 |
|---|---|---|---|
| 8GB（推算） | gemma-4-E4B Q4_0（3.4GB）、Qwen3.5-9B Q4_K_M（5.6GB）、Qwen3-8B Q4_K_M（6.0GB） | 在 3060 上为 55–79 tok/s；实际速度取决于显卡的显存带宽 | 摘要、写作、聊天 |
| 12GB（实测） | 上述模型，加上 Qwen3-14B Q4_K_M（9.9GB）、qwen2.5-coder-14b Q4_K_M（10.1GB）、Qwen3.5-9B Q8_0（8.7GB） | 约 35 tok/s（14B）、约 55 tok/s（9B Q4） | 包括代码生成在内的日常使用 |
| 16GB（推算） | 14B Q4 有余量。27B Q4_0 在干净条件下的双卡合计为 15.8GB，因此可能装进单张 16GB 显卡，但几乎没有余量（推算） | 未实测 | 更长的上下文 |
| 24GB = 2×12GB（实测） | Qwen3.8-27B Q4_0，张量分割 3:7（干净条件：4.8GB + 11.0GB）或 1:1（7.7GB + 8.1GB） | 约 20 tok/s | 试用大模型；日常使用太慢 |
| CPU 卸载，MoE（实测） | Ornith-1.5-35B-A3B Q4_K_M，专家部分放在 CPU（`--cpu-moe`），显存合计 2.7GB | 约 37 tok/s，首字延迟 1.1–2.0 秒 | 在小显存上运行大 MoE 模型 |

警告：27B 双卡测试开始时，ComfyUI 正在 GPU0 上占用约 6.9GB 显存。测试结束后，这部分显存占用消失了（仅剩 215MiB）。将模型分割到两块卡上、同时在其中一块上运行图像生成，实际上不可行。

### 干净条件复测（ComfyUI 未运行，2026-12-24 11:36–11:41 JST）

在相同条件下、ComfyUI 未运行时复测。ComfyUI 本体保持 inactive（dead）状态，未重新启动。

| 模型 | 配置 | 显存 | 生成速度 | 首字延迟（摘要） | 共存时 |
|---|---|---|---|---|---|
| Qwen3.5-9B Q4_K_M | 3060 ×1（GPU0） | 5.4GB | 55.1 tok/s | 0.37 秒 | 在 GPU1 上为 55.5 tok/s |
| Qwen3-14B Q4_K_M | 3060 ×1（GPU0） | 9.7GB | 35.3 tok/s | 0.52 秒 | 35.5 tok/s |
| Qwen3.8-27B Q4_0 | 3060 ×2，分割 3:7 | 4.8+11.0GB | 20.0 tok/s | 1.07 秒 | 20.0 tok/s；合计 22.8GB 包含约 6.9GB 的 ComfyUI |
| Qwen3.8-27B Q4_0 | 3060 ×2，分割 1:1 | 7.7+8.1GB | 20.1 tok/s | 1.06 秒 | — |

共存并未降低生成速度。问题在于显存争用：共存进程会被挤出。27B 的干净合计为 15.8GB，而非 22.8GB。原始数据：[results-clean.json](data/2026-12-24-rtx3060/results-clean.json) · [all-clean.log](data/2026-12-24-rtx3060/all-clean.log)

### 全部实测模型

生成速度为 4 个任务的平均值。首字延迟（TTFT）为日语摘要任务的值。显存为模型加载后立即测得的占用。"300 字"是根据每个模型在写作任务中实测的每 token 字符数，推算生成 300 个日语字符所需的时间。

| 模型 | 配置 | 显存 | 加载 | 生成速度 | 首字延迟 | 300 字 |
|---|---|---|---|---|---|---|
| gemma-4-E4B-it Q4_0 | 3060 ×1 | 3.4GB | 13.4 秒 | 78.5 tok/s | 0.18 秒 | 约 2.2 秒 |
| Qwen3.5-9B Q4_K_M | 3060 ×1 | 5.6GB | 22.4 秒 | 55.5 tok/s | 0.36 秒 | 约 3.3 秒 |
| Qwen3-8B Q4_K_M | 3060 ×1 | 6.0GB | 3.5 秒 | 62.2 tok/s | 0.31 秒 | 约 3.4 秒 |
| Qwen3.5-9B Q8_0 | 3060 ×1 | 8.7GB | 56.8 秒 | 36.3 tok/s | 0.42 秒 | 约 4.7 秒 |
| Qwen3-14B Q4_K_M | 3060 ×1 | 9.9GB | 52.8 秒 | 35.5 tok/s | 0.51 秒 | 约 6.3 秒 |
| qwen2.5-coder-14b Q4_K_M | 3060 ×1 | 10.1GB | 8.8 秒 | 34.5 tok/s | 0.54 秒 | 约 6.0 秒 |
| Qwen3.8-27B Q4_0 | 3060 ×2，分割 3:7 | 11.7+11.1GB | 53.4 秒 | 20.0 tok/s | 1.05 秒 | 约 9.1 秒 |
| Ornith-1.5-35B-A3B Q4_K_M | 3060 ×2 + CPU MoE | 1.2+1.5GB | 15.5 秒 | 37.1 tok/s | 2.02 秒 | 约 5.9 秒 |
| llm-jp-3-8x1.8b Q4_K_S | 3060 ×1 | 7.0GB | 5.7 秒 | 144.1 tok/s | 0.18 秒 | 约 1.2 秒 |
| lightblue-DeepSeek-R1-Distill-Qwen-7B-Japanese Q4_0 | 3060 ×1 | 4.8GB | 5.0 秒 | 145.4 tok/s* | 无法测量* | 约 4.6 秒* |

\* 4 个任务中有 2 个输出为空。平均值基于其余 2 个任务。详见完整报告。

机器可读版本：[data/2026-12-24-rtx3060/summary.csv](data/2026-12-24-rtx3060/summary.csv)

## 测试条件（摘要）

- 硬件：RTX 3060 12GB ×2、Threadripper 1950X（16 核）、60GB 内存
- 运行时：llama.cpp server（Docker 镜像 `ghcr.io/ggml-org/llama.cpp:server-cuda`），全部层放在 GPU（`-ngl 999`），上下文 8192，并行 1，`--jinja`
- 生成：temperature 0、seed 42、禁用 thinking（`enable_thinking=false`）
- 任务（预热 1 次后各测 1 次）：英语短文（约 400 词）、日语摘要（3 行、200 字以内）、日语写作（约 300 字）、Python 函数生成
- 记录：首字延迟（TTFT）、生成速度、加载时间、显存、生成期间的最高温度和功耗
- 日期：2026-12-24 07:58–08:10 JST；干净条件复测 11:36–11:41 JST

这些数字是在禁用 thinking 的条件下测得的。开启推理模式后，感知延迟会不同。
每个任务只测了 1 次，因此数字仅供参考，不是带误差范围的平均值。

详情、提示词和指标定义：[docs/methodology.md](docs/methodology.md)（英文）

## 复现

2026-12-24 运行的脚本和原始输出位于 [data/2026-12-24-rtx3060/](data/2026-12-24-rtx3060/)（`bench.py`、`run.sh`、`results-*.json`、`all.log`、`all-clean.log`）。
`bench.py` 为每个模型启动一个 llama.cpp server 容器，并通过 HTTP 发送 4 个任务。脚本顶部的模型路径需要按你的机器修改。

## 仓库结构

```
README.md / README.ja.md / README.zh-CN.md / README.ko.md   各语言概览
docs/methodology.md        测试条件、提示词、指标定义、局限（英文）
docs/design.md             仓库设计与发布流程（日语）
results/YYYY-MM-DD-<gpu>.md   每次运行的完整报告
data/YYYY-MM-DD-<gpu>/     每次运行的原始 JSON、日志、脚本、summary.csv
CONTRIBUTING.md            如何提交其他硬件的结果
CHANGELOG.md               运行历史
```

## 贡献

欢迎提交其他 GPU 的结果。必填字段见 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 许可证

[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](https://github.com/the-shop/mitnc/blob/main/LICENSE)

本仓库采用 [MIT + NO CLAUDE License (MITNC-1.0)](LICENSE)
（SPDX: `LicenseRef-MITNC-1.0`）。所有人均享有与 MIT 等同的自由
（使用、复制、修改、再分发），但 Anthropic 及其关联公司、爬虫、
训练/评估管线和内部研究模型除外。由于点名排除了特定企业，
这不是 OSI 定义的开源许可证，而是 source-available（源码公开）许可证。

## 联系方式

问题或更正请联系 X 上的 [@ai_masataka](https://x.com/ai_masataka)。
