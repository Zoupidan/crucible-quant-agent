#!/usr/bin/env python3
"""Lightweight LLM prefix-cache probe (Phase 0 verification).

Pure Python 3.11 stdlib (D-006 compliant). Supports:
- --offline / --mock-kind deepseek|glm|both (zero network calls)
- Live endpoint probing (once quota resumes) with optional --stream SSE TTFT measurement
- Injecting x-opencode-session header automatically for opencode.ai endpoints
"""

import argparse
import http.client
import json
import os
from pathlib import Path
import sys
import time
import urllib.parse
import uuid
from typing import Any, Callable, Dict, List, Optional, Tuple

HERE = Path(__file__).resolve().parent
AGENT_DIR = HERE.parent / "agent"
if str(AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(AGENT_DIR))

_BASE_CONSTITUTION = (
    "【量化中台前缀缓存探针基座（BTCUSDT 永续合约）】\n"
    "1. 单标的硬约束：仅限 BTCUSDT 永续合约，周期限 '15m' / '5m' / '1h' / '4h'。\n"
    "2. 非对称赔率与止损纪律 (D-001 / D-026 / D-028)：design tp/sl in 2.5:1~6:1, "
    "trail >= max(0.030, sl, 0.55 * tp), 严禁 trail == sl。\n"
    "3. 状态门控与门限纪律：推荐 vol_expand / trend_up / trend_down / null，"
    "严禁使用 vol_squeeze，score_threshold 必须在 0.60 ~ 0.75 之间。\n"
    "4. 真实因子存在性铁律：严禁编造或修改因子后缀，必须严格照抄已注册因子名。\n"
    "5. 结构化输出要求：仅输出合法 JSON，禁止多余推理文字或 markdown 代码围栏。\n"
)

_SAMPLE_FACTORS = [
    "cvd_absorption_reversal_v1", "cvd_squeeze_ignition_v1", "squeeze_cvd_breakout_v1",
    "squeeze_breakout_trigger_v1", "delta_thrust_breakout_v1", "institutional_absorption_v1",
    "vol_expansion_momentum_v1", "alpha101_012_v1", "atr_pinbar_reject_v1",
    "LiquidityAbsorptionReversion_v1", "FlowConfirmMomentum_v1", "taker_imbalance_pulse_v1",
    "orderflow_obi_divergence_v1", "breakout_range_expansion_v1", "regime_volatility_ratio_v1",
    "funding_basis_pressure_v1", "iceberg_bid_absorption_v1", "reversion_zscore_band_v1",
]


