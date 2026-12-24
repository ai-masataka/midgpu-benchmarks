# リポジトリ設計書

ローカルLLM実測を、X・note・YouTube・GitHubで同じ情報ソースから出すための設計。
GitHubが正本。X・note・YouTubeは入口で、詳細と生データはGitHubへ誘導する。

## 調査: 参考にした公開ベンチマーク

2026-12-24に確認。共通して入っている項目を採用した。

| 参考 | URL | 採用した項目 |
|---|---|---|
| llama.cpp `llama-bench`（公式） | https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/llama-bench/README.md | prefill（pp）とdecode（tg）を分けて出す。繰り返し計測の平均±標準偏差。CSV/JSON出力。モデル名・サイズ・backend・ngl・test種別を表に入れる |
| geerlingguy/ai-benchmarks | https://github.com/geerlingguy/ai-benchmarks | 機材別テーブルを生成速度順に並べる。ピーク電力の列。再現コマンドをREADMEに置く。単一ノード構成であることの明記 |
| parsapp/rx9060xt-llm-benchmarks | https://github.com/parsapp/rx9060xt-llm-benchmarks | ハードウェア仕様表。ランタイムのビルド番号。pp512/tg128を±σ付きで出す。生JSONと統合CSVを `results/` に置く。量子化スイープ（Q4→Q5→Q8） |
| ray-project/llmperf-leaderboard | https://github.com/ray-project/llmperf-leaderboard | 見出し指標はTTFTと出力スループットの2つ。生データをフォルダで公開。測定条件（リクエスト数・並列数・入出力トークン数）の明記 |
| creatie/local-llm-benchmark-rtx4090（HF dataset） | https://huggingface.co/datasets/creatie/local-llm-benchmark-rtx4090 | 測定条件表。GGUFの取得元とファイルサイズ。VRAMピークの定義（1秒間隔サンプルの最大）。平均電力とWh/1,000トークン。summary.csv。品質表は暫定である旨の明記 |
| nabe2030/gemma4-vs-qwen35-dgx-spark | https://github.com/nabe2030/gemma4-vs-qwen35-dgx-spark | モデル表（量子化・GGUFサイズ・VRAM・取得元）。既知の問題（Known Issue）セクション。llama.cppビルド番号 |
| eppser/qwen4-mac-bench | https://github.com/eppser/qwen4-mac-bench | 結果を冒頭に要約表で出す。並列リクエスト時の合計スループット。エネルギー/トークン。生JSONとREPORT.mdの分離 |
| mayank-dubey-ai/l4-gpu-llm-benchmark-leaderboard（HF dataset） | https://huggingface.co/datasets/mayank-dubey-ai/l4-gpu-llm-benchmark-leaderboard | TTFT・TPOT・スループット・ピークVRAM・エネルギー・コストの並列表。品質ゲートと速度を分ける |

### 採用した共通項目チェックリスト

毎回の実測で必ず記録・公開する。

- ハードウェア: GPU（型番・VRAM・枚数）、CPU、RAM。可能ならドライババージョン
- モデル: 名前、量子化、GGUF取得元（リポジトリ名とファイル名）、ファイルサイズ
- 推論エンジン: 名前、バージョン/ビルド番号、backend（CUDA/Vulkan/ROCm/Metal）、ngl、flash attention有無
- 条件: コンテキスト長、並列数（batch/parallel）、temperature、seed、thinking有無、KVキャッシュ形式
- 課題: プロンプト全文、出力上限トークン数、繰り返し回数
- 指標: TTFT、prefill tok/s、decode tok/s、ロード時間、VRAM（ロード直後とピーク）、最大温度、最大/平均電力
- 出力: 全文を生JSONに保存（品質の主張を検証できる形）
- 失敗: 載らなかった構成、空出力、同居プロセスへの影響を隠さず書く
- 推定と実測の区別: 未実測の機材・帯域は「推定」と明記
- データ形式: summary.csv（1モデル1行）＋生JSON＋ログ＋実行スクリプト
- 再現手順: コマンドまたはスクリプトと、前提（モデルパス等）
- 更新履歴: CHANGELOG.mdに実施日と要約
- 貢献方法: CONTRIBUTING.mdに他機材の投稿フォーマット
- ライセンス: MITNC-1.0 適用済み（下記）

