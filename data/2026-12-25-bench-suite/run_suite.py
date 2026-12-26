#!/usr/bin/env python3
"""MidGPU bench suite runner (llama.cpp server-cuda via docker).

Usage on the GPU host:
  python3 run_suite.py --label "Qwen3.5-9B Q4_K_M" --model /models/Qwen3.5-9B-Q4_K_M.gguf --gpu device=1 --thinking on
  python3 run_suite.py --label "Qwen3.5-9B Q8_0"   --model /models3/Qwen3.5-9B-Q8_0.gguf  --gpu device=1 --thinking on

Writes results-<label-slug>-thinking-<on|off>.json next to this script (or --outdir).
Scoring is mechanical: unit tests for code, ANSWER match for reasoning,
length/keyword checks for long-form. Raw outputs are kept in the JSON.
"""
import argparse, json, os, re, subprocess, sys, threading, time, urllib.request

PORT = 18080
BASE = f"http://127.0.0.1:{PORT}"
IMG = "ghcr.io/ggml-org/llama.cpp:server-cuda"
HOME = os.path.expanduser("~")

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

class Sampler(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.stop_flag = False
        self.max_vram, self.max_temp, self.max_power = {}, {}, {}
        self.power_samples = []
    def run(self):
        while not self.stop_flag:
            for g in gpu_stat():
                i = g["gpu"]
                self.max_vram[i] = max(self.max_vram.get(i, 0), g["vram_mib"])
                self.max_temp[i] = max(self.max_temp.get(i, 0), g["temp_c"])
                self.max_power[i] = max(self.max_power.get(i, 0), g["power_w"])
                self.power_samples.append(g["power_w"])
            time.sleep(0.5)

def start_server(model_path, gpus, ctx, tensor_split=None, cpu_moe=False):
    sh("docker rm -f midgpu-bench 2>/dev/null"); time.sleep(1)
    cmd = ["docker", "run", "-d", "--rm", "--name", "midgpu-bench",
           "--gpus", gpus, "-p", f"127.0.0.1:{PORT}:8080",
           "-v", f"{HOME}/genai/models/gguf:/models:ro",
           "-v", "/mnt/data2t/ai/models/gguf:/models2:ro",
           "-v", f"{HOME}/note-llm-bench/dl:/models3:ro",
           IMG, "-m", model_path, "-ngl", "999", "-c", str(ctx),
           "-np", "1", "--host", "0.0.0.0", "--port", "8080", "--jinja"]
    if tensor_split:
        cmd += ["--tensor-split", tensor_split]
    if cpu_moe:
        cmd += ["--cpu-moe"]
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        return False, time.time() - t0, r.stderr[-2000:]
    while time.time() - t0 < 420:
        rc, out = sh("docker ps -q -f name=midgpu-bench")
        if not out.strip():
            _, log = sh("docker logs midgpu-bench 2>&1 | tail -30")
            return False, time.time() - t0, log[-3000:]
        try:
            with urllib.request.urlopen(BASE + "/health", timeout=3) as resp:
                if resp.status == 200:
                    return True, time.time() - t0, ""
        except Exception:
            pass
        time.sleep(1)
    return False, time.time() - t0, "health timeout"

def stop_server():
    sh("docker stop midgpu-bench 2>/dev/null", timeout=60); time.sleep(2)

def chat(prompt, max_tokens, thinking):
    payload = {"model": "local", "messages": [{"role": "user", "content": prompt}],
               "max_tokens": max_tokens, "temperature": 0.0, "seed": 42,
               "stream": True, "stream_options": {"include_usage": True},
               "chat_template_kwargs": {"enable_thinking": thinking}}
    req = urllib.request.Request(BASE + "/v1/chat/completions",
                                 data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    t0 = time.time(); ttft = None; text = ""; reasoning = ""; usage = {}
    with urllib.request.urlopen(req, timeout=1800) as resp:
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
            for ch in obj.get("choices", []):
                d = ch.get("delta", {})
                if d.get("reasoning_content"):
                    reasoning += d["reasoning_content"]
                    if ttft is None: ttft = time.time() - t0
                if d.get("content"):
                    if ttft is None: ttft = time.time() - t0
                    text += d["content"]
    total = time.time() - t0
    comp = usage.get("completion_tokens")
    return {"ttft_s": round(ttft, 3) if ttft else None, "total_s": round(total, 2),
            "prompt_tokens": usage.get("prompt_tokens"), "completion_tokens": comp,
            "gen_tok_s": round(comp / total, 2) if comp and total else None,
            "reasoning_chars": len(reasoning), "output": text}

def extract_code(text):
    m = re.search(r"```(?:python)?\s*\n(.*?)```", text, re.S)
    return m.group(1) if m else text

def score(task, output):
    cat = task["category"]
    if cat == "code":
        code = extract_code(output)
        try:
            ns = {}
            exec(code, ns)
            exec(task["tests"], ns)
            return {"pass": True}
        except Exception as e:
            return {"pass": False, "error": f"{type(e).__name__}: {e}"[:300]}
    if cat == "reasoning":
        m = re.findall(r"ANSWER:\s*(.+)", output)
        got = m[-1].strip().strip(".") if m else ""
        return {"pass": got.lower() == str(task["answer"]).lower(), "got": got}
    if cat == "instruction":
        try:
            obj = json.loads(extract_code(output))
            keys = task["checks"]["json_keys"]
            return {"pass": all(k in obj for k in keys), "keys": list(obj.keys())}
        except Exception as e:
            return {"pass": False, "error": str(e)[:200]}
    # long-form: mechanical checks only; quality judged from raw output
    c = task.get("checks", {}); res = {}
    if "max_chars" in c: res["chars"] = len(output); res["chars_ok"] = len(output) <= c["max_chars"]
    if "min_chars" in c: res["chars"] = len(output); res["chars_ok"] = c["min_chars"] <= len(output) <= c.get("max_chars", 10**9)
    if "max_words" in c or "min_words" in c:
        w = len(output.split()); res["words"] = w
        res["words_ok"] = c.get("min_words", 0) <= w <= c.get("max_words", 10**9)
    if "must_include" in c:
        res["included"] = {k: (k in output) for k in c["must_include"]}
    res["pass"] = all(v for k, v in res.items() if k.endswith("_ok")) and \
                  all(res.get("included", {}).values())
    return res

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--model", required=True, help="path inside container, e.g. /models/X.gguf")
    ap.add_argument("--gpu", default="device=1")
    ap.add_argument("--ctx", type=int, default=16384)
    ap.add_argument("--tensor-split", default=None)
    ap.add_argument("--cpu-moe", action="store_true")
    ap.add_argument("--thinking", choices=["on", "off"], default="on")
    ap.add_argument("--outdir", default=os.path.dirname(os.path.abspath(__file__)))
    ap.add_argument("--tasks", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "tasks.json"))
    a = ap.parse_args()
    suite = json.load(open(a.tasks, encoding="utf-8"))
    rec = {"label": a.label, "model": a.model, "gpu": a.gpu, "ctx": a.ctx,
           "thinking": a.thinking, "tensor_split": a.tensor_split, "cpu_moe": a.cpu_moe, "suite_version": suite["version"],
           "started_at": time.strftime("%Y-%m-%d %H:%M:%S %Z"),
           "gpu_before": gpu_stat(), "tasks": {}}
    ok, load_s, err = start_server(a.model, a.gpu, a.ctx, a.tensor_split, a.cpu_moe)
    rec["load_s"] = round(load_s, 1); rec["started"] = ok
    if not ok:
        rec["error"] = err; print("START FAILED", err[-500:], flush=True)
    else:
        rec["vram_loaded"] = gpu_stat()
        print(f"loaded {a.label} in {load_s:.1f}s", flush=True)
        try: chat("こんにちは。一言で返事をしてください。", 16, a.thinking == "on")
        except Exception as e: print("warmup error", e, flush=True)
        sampler = Sampler(); sampler.start()
        for task in suite["tasks"]:
            try:
                r = chat(task["prompt"], task["max_tokens"], a.thinking == "on")
                r["score"] = score(task, r["output"])
            except Exception as e:
                r = {"error": str(e), "score": {"pass": False}}
            r["category"] = task["category"]
            rec["tasks"][task["id"]] = r
            print(f"  {task['id']}: pass={r['score'].get('pass')} "
                  f"tok/s={r.get('gen_tok_s')} total={r.get('total_s')}s "
                  f"ctok={r.get('completion_tokens')}", flush=True)
        sampler.stop_flag = True; sampler.join(timeout=3)
        rec["max_vram_mib"] = sampler.max_vram
        rec["max_temp_c"] = sampler.max_temp
        rec["max_power_w"] = sampler.max_power
        if sampler.power_samples:
            rec["avg_power_w"] = round(sum(sampler.power_samples) / len(sampler.power_samples), 1)
    stop_server()
    rec["gpu_after"] = gpu_stat()
    rec["finished_at"] = time.strftime("%Y-%m-%d %H:%M:%S %Z")
    slug = re.sub(r"[^A-Za-z0-9]+", "-", a.label).strip("-").lower()
    out = os.path.join(a.outdir, f"results-{slug}-thinking-{a.thinking}.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False, indent=1)
    passed = sum(1 for t in rec["tasks"].values() if t.get("score", {}).get("pass"))
    print(f"WROTE {out}  pass {passed}/{len(rec['tasks'])}", flush=True)

if __name__ == "__main__":
    main()
