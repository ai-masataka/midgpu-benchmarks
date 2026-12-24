#!/usr/bin/env python3
"""Local LLM bench on 211: llama.cpp server-cuda via docker, GPU1-centred.
Usage: python3 bench.py main|extra|ctx|dl
Writes ~/note-llm-bench/results-<group>.json and prints progress.
Never touches ComfyUI (GPU0) or existing containers.
"""
import json, os, subprocess, sys, threading, time, urllib.request, urllib.error

HOME = os.path.expanduser("~")
OUTDIR = os.path.join(HOME, "note-llm-bench")
DLDIR = os.path.join(OUTDIR, "dl")
PORT = 18080
BASE = f"http://127.0.0.1:{PORT}"
IMG = "ghcr.io/ggml-org/llama.cpp:server-cuda"
os.makedirs(DLDIR, exist_ok=True)

def sh(cmd, timeout=120):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
    return r.returncode, (r.stdout or "") + (r.stderr or "")

def gpu_stat():
    rc, out = sh("nvidia-smi --query-gpu=index,memory.used,temperature.gpu,power.draw "
                 "--format=csv,noheader,nounits")
    rows = []
    for line in out.strip().splitlines():
        p = [x.strip() for x in line.split(",")]
        if len(p) == 4:
            rows.append({"gpu": int(p[0]), "vram_mib": int(p[1]),
                         "temp_c": int(p[2]), "power_w": float(p[3])})
    return rows

def http_json(path, payload=None, timeout=600):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(BASE + path, data=data,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())

