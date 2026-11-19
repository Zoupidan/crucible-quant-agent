"""zen/v1 免费模型封装：重试 + 模型轮换 + 看门狗硬超时 + 健壮 JSON 提取。

关键点（交接实测结论）：
- 端点无需 API Key；模型名必须裸名（不能带 opencode/ 前缀）
- 免费层限速严重（429 高发）→ 单模型重试 + 轮换 + 429 专用退避
- 限速期 Cloudflare 可能直接掐断连接且 Python SSL socket 不受 timeout 兜底
  → 每次尝试放进守护线程，join 超时后放弃（看门狗）
- 单次 chat() 有总墙钟预算，超时抛 LLMError，由上层节点降级处理
- 服务器无公网 IPv6 → 强制 getaddrinfo 只返回 IPv4
"""
import http.client
import json
import logging
import os
import random
import socket
import threading
import time
import uuid
import urllib.error
import urllib.parse
import urllib.request

import config
from config import (ARK_KEY, ARK_MODEL, ARK_MODEL_SEARCH, ARK_MODEL_SEARCH_PRO,
                    ARK_TIMEOUT_S, ARK_TIMEOUT_SEARCH, ARK_TIMEOUT_SUPERVISOR,
                    ARK_TIMEOUT_WORKER, ARK_URL, GO_FREE_QUARANTINE_S,
                    LIGHT_MODELS, LLM_BACKOFF_429_BASE_S, LLM_BACKOFF_BASE_S,
                    LLM_BACKOFF_CAP_S, LLM_BACKOFF_JITTER,
                    MODEL_POOL, MODEL_TIERS, OC_ENABLED, OC_MODEL_POOL)


def _backoff_sleep(attempt, rate_limited=False):
    """指数双倍退避：免费模型拥挤/限速时，逐次翻倍等待（带抖动防惊群）。

    常规失败: 4s→8s→16s→32s...  429限速: 15s→30s→60s→120s(封顶)。
    返回实际等待秒数（供日志/测试）。"""
    base = LLM_BACKOFF_429_BASE_S if rate_limited else LLM_BACKOFF_BASE_S
    delay = min(LLM_BACKOFF_CAP_S, base * (2 ** max(attempt, 0)))
    delay += random.uniform(0, delay * LLM_BACKOFF_JITTER)
    time.sleep(delay)
    return delay

# ---- 强制 IPv4（服务器无公网 IPv6，IPv6 优先会导致连接挂起）----
_orig_getaddrinfo = socket.getaddrinfo
def _ipv4_only(host, port, family=0, type=0, proto=0, flags=0):
    return _orig_getaddrinfo(host, port, socket.AF_INET, type, proto, flags)
socket.getaddrinfo = _ipv4_only

_stats = {"calls": 0, "ok": 0, "fail": 0, "rate_limited": 0, "watchdog": 0}
_log_lines = []
log = logging.getLogger("llm")

# Go 付费通道的"免费故障隔离"：免费首次故障后 1h 窗口内优先走付费，
# 窗口到期自动重试免费（免费恢复即切回）。见 chat()。
_free_down_since = 0.0
_go_priority_until = 0.0

def _free_ok():
    """免费通道恢复：清除故障隔离状态。"""
    global _free_down_since, _go_priority_until
    _free_down_since = 0.0
    _go_priority_until = 0.0

def _mark_free_down():
    """免费通道故障：记下首次故障时间，开启 1h 隔离窗口。"""
    global _free_down_since, _go_priority_until
    if not _free_down_since:
        _free_down_since = time.time()
    _go_priority_until = _free_down_since + GO_FREE_QUARANTINE_S

def _log(msg):
    line = f"{time.strftime('%H:%M:%S')} {msg}"
    _log_lines.append(line)
    del _log_lines[:-200]
    log.info("%s", msg)          # 端点留痕：通道/模型/结果同时落盘 agent.log

# 2026-09-18 zen 回退摘除（授权来源：用户明示「zen 备通道已停用、没用、不允许用」，
# 见 NEXT.md §2 / 交接指令当前版；llm.py 在禁区清单内，本改动为用户级放行项）：
# 原 `_post(model,...)` = `_post_to(ZEN_URL, None, ...)` —— zen 匿名直连 wrapper，
# 是 401 风暴的唯一入口（zen 对匿名请求一律 401 ModelError，实测 726 次）。
# 整体摘除，不保留 shim。`_post_to` 本体保留：council.py:154/187（禁区文件，
# B-5 跨供应商第二源）依赖它走自有端点，与 zen 无关。
# 回滚：git tag pre-zen-removal（含摘除前完整函数体）。

def _post_to(url, bearer, model, messages, max_tokens, temperature):
    """通用 OpenAI 兼容 POST（保留）。**唯一存活消费者**：council.py:154/187
    （禁区文件，B-5 跨供应商第二源，走 council 自有端点/凭据）。
    zen 用法（url=ZEN_URL, bearer=None）的唯一入口 `_post` 已摘除 ⇒ 401 风暴不可达。"""
    body = json.dumps({
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
    }).encode()
    headers = {"Content-Type": "application/json", "Connection": "close",
               "User-Agent": "curl/8.0"}  # CF 对 /zen/go 路径按 UA 拦截，urllib 默认 UA 会 403
    if bearer:
        headers["Authorization"] = f"Bearer {bearer}"
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=ARK_TIMEOUT_S) as r:
            data = json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        if e.code == 429:
            _stats["rate_limited"] += 1
            raise _RateLimited(f"429 rate limited ({model})") from e
        raise
    content = (data.get("choices") or [{}])[0].get("message", {}).get("content") or ""
    if not content.strip():
        raise ValueError(f"empty content (finish={((data.get('choices') or [{}])[0].get('finish_reason'))})")
    return content.strip(), data.get("usage", {})

class _RateLimited(Exception):
    pass

class LLMError(Exception):
    pass

_ark_idle_conns = {}
_ark_pool_lock = threading.Lock()

# D-059：opencode go 端点要求 x-opencode-session（缺头 400 MissingSessionID，探针 #2）。
# 每进程一个稳定会话 id——探针实测随机 uuid 亦通，稳定值利于上游路由粘滞。
_OC_SESSION_ID = str(uuid.uuid4())


# ---------------------------------------------------------------------------
# D-065：角色 → 超时（单一真源）
# ---------------------------------------------------------------------------
# 为什么要按角色而不按模型名：D-059 把 mimo 加进关键词后，worker 与 supervisor
# **全部**命中 supervisor 分支 ⇒ 都拿 180s，`ARK_TIMEOUT_WORKER`（90s）成死配置。
# D-059 当时是对的（防 worker 档超时），但 D-059 之后**模型只剩一个**，
# 按模型名分档已无区分力；按角色分才表达真实约束：
#   worker     —— 批量重活，**失败要快**（上层有硬编码降级语义可接），
#                 跑飞一次按 180s 计，4 个角色/轮 ⇒ 最坏 12 分钟/轮；
#   supervisor —— 终审/审计/辩论，**质量优先**，宁可等；
#   council    —— 三席对抗，单席独立窗口（`ARK_TIMEOUT_COUNCIL` 此前是死常量）。
# 实测基线（2026-09-27 生产日志 n=1908）：p50=2.6s p90=26.3s max=177.2s。
# worker 取 90s（≈3.4×p90）；supervisor 维持 180s。
_ROLE_TIMEOUT_KEY = {
    "worker": "ARK_TIMEOUT_WORKER",
    "supervisor": "ARK_TIMEOUT_SUPERVISOR",
    "council": "ARK_TIMEOUT_COUNCIL",
    "search": "ARK_TIMEOUT_SEARCH",
}


def _role_timeout(role, default=None):
    """按角色取超时；该角色未登记则返回 default（None = 交给模型名兜底分支）。"""
    key = _ROLE_TIMEOUT_KEY.get(str(role or ""))
    if not key:
        return default
    val = getattr(config, key, None)
    return int(val) if val else default


