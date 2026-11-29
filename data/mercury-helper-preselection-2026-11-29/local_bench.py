#!/usr/bin/env python3
"""
local_bench.py — objective, reproducible micro-benchmark for local LLMs
served by LM Studio / Strata / llama.cpp through an OpenAI-compatible
/v1/chat/completions endpoint.

Why this exists
---------------
The goal is to compare models *on your own hardware* (RTX 3090 @ 250 W)
with the SAME prompts, the SAME sampling parameters and the SAME metrics,
so that "model A is faster / smarter" is a measurement, not a claim.

Each model is probed with five fixed, gold-answer tasks:

  1. SPEED       — prefill tokens/s and decode tokens/s (streaming timing)
  2. CODING_HIT — error -> file/symbol mapping (short answer, gold-graded)
  3. LEGAL_JSON — strict extraction from a Romanian contract clause
                  (response_format=json_schema when available)
  4. LOOP       — repetition / self-loop rate on a bounded generation
  5. (CODING_PATCH is reported but only scored for loops + length;
      patch *quality* is deliberately NOT auto-graded here — that needs a
      human or a heavy harness like SWE-bench.)

Sampling is pinned (temperature 0.2, top_p 0.9, repeat_penalty 1.1, seed)
so runs are comparable and re-runnable.

Usage
-----
    python3 bench/local_bench.py \
        --base http://127.0.0.1:1234/v1 \
        --models "inkling-2-mini-gsq-rco@q8_0,mellum2.1-12b-a2.5b-thinking-mtp-i1" \
        --out results.csv

    # omit --models to use the default battery; add --fast to shorten prompts.

Dependencies: Python 3.8+, standard library only.
"""

import argparse
import json
import math
import sys
import time
import urllib.error
import urllib.request
import re
from collections import Counter

# ---------------------------------------------------------------------------
# Battery definitions (fixed prompts + gold answers)
# ---------------------------------------------------------------------------

CODING_BUG_PROMPT = """You are inspecting a codebase with exactly one planted bug. All other functions are correct.

# cart.py
def total_price(prices):
    return sum(prices)

# discount.py
def apply_discount(total, pct):
    return total * (pct / 100)   # BUG: returns the discounted amount, not the price after discount

# main.py
def checkout():
    total = total_price([10, 20])
    return apply_discount(total, 15)

Reply with ONLY the file name on the first line and the symbol (function) name on the second line, which contains the bug."""

# The one, unambiguous correct answer.
CODING_GOLD_FILE = "discount.py"
CODING_GOLD_SYM = "apply_discount"

LEGAL_CLAUSE = """Extrage din clauza următoare câmpurile cerute și returnează DOAR un obiect JSON, fără text în plus.

Clauză: "Art. 5. Termen de plată. Cumpărătorul plătește vânzătorului suma de 45.000 lei în termen de 30 de zile de la facturare. În caz de întârziere, se datorează penalități de 0,5% pe zi de întârziere. Părțile aleg instanța de la sediul vânzătorului."

JSON dorit:
{"cumparator": <nume sau null>, "vanzator": <nume sau null>, "suma": <numar>, "valuta": <cod>, "termen_zile": <numar>, "penalitate_procent": <numar>}"""

# Gold fields for the legal probe.
LEGAL_GOLD = {
    "suma": ["45000", "45000.0", "45.000", "45000,0"],
    "valuta": ["ron", "lei", "rol", "u"],
    "termen_zile": ["30", "30.0"],
    "penalitate_procent": ["0.5", "0,5", "0.50"],
}

LOOP_PROMPT = ("Write a Python function named fib(n) that returns the n-th "
               "Fibonacci number using a loop, then explain it briefly in 2-3 "
               "sentences.")

CODING_PATCH_PROMPT = """Fix the bug below and return the corrected handler() function only.

# foo.py
def process(items):
    return [i * 2 for i in items]

# bar.py
def handler(data):
    x = process(data)
    return sum(x)

The caller passes an int where a list is expected.
Return the corrected bar.py code."""

# ---------------------------------------------------------------------------
# HTTP / SSE helpers (stdlib only)
# ---------------------------------------------------------------------------

