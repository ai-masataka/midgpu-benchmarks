# ローカルLLM ベンチマーク

[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](https://github.com/the-shop/mitnc/blob/main/LICENSE)

家庭用GPUでローカルLLMを動かしたときの速度・VRAM使用量・出力品質の実測記録です。
毎回、生データ・スクリプト・試験条件を公開します。再現と比較ができます。

**言語:** [English](README.md) · 日本語（このファイル） · [简体中文](README.zh-CN.md) · [한국어](README.ko.md)

> 注: 日本語版は英語版をもとにAI翻訳・作成しています。数字と条件は全言語で同一です。表記に差がある場合は英語版を正とします。

## 追試: 思考モード有効・14タスクでQ4とQ8を比べ直した（2026-12-25）

Qwen3.5-9Bを思考モード有効で、機械採点できる14タスク（コード6・推論3・日本語長文2・英語長文2・指示追従1、ctx16384、temperature 0）で測り直しました。

| モデル | 構成 | 正解 | 生成速度 | 合計時間 |
|---|---|---|---|---|
| Qwen3.5-9B Q4_K_M | 3060×1 | 2/14 | 54.1 tok/s | 646秒 |
| Qwen3.5-9B Q4_K_M | 3060×2、分割1:1 | 2/14 | 55.0 tok/s | 635秒 |
| Qwen3.5-9B Q8_0 | 3060×1 | 6/14 | 35.8 tok/s | 902秒 |
| Qwen3.5-9B Q8_0 | 3060×2、分割1:1 | 6/14 | 35.9 tok/s | 898秒 |
| Ornith-1.5-35B-A3B Q4_K_M | 3060×2＋CPU-MoE | 13/14 | 31.7 tok/s | 259秒 |

失敗の大半は、思考が出力トークン上限を食い切って答えが空になる形でした。1枚に載るモデルを2枚に分割しても速くなりませんでした。MoEモデルが最速で最高得点で、唯一の失敗は日本語要約（出力空）です。

詳細レポート: [results/2026-12-25-bench-suite.md](results/2026-12-25-bench-suite.md) · 生データ: [data/2026-12-25-bench-suite/](data/2026-12-25-bench-suite/) · 課題セット: [bench-suite/](bench-suite/)

## RTX 3060 12GB、10モデル（2026-12-24）

RTX 3060 12GBが1枚あれば、9BモデルのQ4_K_Mが約55 tok/sで動きます。読む速度より速く、要約・文章作成・簡単なコード生成に十分です。
14Bモデルも12GBに載ります。速度は約35 tok/sです。27Bモデルは3060が2枚必要で、約20 tok/sです。

一番大きかった差は量子化です。同じQwen3.5-9Bで、Q4_K_Mは55.5 tok/s（VRAM 5.6GB）、Q8_0は36.3 tok/s（VRAM 8.7GB）でした。12GBではQ4が標準の選択です。今回の短い課題では、出力品質の差はほぼ見分けがつきませんでした。

詳細レポート: [results/2026-12-24-rtx3060.md](results/2026-12-24-rtx3060.md) · 生データ: [data/2026-12-24-rtx3060/](data/2026-12-24-rtx3060/)

### VRAM帯ごとに試せるモデル

実測はRTX 3060 12GB（1枚と2枚）です。8GBと16GBの行は、実測したVRAM使用量からの推定です。そのカードでの実測ではありません。

| VRAM | モデル | 速度 | 向く用途 |
|---|---|---|---|
| 8GB（推定） | gemma-4-E4B Q4_0（3.4GB）、Qwen3.5-9B Q4_K_M（5.6GB）、Qwen3-8B Q4_K_M（6.0GB） | 3060で55〜79 tok/s。実際の速度はカードのメモリ帯域によります | 要約、文章作成、チャット |
| 12GB（実測） | 上記＋Qwen3-14B Q4_K_M（9.9GB）、qwen2.5-coder-14b Q4_K_M（10.1GB）、Qwen3.5-9B Q8_0（8.7GB） | 14Bで約35 tok/s、9B Q4で約55 tok/s | コード生成を含む日常利用 |
| 16GB（推定） | 14B Q4に余裕があります。27B Q4_0はクリーン条件の2枚合計が15.8GBだったため、単体16GBに載る可能性はありますが、余裕はほぼありません（推定） | 未実測 | 長いコンテキスト |
| 24GB＝12GB×2（実測） | Qwen3.8-27B Q4_0、分割比3:7（クリーン条件で4.8GB＋11.0GB）／1:1（7.7GB＋8.1GB） | 約20 tok/s | 大きいモデルを試す用途。常用には遅い |
| CPUオフロード、MoE（実測） | Ornith-1.5-35B-A3B Q4_K_M、専門家部分はCPU（`--cpu-moe`）、VRAM合計2.7GB | 約37 tok/s、初回応答1.1〜2.0秒 | 小さいVRAMで大きいMoEモデル |

注意: 27Bの2枚分割は、GPU0でComfyUIが約6.9GB使っていた状態で開始しました。実測後、そのVRAMは消えていました（使用量215MiB）。モデルを2枚に分割しながら、片方で画像生成を回す併用は現実的ではありません。

### クリーン条件での再実測（ComfyUI非稼働、2026-12-24 11:36〜11:41 JST）

同じ条件で、ComfyUIが動いていない状態で再実測しました。ComfyUI本体はinactive（dead）のままで、再起動していません。

| モデル | 構成 | VRAM | 生成速度 | 初回応答（要約） | 同居時 |
|---|---|---|---|---|---|
| Qwen3.5-9B Q4_K_M | 3060×1（GPU0） | 5.4GB | 55.1 tok/s | 0.37秒 | GPU1で55.5 tok/s |
| Qwen3-14B Q4_K_M | 3060×1（GPU0） | 9.7GB | 35.3 tok/s | 0.52秒 | 35.5 tok/s |
| Qwen3.8-27B Q4_0 | 3060×2、分割3:7 | 4.8+11.0GB | 20.0 tok/s | 1.07秒 | 20.0 tok/s。合計22.8GBはComfyUI約6.9GB込み |
| Qwen3.8-27B Q4_0 | 3060×2、分割1:1 | 7.7+8.1GB | 20.1 tok/s | 1.06秒 | — |

同居していても生成速度は落ちていませんでした。問題はVRAMの取り合いで、同居側が押し出されることです。27Bのクリーン合計は22.8GBではなく15.8GBです。生データ: [results-clean.json](data/2026-12-24-rtx3060/results-clean.json) · [all-clean.log](data/2026-12-24-rtx3060/all-clean.log)

### 実測した全モデル

生成速度は4タスクの平均です。初回応答は日本語要約タスクの値です。VRAMはロード直後の使用量です。「300字」は、文章作成タスクで実測した1トークンあたりの文字数から計算した、300字生成にかかる時間の推定です。

| モデル | 構成 | VRAM | ロード | 生成速度 | 初回応答 | 300字 |
|---|---|---|---|---|---|---|
| gemma-4-E4B-it Q4_0 | 3060×1 | 3.4GB | 13.4秒 | 78.5 tok/s | 0.18秒 | 約2.2秒 |
| Qwen3.5-9B Q4_K_M | 3060×1 | 5.6GB | 22.4秒 | 55.5 tok/s | 0.36秒 | 約3.3秒 |
| Qwen3-8B Q4_K_M | 3060×1 | 6.0GB | 3.5秒 | 62.2 tok/s | 0.31秒 | 約3.4秒 |
| Qwen3.5-9B Q8_0 | 3060×1 | 8.7GB | 56.8秒 | 36.3 tok/s | 0.42秒 | 約4.7秒 |
| Qwen3-14B Q4_K_M | 3060×1 | 9.9GB | 52.8秒 | 35.5 tok/s | 0.51秒 | 約6.3秒 |
| qwen2.5-coder-14b Q4_K_M | 3060×1 | 10.1GB | 8.8秒 | 34.5 tok/s | 0.54秒 | 約6.0秒 |
| Qwen3.8-27B Q4_0 | 3060×2、分割3:7 | 11.7+11.1GB | 53.4秒 | 20.0 tok/s | 1.05秒 | 約9.1秒 |
| Ornith-1.5-35B-A3B Q4_K_M | 3060×2＋CPU MoE | 1.2+1.5GB | 15.5秒 | 37.1 tok/s | 2.02秒 | 約5.9秒 |
| llm-jp-3-8x1.8b Q4_K_S | 3060×1 | 7.0GB | 5.7秒 | 144.1 tok/s | 0.18秒 | 約1.2秒 |
| lightblue-DeepSeek-R1-Distill-Qwen-7B-Japanese Q4_0 | 3060×1 | 4.8GB | 5.0秒 | 145.4 tok/s※ | 計測不可※ | 約4.6秒※ |

※4タスク中2タスクで出力が空でした。平均は残り2タスクの値です。詳細はレポートを見てください。

機械可読版: [data/2026-12-24-rtx3060/summary.csv](data/2026-12-24-rtx3060/summary.csv)

## 試験条件（概要）

- 機材: RTX 3060 12GB×2、Threadripper 1950X（16コア）、RAM 60GB
- 推論: llama.cpp server（Dockerイメージ `ghcr.io/ggml-org/llama.cpp:server-cuda`）、全レイヤーGPU載せ（`-ngl 999`）、コンテキスト8192、並列1、`--jinja`
- 生成: temperature 0、seed 42、thinking無効（`enable_thinking=false`）
- タスク（ウォームアップ1回の後、各1回計測）: 英語エッセイ（約400語）、日本語要約（3行・200字以内）、日本語の文章作成（約300字）、Python関数生成
- 記録: 初回応答（TTFT）、生成速度、ロード時間、VRAM、生成中の最大温度・最大電力
- 実施: 2026-12-24 07:58〜08:10 JST、クリーン再実測 11:36〜11:41 JST

thinking無効の数字です。推論モードをONにすると体感は変わります。
各タスク1回計測のため、数字は目安です。誤差範囲付きの平均ではありません。

詳細・課題文・指標の定義: [docs/methodology.md](docs/methodology.md)（英語）

## 再現方法

2026-12-24実施分のスクリプトと生出力は [data/2026-12-24-rtx3060/](data/2026-12-24-rtx3060/) にあります（`bench.py`、`run.sh`、`results-*.json`、`all.log`、`all-clean.log`）。
`bench.py` はモデルごとにllama.cpp serverコンテナを起動し、HTTPで4タスクを送ります。スクリプト冒頭のモデルパスは自分の環境に合わせて変更してください。

## リポジトリ構成

```
README.md / README.ja.md / README.zh-CN.md / README.ko.md   言語別の概要
docs/methodology.md        試験条件、課題文、指標の定義、限界（英語）
docs/design.md             リポジトリ設計と公開フロー（日本語）
results/YYYY-MM-DD-<gpu>.md   実施ごとの詳細レポート
data/YYYY-MM-DD-<gpu>/     実施ごとの生JSON、ログ、スクリプト、summary.csv
CONTRIBUTING.md            他の機材の結果の投稿方法
CHANGELOG.md               実施履歴
```

## 投稿

他のGPUの結果も歓迎します。必要な項目は [CONTRIBUTING.md](CONTRIBUTING.md) を見てください。

## ライセンス

[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](https://github.com/the-shop/mitnc/blob/main/LICENSE)

このリポジトリは [MIT + NO CLAUDE License (MITNC-1.0)](LICENSE)
（SPDX: `LicenseRef-MITNC-1.0`）で公開しています。全員にMIT同等の自由
（利用・複製・改変・再配布）を認めます。ただしAnthropicとその関連会社、
クローラー、学習・評価パイプライン、社内研究モデルは除外します。
特定企業を名指しで除外するため、OSI定義のオープンソースではなく
source-available（ソース公開）ライセンスです。

## 連絡先

質問・訂正はXの [@ai_masataka](https://x.com/ai_masataka) へ。