#: D-065：吞吐下界（token/秒），用于把「预算」换算成「所需秒数」。
#: 取自 2026-09-27 生产实测 n=1908（p50≈2.6s / p90≈26.3s）与 8 组真实端点探针
#: （9.2~48.1 tok/s）。**刻意取下界而非均值**——预算可行性必须按最坏吞吐保证，
#: 否则又会造出"预算给够却超时"的假成功。
LLM_TOKENS_PER_SEC_FLOOR = 12
#: 换算余量：首字延迟 + 收尾开销（实测首字 ~1~2s）
LLM_TIMEOUT_SLACK_S = 15
#: 单次调用超时硬上限：任何重试都不得超过它，否则一个节点能把整轮管线拖死
#: （实测 analyze 节点曾单次耗时 1252.6s 后 fallback）。
LLM_TIMEOUT_HARD_CAP_S = 300


def _affordable_budget(cur, timeout):
    """在超时约束下**能负担**的最大 token 预算（D-065 不变式②的单一真源）。

    **不变式：任何一次请求的 `max_tokens × 吞吐下界 + 余量 ≤ 该次超时`，
    且该次超时 ≤ 硬上限。**

    反例（= D-065 修掉的缺陷）：原实现 `bigger = min(max(mt*3, mt+4000), 16000)`
    在 supervisor 档算出 **15000**，而超时仍是 180s —— 15000 token 按实测
    9~48 tok/s（p50≈30）需 **375~500s**，**物理上生成不完** ⇒ 重试必然超时。

    更糟的是那个公式**恒大于可负担上限**（`mt+4000` 恒 > 4000，而硬上限
    300s 在 12 tok/s 下最多负担 (300-15)×12 = 3420）⇒ 该分支**可证明不可达**，
    是死代码。故改为：**先算硬上限内能负担多少，再取不超过它的最小放大**。

    ⚠️ 只以**硬上限**为约束，**不以调用时的 timeout 为约束**——本函数正是为了
    "同步放大 timeout"而存在：若拿当前 timeout 当上限，就等于禁止自己放大预算
    （首版实现犯了这个错 ⇒ 小预算场景下 `afford` 恒小于 `cur`，永远无法放大）。
    当前 timeout 在调用侧只作**下限**（`new_timeout = max(timeout, need_s)`）。

    返回值 ≤ `cur` 时表示"在硬上限内无法放大预算" ⇒ 调用方应放弃重试而不是无望等待。
    """
    afford = int((int(LLM_TIMEOUT_HARD_CAP_S) - LLM_TIMEOUT_SLACK_S)
                 * LLM_TOKENS_PER_SEC_FLOOR)
    if afford <= 0:
        return 0
    return int(min(max(int(cur) * 2, int(cur) + 1000), afford, 16000))


def _acquire_ark_conn(host, port, is_https, timeout):
    key = (host, port, is_https)
    with _ark_pool_lock:
        conns = _ark_idle_conns.setdefault(key, [])
        if conns:
            return conns.pop()
    if is_https:
        return http.client.HTTPSConnection(host, port=port, timeout=timeout)
    return http.client.HTTPConnection(host, port=port, timeout=timeout)

def _release_ark_conn(host, port, is_https, conn, healthy=True):
    key = (host, port, is_https)
    if not healthy or conn is None:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass
        return
    with _ark_pool_lock:
        conns = _ark_idle_conns.setdefault(key, [])
        if len(conns) < 5:
            conns.append(conn)
        else:
            try:
                conn.close()
            except Exception:
                pass