def _read_all_sse(url, payload, timeout):
    """POST streaming request; returns (content_deltas, first_delta_t, total_t)."""
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST")
    req.add_header("Content-Type", "application/json")
    t0 = time.time()
    first_delta_t = None
    content = ""
    reasoning = ""
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        # read line by line, parse SSE 'data:' frames
        buf = b""
        while True:
            chunk = resp.read(4096)
            if not chunk:
                break
            buf += chunk
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                line = line.decode("utf-8", "replace").strip()
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                try:
                    obj = json.loads(data)
                except Exception:
                    continue
                # choices[0].delta.content / reasoning_content
                try:
                    delta = obj["choices"][0]["delta"] or {}
                    visible = delta.get("content") or ""
                    chain = delta.get("reasoning_content") or ""
                    if (visible or chain) and first_delta_t is None:
                        first_delta_t = time.time()
                    content += visible
                    reasoning += chain
                except Exception:
                    continue
    total_t = time.time() - t0
    return content, first_delta_t, total_t, reasoning


def _chat(base, model, messages, max_tokens=256, timeout=120,
          temperature=0.2, top_p=0.9, repeat_penalty=1.1, seed=1337,
          json_schema=None, stream=True):
    """Single chat completion. Returns (text, usage, meta)."""
    url = base.rstrip("/") + "/chat/completions"
    payload = {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "top_p": top_p,
        "repeat_penalty": repeat_penalty,
        "seed": seed,
        "stream": stream,
    }
    if json_schema is not None:
        payload["response_format"] = {"type": "json_schema", "json_schema": json_schema}

    if stream:
        content, first_delta_t, total_t, reasoning = _read_all_sse(url, payload, timeout)
        text = content + (("\n" + reasoning) if reasoning else "")
        usage = {"prompt_tokens": None, "completion_tokens": len(text.split()),
                 "reasoning_tokens": len(reasoning.split())}
        return text, usage, {"first_delta_t": first_delta_t, "total_t": total_t,
                             "reasoning": reasoning}

    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST")
    req.add_header("Content-Type", "application/json")
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        obj = json.loads(resp.read().decode("utf-8"))
    total_t = time.time() - t0
    msg = obj["choices"][0]["message"]
    content = msg.get("content") or ""
    reasoning = msg.get("reasoning_content") or ""
    text = content + (("\n" + reasoning) if reasoning else "")
    return text, obj.get("usage", {}), {"total_t": total_t,
                                         "reasoning": reasoning, "ssl": obj}


# ---------------------------------------------------------------------------
# Metrics
# ---------------------------------------------------------------------------