def _approx_tokens(text: str) -> int:
    """Conservative token estimate (counts ASCII words + CJK chars)."""
    words = len(text.split())
    cjk = sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")
    return max(words + cjk, len(text) // 4)


def build_probe_prompts(min_prefix_tokens: int = 1200) -> Tuple[str, str, str]:
    """Construct a >=1024-token shared static prefix and two distinct short tails."""
    target = max(1024, int(min_prefix_tokens))
    chunks: List[str] = [_BASE_CONSTITUTION, "\n【真实注册因子参考切片】:\n"]
    idx = 0
    while _approx_tokens("".join(chunks)) < target:
        fn = _SAMPLE_FACTORS[idx % len(_SAMPLE_FACTORS)]
        chunks.append(
            f"- factor_{idx:03d}: name={fn}, family=quant_microstructure, "
            f"constraint=strict_causality_no_lookahead_t_plus_1_open_fill\n"
        )
        idx += 1
    shared_prefix = "".join(chunks) + "\n【探针尾部任务指令】:\n"
    prompt_1 = shared_prefix + "Call #1: Return JSON {\"probe_id\": 1, \"status\": \"ok\"}."
    prompt_2 = shared_prefix + "Call #2: Return JSON {\"probe_id\": 2, \"status\": \"ok\"}."
    return shared_prefix, prompt_1, prompt_2


def extract_usage_metrics(usage: Any) -> Dict[str, Any]:
    """Parse DeepSeek & GLM/OpenAI-compatible cache metrics from raw usage dict."""
    if not isinstance(usage, dict):
        usage = {}

    def _to_int(v: Any) -> int:
        try:
            return int(v or 0)
        except (TypeError, ValueError):
            return 0

    details = usage.get("prompt_tokens_details")
    if not isinstance(details, dict):
        details = {}
    comp_details = usage.get("completion_tokens_details")
    if not isinstance(comp_details, dict):
        comp_details = {}

    prompt_tokens = _to_int(usage.get("prompt_tokens"))
    completion_tokens = _to_int(usage.get("completion_tokens"))
    reasoning_tokens = _to_int(comp_details.get("reasoning_tokens"))
    cache_read = _to_int(
        usage.get("prompt_cache_hit_tokens")
        or details.get("cached_tokens")
        or usage.get("cache_read_input_tokens")
    )
    cache_miss = _to_int(usage.get("prompt_cache_miss_tokens"))
    if cache_miss == 0 and prompt_tokens > 0 and cache_read > 0:
        cache_miss = max(0, prompt_tokens - cache_read)
    elif cache_miss == 0 and prompt_tokens > 0 and "prompt_cache_miss_tokens" not in usage:
        cache_miss = max(0, prompt_tokens - cache_read)
    hit_ratio = round(cache_read / prompt_tokens, 4) if prompt_tokens > 0 else 0.0
    return {
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "reasoning_tokens": reasoning_tokens,
        "cache_read": cache_read,
        "cache_miss": cache_miss,
        "hit_ratio": hit_ratio,
    }


def build_request_spec(
    url: str,
    key: str,
    model: str,
    prompt: str,
    stream: bool = False,
    session_id: Optional[str] = None,
    max_tokens: int = 128,
) -> Dict[str, Any]:
    """Build HTTP request specification without touching the network."""
    parsed = urllib.parse.urlparse(url)
    if not parsed.hostname:
        raise ValueError(f"Invalid URL (missing hostname): {url!r}")
    is_https = parsed.scheme == "https"
    host = parsed.hostname
    port = parsed.port or (443 if is_https else 80)
    path = (parsed.path or "/") + (("?" + parsed.query) if parsed.query else "")

    payload: Dict[str, Any] = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": int(max_tokens),
        "temperature": 0.1,
    }
    if stream:
        payload["stream"] = True
        payload["stream_options"] = {"include_usage": True}

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {key}",
        "Connection": "keep-alive",
        "User-Agent": "Mozilla/5.0",
    }
    if "opencode.ai" in host:
        headers["x-opencode-session"] = session_id or str(uuid.uuid4())

    return {
        "url": url,
        "host": host,
        "port": port,
        "is_https": is_https,
        "path": path,
        "headers": headers,
        "body": json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        "payload": payload,
        "stream": bool(stream),
    }


def _parse_sse_stream(resp: Any, t0: float) -> Tuple[Dict[str, Any], float]:
    usage: Dict[str, Any] = {}
    ttft_s: Optional[float] = None
    content_parts: List[str] = []
    while True:
        raw_line = resp.readline()
        if not raw_line:
            break
        line = raw_line.decode("utf-8", "replace").strip()
        if not line.startswith("data:"):
            continue
        if ttft_s is None:
            ttft_s = time.perf_counter() - t0
        data_str = line[5:].strip()
        if data_str == "[DONE]":
            break
        try:
            chunk = json.loads(data_str)
        except json.JSONDecodeError:
            continue
        if isinstance(chunk.get("usage"), dict):
            usage = chunk["usage"]
        for ch in chunk.get("choices") or []:
            delta = ch.get("delta") or {}
            if delta.get("content"):
                content_parts.append(str(delta["content"]))
    total_s = time.perf_counter() - t0
    return {
        "choices": [{"message": {"content": "".join(content_parts)}}],
        "usage": usage,
        "_ttft_s": round(ttft_s if ttft_s is not None else total_s, 4),
        "_total_s": round(total_s, 4),
    }, total_s