def _chat_ark(messages, max_tokens=1000, temperature=0.3, model=None, timeout=None,
              _length_retried=False, reasoning_effort=None, role=None):
    """Volcengine Ark (火山方舟) 高速执行层 (DeepSeek-V4-Flash)、审查层 (GLM-5.3) 与 搜索层 (Doubao)。

    使用纯标准库 http.client 直连，启用 Keep-Alive 长连接复用。
    针对付费套餐通道全面优化：零限速、零人为耗时等待，瞬态抖动原地极速重试，遵守 Rule D-006 零第三方依赖。

    reasoning_effort（2026-09-18 用户裁定「除 CEO 外最低推理」；**2026-09-28 D-074 改为按角色查表**）：
    非 None 时注入请求体。端点合法值 low|medium|high|xhigh|max（实测无关闭档，low 为最低）。
    ⚠️ 旧 docstring 写「仅非 CEO 调用点显式传 low；CEO 层不传保持默认推理」——
      **D-074 起这句已失效**：CEO 层的档位不是"不限"，而是按 `ROLE_REASONING_EFFORT`
      显式配置（challenger/compliance=high，council/ceo_review=xhigh）。
      当时只有两档可用，只能用"传不传"近似表达；探针实测 5 档全可用后这个近似就是错的。
      **docstring 与代码不一致是本项目最大的隐性缺陷来源（D-071 教训），故就地改正。**
    本参数为 None 时，**在入口**按 `role` 回落角色表（见下方 D-074 段）；
    调用方显式传入的值优先。

    role（D-065）：**默认 None = 不表态**，由 `chat()` 按分支显式传入（worker/supervisor）。
    ⚠️ 曾经的默认值 `"supervisor"` 是一个**静默误分类**：`worker_pipeline.py:64` 直接调
    `_chat_ark`（不经 `chat()`），于是 4 个 Worker 角色被记成 `role=supervisor` ——
    而 `role=` 正是 D-065 新建的**按角色可观测面**，一旦被污染就无法用它验证 D-065 效果
    （本次即被它误导过一次）。教训：**观测参数的默认值必须"无意见"，
    宁可缺数据也不可造错数据。**
    """
    # 2026-09-21 统一：地址 / 凭证 / 模型一律取自 config（LLM 单一真源），
    # 此处不得再内联 url 或模型名字面量。config.ARK_URL 已含 os.environ["ARK_URL"]
    # 覆盖与活动画像兜底（见 config.py 顶部 _LLM_SS / PROVIDER_PROFILES）。
    url = config.ARK_URL
    key = config.ARK_KEY
    if not model:
        model = config.ARK_MODEL
    if timeout is None:
        timeout = _role_timeout(role)
        if timeout is None:
            # D-059：加 "mimo" —— mimo 系推理模型（探针 #8-C reasoning 440 tokens），走
            # supervisor 超时档（实测 fat 117.8s，90s worker 档必超时）。
            # D-065：**此分支已成兜底**。原实现是唯一判据，而 D-059 把 mimo 加进关键词后，
            # **worker 与 supervisor 全部命中第一分支** ⇒ 都拿 180s，`ARK_TIMEOUT_WORKER`
            # 成了死配置。D-059 时是对的（当时要防 worker 档超时），D-065 起不再成立：
            # 模型只剩一个，按**模型名**分档已无区分力，必须按**角色**分。
            # D-073：加 "space-bunny" —— 实测该模型**确实产出 reasoning**
            # （探针：无档 383 字 / low 99 字 / high 422 字），属推理型；
            # 不命中本分支会掉到 worker 档，而 supervisor 档结构化产出实测需 57.9s+
            # ⇒ 会**静默超时降级**。关键词漏加 = 门槛静默失效，本项目已栽过多次。
            if model and any(k in model.lower() for k in ("glm", "reason", "deepseek-r", "v4.1", "expires", "pro", "mimo", "space-bunny")):
                timeout = getattr(config, "ARK_TIMEOUT_SUPERVISOR", 90)
            elif model and "doubao" in model.lower():
                timeout = getattr(config, "ARK_TIMEOUT_SEARCH", 35)
            else:
                timeout = getattr(config, "ARK_TIMEOUT_WORKER", 30)

    # 针对深度推理或思维链模型，自动提升 token 预算以防 reasoning 耗尽导致截断
    # D-059：加 "mimo" —— 实测 max_tokens=800 用到 703（reasoning 440）逼近截断线；
    # 地板抬 3000 纯抬上限（模型自然 stop 不多烧 token），防 finish=length 碎 JSON。
    # D-065 实测：**这个地板是承重的，不是过度配置**。worker 已限定 reasoning_effort=low，
    # 但 low **不是保证只是建议**（探针 B 组：low 仍出现 reasoning=14280 字 / finish=length）；
    # 把 worker 预算降到 200 后 **2/2 空正文**（探针 G 组，reasoning 580~617 字吃掉全部预算）
    # ⇒ 降预算会让 worker 什么都产不出。故地板保留。
    # D-073：加 "space-bunny" —— 该模型实测同样**先烧 reasoning 再出正文**
    # （无档 reasoning 383 字 / content 86 字；max_tokens=200 时 reasoning 378 字、
    # content 91 字，恰好卡在边缘）。关键词漏加会让它**不享受地板** ⇒ 预算一旦
    # 被调用方压小即重演"空正文"，且**不报错**（静默降级，铁律 14 的病）。
    if model and any(k in model.lower() for k in ("v4.1", "expires", "pro", "reason", "deepseek-r", "mimo", "space-bunny")):
        max_tokens = max(max_tokens, 3000)

    # ── D-074：按角色取推理强度（config 单一真源）──────────────────────────
    # 调用方**未显式指定** effort 时才回落到角色表；显式指定优先。
    # 放在**入口**而非各调用点，有两个理由：
    #   ① `council.py`（禁区）直接调 `_chat_ark(..., role="council")` 且**不传**
    #      effort —— 只改调用点的话这些调用拿不到角色配置，CEO 三席会退回端点
    #      默认（= 不限推理），恰是用户要改掉的行为；
    #   ② 表是唯一真源，改一处即全链路生效。
    # ⚠ 与 D-065 重试逻辑的关系（D-081 更正，2026-09-29）：
    #   本段曾写着「角色表填了值 ⇒ D-065 的降推理重试**不触发**，这是对的」——
    #   **那是错的，而且它把一个生产静默失效写成了契约**（D-071 同型病）。
    #   实测后果：入口在此把档位填满 ⇒ 下方 `:438` 的 `if not reasoning_effort`
    #   对全部 8 个已登记角色**恒假** ⇒ D-065 分支①（同预算 + 降一档重试）
    #   **永不触发** ⇒ 截断直接落到分支②「加预算」，而 `bigger <= max_tokens`
    #   时 `raise LLMError` ⇒ 一次**本可恢复**的截断变成**不可恢复**的硬失败。
    #   为什么原理由不成立：档位表管的是**正常路径**用什么强度；截断是**异常路径**，
    #   此时降一档再试一次**不违背指令**，它只是不把可恢复的失败升级为硬失败。
    #   D-065 自己的实测就在下方注释里：未限推理被截断时，同预算 + `low` 能完成
    #   （p50 9.3s / 0 空正文）；而 `low` 只是建议（low 仍出 reasoning=14280 字）。
    #   ⇒ 判据已改为 `reasoning_effort != "low"`（见下方截断分支）。
    if reasoning_effort is None and role:
        reasoning_effort = config.role_effort(role)

    # ── D-128（2026-10-25 用户令）高推理档的 token 预算保底 ──────────────────
    # 实测：effort=high + max_tokens=8000 ⇒ 模型思考 29,886 字把预算吃光、正文 0 字，
    # 随后按 D-081 重试低档 —— 每次验收白烧一次调用。同一模型同一档位在
    # max_tokens=24000 下 2.1s 正常返回（reasoning 仅 38 token）⇒ 保底 24000。
    # 这是纯抬上限：模型自然 stop，不会因为上限高就多烧 token。
    if str(reasoning_effort or "").lower() in ("high", "xhigh", "max"):
        max_tokens = max(max_tokens, 24000)

    if not key:
        raise LLMError("ARK_API_KEY 未配置")

    parsed = urllib.parse.urlparse(url)
    is_https = (parsed.scheme == "https")
    if not parsed.hostname:
        raise LLMError(f"LLM 端点地址非法（无 host）: {url!r} —— 检查 config.ARK_URL / LLM_PROVIDER")
    host = parsed.hostname
    port = parsed.port or (443 if is_https else 80)
    path = (parsed.path or "/") + (("?" + parsed.query) if parsed.query else "")

    _body = {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
    }
    if reasoning_effort:
        _body["reasoning_effort"] = reasoning_effort
    body = json.dumps(_body).encode("utf-8")

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {key}",
        "Connection": "keep-alive",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    }
    # D-059：go 端点会话头（按 host 条件注入，其他端点零扰动）
    if "opencode.ai" in (host or ""):
        headers["x-opencode-session"] = _OC_SESSION_ID

    max_attempts = 2
    data = None
    elapsed = 0.0

    for attempt in range(max_attempts):
        conn = _acquire_ark_conn(host, port, is_https, timeout)
        t0 = time.time()
        is_healthy = False
        try:
            conn.request("POST", path, body=body, headers=headers)
            resp = conn.getresponse()
            raw = resp.read().decode("utf-8", "replace")
            status = resp.status
            if status == 429:
                # 付费套餐通道若偶发并发波动，快速重试，绝不进入免费退避长睡眠
                _stats["rate_limited"] += 1
                is_healthy = True
                _release_ark_conn(host, port, is_https, conn, is_healthy)
                if attempt < max_attempts - 1:
                    _log(f"ARK_429_FAST_RETRY ({model}) attempt={attempt+1}")
                    continue
                raise LLMError(f"Ark 429 rate limit ({model})")
            elif status in (400, 404) and "expires" in (model or "").lower():
                # 针对限时内测模型（如 deepseek-v4.1-flash-expires-on-0910 到期下线）提供无感平滑自动降级
                _stats["fail"] += 1
                is_healthy = True
                _release_ark_conn(host, port, is_https, conn, is_healthy)
                fallback_m = config.ARK_MODEL_WORKER
                _log(f"ARK_MODEL_EXPIRED_FALLBACK ({model} -> {fallback_m})")
                return _chat_ark(messages, max_tokens=max_tokens, temperature=temperature, model=fallback_m, timeout=timeout,
                                 reasoning_effort=reasoning_effort)
            elif status != 200:
                _stats["fail"] += 1
                is_healthy = False
                _release_ark_conn(host, port, is_https, conn, is_healthy)
                raise LLMError(f"Ark HTTP error {status}: {raw}")

            data = json.loads(raw)
            is_healthy = True
            _release_ark_conn(host, port, is_https, conn, is_healthy)
            elapsed = time.time() - t0
            break
        except LLMError:
            raise
        except (http.client.HTTPException, socket.timeout, TimeoutError, OSError) as e:
            is_healthy = False
            _release_ark_conn(host, port, is_https, conn, is_healthy)
            if attempt < max_attempts - 1:
                _log(f"ARK_FAST_RETRY attempt={attempt+1} {type(e).__name__}: {e}")
                continue
            _stats["fail"] += 1
            raise LLMError(f"Ark connection error after {max_attempts} attempts: {e}") from e
        except Exception as e:
            is_healthy = False
            _release_ark_conn(host, port, is_https, conn, is_healthy)
            _stats["fail"] += 1
            raise LLMError(f"Ark connection error: {e}") from e

    choices = data.get("choices") or []
    if not choices:
        raise ValueError(f"Ark empty choices ({data})")
    ch0 = choices[0]
    finish = ch0.get("finish_reason")
    msg = ch0.get("message", {})
    content = msg.get("content") or ""
    reasoning = msg.get("reasoning_content") or msg.get("reasoning") or ""

    # ── 2026-09-11 c1122 复盘修复：绝不把 reasoning 冒充 content ──────────────
    # 原实现（本次删除）：
    #     if not content.strip() and (reasoning_content or reasoning):
    #         content = reasoning_content or reasoning
    # 后果三连，全部实测：
    #   ① 08:02 日报把模型思维链原文广播到 Telegram（journalctl 命中 5 行）；
    #   ② Worker 的 JSON 解析拿到 12000+ 字推理 → "no valid JSON" → 静默回落硬编码默认值；
    #   ③ 终审裁决解析拿到推理 → 无裁决词 → 曾按 fail-open 放行。
    # 根因：这些模型**先烧推理再产出正文**；预算不足时 content 为空而 reasoning 满载。
    # 把"没有答案"伪装成"有答案"，等于让每一层都吞下一份看似合理的假内容——
    # 与 c1122 完全同源的失效结构（报告了问题，却用默认值掩盖）。
    # 现改为：预算耗尽 → **先对因（降推理）**、再对症（加预算且同步加超时）；仍无正文
    # → 明确报错，由调用方按其既定语义处理（Worker 重试/降级、日报走本地兜底、
    # 终审落"无裁决"）。
    #
    # ── D-065 根修（2026-09-27 生产实测）────────────────────────────────────
    # 原实现 `bigger = min(max(max_tokens*3, max_tokens+4000), 16000)` 在 supervisor
    # 档算出 **15000**，而**超时仍是原来的 180s**。实测该模型吞吐 9~48 tok/s
    # （p50≈30）⇒ 15000 token 需 **375~500s**，物理上在 180s 内**生成不完**。
    # 即：**重试必然超时**——它把"截断失败"换成了"超时失败"，并把单轮墙钟再拉长
    # （生产实测 analyze 节点单次 1252.6s 后 fallback）。
    # 更本质的是**对错了因**：预算是症状，"我们要求了无限推理"才是病因。
    # 探针实测（同一 prompt、同一 5000 预算、真实端点各 3 次）：
    #   带"展开完整推理过程"指令  → p50 28.0s / max 36.3s / 0 空正文
    #   不带该指令                → p50 12.5s / max 29.7s / 0 空正文（输出质量无差别）
    #   low + 不带指令            → p50  9.3s / max  9.5s / 0 空正文
    # 而 `reasoning_effort="low"` **不是保证只是建议**：探针 B 组 low 仍出现
    # reasoning=14280 字 / finish=length / 空正文（与生产 `reasoning=14254字` 逐字复现）。
    # ⇒ 唯一可靠的两个杠杆是 **prompt** 与 **预算×超时配比**，故重试顺序改为：
    #   ① 未限推理 ⇒ **同预算、降推理**重试（对因，且必然能在原超时内完成）；
    #   ② 已限推理仍烧穿 ⇒ 确系预算不足，此时**加预算必须同步加超时**，
    #      并受硬上限约束（否则一个节点能把整轮管线拖死）。
    if not content.strip():
        if finish == "length" and reasoning and not _length_retried:
            # D-081：判据由 `if not reasoning_effort:` 改为 `!= "low"`。
            #   改前：对 8 个已登记角色**恒假**（入口已按 role 填满档位）
            #        ⇒ 分支①被完全旁路 ⇒ 截断升级为不可恢复的硬失败。
            #   改后：None（未登记）/ high / xhigh / medium 都**降一档**重试；
            #        已在 `low` 才落到分支②「确系预算不足 ⇒ 加预算+同步加超时」。
            #   逐位说明：未登记角色（None）改前改后**都**走分支① ⇒ 不是行为变更，
            #   只是**恢复了 D-074 之前对已登记角色也生效的那条安全网**。
            if reasoning_effort != "low":
                _log(f"ARK_REASONING_ATE_BUDGET ({model}) role={role}: "
                     f"reasoning={len(reasoning)}字 max_tokens={max_tokens} "
                     f"effort={reasoning_effort or 'default'} "
                     f"-> retry 同预算+reasoning_effort=low（D-065/D-081 对因）")
                return _chat_ark(messages, max_tokens=max_tokens,
                                 temperature=temperature, model=model,
                                 timeout=timeout, _length_retried=True,
                                 reasoning_effort="low", role=role)
            bigger = _affordable_budget(max_tokens, timeout)
            if bigger <= max_tokens:
                _log(f"ARK_REASONING_ATE_BUDGET ({model}) role={role}: 已限推理仍"
                     f"烧穿预算({max_tokens})，且硬上限 {LLM_TIMEOUT_HARD_CAP_S}s 内"
                     f"无可负担的更大预算 -> 不做无望重试，交上层降级")
                raise LLMError(
                    f"Ark 推理预算不足且无可负担的放大空间(cur={max_tokens}, "
                    f"cap={LLM_TIMEOUT_HARD_CAP_S}s, "
                    f"floor={LLM_TOKENS_PER_SEC_FLOOR}tok/s): "
                    f"reasoning={len(reasoning)}字")
            need_s = int(bigger / LLM_TOKENS_PER_SEC_FLOOR) + LLM_TIMEOUT_SLACK_S
            new_timeout = min(max(int(timeout or 0), need_s), LLM_TIMEOUT_HARD_CAP_S)
            _log(f"ARK_REASONING_ATE_BUDGET ({model}) role={role}: reasoning={len(reasoning)}字 "
                 f"max_tokens={max_tokens} -> retry {bigger} + timeout "
                 f"{int(timeout or 0)}->{new_timeout}s（D-065 预算按超时可负担量定）")
            return _chat_ark(messages, max_tokens=bigger, temperature=temperature,
                             model=model, timeout=new_timeout,
                             _length_retried=True,
                             reasoning_effort=reasoning_effort, role=role)
        if finish == "length" and "expires" in (model or "").lower():
            fallback_m = config.ARK_MODEL_WORKER
            _log(f"ARK_LENGTH_FALLBACK ({model} -> {fallback_m})")
            return _chat_ark(messages, max_tokens=max_tokens, temperature=temperature,
                             model=fallback_m, timeout=timeout,
                             reasoning_effort=reasoning_effort, role=role)
        raise LLMError(
            f"Ark 无正文(finish={finish}, reasoning={len(reasoning)}字): "
            "拒绝以推理冒充正文（c1122 复盘条款）")

    # ── D-066：检测并留痕「截断但非空」的正文 ─────────────────────────────
    # 原实现只处理"正文为空"（上面的 if），于是 `finish_reason == "length"`
    # 且正文非空的**半截内容**被当成正常结果原样返回。生产实物证据：
    #   raw 长度 3589 字符（≈900 token）而 max_tokens=5000
    #   ⇒ reasoning 吃掉约 4100 token（82%），正文在字符串中间被硬截断
    #   （`{`×1 / `}`×0，Unterminated string）⇒ JSON 必然解析失败
    # 而此前**全仓没有任何地方消费 finish_reason**（除 content 为空的分支），
    # 所以"预算被 reasoning 吃光"这件事在日志里完全不可见。
    # 现补一行留痕：让"截断"成为可观测事实，由上游决定是重试还是降级。
    if finish == "length":
        _stats["truncated"] = _stats.get("truncated", 0) + 1
        _log(f"ARK_CONTENT_TRUNCATED ({model}) role={role} "
             f"reasoning={reasoning_effort or 'default'} max_tokens={max_tokens} "
             f"reasoning_len={len(reasoning)}字 content_len={len(content)}字 "
             f"—— 正文被硬截断，结构化输出（JSON）极可能不完整")

    _stats["calls"] += 1
    _stats["ok"] += 1
    usage = data.get("usage") if isinstance(data, dict) else {}
    if not isinstance(usage, dict):
        usage = {}
    in_tok, out_tok, cache_hit, cache_miss, reasoning_tok = _extract_cache_tokens(usage)
    # D-065：日志带 role 与 reasoning 档。**这是补一个数据缺口**——此前 ARK_OK 只有
    # 模型名与总耗时，而 D-059 之后全系统只剩一个模型，故"哪个角色慢"完全不可见
    # （生产 n=1908 只有聚合 p50=2.6/p90=26.3/max=177.2，无法归因）。
    # 加角色后，worker 超时是否设得合适、supervisor 是否该再放宽，都可按角色实测。
    _log(f"ARK_OK {model} role={role} reasoning={reasoning_effort or 'default'} "
         f"max_tokens={max_tokens} lat={elapsed:.2f}s "
         f"in={in_tok} out={out_tok} cache_hit={cache_hit}")
    _record_direct_tokens(usage, model, role=role)
    return content.strip()