class Sampler(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.stop_flag = False
        self.max_vram = {}
        self.max_temp = {}
        self.max_power = {}
    def run(self):
        while not self.stop_flag:
            for g in gpu_stat():
                i = g["gpu"]
                self.max_vram[i] = max(self.max_vram.get(i, 0), g["vram_mib"])
                self.max_temp[i] = max(self.max_temp.get(i, 0), g["temp_c"])
                self.max_power[i] = max(self.max_power.get(i, 0), g["power_w"])
            time.sleep(0.5)

def start_server(model_path, gpus, ctx=8192, ngl=999, extra=None):
    """model_path like /models/xxx.gguf inside container. Returns (ok, load_sec, log_tail)."""
    sh("docker rm -f note-llm-bench 2>/dev/null")
    time.sleep(1)
    cmd = ["docker", "run", "-d", "--rm", "--name", "note-llm-bench",
           "--gpus", gpus, "-p", f"127.0.0.1:{PORT}:8080",
           "-v", f"{HOME}/genai/models/gguf:/models:ro",
           "-v", "/mnt/data2t/ai/models/gguf:/models2:ro",
           "-v", f"{DLDIR}:/models3:ro",
           IMG, "-m", model_path, "-ngl", str(ngl), "-c", str(ctx),
           "-np", "1", "--host", "0.0.0.0", "--port", "8080", "--jinja"]
    if extra:
        cmd += extra
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        return False, time.time() - t0, "docker run failed: " + r.stderr[-2000:]
    while time.time() - t0 < 420:
        rc, out = sh("docker ps -q -f name=note-llm-bench")
        if not out.strip():
            _, log = sh("docker logs note-llm-bench 2>&1 | tail -30")
            return False, time.time() - t0, "container exited. log tail:\n" + log[-3000:]
        try:
            req = urllib.request.Request(BASE + "/health")
            with urllib.request.urlopen(req, timeout=3) as resp:
                if resp.status == 200:
                    return True, time.time() - t0, ""
        except Exception:
            pass
        time.sleep(1)
    _, log = sh("docker logs note-llm-bench 2>&1 | tail -30")
    return False, time.time() - t0, "health timeout. log tail:\n" + log[-3000:]

def stop_server():
    sh("docker stop note-llm-bench 2>/dev/null", timeout=60)
    time.sleep(2)

_counter = [0]
def chat_stream(prompt, max_tokens, temperature=0.0):
    _counter[0] += 1
    payload = {
        "model": "local",
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": temperature,
        "seed": 42,
        "stream": True,
        "stream_options": {"include_usage": True},
        "chat_template_kwargs": {"enable_thinking": False},
    }
    req = urllib.request.Request(BASE + "/v1/chat/completions",
                                 data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    ttft = None
    text = ""
    usage = {}
    timings = {}
    with urllib.request.urlopen(req, timeout=900) as resp:
        for raw in resp:
            line = raw.decode("utf-8", "ignore").strip()
            if not line.startswith("data:"):
                continue
            body = line[5:].strip()
            if body == "[DONE]":
                break
            try:
                obj = json.loads(body)
            except Exception:
                continue
            if obj.get("usage"):
                usage = obj["usage"]
            if obj.get("timings"):
                timings = obj["timings"]
            for ch in obj.get("choices", []):
                delta = ch.get("delta", {}).get("content") or ""
                if delta:
                    if ttft is None:
                        ttft = time.time() - t0
                    text += delta
    total = time.time() - t0
    comp = usage.get("completion_tokens")
    gen_tok_s = None
    if comp and ttft is not None and total > ttft:
        gen_tok_s = comp / (total - ttft)
    return {"ttft_s": round(ttft, 3) if ttft is not None else None,
            "total_s": round(total, 3),
            "prompt_tokens": usage.get("prompt_tokens"),
            "completion_tokens": comp,
            "gen_tok_s": round(gen_tok_s, 2) if gen_tok_s else None,
            "timings": timings,
            "output": text}

SUMMARY_SRC = (
    "ローカルLLMとは、クラウドのAPIを使わず、自分のパソコンやサーバーの中で大規模言語モデルを動かす使い方のことである。"
    "最大の利点は、入力した文章が外部に送信されないことと、使った分だけ課金される心配がないことだ。"
    "社内の文書や個人のメモなど、外に出したくないテキストを扱う場面では特に安心感がある。"
    "一方で、動かせるモデルの大きさはグラフィックボードのVRAM容量に強く制約される。"
    "VRAMが12GBあれば、量子化した9Bから14Bクラスのモデルが現実的な選択肢になる。"
    "量子化とは、モデルの重みを少ないビット数で表してファイルサイズとメモリ使用量を減らす技術で、"
    "4bit量子化では元のモデルのおよそ4分の1の容量で済むが、品質はわずかに落ちる場合がある。"
    "生成速度はモデルの大きさと量子化の方式、グラフィックボードのメモリ帯域でほぼ決まる。"
    "日常の文章作成や要約であれば、毎秒30トークンも出れば人間が読む速度より速く、待ち時間はほとんど気にならない。"
    "逆に、大きなモデルをCPUに逃がして動かすと速度は一桁台まで落ちることがあり、実用性は大きく下がる。"
    "近年は日本語に強い小型モデルも増えており、家庭用グラフィックボード1枚でも、"
    "要約、文章の下書き、簡単なコード生成といった用途なら十分に実用的になってきた。"
    "ただし、長い文書を一度に読ませる場合はコンテキスト長とVRAMの両方に注意が必要で、"
    "設定を詰めないと途中でメモリ不足になったり、極端に遅くなったりする。"
    "結局のところ、ローカルLLMは万能ではないが、用途と機材の釣り合いが取れれば、"
    "月額料金なしで何度でも使える道具として、かなり魅力的な選択肢である。"
)

TASKS = [
    ("speed_en", "Write an essay of about 400 words about the history of personal computers. "
                 "Start directly with the essay, no preamble.", 400),
    ("summary_ja", "次の文章を3行、200字以内で要約してください。要約だけを出力してください。\n\n" + SUMMARY_SRC, 300),
    ("writing_ja", "note記事の冒頭文を300字程度で書いてください。テーマは「RTX 3060でローカルLLMを試したら、"
                   "思ったより実用的だった」。読者は自宅PCでAIを動かすことに興味がある人です。冒頭文だけを出力してください。", 500),
    ("code_ja", "Pythonで、文字列のリストから重複を取り除き、最初に現れた順序を保ったまま返す関数 "
                "unique_in_order を書いてください。型ヒントと簡単なテストコードも付けてください。コードと短い説明だけを出力してください。", 600),
]

def run_model(label, model_path, gpus, ctx=8192, ngl=999, extra=None, tasks=TASKS):
    print(f"\n### {label}  {model_path} gpus={gpus} ctx={ctx} ngl={ngl} extra={extra}", flush=True)
    rec = {"label": label, "model_path": model_path, "gpus": gpus, "ctx": ctx,
           "ngl": ngl, "extra": extra, "vram_before": gpu_stat()}
    ok, load_s, err = start_server(model_path, gpus, ctx, ngl, extra)
    rec["load_s"] = round(load_s, 1)
    rec["started"] = ok
    if not ok:
        rec["error"] = err
        print("  START FAILED:", err[-500:], flush=True)
        stop_server()
        rec["vram_after_stop"] = gpu_stat()
        return rec
    rec["vram_loaded"] = gpu_stat()
    print(f"  loaded in {load_s:.1f}s vram={rec['vram_loaded']}", flush=True)
    # warmup (not recorded as task)
    try:
        chat_stream("こんにちは。一言で返事をしてください。", 16)
    except Exception as e:
        print("  warmup error:", e, flush=True)
    rec["tasks"] = {}
    sampler = Sampler()
    sampler.start()
    for name, prompt, mt in tasks:
        try:
            r = chat_stream(prompt, mt)
        except Exception as e:
            r = {"error": str(e)}
        rec["tasks"][name] = r
        print(f"  {name}: ttft={r.get('ttft_s')}s tok/s={r.get('gen_tok_s')} "
              f"ptok={r.get('prompt_tokens')} ctok={r.get('completion_tokens')}", flush=True)
    sampler.stop_flag = True
    sampler.join(timeout=3)
    rec["max_vram_mib"] = sampler.max_vram
    rec["max_temp_c"] = sampler.max_temp
    rec["max_power_w"] = sampler.max_power
    stop_server()
    rec["vram_after_stop"] = gpu_stat()
    return rec

def tokenize_count(text):
    try:
        r = http_json("/tokenize", {"content": text}, timeout=60)
        return len(r.get("tokens", []))
    except Exception:
        return None

def ctx_test():
    label = "Qwen3.5-9B ctx-length"
    print(f"\n### {label}", flush=True)
    rec = {"label": label, "vram_before": gpu_stat()}
    ok, load_s, err = start_server("/models/Qwen3.5-9B-Q4_K_M.gguf", "device=1", ctx=32768)
    rec["load_s"] = round(load_s, 1)
    rec["started"] = ok
    if not ok:
        rec["error"] = err
        stop_server()
        return rec
    rec["vram_loaded"] = gpu_stat()
    chat_stream("こんにちは。一言で返事をしてください。", 16)
    sentence = "ローカルLLMの実測では、生成速度と初回応答の速さ、VRAM使用量を条件と一緒に記録することが大切です。"
    per = tokenize_count(sentence) or 40
    rec["sentence_tokens"] = per
    rec["points"] = []
    for target in (500, 2000, 6000, 16000):
        reps = max(1, target // per)
        filler = "".join(f"({i})" + sentence for i in range(reps))
        prompt = ("次の記録メモを読んで、最後に「確認しました」とだけ返し、"
                  "続けてローカルLLMの利点を200字程度で説明してください。\n\n" + filler)
        r = chat_stream(prompt, 250)
        r["target_prompt_tokens"] = target
        r["output_head"] = r.pop("output", "")[:300]
        rec["points"].append(r)
        print(f"  target={target} ptok={r.get('prompt_tokens')} ttft={r.get('ttft_s')}s "
              f"tok/s={r.get('gen_tok_s')}", flush=True)
    stop_server()
    rec["vram_after_stop"] = gpu_stat()
    return rec

def hf_files(repo):
    url = f"https://huggingface.co/api/models/{repo}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        obj = json.loads(r.read().decode())
    return [s["rfilename"] for s in obj.get("siblings", [])]

def download(repo, filename):
    dst = os.path.join(DLDIR, filename)
    url = f"https://huggingface.co/{repo}/resolve/main/{filename}"
    if os.path.exists(dst) and os.path.getsize(dst) > 10**8:
        print(f"  have {filename} {os.path.getsize(dst)/2**30:.2f}GB", flush=True)
        return {"repo": repo, "file": filename, "path": dst,
                "size_bytes": os.path.getsize(dst), "url": url, "cached": True}
    print(f"  download {url}", flush=True)
    t0 = time.time()
    rc, out = sh(f"curl -fL --retry 5 -C - -o {dst}.part {url}", timeout=3600)
    if rc != 0:
        return {"repo": repo, "file": filename, "error": out[-1000:]}
    os.rename(dst + ".part", dst)
    return {"repo": repo, "file": filename, "path": dst,
            "size_bytes": os.path.getsize(dst), "url": url,
            "download_s": round(time.time() - t0, 1)}

def main():
    group = sys.argv[1] if len(sys.argv) > 1 else "main"
    results = {"group": group, "started_at": time.strftime("%Y-%m-%d %H:%M:%S %Z"),
               "gpu_before_all": gpu_stat(), "records": []}
    if group == "main":
        results["records"].append(run_model(
            "gemma-4-E4B-it Q4_0 GPU1", "/models/gemma-4-E4B-it-Q4_0.gguf", "device=1"))
        results["records"].append(run_model(
            "Qwen3.5-9B Q4_K_M GPU1", "/models/Qwen3.5-9B-Q4_K_M.gguf", "device=1"))
        results["records"].append(run_model(
            "Qwen3-14B Q4_K_M GPU1", "/models/Qwen3-14B-Q4_K_M.gguf", "device=1"))
        # 27B: GPU0 has ComfyUI ~6.9GB, free ~5.3GB. Try split favouring GPU1.
        r = run_model("Qwen3.8-27B Q4_0 dual split3,7",
                      "/models/Qwen3.8-27B-Q4_0.gguf", "all",
                      extra=["--tensor-split", "3,7"])
        results["records"].append(r)
        if not r["started"]:
            r = run_model("Qwen3.8-27B Q4_0 dual split2,8",
                          "/models/Qwen3.8-27B-Q4_0.gguf", "all",
                          extra=["--tensor-split", "2,8"])
            results["records"].append(r)
        if not r["started"]:
            r = run_model("Qwen3.8-27B Q4_0 GPU1 ngl32 CPU-offload",
                          "/models/Qwen3.8-27B-Q4_0.gguf", "device=1", ngl=32)
            results["records"].append(r)
    elif group == "ctx":
        results["records"].append(ctx_test())
    elif group == "extra":
        results["records"].append(run_model(
            "llm-jp-3-8x1.8b-instruct3 Q4_K_S GPU1 (Japanese)",
            "/models2/llm-jp-3-8x1.8b-instruct3-Q4_K_S.gguf", "device=1"))
        results["records"].append(run_model(
            "lightblue-DeepSeek-R1-Distill-Qwen-7B-Japanese Q4_0 GPU1",
            "/models2/lightblue-DeepSeek-R1-Distill-Qwen-7B-Japanese-Q4_0.gguf", "device=1"))
        results["records"].append(run_model(
            "qwen2.5-coder-14b-instruct Q4_K_M GPU1",
            "/models2/qwen2.5-coder-14b-instruct-q4_k_m.gguf", "device=1"))
        r = run_model("Ornith-1.5-35B-A3B Q4_K_M dual split3,7 cpu-moe",
                      "/models2/Ornith-1.5-35B-A3B-Q4_K_M.gguf", "all",
                      extra=["--tensor-split", "3,7", "--cpu-moe"])
        results["records"].append(r)
    elif group == "dl":
        # Quantisation comparison + 8B representative, repos verified via HF API.
        dls = []
        try:
            files = hf_files("unsloth/Qwen3.5-9B-GGUF")
            cand = [f for f in files if f.endswith("Q8_0.gguf")]
            print("Qwen3.5-9B-GGUF Q8 files:", cand, flush=True)
            if cand:
                dls.append(download("unsloth/Qwen3.5-9B-GGUF", cand[0]))
        except Exception as e:
            dls.append({"repo": "unsloth/Qwen3.5-9B-GGUF", "error": str(e)})
        try:
            files = hf_files("unsloth/Qwen3-8B-GGUF")
            cand = [f for f in files if f.endswith("Q4_K_M.gguf")]
            print("Qwen3-8B-GGUF Q4_K_M files:", cand, flush=True)
            if cand:
                dls.append(download("unsloth/Qwen3-8B-GGUF", cand[0]))
        except Exception as e:
            dls.append({"repo": "unsloth/Qwen3-8B-GGUF", "error": str(e)})
        results["downloads"] = dls
        for d in dls:
            if d.get("path"):
                results["records"].append(run_model(
                    f"{d['file']} GPU1 (downloaded)", "/models3/" + d["file"], "device=1"))
    results["gpu_after_all"] = gpu_stat()
    results["finished_at"] = time.strftime("%Y-%m-%d %H:%M:%S %Z")
    out = os.path.join(OUTDIR, f"results-{group}.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=1)
    print("\nWROTE", out, flush=True)

if __name__ == "__main__":
    main()
