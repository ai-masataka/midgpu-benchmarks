# 로컬 LLM 벤치마크

[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](https://github.com/the-shop/mitnc/blob/main/LICENSE)

소비자용 GPU에서 로컬 LLM을 실행했을 때의 속도, VRAM 사용량, 출력 품질 실측 기록입니다.
매 실행마다 원본 데이터, 스크립트, 테스트 조건을 공개합니다. 재현과 비교가 가능합니다.

**언어:** [English](README.md) · [日本語](README.ja.md) · [简体中文](README.zh-CN.md) · 한국어(이 파일)

> 참고: 이 파일은 영어판 README.md를 AI로 번역한 것입니다. 숫자와 조건은 모든 언어 버전에서 동일합니다. 표현이 다를 경우 영어판이 기준입니다.

## 최신 결과: RTX 3060 12GB, 10개 모델 (2026-12-24)

RTX 3060 12GB 한 장으로 9B 모델의 Q4_K_M 양자화를 약 55 tok/s로 실행할 수 있습니다. 읽는 속도보다 빠르며, 요약, 글쓰기, 간단한 코드 생성에 충분합니다.
14B 모델도 12GB에 들어가며 속도는 약 35 tok/s입니다. 27B 모델은 3060 두 장이 필요하고 약 20 tok/s입니다.

가장 큰 차이는 양자화였습니다. 같은 Qwen3.5-9B에서 Q4_K_M은 55.5 tok/s(VRAM 5.6GB), Q8_0은 36.3 tok/s(VRAM 8.7GB)였습니다. 12GB 카드에서는 Q4가 기본 선택입니다. 이번 짧은 과제에서는 출력 품질 차이를 거의 구분할 수 없었습니다.

전체 보고서: [results/2026-12-24-rtx3060.md](results/2026-12-24-rtx3060.md) · 원본 데이터: [data/2026-12-24-rtx3060/](data/2026-12-24-rtx3060/)

### VRAM 용량별로 실행 가능한 모델

실측 하드웨어는 RTX 3060 12GB(1장과 2장)입니다. 8GB와 16GB 행은 실측한 VRAM 사용량에서 추정한 값이며, 해당 카드에서의 실측이 아닙니다.

| VRAM | 모델 | 속도 | 적합한 용도 |
|---|---|---|---|
| 8GB (추정) | gemma-4-E4B Q4_0 (3.4GB), Qwen3.5-9B Q4_K_M (5.6GB), Qwen3-8B Q4_K_M (6.0GB) | 3060에서 55–79 tok/s. 실제 속도는 카드의 메모리 대역폭에 따릅니다 | 요약, 글쓰기, 채팅 |
| 12GB (실측) | 위 모델에 더해 Qwen3-14B Q4_K_M (9.9GB), qwen2.5-coder-14b Q4_K_M (10.1GB), Qwen3.5-9B Q8_0 (8.7GB) | 약 35 tok/s (14B), 약 55 tok/s (9B Q4) | 코드 생성을 포함한 일상 사용 |
| 16GB (추정) | 14B Q4에 여유가 있습니다. 27B Q4_0은 클린 조건에서 두 장 합계 15.8GB였으므로 단일 16GB 카드에 들어갈 가능성이 있지만 여유는 거의 없습니다(추정) | 미실측 | 더 긴 컨텍스트 |
| 24GB = 12GB×2 (실측) | Qwen3.8-27B Q4_0, 텐서 분할 3:7(클린 조건: 4.8GB + 11.0GB) 또는 1:1(7.7GB + 8.1GB) | 약 20 tok/s | 큰 모델 시험용. 일상 사용에는 느림 |
| CPU 오프로드, MoE (실측) | Ornith-1.5-35B-A3B Q4_K_M, 전문가 부분은 CPU(`--cpu-moe`), VRAM 합계 2.7GB | 약 37 tok/s, 첫 토큰 지연 1.1–2.0초 | 작은 VRAM에서 큰 MoE 모델 실행 |

경고: 27B 두 장 분할 테스트는 GPU0에서 ComfyUI가 약 6.9GB를 사용하던 상태에서 시작했습니다. 테스트 후 그 VRAM 사용량은 사라졌습니다(215MiB만 사용). 모델을 두 장에 분할하면서 한쪽에서 이미지 생성을 동시에 돌리는 것은 실제로는 불가능합니다.

### 클린 조건 재실측 (ComfyUI 미실행, 2026-12-24 11:36–11:41 JST)

같은 조건으로 ComfyUI가 실행되지 않은 상태에서 재실측했습니다. ComfyUI 본체는 inactive(dead) 상태 그대로이며 재시작하지 않았습니다.

| 모델 | 구성 | VRAM | 생성 속도 | 첫 토큰 지연(요약) | 공존 시 |
|---|---|---|---|---|---|
| Qwen3.5-9B Q4_K_M | 3060 ×1(GPU0) | 5.4GB | 55.1 tok/s | 0.37초 | GPU1에서 55.5 tok/s |
| Qwen3-14B Q4_K_M | 3060 ×1(GPU0) | 9.7GB | 35.3 tok/s | 0.52초 | 35.5 tok/s |
| Qwen3.8-27B Q4_0 | 3060 ×2, 분할 3:7 | 4.8+11.0GB | 20.0 tok/s | 1.07초 | 20.0 tok/s. 합계 22.8GB에는 ComfyUI 약 6.9GB 포함 |
| Qwen3.8-27B Q4_0 | 3060 ×2, 분할 1:1 | 7.7+8.1GB | 20.1 tok/s | 1.06초 | — |

공존해도 생성 속도는 떨어지지 않았습니다. 문제는 VRAM 경합으로, 공존 프로세스가 밀려나는 것입니다. 27B의 클린 합계는 22.8GB가 아니라 15.8GB입니다. 원본 데이터: [results-clean.json](data/2026-12-24-rtx3060/results-clean.json) · [all-clean.log](data/2026-12-24-rtx3060/all-clean.log)

### 실측한 전체 모델

생성 속도는 4개 과제의 평균입니다. 첫 토큰 지연(TTFT)은 일본어 요약 과제의 값입니다. VRAM은 모델 로드 직후 사용량입니다. "300자"는 글쓰기 과제에서 실측한 토큰당 문자 수로 계산한, 일본어 300자 생성 시간 추정값입니다.

| 모델 | 구성 | VRAM | 로드 | 생성 속도 | 첫 토큰 지연 | 300자 |
|---|---|---|---|---|---|---|
| gemma-4-E4B-it Q4_0 | 3060 ×1 | 3.4GB | 13.4초 | 78.5 tok/s | 0.18초 | 약 2.2초 |
| Qwen3.5-9B Q4_K_M | 3060 ×1 | 5.6GB | 22.4초 | 55.5 tok/s | 0.36초 | 약 3.3초 |
| Qwen3-8B Q4_K_M | 3060 ×1 | 6.0GB | 3.5초 | 62.2 tok/s | 0.31초 | 약 3.4초 |
| Qwen3.5-9B Q8_0 | 3060 ×1 | 8.7GB | 56.8초 | 36.3 tok/s | 0.42초 | 약 4.7초 |
| Qwen3-14B Q4_K_M | 3060 ×1 | 9.9GB | 52.8초 | 35.5 tok/s | 0.51초 | 약 6.3초 |
| qwen2.5-coder-14b Q4_K_M | 3060 ×1 | 10.1GB | 8.8초 | 34.5 tok/s | 0.54초 | 약 6.0초 |
| Qwen3.8-27B Q4_0 | 3060 ×2, 분할 3:7 | 11.7+11.1GB | 53.4초 | 20.0 tok/s | 1.05초 | 약 9.1초 |
| Ornith-1.5-35B-A3B Q4_K_M | 3060 ×2 + CPU MoE | 1.2+1.5GB | 15.5초 | 37.1 tok/s | 2.02초 | 약 5.9초 |
| llm-jp-3-8x1.8b Q4_K_S | 3060 ×1 | 7.0GB | 5.7초 | 144.1 tok/s | 0.18초 | 약 1.2초 |
| lightblue-DeepSeek-R1-Distill-Qwen-7B-Japanese Q4_0 | 3060 ×1 | 4.8GB | 5.0초 | 145.4 tok/s* | 측정 불가* | 약 4.6초* |

\* 4개 과제 중 2개에서 출력이 비어 있었습니다. 평균은 나머지 2개 과제의 값입니다. 자세한 내용은 전체 보고서를 보세요.

기계 판독용 버전: [data/2026-12-24-rtx3060/summary.csv](data/2026-12-24-rtx3060/summary.csv)

## 테스트 조건 (요약)

- 하드웨어: RTX 3060 12GB ×2, Threadripper 1950X(16코어), RAM 60GB
- 런타임: llama.cpp server(Docker 이미지 `ghcr.io/ggml-org/llama.cpp:server-cuda`), 모든 레이어 GPU 탑재(`-ngl 999`), 컨텍스트 8192, 병렬 1, `--jinja`
- 생성: temperature 0, seed 42, thinking 비활성화(`enable_thinking=false`)
- 과제(워밍업 1회 후 각 1회 측정): 영어 에세이(약 400단어), 일본어 요약(3줄, 200자 이내), 일본어 글쓰기(약 300자), Python 함수 생성
- 기록: 첫 토큰 지연(TTFT), 생성 속도, 로드 시간, VRAM, 생성 중 최대 온도·전력
- 날짜: 2026-12-24 07:58–08:10 JST; 클린 재실측 11:36–11:41 JST

thinking을 끈 상태의 숫자입니다. 추론 모드를 켜면 체감 지연이 달라집니다.
각 과제를 1회만 측정했으므로 숫자는 참고값입니다. 오차 범위가 있는 평균이 아닙니다.

상세, 프롬프트, 지표 정의: [docs/methodology.md](docs/methodology.md)(영어)

## 재현

2026-12-24 실행의 스크립트와 원본 출력은 [data/2026-12-24-rtx3060/](data/2026-12-24-rtx3060/)에 있습니다(`bench.py`, `run.sh`, `results-*.json`, `all.log`, `all-clean.log`).
`bench.py`는 모델마다 llama.cpp server 컨테이너를 시작하고 HTTP로 4개 과제를 보냅니다. 스크립트 상단의 모델 경로는 자기 환경에 맞게 수정하세요.

## 저장소 구성

```
README.md / README.ja.md / README.zh-CN.md / README.ko.md   언어별 개요
docs/methodology.md        테스트 조건, 프롬프트, 지표 정의, 한계(영어)
docs/design.md             저장소 설계와 공개 흐름(일본어)
results/YYYY-MM-DD-<gpu>.md   실행별 전체 보고서
data/YYYY-MM-DD-<gpu>/     실행별 원본 JSON, 로그, 스크립트, summary.csv
CONTRIBUTING.md            다른 하드웨어 결과 제출 방법
CHANGELOG.md               실행 이력
```

## 기여

다른 GPU의 결과도 환영합니다. 필수 항목은 [CONTRIBUTING.md](CONTRIBUTING.md)를 보세요.

## 라이선스

[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](https://github.com/the-shop/mitnc/blob/main/LICENSE)

이 저장소는 [MIT + NO CLAUDE License (MITNC-1.0)](LICENSE)
(SPDX: `LicenseRef-MITNC-1.0`)로 공개합니다. 모두에게 MIT와 동등한 자유
(이용·복제·수정·재배포)를 허용합니다. 단, Anthropic과 그 계열사,
크롤러, 학습/평가 파이프라인, 사내 연구 모델은 제외합니다.
특정 기업을 지명해 제외하므로 OSI 정의의 오픈소스가 아닌
source-available(소스 공개) 라이선스입니다.

## 연락처

질문이나 정정은 X의 [@ai_masataka](https://x.com/ai_masataka)로 연락해 주세요.