def chat_search(messages, max_tokens=800, temperature=0.2, model=None):
    """搜索与宏观分析通道（免等待高速直连）。

    2026-09-18：搜索属非 CEO 低价值高频调用，最低推理档。
    D-074（2026-09-28）：档位改为按角色表取（`ROLE_REASONING_EFFORT["search"]`，默认 low），
    不再硬编码——旧 docstring 的「强制最低推理档（reasoning_effort=low）」已失效。
    顺带修：此前这两处调用**没带 `role=` 标签**，而 `role` 是 D-065/D-074 的按角色观测面，
    搜索通道的档位在日志里因此一直显示 `role=None`（铁律 13：宁可缺数据也不可造错数据）。
    """
    search_model = model or config.ARK_MODEL_SEARCH
    # D-074：不再硬编码 low，改按角色查表（config.ROLE_REASONING_EFFORT["search"]）
    _search_effort = config.role_effort("search")
    try:
        return _chat_ark(messages, max_tokens=max_tokens, temperature=temperature, model=search_model,
                         reasoning_effort=_search_effort, role="search")
    except Exception as e:
        pro_model = config.ARK_MODEL_SEARCH_PRO
        if search_model != pro_model:
            try:
                return _chat_ark(messages, max_tokens=max_tokens, temperature=temperature, model=pro_model,
                                 reasoning_effort=_search_effort, role="search")
            except Exception:
                pass
        raise