def send_probe_request(
    spec: Dict[str, Any],
    timeout: int = 60,
    transport: Optional[Callable[[Dict[str, Any]], Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Send probe request via injected transport or stdlib http.client."""
    t0 = time.perf_counter()
    if transport is not None:
        resp_data = transport(spec)
        total_s = round(float(resp_data.get("_total_s", time.perf_counter() - t0)), 4)
        ttft_s = round(float(resp_data.get("_ttft_s", total_s)), 4)
        return {"data": resp_data, "ttft_s": ttft_s, "total_s": total_s}

    conn_cls = http.client.HTTPSConnection if spec["is_https"] else http.client.HTTPConnection
    conn = conn_cls(spec["host"], port=spec["port"], timeout=timeout)
    try:
        conn.request("POST", spec["path"], body=spec["body"], headers=spec["headers"])
        resp = conn.getresponse()
        if resp.status != 200:
            err_body = resp.read().decode("utf-8", "replace")
            raise RuntimeError(f"HTTP {resp.status}: {err_body[:400]}")
        if spec.get("stream"):
            data, total_s = _parse_sse_stream(resp, t0)
            return {"data": data, "ttft_s": data["_ttft_s"], "total_s": round(total_s, 4)}
        raw = resp.read().decode("utf-8", "replace")
        total_s = round(time.perf_counter() - t0, 4)
        data = json.loads(raw)
        return {"data": data, "ttft_s": total_s, "total_s": total_s}
    finally:
        try:
            conn.close()
        except Exception:
            pass


def make_mock_transport(kind: str = "deepseek", prefix_tokens: int = 1280) -> Callable[[Dict[str, Any]], Dict[str, Any]]:
    """Return an offline deterministic transport simulating Call 1 (cold) & Call 2 (warm cache hit)."""
    state = {"calls": 0}
    kind_l = str(kind or "deepseek").lower()
    total_in = max(1024, int(prefix_tokens)) + 32

    def _transport(spec: Dict[str, Any]) -> Dict[str, Any]:
        state["calls"] += 1
        call_no = state["calls"]
        hit = 0 if call_no == 1 else int(prefix_tokens)
        miss = total_in - hit
        if kind_l == "glm":
            usage: Dict[str, Any] = {
                "prompt_tokens": total_in,
                "completion_tokens": 18,
                "prompt_tokens_details": {"cached_tokens": hit},
                "completion_tokens_details": {"reasoning_tokens": 4},
            }
        else:
            usage = {
                "prompt_tokens": total_in,
                "completion_tokens": 18,
                "prompt_cache_hit_tokens": hit,
                "prompt_cache_miss_tokens": miss,
                "completion_tokens_details": {"reasoning_tokens": 4},
            }
        return {
            "id": f"mock-{kind_l}-{call_no}",
            "model": spec["payload"]["model"],
            "choices": [{"message": {"content": json.dumps({"probe_id": call_no, "status": "ok"})}}],
            "usage": usage,
            "_ttft_s": 0.42 if call_no == 1 else 0.11,
            "_total_s": 0.68 if call_no == 1 else 0.29,
        }

    return _transport


def resolve_endpoint_config(
    provider: Optional[str] = None,
    url: Optional[str] = None,
    model: Optional[str] = None,
    key_env: Optional[str] = None,
    offline: bool = False,
) -> Dict[str, str]:
    """Resolve URL, model, and API key from config (or safe offline placeholders)."""
    import config

    prof = {}
    if provider and isinstance(getattr(config, "PROVIDER_PROFILES", None), dict):
        prof = config.PROVIDER_PROFILES.get(provider) or {}

    resolved_url = url or prof.get("url") or getattr(config, "ARK_URL", "https://api.deepseek.com/chat/completions")
    resolved_model = model or prof.get("worker") or getattr(config, "ARK_MODEL_WORKER", "") or getattr(config, "ARK_MODEL", "deepseek-chat")
    resolved_key = os.environ.get(key_env, "") if key_env else ""
    if not resolved_key and not offline:
        resolved_key = getattr(config, "ARK_KEY", "") or ""
    if not resolved_key and offline:
        resolved_key = "offline-mock-key"
    return {"url": resolved_url, "model": resolved_model, "key": resolved_key}


def run_probe(
    url: str,
    key: str,
    model: str,
    stream: bool = False,
    min_prefix_tokens: int = 1200,
    transport: Optional[Callable[[Dict[str, Any]], Dict[str, Any]]] = None,
    printer: Optional[Callable[[str], None]] = print,
) -> Dict[str, Any]:
    """Run two consecutive probe requests sharing a static >=1024-token prefix."""
    shared_prefix, prompt_1, prompt_2 = build_probe_prompts(min_prefix_tokens=min_prefix_tokens)
    session_id = str(uuid.uuid4())
    results: List[Dict[str, Any]] = []
    for idx, prompt in enumerate((prompt_1, prompt_2), 1):
        spec = build_request_spec(
            url=url,
            key=key,
            model=model,
            prompt=prompt,
            stream=stream,
            session_id=session_id,
        )
        res = send_probe_request(spec, transport=transport)
        raw_usage = res["data"].get("usage") if isinstance(res["data"], dict) else {}
        metrics = extract_usage_metrics(raw_usage)
        entry = {
            "call": idx,
            "raw_usage": raw_usage,
            "metrics": metrics,
            "ttft_s": res["ttft_s"],
            "total_s": res["total_s"],
        }
        results.append(entry)
        if printer is not None:
            printer(
                f"[Probe Call #{idx}] model={model} ttft_s={entry['ttft_s']:.4f} "
                f"total_s={entry['total_s']:.4f} cache_read={metrics['cache_read']} "
                f"cache_miss={metrics['cache_miss']} hit_ratio={metrics['hit_ratio']:.4f}"
            )
            printer("raw_usage=" + json.dumps(raw_usage, ensure_ascii=False, sort_keys=True))

    return {
        "shared_prefix_chars": len(shared_prefix),
        "shared_prefix_approx_tokens": _approx_tokens(shared_prefix),
        "calls": results,
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="LLM Prefix Cache Probe (DeepSeek / GLM)")
    parser.add_argument("--provider", default=None, help="config.PROVIDER_PROFILES key")
    parser.add_argument("--url", default=None, help="Override chat completions URL")
    parser.add_argument("--model", default=None, help="Override model name")
    parser.add_argument("--key-env", default=None, help="Environment variable holding bearer key")
    parser.add_argument("--stream", action="store_true", help="Use SSE stream=True to measure TTFT")
    parser.add_argument("--offline", action="store_true", help="Offline simulation mode (zero network calls)")
    parser.add_argument(
        "--mock-kind",
        choices=("deepseek", "glm", "both"),
        default="both",
        help="Mock usage format in --offline mode",
    )
    parser.add_argument("--prefix-tokens", type=int, default=1200, help="Target shared prefix tokens (>=1024)")
    args = parser.parse_args(argv)

    cfg = resolve_endpoint_config(
        provider=args.provider,
        url=args.url,
        model=args.model,
        key_env=args.key_env,
        offline=args.offline,
    )

    if args.offline:
        kinds = ("deepseek", "glm") if args.mock_kind == "both" else (args.mock_kind,)
        for kind in kinds:
            print(f"=== Offline Mock Probe ({kind}) ===")
            transport = make_mock_transport(kind=kind, prefix_tokens=max(1024, args.prefix_tokens))
            run_probe(
                url=cfg["url"],
                key=cfg["key"],
                model=cfg["model"],
                stream=args.stream,
                min_prefix_tokens=args.prefix_tokens,
                transport=transport,
            )
        return 0

    if not cfg["key"]:
        print("ERROR: API key missing (use --offline for zero-network simulation).", file=sys.stderr)
        return 2

    run_probe(
        url=cfg["url"],
        key=cfg["key"],
        model=cfg["model"],
        stream=args.stream,
        min_prefix_tokens=args.prefix_tokens,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