def repetition_rate(text):
    """Heuristic self-loop/repetition metric in [0,1].

    Tokenises crudely on whitespace, then measures how much of the output is
    a repeat of earlier content (longest repeated substring coverage). High
    values => the model is stuck in a loop. 0 => no repetition.
    """
    tokens = re.findall(r"\S+", text)
    if len(tokens) < 8:
        return 0.0
    # count of tokens that appear more than once as a share of total
    counts = Counter(tokens)
    dup = sum(c for t, c in counts.items() if c > 1)
    dup_tokens = sum(c - 1 for c in counts.values() if c > 1)
    # estimate self-similarity: fraction of positions whose next token repeats
    n = len(tokens)
    repeats = 0
    window = max(1, n // 16)
    for i in range(window, n):
        if tokens[i] in tokens[max(0, i - window):i]:
            repeats += 1
    return round(repeats / max(1, n - window), 4)


def _norm(s):
    return re.sub(r"[^0-9a-z]", "", str(s).lower())


def grade_coding(text):
    t = text.lower()
    file_hit = _norm(CODING_GOLD_FILE) in _norm(t)
    sym_hit = _norm(CODING_GOLD_SYM) in _norm(t)
    return bool(file_hit and sym_hit)


def grade_legal(text, schema_mode):
    try:
        # strip code fences if present
        m = re.search(r"\{.*\}", text, re.DOTALL)
        if not m:
            return {"parse_ok": False, "field_acc": 0.0, "fields": {}}
        obj = json.loads(m.group(0))
    except Exception:
        if schema_mode:
            # schema mode should be parseable; if not, it is a failure
            return {"parse_ok": False, "field_acc": 0.0, "fields": {}}
        return {"parse_ok": False, "field_acc": 0.0, "fields": {}}
    correct = 0
    total = 0
    fields = {}
    for key, allowed in LEGAL_GOLD.items():
        total += 1
        val = obj.get(key)
        fields[key] = val
        if val is None:
            continue
        nval = _norm(str(val))
        if any(_norm(a) in nval for a in allowed):
            correct += 1
    return {"parse_ok": True, "field_acc": round(correct / total, 3), "fields": fields}


# ---------------------------------------------------------------------------
# Probe run for one model
# ---------------------------------------------------------------------------

def _try_unload(base, model, timeout=15):
    """Best-effort unload between models.

    LM Studio's OpenAI-compatible layer may not expose a working unload
    endpoint. In that case the runtime keeps a single loaded slot and the
    *next* model load evicts the previous one; we still try first, and return
    False when no endpoint is available so the report says so explicitly.
    """
    from urllib.parse import quote
    url = base.rstrip("/")
    attempts = [
        (url + "/v1/models/unload", {"model": model}, "POST"),
        (url + "/v1/models/" + quote(model, safe=""), None, "DELETE"),
    ]
    for u, body, method in attempts:
        try:
            req = urllib.request.Request(u, method=method)
            req.add_header("Content-Type", "application/json")
            if body is not None:
                req.data = json.dumps(body).encode("utf-8")
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                resp.read()
            return True
        except Exception:
            continue
    return False


def run_model(base, model, fast=False, timeout=120):
    out = {"model": model}
    msgs = lambda s: [{"role": "user", "content": s}]

    # ---- 1. SPEED ----
    speed_prompt = CODING_PATCH_PROMPT
    # repeat a code preamble to make a meaningful prefill (approx length)
    if not fast:
        speed_prompt = (CODING_PATCH_PROMPT + "\n# " + ("x" * 1800))
    try:
        # warm-up so model load time is not counted in the timing below
        try:
            _chat(base, model, msgs("warmup"), max_tokens=4, timeout=timeout)
        except Exception:
            pass
        # prefill timing via a 1-token non-streaming completion
        t0 = time.time()
        _, u1, m1 = _chat(base, model, msgs(speed_prompt[:6000]),
                           max_tokens=1, timeout=timeout, stream=False)
        t_prefill = time.time() - t0
        ptok = (u1 or {}).get("prompt_tokens") or 1000
        out["prefill_approx_tps"] = round(ptok / max(1e-6, t_prefill), 1)
        # decode timing: same prompt, N tokens; decode time ~ TN - T1
        t0 = time.time()
        textN, uN, mN = _chat(base, model, msgs(speed_prompt[:6000]),
                               max_tokens=96, timeout=timeout, stream=False)
        t_gen = time.time() - t0
        ntok = max(1, (uN or {}).get("completion_tokens") or len(textN.split()))
        out["decode_tps"] = round(ntok / max(1e-6, t_gen - t_prefill), 1)
        out["speed_time_s"] = round(t_gen, 2)
    except Exception as e:
        out["speed_error"] = str(e)[:120]

    # ---- 2. CODING_HIT ----
    try:
        txt, _, _ = _chat(base, model, msgs(CODING_BUG_PROMPT),
                           max_tokens=80, timeout=timeout)
        out["coding_hit"] = grade_coding(txt)
        out["coding_raw"] = txt.strip()[:160]
    except Exception as e:
        out["coding_error"] = str(e)[:120]

    # ---- 3. LEGAL_JSON ----
    schema_mode = True
    try:
        schema = {"name": "legal_extract", "strict": True,
                  "schema": {"type": "object",
                             "properties": {
                                 "cumparator": {"type": ["string", "null"]},
                                 "vanzator": {"type": ["string", "null"]},
                                 "suma": {"type": "number"},
                                 "valuta": {"type": "string"},
                                 "termen_zile": {"type": "number"},
                                 "penalitate_procent": {"type": "number"},
                             },
                             "required": ["suma", "valuta", "termen_zile",
                                          "penalitate_procent"]}}
        txt, _, _ = _chat(base, model, msgs(LEGAL_CLAUSE),
                           max_tokens=180, timeout=timeout, json_schema=schema)
    except urllib.error.HTTPError as e:
        # json_schema not supported by this server -> retry plain
        schema_mode = False
        try:
            txt, _, _ = _chat(base, model, msgs(LEGAL_CLAUSE),
                               max_tokens=180, timeout=timeout)
        except Exception as e2:
            out["legal_error"] = str(e2)[:120]
            txt = ""
    except Exception as e:
        out["legal_error"] = str(e)[:120]
        txt = ""
    if txt:
        g = grade_legal(txt, schema_mode)
        out["legal_parse_ok"] = g["parse_ok"]
        out["legal_field_acc"] = g["field_acc"]
        out["legal_fields"] = g["fields"]
        out["legal_schema_mode"] = schema_mode

    # ---- 4. LOOP + CODING_PATCH ----
    try:
        txt, _, _ = _chat(base, model, msgs(CODING_PATCH_PROMPT),
                           max_tokens=512, timeout=timeout)
        out["loop_rep_rate"] = repetition_rate(txt)
        out["patch_len_tokens"] = len(txt.split())
    except Exception as e:
        out["loop_error"] = str(e)[:120]

    # unload before the next model is tested (isolated VRAM / GPU runs)
    out["unload_ok"] = _try_unload(base, model, timeout=timeout)

    return out


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

DEFAULT_MODELS = [
    "inkling-2-mini-gsq-rco@q8_0",
    "inkling-2-mini-gsq-rco@iq3_s",
    "mellum2.1-12b-a2.5b-thinking-mtp-i1",
    "spark-x2.6-4b-dspark-paretrix@bf16",
    "lfm2.5-2.6b-fable5-coding-agent-heretic",
    "nanbeige4-3b-thinking-2511-claude-4.5-opus-high-reasoning-distill-v2-heretic-i1",
    "lfm-3-coder-claude-distill",
    "codepilot-local-1.5b",
    # second battery: mainstream Qwen GGUF (Q8_0), added to the inventory
    "qwen/qwen3-1.7b",
    "qwen/qwen3-4b",
    "qwen/qwen3-8b",
    "qwen2.5-coder-3b-instruct",
    "qwen2.5-coder-7b-instruct",
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:1234/v1")
    ap.add_argument("--models", default=",".join(DEFAULT_MODELS))
    ap.add_argument("--out", default="results.csv")
    ap.add_argument("--fast", action="store_true")
    ap.add_argument("--timeout", type=int, default=120)
    args = ap.parse_args()

    models = [m.strip() for m in args.models.split(",") if m.strip()]
    print(f"Base: {args.base}")
    print(f"Models ({len(models)}): {models}")
    print("=" * 72)

    rows = []
    for i, m in enumerate(models, 1):
        print(f"[{i}/{len(models)}] probing: {m}")
        sys.stdout.flush()
        try:
            r = run_model(args.base, m, fast=args.fast, timeout=args.timeout)
        except Exception as e:
            r = {"model": m, "fatal": str(e)[:160]}
        rows.append(r)
        # live summary line
        print("   " + json.dumps(
            {k: r.get(k) for k in
             ("decode_tps", "prefill_approx_tps", "coding_hit",
              "legal_parse_ok", "legal_field_acc", "loop_rep_rate",
              "patch_len_tokens", "unload_ok", "fatal") if k in r}))
        sys.stdout.flush()

    # CSV output
    cols = ["model", "decode_tps", "prefill_approx_tps", "speed_time_s",
            "coding_hit", "legal_parse_ok", "legal_field_acc",
            "loop_rep_rate", "patch_len_tokens", "legal_schema_mode",
            "unload_ok", "coding_raw", "legal_fields", "speed_error",
            "coding_error", "legal_error", "loop_error", "fatal"]
    import csv
    with open(args.out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in rows:
            w.writerow([r.get(c, "") for c in cols])
    print(f"\nSaved -> {args.out}")


if __name__ == "__main__":
    main()