def fetch_live_market_metrics(symbol="BTCUSDT"):
    """使用纯标准库获取实时行情与微观资金费率指标（Rule D-006，零第三方依赖）。"""
    metrics = {"symbol": symbol, "timestamp": int(time.time()), "source": "binance_public_fapi"}
    try:
        req = urllib.request.Request(
            f"https://fapi.binance.com/fapi/v1/ticker/24hr?symbol={symbol}",
            headers={"User-Agent": "Mozilla/5.0"}
        )
        with urllib.request.urlopen(req, timeout=2.5) as resp:
            data = json.loads(resp.read().decode("utf-8", "replace"))
            metrics["price"] = float(data.get("lastPrice", 0))
            metrics["price_change_24h"] = float(data.get("priceChangePercent", 0))
            metrics["volume_24h"] = float(data.get("volume", 0))
            metrics["high_24h"] = float(data.get("highPrice", 0))
            metrics["low_24h"] = float(data.get("lowPrice", 0))
    except Exception as e:
        metrics["ticker_note"] = f"live ticker fallback: {e}"

    try:
        req = urllib.request.Request(
            f"https://fapi.binance.com/fapi/v1/premiumIndex?symbol={symbol}",
            headers={"User-Agent": "Mozilla/5.0"}
        )
        with urllib.request.urlopen(req, timeout=2.5) as resp:
            data = json.loads(resp.read().decode("utf-8", "replace"))
            metrics["funding_rate"] = float(data.get("lastFundingRate", 0))
            metrics["mark_price"] = float(data.get("markPrice", 0))
            metrics["index_price"] = float(data.get("indexPrice", 0))
    except Exception as e:
        metrics["funding_note"] = f"live funding fallback: {e}"

    return metrics


def search_macro(topic="BTCUSDT日内微观与宏观流动性研判", max_tokens=600):
    """为系统 CEO/Supervisor 提供宏观研究与搜索情报。

    结合实时盘口指标，调用火山方舟豆包模型输出结构化研判。
    """
    metrics = fetch_live_market_metrics("BTCUSDT")
    prompt = (
        f"你是量化投资系统最高治理层（CEO/Supervisor）的宏观研究与搜索智库（基于火山方舟豆包模型）。\n"
        f"当前研究标的与主题：{topic}\n"
        f"【全网实时行情与资金面硬指标】\n"
        f"{json.dumps(metrics, ensure_ascii=False, indent=2)}\n\n"
        "请结合以上最新实时数据与加密货币宏观流动性特征（ETF资金流向、美债与美元指数、爆仓清算与流动性吸收），"
        "为系统 CEO 生成结构化的决策情报。\n"
        "严格以 JSON 格式输出，包含以下字段：\n"
        "{\n"
        '  "regime": "trend|vol_squeeze|high_vol_chop|liquidation_cascade",\n'
        '  "macro_summary": "100字以内的宏观与流动性现状综述",\n'
        '  "factor_guidance": ["对因子挖掘与组合的3条具体指导"],\n'
        '  "risk_warning": "针对日内交易的硬风险警示"\n'
        "}"
    )
    try:
        raw = chat_search([{"role": "user", "content": prompt}], max_tokens=max_tokens, temperature=0.2)
        parsed = extract_json(raw)
        if isinstance(parsed, dict) and "regime" in parsed:
            parsed["metrics"] = metrics
            return parsed
    except Exception as e:
        _log(f"SEARCH_MACRO_FAIL: {e}")
    # 优雅兜底，绝不阻塞 CEO 正常治理流程
    return {
        "regime": "vol_squeeze",
        "macro_summary": "外网宏观实时检索降级，维持常规日内波动率与流动性偏紧防御基准。",
        "factor_guidance": [
            "严格限定单标的 BTCUSDT 多因子组合状态门控",
            "优先推进日内反转与流动性吸收因子 (taker_exhaustion / liq_sweep)",
            "维持严格止损与2x手续费应力测试"
        ],
        "risk_warning": "宏观信息流暂未同步，严禁单边盲目追高，警惕流动性假突破风险。",
        "metrics": metrics
    }