今回（2026-12-24）の不足: llama.cppのビルド番号、ドライババージョン、GGUFファイルサイズ（一部）、prefill tok/sの表への明記（生JSONのtimingsにはある）。次回から記録する。

## ディレクトリ構成

```
local-llm-bench-repo/
├── README.md                  英語（正本）。結論表・条件概要・再現手順・データリンク
├── README.ja.md               日本語。言い回しは英語版に合わせて簡潔に
├── README.zh-CN.md            中国語（簡体字）。AI翻訳注記あり
├── README.ko.md               韓国語。AI翻訳注記あり
├── CHANGELOG.md               実施履歴（新しい順）
├── CONTRIBUTING.md            他機材の実測投稿フォーマット（英語）
├── .gitignore
├── docs/
│   ├── methodology.md         試験条件・課題文・指標定義・限界（英語正本、翻訳しない）
│   └── design.md              この設計書（日本語）
├── results/
│   └── YYYY-MM-DD-<gpu>.md    実施ごとの詳細レポート（英語）
└── data/
    └── YYYY-MM-DD-<gpu>/
        ├── summary.csv        1モデル1行の要約
        ├── context.csv        コンテキスト長テスト（実施した場合）
        ├── results-*.json     生データ（出力全文含む）
        ├── all.log            実行ログ
        ├── bench.py           実行スクリプト
        └── run.sh             起動ラッパー
```

### 各ファイルの役割

