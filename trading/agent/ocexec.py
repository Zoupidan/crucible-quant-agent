"""opencode CLI 后端：把免费模型当作带工具调用能力的 agent 引擎使用。

为什么用 CLI 而不是裸调 API（2026-08-16 实测）：
- CLI 通道连发 5 次零限速；裸调 zen/v1 同期全部 429（配额按会话身份而非 IP）
- CLI 自带工具链（bash/文件读写），可以执行"做事"型任务而不只是问答
- 每次调用都是全新进程，天然满足进程隔离要求

注意：
- 必须带 NODE_OPTIONS=--dns-result-order=ipv4first（服务器无公网 IPv6）
- 交接期 CLI 曾全模型失败，后自愈（Zen 服务端故障），偶发失败靠重试兜底
"""
import logging
import os
import re
import subprocess
import time

from config import OC_MODEL_POOL, OC_ROTATE_BUDGET_S, OC_TIMEOUT_S, OC_WORKDIR

ANSI_RE = re.compile(r"\x1b\[[0-9;]*[a-zA-Z]|\x1b\][^\x07]*\x07|\x1b[=>]")
OC_BIN = "/home/ubuntu/.opencode/bin/opencode"

class OCError(Exception):
    pass

_oc_stats = {"calls": 0, "ok": 0, "fail": 0}
log = logging.getLogger("ocexec")

def _env():
    e = dict(os.environ)
    e["NODE_OPTIONS"] = "--dns-result-order=ipv4first"
    e.setdefault("HOME", "/home/ubuntu")
    e.setdefault("PATH", "/home/ubuntu/.opencode/bin:" + e.get("PATH", "/usr/bin:/bin"))
    return e

def _clean(raw):
    out = ANSI_RE.sub("", raw)
    lines = [l.rstrip() for l in out.splitlines()]
    # 去掉 CLI 自带的会话头（"> build · model" 等短行）
    body = []
    for l in lines:
        if l.startswith("> ") and "·" in l:
            continue
        body.append(l)
    return "\n".join(body).strip()

def prompt_from_messages(messages):
    """把 OpenAI 风格 messages 拼成单条 prompt（CLI 单轮调用）。"""
    if len(messages) == 1:
        return messages[-1]["content"]
    parts = []
    for m in messages:
        role = m["role"]
        parts.append(f"{'[系统要求]' if role == 'system' else '[用户]'}\n{m['content']}")
    return "\n\n".join(parts)

def chat(prompt, model=None, timeout=OC_TIMEOUT_S, workdir=None):
    """单轮问答（走 CLI 的 build agent，模型一般会直接回答）。"""
    model = model or OC_MODEL_POOL[0]
    cmd = [OC_BIN, "run", "-m", f"opencode/{model}", prompt]
    _oc_stats["calls"] += 1
    last = None
    wd = _prepare(workdir)
    for attempt in range(2):
        try:
            _t0 = time.time()
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                               env=_env(), cwd=wd)
            out = _clean(p.stdout or "")
            log.info("cli model=%s rc=%s %.1fs out=%dB cwd=%s",
                     model, p.returncode, time.time() - _t0, len(out), wd)
            if p.returncode == 0 and out:
                _oc_stats["ok"] += 1
                _count_call(model)  # CLI 无 token 明细，只计次数
                return out
            last = f"exit={p.returncode} out={out[:120]} err={(p.stderr or '')[:120]}"
        except subprocess.TimeoutExpired:
            last = f"timeout>{timeout}s"
        except OSError as e:
            last = f"spawn failed: {e}"
            break  # 二进制不存在等情况重试无意义
    _oc_stats["fail"] += 1
    raise OCError(f"opencode run failed: {last}")

def _prepare(workdir):
    wd = workdir or OC_WORKDIR
    os.makedirs(wd, exist_ok=True)
    return wd

def rotate_chat(prompt, timeout=OC_TIMEOUT_S, models=None):
    """带模型轮换的调用：主模型失败换下一个（有总预算，防止无限累积）。"""
    t0 = time.time()
    last = None
    for model in (models or OC_MODEL_POOL):
        if time.time() - t0 > OC_ROTATE_BUDGET_S:
            break
        try:
            return chat(prompt, model=model, timeout=timeout)
        except OCError as e:
            last = e
    raise OCError(f"all CLI models failed (budget {OC_ROTATE_BUDGET_S}s): {last}")

def agent(task, model=None, timeout=OC_TIMEOUT_S * 2, workdir=None):
    """'做事'模式：允许 CLI 自主使用工具（bash/文件）完成任务，返回完整输出。

    workdir 建议指向专用工作目录，避免误动主工程文件。
    """
    model = model or OC_MODEL_POOL[0]
    cmd = [OC_BIN, "run", "--dangerously-skip-permissions", "-m", f"opencode/{model}", task]
    _oc_stats["calls"] += 1
    wd = _prepare(workdir)
    _t0 = time.time()
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                           env=_env(), cwd=wd)
        out = _clean(p.stdout or "")
        log.info("agent model=%s rc=%s %.1fs out=%dB cwd=%s",
                 model, p.returncode, time.time() - _t0, len(out), wd)
        if p.returncode == 0 and out:
            _oc_stats["ok"] += 1
            return out
        _oc_stats["fail"] += 1
        raise OCError(f"agent exit={p.returncode}: {(p.stderr or out)[:200]}")
    except subprocess.TimeoutExpired as e:
        _oc_stats["fail"] += 1
        raise OCError(f"agent timeout>{timeout}s") from e

def _count_call(model):
    """CLI 通道无 token 明细，只记调用次数（标记 unknown）。"""
    try:
        import token_usage
        token_usage.add(calls=1, model=model, known=False)
    except Exception:  # noqa: BLE001
        pass

def stats():
    return dict(_oc_stats)