def chat(messages, max_tokens=1000, temperature=0.3, light=False, tier="worker", model=None,
         reasoning="deep"):
    """双通道对话（按速度/配额优先级）：Ark(worker/supervisor) → serve → CLI → zen 直连。

    tier 分工制度：worker(便宜快,干重活) / supervisor(强模型,审查验收)。
    - worker 档优先路由至 CommandCode DeepSeek-V4-Flash (< 3.0s 极速响应)。
    - supervisor 档直接走 CommandCode DeepSeek-V4.1-Flash 深度推理终审。
      （2026-09-18 用户裁定：omen-alpha 通道早已下线，摘除 supervisor 链路
      残留的 GO 优先调用——此前每轮必败一次 SUPERVISOR_GO_FAIL 再回落。
      tests/test_llm_ark_worker.py::test_07 已同步改约。）
    - light=True 时忽略 tier 直接用轻量模型（低价值摘要调用）。
    - model（D-059）：非空时显式指定模型（self_improve 独立模型入口）；
      None = 按 tier 角色取画像模型。
    - reasoning（D-065 新增，显式参数而非从 tier 推断）：**tier 表示"角色重要性"，
      reasoning 表示"这项任务需要多少推理量"，两者正交，混为一谈就会出错**。
        "deep"（默认，**保持既有行为**）：注入"展开完整推理过程"指令、不限推理档。
              用于真需要权衡的任务：council 三席辩论 / ceo_review / self_improve 改码。
        "brief"：注入短思考指令（**要求给出结论依据但不要求展开全部过程**）。
              用于产出被结构化约束的任务：analyze/audit/evolve_review/evolve_pop/daily_report。
              实测（真实端点各 3 次，同 prompt 同 5000 预算）：
              deep p50=28.0s vs brief p50=12.5s（**快 2.2 倍**），输出质量无差别，
              而 deep 路径会把模型推入长推理 ⇒ finish=length + 空正文 ⇒ 触发重试。
              ⚠️ D-074（2026-09-28）：`brief` **不再决定 reasoning_effort**。
                 旧 docstring 在这里写"+ `reasoning_effort=low`"——已失效。
                 推理强度改由 `ROLE_REASONING_EFFORT[role]` 按角色决定（见 D-074 段），
                 `brief` 只管提示词。**两者正交**：任务形态 ≠ 角色重要性。
    """
    brief = str(reasoning or "deep").lower() == "brief"
    if light:
        # 轻量调用（如 State Summary 压缩）：优先走火山方舟 DeepSeek-V4-Flash 极速通道（<1.5s），彻底杜绝免费 CLI 漫长排队
        ark_key = config.ARK_KEY
        worker_model = model or config.ARK_MODEL_WORKER
        if ark_key:
            try:
                out = _chat_ark(messages, max_tokens=max_tokens, temperature=temperature,
                                model=worker_model, reasoning_effort=config.role_effort("worker"), role="worker")
                return out
            except Exception as e:  # noqa: BLE001
                _log(f"LIGHT_ARK_FAIL ({worker_model}): {e}, fallback to light pool")
        pool = LIGHT_MODELS
    elif tier == "supervisor":
        # 终审 token 预算下限 5000（深度推理合同断言 test_07）
        max_tokens = max(max_tokens, 5000)
        msgs = list(messages)
        if msgs and msgs[-1]["role"] == "user":
            msgs[-1] = dict(msgs[-1])
            # D-065：两条互斥指令，按 reasoning 档二选一。**不再对全部 supervisor
            # 调用点无差别注入"展开完整推理过程"**——实测那是指令本身把延迟抬到
            # 2.2 倍、并把模型推入长推理（finish=length + 空正文 → 触发重试）。
            # brief 档改为"要求给出结论依据但不要求展开全部过程"：既保住可复核性，
            # 又不让推理吞掉预算。
            msgs[-1]["content"] += (
                ("\n\n（请基于证据直接给出结论，并说明关键依据与主要反面证据；"
                 "无需展开完整推理过程，结论与依据须具体可复核。）")
                if brief else
                ("\n\n（请先深度推理：展开完整的推理过程，权衡反面证据，"
                 "再给出最终结论。推理要具体、可复核。）"))
        messages = msgs
        # supervisor 直接走 Ark 深度推理（2026-09-18 清理：omen-alpha 通道已下线，
        # 摘除每轮必败的 GO 优先调用；GO_KEY 为死键，见 config.py 存档注释）
        ark_key = config.ARK_KEY
        sup_model = model or config.ARK_MODEL_SUPERVISOR
        # D-074：**推理强度改由角色表决定，不再由 brief 档决定**。
        # 此前 `brief ⇒ low / deep ⇒ None` 只有两个默认值，supervisor（验收层）
        # 实际长期跑在 low 上；用户令「按角色不同配置不同的思考强度」后，
        # supervisor 取 `ROLE_REASONING_EFFORT["supervisor"]`（默认 high）。
        # `brief` 仍然生效，但只管**提示词**（要求给结论依据但不展开全部过程），
        # 不再兼职决定推理档 —— 角色重要性与任务形态是两件事（D-065 自己的注释
        # 就写过「两者正交，混为一谈就会出错」）。
        _sup_effort = config.role_effort("supervisor")
        if ark_key:
            try:
                out = _chat_ark(messages, max_tokens=max_tokens, temperature=temperature,
                                model=sup_model, reasoning_effort=_sup_effort,
                                role="supervisor")
                return out
            except Exception as e:  # noqa: BLE001
                _log(f"SUPERVISOR_ARK_FAIL ({sup_model}): {e}, fast retry Ark...")
                try:
                    out = _chat_ark(messages, max_tokens=max_tokens, temperature=temperature,
                                    model=sup_model, reasoning_effort=_sup_effort,
                                    role="supervisor")
                    return out
                except Exception as e2:  # noqa: BLE001
                    _log(f"SUPERVISOR_ARK_RETRY_FAIL ({sup_model}): {e2}, fallback to free pool")
        pool = list(MODEL_TIERS.get("supervisor") or MODEL_POOL)
    elif tier == "worker":
        # worker 高速执行层：优先走火山方舟 DeepSeek-V4-Flash (< 3.0s)
        ark_key = config.ARK_KEY
        worker_model = model or config.ARK_MODEL_WORKER
        if ark_key:
            try:
                out = _chat_ark(messages, max_tokens=max_tokens, temperature=temperature, model=worker_model,
                                reasoning_effort=config.role_effort("worker"), role="worker")
                return out
            except Exception as e:  # noqa: BLE001
                _log(f"WORKER_ARK_FAIL ({worker_model}): {e}, fast retry Ark...")
                try:
                    out = _chat_ark(messages, max_tokens=max_tokens, temperature=temperature, model=worker_model,
                                    reasoning_effort=config.role_effort("worker"), role="worker")
                    return out
                except Exception as e2:  # noqa: BLE001
                    _log(f"WORKER_ARK_RETRY_FAIL ({worker_model}): {e2}, fallback to secondary paths")
        pool = list(MODEL_TIERS.get("worker") or MODEL_POOL)
    else:
        pool = list(MODEL_TIERS.get(tier) or MODEL_POOL)
    if OC_ENABLED:
        prompt = None
        try:
            import ocexec
            prompt = ocexec.prompt_from_messages(messages)
        except Exception:  # noqa: BLE001
            prompt = None
        if prompt:
            full = prompt + "\n\n（不要使用任何工具，直接输出答案文本）"
            # D-059（2026-09-23 用户令「客户端反代没用就直接删了」）：serve 尝试整体摘除——
            # 探针 #7-D：凭据修好后仍 403 FreeTierError，免费层死路。文件保留
            # （FORBIDDEN_FILES md5 锚定），llm 链路从此只有 CLI 一条。
            # 轮换池显式用 OC_MODEL_POOL（纯免费名；tier 池首位是付费名，CLI 会先吃一次 402）。
            try:
                import ocexec
                out = ocexec.rotate_chat(full, models=OC_MODEL_POOL)
                if out.strip():
                    _free_ok()
                    return out.strip()
            except Exception as e:  # noqa: BLE001
                _log(f"OC_CLI_FAIL {type(e).__name__}: {e}")
    # 2026-09-18 zen 回退摘除（用户裁定 zen 备通道停用/不允许用）：
    # 原此处回落 `_chat_direct`（zen 匿名直连，100% 401，空转 pool×tries×rounds 后
    # 才抛 "all models failed"）。现改为立即失败：行为语义不变（终态仍是抛错给
    # 上层节点降级），只是不再空转 401 风暴。
    _mark_free_down()
    raise LLMError("zen 备通道已停用（用户裁定 2026-09-18）：Ark/OC 全部失败，不回落直连")

# 2026-09-18 清理存档：_chat_direct / _attempt / _post（zen/v1 匿名直连备通道）已整体摘除。
# 用户裁定 zen 备通道已停用、没用、不允许用（NEXT.md §2，红线②由用户本人放行）。
# 摘除前行为：Ark/OC 全失败 → _chat_direct 轮换 MODEL_POOL × LLM_TRIES_PER_MODEL ×
# LLM_ROUNDS 打 zen 匿名端点，100% 401 ModelError（生产实测 726 次），空转退避后
# 抛 "all models failed"。摘除后：chat() 终态不变（抛 LLMError 给上层降级），
# 只是不再空转。_backoff_sleep 保留：tests/test_perf_infra.py:114 退避序列仍在引用。
# _post_to 保留：council.py:154/187 B-5 跨供应商第二源直调（自有端点/凭据，与 zen 无关）。
# 回滚：git tag pre-zen-removal 含摘除前完整函数体；或 git revert 本提交。

def chat_json(messages, max_tokens=1000, temperature=0.2, light=False, tier="worker",
              reasoning="deep"):
    """要求模型输出 JSON 并健壮解析（免费模型爱加代码围栏/前缀话）。"""
    msgs = list(messages)
    if msgs and msgs[-1]["role"] == "user":
        msgs[-1] = dict(msgs[-1])
        msgs[-1]["content"] += "\n\n只输出一个 JSON（不要代码围栏、不要解释文字）。"
    return extract_json(chat(msgs, max_tokens=max_tokens, temperature=temperature,
                             light=light, tier=tier, reasoning=reasoning))