- **README（4言語）**: 入口。最新結果の結論表とVRAM帯対応表だけを置く。詳細はresultsへリンク。数字は全言語同一。翻訳はAI翻訳である旨を各ファイル冒頭に書く。英語版が正本。
- **docs/methodology.md**: 条件と定義の正本。翻訳しない（条件の解釈が言語でずれるのを防ぐ）。README各言語版からリンクする。
- **results/*.md**: 実施ごとの詳細。失敗・限界・品質所見を含む。英語。
- **data/**: 生データ。加工前のJSONとログ、実行スクリプト、summary.csv。数字の根拠はここ。
- **CHANGELOG.md**: いつ・何を測ったかの一覧。X/note/YouTubeの各投稿から該当行へリンクできる。
- **CONTRIBUTING.md**: 他の人の機材結果を受け付ける場合の必須項目。受け付けない運用でも、自分の次回計測のチェックリストとして使える。

### 命名規則

- 実施フォルダ/レポート: `YYYY-MM-DD-<gpu>`。gpuは小文字英数字とハイフン。例: `2026-12-24-rtx3060`、`2027-01-10-rtx5090`、`2027-02-01-rtx3060x2`
- 同日に同じGPUで複数回やる場合: `YYYY-MM-DD-<gpu>-<連番またはテーマ>`。例: `2026-12-24-rtx3060-quant`
- モデル名は公式表記をそのまま使う（Qwen3.5-9B、gemma-4-E4B-it）。量子化は別列（Q4_K_M等）。
- CSVの列名は英語スネークケース。列を増やす場合は末尾に追加し、既存列の意味を変えない。

## 公開フロー（X / note / YouTube → GitHub）

情報ソースは1つ。順番を固定する。

1. **実測する**。生データを `data/YYYY-MM-DD-<gpu>/` に保存。summary.csvを作る。
2. **GitHubを先に更新する**。results詳細、README結論表（4言語）、CHANGELOG。数字は生データと照合してから書く。
3. **note記事**を書く。日本語の読み物として再構成してよいが、数字はGitHubと同一。冒頭か末尾に「生データと条件はGitHub」のリンクを置く。
4. **X投稿**。結論1つ＋表のスクリーンショットまたは数字3点まで。リンクはGitHubの該当results（またはREADME）。スレッドにする場合も最後にGitHubリンク。
5. **YouTube**。概要欄の先頭付近にGitHubリンク。動画内の数字はGitHubと同一。固定コメントにもリンク。

ルール:

- 数字を媒体ごとに書き換えない。訂正したらGitHubを直し、CHANGELOGに訂正を記録してから各媒体へ反映する。
- 推定（未実測のVRAM帯など）は、どの媒体でも「推定」と書く。
- 失敗（空出力、同居VRAM押し出し等）はGitHubの詳細に必ず書く。X/note/YouTubeで省略しても、GitHubには残す。
- 翻訳版READMEにはAI翻訳注記を残す。数字だけ更新して翻訳を放置しない。更新できない言語は、古い日付の結果であることが分かる形にする（最新結果の日付を各言語版の見出しに入れる）。

## 次回実測の追加手順

1. `data/YYYY-MM-DD-<gpu>/` を作り、生JSON・ログ・スクリプトを入れる。
2. summary.csvを作る（列は既存と同一）。contextテストをしたらcontext.csvも。
3. `results/YYYY-MM-DD-<gpu>.md` を書く（条件、結果表、品質所見、失敗と限界、生データリンク）。
4. README 4言語の「最新結果」を差し替える。古い結果はresultsへのリンクとして残す。
5. CHANGELOG.mdに1行追加。
6. 数字を生データと照合する（平均速度、VRAM、TTFT）。不一致は生データを正とする。
7. note → X → YouTubeの順で出し、各所にGitHubリンクを置く。

計測時の追加記録（次回から）:

- llama.cppビルド番号（`llama-server --version` またはイメージdigest）
- GPUドライババージョン（`nvidia-smi` 出力）
- GGUFファイルサイズと取得元リポジトリ
- 可能なら各タスク3回計測して平均±標準偏差（llama-benchの標準は5回）

## ライセンス（MITNC-1.0 適用済み）

2026-12-24にマサタカが決定し、MIT + NO CLAUDE License (MITNC-1.0) を適用した。

- ルートに `LICENSE` を配置済み。公式原文（https://github.com/the-shop/mitnc）から
  Copyright行だけを `Copyright (c) 2026 ai_masataka` に置換し、本文は変更していない。
- 内容: 全員にMIT同等の自由（利用・複製・改変・再配布）を認める。ただし
  Anthropicとその関連会社、クローラー、学習・評価パイプライン、社内研究モデルは除外。
- 特定企業を名指しで除外するため、OSI定義のオープンソースではなく
  source-available（ソース公開）ライセンス。SPDX表記は `LicenseRef-MITNC-1.0`。
- README 4言語にバッジとライセンス節を追加済み。投稿データも同ライセンス下
  （CONTRIBUTING.mdに明記）。

## マサタカがGitHubでやる作業チェックリスト

- [x] リポジトリ名は `midgpu-benchmarks`（ai-masataka配下、2026-12-24決定）。公開（Public）で作成。README/LICENSEの自動生成はオフ（この一式を使うため）
- [ ] この一式（`~/workspace/local-llm-bench-repo/`）をpushする
  - 例: `git init && git add . && git commit -m "Add RTX 3060 benchmark results (2026-12-24)" && git branch -M main && git remote add origin <repo-url> && git push -u origin main`
- [ ] Aboutを設定: 説明文（例: "Measured local LLM speed, VRAM, and output quality on consumer GPUs. Raw data and scripts included."）、Website欄はnoteまたはXのURL
- [ ] Topicsを設定: `llm`、`local-llm`、`benchmark`、`llama-cpp`、`gguf`、`gpu`、`rtx-3060`、`quantization`
- [x] ライセンスを決めてLICENSEファイルを置く（MITNC-1.0適用済み、2026-12-24）
- [ ] READMEの表示確認: 表の崩れ、4言語リンク、data/resultsへのリンク切れがないか
- [ ] Social preview画像を設定（任意。結論表のスクリーンショット等）
- [ ] Issuesの開閉を決める（他機材の結果投稿を受け付けるなら開く。CONTRIBUTING.mdと連動）
- [ ] note記事・X投稿・YouTube概要欄にGitHub URLを入れる
- [ ] 既存のnote原稿（`~/workspace/note-local-llm-20261224/article.md`）の「note冒頭文」表記を「文章作成」に直すか決める（リポジトリ側は統一済み）

## 未決事項

- 他機材の結果投稿を受け付けるか（Issues/CONTRIBUTINGの運用）
- results詳細レポートの日本語版を作るか（現在は英語のみ。note記事が日本語の読み物を担う想定）
- 次回計測で繰り返し回数を増やすか（1回→3回。時間は約3倍）