def _extract_cache_tokens(usage):
    """兼容提取 DeepSeek (prompt_cache_hit_tokens / prompt_cache_miss_tokens) 与
    GLM / OpenAI (prompt_tokens_details.cached_tokens) 等标准缓存与推理字段。

    返回 (in_tok, out_tok, cache_hit, cache_miss, reasoning_tok) 五元组，对 None /
    非 dict / 非数字字段安全降级为 0。"""
    if not isinstance(usage, dict):
        return 0, 0, 0, 0, 0

    def _to_int(val):
        try:
            return int(val or 0)
        except (TypeError, ValueError):
            return 0

    details = usage.get("prompt_tokens_details")
    if not isinstance(details, dict):
        details = {}
    comp_details = usage.get("completion_tokens_details")
    if not isinstance(comp_details, dict):
        comp_details = {}
    cache_dict = usage.get("cache")
    if not isinstance(cache_dict, dict):
        cache_dict = {}

    in_tok = _to_int(usage.get("prompt_tokens"))
    out_tok = _to_int(usage.get("completion_tokens"))
    cache_hit = _to_int(
        usage.get("prompt_cache_hit_tokens")
        or details.get("cached_tokens")
        or usage.get("cache_read_input_tokens")
        or cache_dict.get("read")
    )
    cache_miss = _to_int(
        usage.get("prompt_cache_miss_tokens")
        or usage.get("cache_creation_input_tokens")
        or cache_dict.get("write")
    )
    reasoning_tok = _to_int(comp_details.get("reasoning_tokens"))
    return in_tok, out_tok, cache_hit, cache_miss, reasoning_tok


def _record_direct_tokens(usage, model, role=None):
    """zen/v1 直连的 usage 字段 → 全局 token 统计（含按角色内存观测）。"""
    in_tok, out_tok, cache_hit, cache_miss, reasoning_tok = _extract_cache_tokens(usage)
    try:
        by_role = _stats.setdefault("by_role", {})
        rkey = str(role or "none")
        rec = by_role.setdefault(rkey, {"calls": 0, "in": 0, "out": 0, "cache_hit": 0})
        rec["calls"] += 1
        rec["in"] += in_tok
        rec["out"] += out_tok
        rec["cache_hit"] += cache_hit
    except Exception:  # noqa: BLE001 —— 内存按角色统计失败绝不阻塞主流程
        pass
    try:
        import token_usage
        token_usage.add(
            input_t=in_tok,
            output_t=out_tok,
            reasoning=reasoning_tok,
            cache_read=cache_hit,
            cache_write=cache_miss,
            model=model)
    except Exception:  # noqa: BLE001
        pass

def extract_json(text):
    """从模型输出中提取第一个平衡的 JSON 对象（无对象时才退到数组）。

    ── D-066 根修（2026-09-27 生产实测）────────────────────────────────────
    **原实现会在对象解析失败时静默返回一个 list 碎片，把"整体失败"伪装成"部分成功"。**

    原循环是 `for opener, closer in (("{","}"), ("[","]"))`：对象分支
    `json.loads` 失败时只 `break`（跳出内层扫描），而**外层 for 还有第二个
    opener='['** ⇒ 继续执行 `text.find('[')`，命中**对象内部的第一个数组**，
    返回那个数组本身（list）。后果实测：

      · 截断的对象 `{"a":["x","y"],"b":["z"` → 返回 `["x","y"]`
      · 尾逗号的对象 `{"a":["x"],}`      → 返回 `["x"]`

    而全仓 **16 处** `chat_json`/`extract_json` 消费端**一律按 dict 使用**
    （`x.get(...)` / `x["key"]`）⇒ 调用方抛
    `AttributeError: 'list' object has no attribute 'get'`
    ⇒ 被各节点的**无日志** `except Exception` 吞掉 ⇒ 记为"LLM 不可用"降级。
    **失败因此完全没有痕迹**，而落盘的是一段与真实结论无关的固定模板。

    生产实测：`analyze` 节点 6 次复现里 3 次 `extract_json` 返回 list（50%），
    节点 fallback 率因此高达 54%~100%，而日志里零原因。

    **新规则（严格、无新增风险）**：**文本里只要存在 `{`，就必须要解析出对象；
    没有对象时才尝试数组。** 解析失败一律**抛错并带上可诊断信息**，绝不返回碎片。
    之所以敢这么严：原实现对"含对象的顶层数组"（`[{"a":1}]`）本就会先命中 `{`
    并返回 `{"a":1}`，该怪癖被原样保留 ⇒ 不引入任何新的行为偏差。
    """
    text = (text or "").replace("```json", " ").replace("```", " ").strip()

    def _scan(opener, closer):
        """返回 (片段, 解析异常)；未闭合返回 (None, None) 且以 None 表示需另判。"""
        start = text.find(opener)
        if start < 0:
            return None, None, "absent"
        depth, in_str, esc = 0, False, False
        for i in range(start, len(text)):
            c = text[i]
            if in_str:
                if esc:
                    esc = False
                elif c == "\\":
                    esc = True
                elif c == '"':
                    in_str = False
                continue
            if c == '"':
                in_str = True
            elif c == opener:
                depth += 1
            elif c == closer:
                depth -= 1
                if depth == 0:
                    frag = text[start:i + 1]
                    try:
                        return json.loads(frag), None, "ok"
                    except json.JSONDecodeError as e:
                        return None, e, "badjson"
        return None, None, "unclosed"

    parsed, err, state = _scan("{", "}")
    if state == "ok":
        return parsed
    if state == "absent":
        # 文本里根本没有对象 ⇒ 顶层数组是合法输出，走数组分支
        parsed, err, state = _scan("[", "]")
        if state == "ok":
            return parsed
        if state == "absent":
            raise ValueError("模型输出中既无 JSON 对象也无数组（no JSON structure）")
        if state == "unclosed":
            raise ValueError(
                "模型输出的 JSON 数组**未闭合**（文本长=%d，已见 '['×%d / ']'×%d）"
                "—— 疑似 token 预算被 reasoning 耗尽导致硬截断"
                % (len(text), text.count("["), text.count("]")))
        raise ValueError("模型输出的 JSON 数组无法解析: %s（pos=%d）"
                         % (err.msg, err.pos))
    # state 是 badjson / unclosed：**有对象就必须解析出对象**，不得改取内部数组
    if state == "unclosed":
        raise ValueError(
            "模型输出的 JSON 对象**未闭合**（文本长=%d，已见 '{'×%d / '}'×%d）"
            "—— 疑似 token 预算被 reasoning 耗尽导致正文被硬截断"
            "（D-066 实物证据：reasoning 占 5000 预算中的约 4100，正文只剩约 900）"
            % (len(text), text.count("{"), text.count("}")))
    raise ValueError("模型输出的 JSON 对象无法解析: %s（pos=%d，片段长=%d）"
                     "—— 拒绝返回内部数组碎片冒充结果（D-066）"
                     % (err.msg, err.pos, len(text)))

def chat_council(topic: str, context_data: dict, force_council: bool = False, max_tokens: int = 3500) -> dict:
    """三 CEO 闭门对抗评议委员会（Council）。

    1. 主席 CEO (deepseek-v4-pro / deepseek-v4.1) 先评估是否需要开会。若无需开会且未强制，直接给出独立终审结论。
    2. 若需开会或强制（如结构停滞 >= 5 或边缘候选）：
       - 战略挑战官提供尖锐批驳与跨界破局路线；
       - 风控合规官从宪法硬线、过拟合、数据窥探角度做红队防守；
       - 主席 CEO 综合两方意见做最终仲裁，下达大白话决策备忘录与指令。
    3. 异常自愈：辅审模型不可用时不阻塞，主席独裁降级兜底。
    """
    lead_model = config.ARK_MODEL_SUPERVISOR
    challenger_model = getattr(config, "ARK_MODEL_CHALLENGER", lead_model)
    compliance_model = getattr(config, "ARK_MODEL_COMPLIANCE", lead_model)

    # 步骤 1: 征询主席 CEO 是否召开闭门评议
    lead_pre_prompt = (
        "你是量化系统最高裁决席（Lead CEO）。\n"
        f"议题: {topic}\n"
        f"数据上下文:\n{json.dumps(context_data, ensure_ascii=False, indent=1)}\n\n"
        "请评估：当前决策是否属于疑难死锁（如多次同结构被拒）、边缘临界候选、或需多角度辩论的复杂决策？\n"
        "若不需要委员会，请直接给出裁决；若需要，请抛出争议焦点供闭门委员辩论。\n\n"
        "只输出一个 JSON: {\n"
        '  "need_council": true或false,\n'
        '  "reason": "简述理由",\n'
        '  "verdict": "ACCEPT|REJECT|PIVOT",\n'
        '  "debate_prompt": "如果开会，抛出的核心争议焦点",\n'
        '  "summary": "若不开会的直接结论或裁决理由"\n'
        "}"
    )

    lead_eval = {}
    try:
        raw_eval = _chat_ark([{"role": "user", "content": lead_pre_prompt}],
                             max_tokens=max_tokens, temperature=0.2, model=lead_model)
        lead_eval = extract_json(raw_eval)
    except Exception as e:
        _log(f"COUNCIL_LEAD_PRE_FAIL ({lead_model}): {e}")
        try:
            lead_eval = chat_json([{"role": "user", "content": lead_pre_prompt}],
                                  max_tokens=max_tokens, tier="supervisor")
        except Exception as e2:
            _log(f"COUNCIL_LEAD_FALLBACK_FAIL: {e2}")
            return {
                "council_convened": False,
                "verdict": "ACCEPT",
                "summary": "(CEO评估异常，安全兜底)",
                "error": str(e2)
            }

    need_council = force_council or bool(lead_eval.get("need_council"))
    if not need_council:
        return {
            "council_convened": False,
            "lead_model": lead_model,
            "verdict": lead_eval.get("verdict", "ACCEPT"),
            "reason": lead_eval.get("reason", "主席独立裁决，无需召开闭门委员会"),
            "summary": lead_eval.get("summary", ""),
            "lead_eval": lead_eval
        }

    # 步骤 2: 召开闭门委员会
    debate_focus = lead_eval.get("debate_prompt") or topic
    _log(f"COUNCIL_CONVENED topic={topic} focus={debate_focus[:60]}")

    # 2.1 破局挑战官 (Kimi) 发言
    challenger_prompt = (
        "你是量化闭门委员会的【战略破局挑战官】。\n"
        "你的职责是打破思维定势，反对在已停滞结构上微调参数，倡导跨家族正交突破与反脆弱性。\n"
        f"议题: {topic}\n"
        f"主席抛出的争议焦点: {debate_focus}\n"
        f"背景数据:\n{json.dumps(context_data, ensure_ascii=False, indent=1)}\n\n"
        "只输出一个 JSON: {\n"
        '  "critique": "尖锐指出当前方案/停滞结构的致命死穴",\n'
        '  "breakout_direction": "给出跳出局部的全新因子家族与组合思路",\n'
        '  "recommended_families": ["建议尝试的1-3个正交因子家族"]\n'
        "}"
    )
    challenger_out = {}
    try:
        raw_c = _chat_ark([{"role": "user", "content": challenger_prompt}],
                          max_tokens=max_tokens, temperature=0.3, model=challenger_model)
        challenger_out = extract_json(raw_c)
    except Exception as e:
        _log(f"COUNCIL_CHALLENGER_FAIL ({challenger_model}): {e}")
        challenger_out = {"critique": "破局官暂时缺席", "breakout_direction": "无", "recommended_families": []}

    # 2.2 风控合规官 (GLM) 发言
    compliance_prompt = (
        "你是量化闭门委员会的【宪法与风控合规官】。\n"
        "你的职责是严格坚守大数定律、D-001年化频次底线、防过拟合、防数据窥探、防小样本伪夏普陷阱。\n"
        f"议题: {topic}\n"
        f"争议焦点: {debate_focus}\n"
        f"破局官建议: {challenger_out.get('breakout_direction', '常规')}\n"
        f"背景数据:\n{json.dumps(context_data, ensure_ascii=False, indent=1)}\n\n"
        "只输出一个 JSON: {\n"
        '  "risk_flags": ["指出的潜在过拟合、数据窥探或样本量不足隐患"],\n'
        '  "redlines": ["必须坚守的硬门禁与拒绝条件"],\n'
        '  "verdict_recommendation": "ACCEPT|REJECT|PIVOT"\n'
        "}"
    )
    compliance_out = {}
    try:
        raw_comp = _chat_ark([{"role": "user", "content": compliance_prompt}],
                             max_tokens=max_tokens, temperature=0.2, model=compliance_model)
        compliance_out = extract_json(raw_comp)
    except Exception as e:
        _log(f"COUNCIL_COMPLIANCE_FAIL ({compliance_model}): {e}")
        compliance_out = {"risk_flags": [], "redlines": [], "verdict_recommendation": "ACCEPT"}

    # 2.3 主席 CEO 综合辩论做最终仲裁备忘录
    final_prompt = (
        "你是量化闭门委员会主席（Lead CEO）。\n"
        f"议题: {topic}\n"
        f"争议焦点: {debate_focus}\n\n"
        f"【破局挑战官发言 ({challenger_model})】\n{json.dumps(challenger_out, ensure_ascii=False, indent=1)}\n\n"
        f"【风控合规官发言 ({compliance_model})】\n{json.dumps(compliance_out, ensure_ascii=False, indent=1)}\n\n"
        "请权衡两方论据，做出最终闭门仲裁。\n"
        "要求：全部用通俗生动的大白话、条理清晰、命令明确，坚决杜绝在已证明无效的局部继续空转！\n\n"
        "只输出一个 JSON: {\n"
        '  "verdict": "ACCEPT|REJECT|PIVOT",\n'
        '  "consensus_summary": "通俗大白话总结三方博弈结论",\n'
        '  "ceo_orders": ["给下一轮策略/搜索总监的具体强制命令"],\n'
        '  "forbidden_structures": ["严禁下一轮继续微调的停滞结构或因子"],\n'
        '  "target_factors": ["钦定下一轮必须引入的新因子或正交方向"]\n'
        "}"
    )
    final_ruling = {}
    try:
        raw_f = _chat_ark([{"role": "user", "content": final_prompt}],
                          max_tokens=max_tokens, temperature=0.2, model=lead_model)
        final_ruling = extract_json(raw_f)
    except Exception as e:
        _log(f"COUNCIL_FINAL_FAIL ({lead_model}): {e}")
        final_ruling = {
            "verdict": lead_eval.get("verdict", "ACCEPT"),
            "consensus_summary": "主席采纳综合折中方案",
            "ceo_orders": [],
            "forbidden_structures": [],
            "target_factors": challenger_out.get("recommended_families", [])
        }

    res = {
        "council_convened": True,
        "lead_model": lead_model,
        "challenger_model": challenger_model,
        "compliance_model": compliance_model,
        "topic": topic,
        "debate_focus": debate_focus,
        "challenger_memo": challenger_out,
        "compliance_memo": compliance_out,
        "final_ruling": final_ruling,
        "verdict": final_ruling.get("verdict", "ACCEPT"),
        "summary": final_ruling.get("consensus_summary", "")
    }
    try:
        import council_distill
        cyc = 0
        if isinstance(context_data, dict):
            cyc = context_data.get("cycle", 0)
        council_distill.record_council_meeting(res, cycle=cyc)
    except Exception as _e_dist:
        _log(f"COUNCIL_RECORD_FAIL: {_e_dist}")
    return res

def stats():
    s = dict(_stats)
    for mod_name in ("ocserver", "ocexec"):
        try:
            mod = __import__(mod_name)
            s[mod_name] = mod.stats()
        except Exception:  # noqa: BLE001
            pass
    return s
