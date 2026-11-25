"""Telegram 告警与 4-Tier 治理通知中枢。

Token 从环境变量/agent.env 注入，不硬编码。
支持 4-Tier 分级通知、多签名持久化磁盘节流 (state/alert_throttle.json)、
D-013 董事会呼叫权 (state/board_calls.json) 以及 4000 字符硬截断。

用法: python3 notify.py "消息文本"
"""
import hashlib
import json
import logging
import os
import re
import sys
import time
import urllib.request
from enum import IntEnum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Tuple, Union

try:
    from config import TG_API, D_STATE
except Exception:
    TG_API = "https://api.telegram.org"
    D_STATE = Path(__file__).resolve().parent.parent / "state"


def load_env():
    """加载 agent.env（systemd 用 EnvironmentFile，手动跑时兜底）。"""
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "agent.env")
    try:
        with open(env_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip())
    except OSError:
        pass


load_env()

log = logging.getLogger("notify")

# ── 探索类播报闸门（2026-10-25 用户令）───────────────────────────────────
# 没有正向收益的探索播报一律不发：它们只增加噪声，不携带可行动信息。
# 门槛可用环境变量调，缺数据按"不放行"处理（宁可少播，不可播错）。
_NOTIFY_MIN_RETURN = float(os.environ.get("NOTIFY_MIN_RETURN", "0.0") or 0.0)
_NOTIFY_MIN_SHARPE = float(os.environ.get("NOTIFY_MIN_SHARPE", "0.0") or 0.0)


def _has_positive_gain(metrics: Optional[Dict[str, Any]]) -> Tuple[bool, str]:
    """探索类播报前置闸门：收益必须为正（可选 Sharpe 门槛）。返回 (放行, 拒因)。"""
    m = metrics or {}
    ret = m.get("total_return")
    if ret is None:
        return False, "缺 total_return"
    try:
        ret = float(ret)
    except (TypeError, ValueError):
        return False, "total_return 不可解析"
    if ret <= _NOTIFY_MIN_RETURN:
        return False, "收益 %+.2f%% 未超过门槛 %+.2f%%" % (ret * 100, _NOTIFY_MIN_RETURN * 100)
    sr = m.get("sharpe")
    if sr is not None and _NOTIFY_MIN_SHARPE > 0:
        try:
            if float(sr) < _NOTIFY_MIN_SHARPE:
                return False, "Sharpe %.2f < 门槛 %.2f" % (float(sr), _NOTIFY_MIN_SHARPE)
        except (TypeError, ValueError):
            pass
    return True, ""


NOTIFY_BRIDGE_URL = os.environ.get(
    "NOTIFY_BRIDGE_URL", "http://127.0.0.1:8751/notify"
)

# -------------------------------------------------------------
# 4-Tier 分级与 Emoji 标头规约
# -------------------------------------------------------------

class NotificationTier(IntEnum):
    TIER_1_CRITICAL = 1
    TIER_2_DIGEST = 2
    TIER_3_CEO_HEAL = 3
    TIER_4_DEBUG = 4


TIER_1_CRITICAL = 1
TIER_2_DIGEST = 2
TIER_3_CEO_HEAL = 3
TIER_4_DEBUG = 4

# 标准语义 Emoji 标头
EMOJI_CRITICAL = "🚨"
EMOJI_RISK = "⚠️"
EMOJI_SECURITY = "🛑"
EMOJI_DIGEST = "📣"
EMOJI_MILESTONE = "🎉"
EMOJI_EVOLUTION = "⚡"
EMOJI_HEARTBEAT = "💓"
EMOJI_HEAL = "🔧"
EMOJI_DEBUG = "📋"

MAX_MESSAGE_LEN = 4000
THROTTLE_WINDOW_S = 1800  # 30 分钟滑动窗口
MAX_THROTTLE_ENTRIES = 100  # LRU 签名上限

# A-1 修复（2026-09-13）：T3 静默自愈连续失败达该阈值 → 升级为 T1 董事会呼叫。
T3_ESCALATE_AFTER = 3

# B-1 修复（2026-09-13）：同文本短窗口幂等去重。用于斩断"桥自递归/重试风暴"
# 这类**逐字重复**的发送。窗口内首次放行、重复静默丢弃（不计为失败）。
_SENT_DEDUP: Dict[str, float] = {}
DEDUP_WINDOW_S = 120
DEDUP_MAX_ENTRIES = 500


def _truncate_text(text: str, limit: int = MAX_MESSAGE_LEN) -> str:
    """严格限制在 4000 UTF-8 字符以内，超出追加 ... [truncated]。"""
    if not text:
        return ""
    if len(text) <= limit:
        return text
    suffix = "\n... [truncated]"
    cutoff = max(0, limit - len(suffix))
    return text[:cutoff] + suffix


def _get_state_dir() -> Path:
    """动态解析状态目录。以 config.D_STATE 为首要真源，兼顾 notify.D_STATE 覆盖。"""
    try:
        import config as _cfg
        if hasattr(_cfg, "D_STATE") and _cfg.D_STATE is not None:
            p = _cfg.D_STATE
            return Path(p) if isinstance(p, str) else p
    except Exception:
        pass
    curr = sys.modules.get("notify")
    if curr and hasattr(curr, "D_STATE") and curr.D_STATE is not None:
        p = curr.D_STATE
        return Path(p) if isinstance(p, str) else p
    return Path(__file__).resolve().parent.parent / "state"


# -------------------------------------------------------------
# 底层网络通信：线上桥与直连降级
# -------------------------------------------------------------

# D-148（2026-11-26 事故）：测试期外发的**最底层硬闸**。
# 旧防线只有 `_deliver()` 里的 `test_mode_active()`，它**只认显式 env**
# （DSH_TEST_MODE/NOTIFY_SINK）；而 pytest/unittest 运行标记 `_test_runner_marker()`
# 只被启动自检用，**从未参与外发判定**。单独跑 tests/test_relax_ladder.py 时
# 不加载 _gate15_guard ⇒ agent.env 凭据被 load_env() 注入 ⇒ board(high=True)
# → send → _deliver → _deliver_external → _send_direct → urlopen 真发 Telegram。
# 现在：真实网络函数本体在触网前自查测试上下文，命中即拒（fail-closed），
# high=True / 自检 / 任何绕过 _deliver 的调用都过不去。
REAL_NET_BLOCKED: List[Tuple[str, str]] = []


def _real_net_forbidden(channel: str, text: str) -> bool:
    """→ True = 测试上下文，禁止触网（已记账）。仅被两个真实网络函数调用。"""
    marker = _test_runner_marker()
    if marker is None and not test_mode_active():
        return False
    REAL_NET_BLOCKED.append((channel, (text or "")[:80]))
    DELIVERY_STATS["suppressed"] += 1
    log.warning("[notify-hard-block] 测试上下文(%s)禁止真实外发 channel=%s",
                marker or "test_mode env", channel)
    return True


def _send_via_bridge(text: str, silent: bool = False) -> bool:
    """走线上桥（本地告警经 SSH 隧道 → 服务器 notify-bridge → 服务器发 Telegram）。

    用户要求"告警走线上"：本地直连 Telegram 被墙/不稳定，由服务器香港出口代发。
    仅当 NOTIFY_VIA_BRIDGE=1（本地侧）启用；服务器自身不启用（防自递归）。
    """
    if _real_net_forbidden("bridge", text):
        return False
    body_text = _truncate_text(text)
    body = json.dumps({"text": body_text, "silent": bool(silent)}).encode("utf-8")
    try:
        req = urllib.request.Request(
            NOTIFY_BRIDGE_URL,
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=20) as r:
            resp = json.loads(r.read().decode("utf-8"))
        ok = bool(resp.get("ok"))
        log.info("send_via_bridge ok=%s len=%d", ok, len(body_text))
        return ok
    except Exception as e:  # noqa: BLE001 —— 桥不可达降级直发
        log.warning("bridge_unreachable err=%s; fallback direct", type(e).__name__)
        return False


def _send_direct(text: str, silent: bool = False) -> bool:
    """直连 Telegram（服务器 notify-bridge 本体也走这条）。"""
    if _real_net_forbidden("direct", text):
        return False
    token = os.environ.get("TG_BOT_TOKEN", "")
    chat_id = os.environ.get("TG_CHAT_ID", "")
    if not token or not chat_id:
        print("[notify] 未配置 TG_BOT_TOKEN/TG_CHAT_ID，跳过发送")
        return False
    body_text = _truncate_text(text)
    body = json.dumps({
        "chat_id": chat_id,
        "text": body_text,
        "disable_notification": silent,
    }).encode("utf-8")
    last = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(
                f"{TG_API}/bot{token}/sendMessage",
                data=body,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=20) as r:
                resp = json.loads(r.read().decode("utf-8"))
            if resp.get("ok"):
                log.info("send_direct ok attempt=%d len=%d", attempt + 1, len(body_text))
                return True
            last = resp
        except Exception as e:  # noqa: BLE001
            last = e
            log.warning("direct_attempt fail=%s attempt=%d", type(e).__name__, attempt + 1)
        time.sleep(3 * (attempt + 1))
    log.error("send_direct FAILED: %s", last)
    print(f"[notify] 发送失败: {last}")
    return False


# 结构化消息的合法起始标头（本系统所有广播/日报正文都以其中之一开头）。
# 用于剥离模型思维链前缀——见 _strip_reasoning_preamble。
_HEADER_MARKERS = (
    "☀️ 【量化投研早报",          # daily_report
    "【🧪 孵化池",                 # TIER_INCUBATION_HEADER
    "【🏆 交付库",                 # TIER_PRODUCTION_HEADER
    "【📊 策略研究简报】",
)


def _strip_reasoning_preamble(text: str) -> str:
    """剥离模型思维链前缀（2026-09-11 c1122 复盘新增）。

    事故：`daily_report` 走 `llm.chat(tier="supervisor")`，而 llm.py 对 supervisor 档
    会追加"（请先深度推理：展开完整的推理过程，权衡反面证据，再给出最终结论…）"。
    当前 worker/supervisor 档模型是**带内联思维链**的推理模型，推理会落进 content，
    于是 08:02 的日报**把模型的推理过程原文广播到了 Telegram**：
      "我们需要回答用户。用户要求作为香港高频/CTA量化基金主席CEO…"
    （journalctl 实测命中 5 行；同一失效结构与 c1122 同源——都是"prompt 提了要求、
      代码却不对结果做校验"。）

    本函数是**出口处的确定性闸门**：不猜测、不做启发式判断，只按"本系统消息必须
    以已知标头开头"这一契约，把标头之前的推理前缀切掉。放在 `send()` 而不是
    `daily_report.py`，是因为：(1) 它保护**所有**发送路径（日报/各类广播/告警/热修），
    不只是一个漏点；(2) daily_report.py 属 config.FORBIDDEN_FILES 治理保护模块，
    不应为修 bug 而改。

    安全边界：正文若本就以标头开头 → 原样返回；全文找不到任何标头（如自由格式告警）
    → 原样返回，绝不误伤。
    """
    if not text:
        return text
    head = text.lstrip()
    if head.startswith(_HEADER_MARKERS):
        return text                      # 已合规，不动
    for marker in _HEADER_MARKERS:
        idx = text.find(marker)
        if idx > 0:
            # 只在标头之前确实有内容（= 前缀）时裁剪，并留痕便于观测模型是否在乱吐推理
            log.warning("strip_reasoning_preamble: 剥离 %d 字思维链前缀（标头=%s）",
                        idx, marker)
            return text[idx:]
    return text


def _dedup_should_send(text: str) -> bool:
    """B-1 修复（2026-09-13）：逐字相同的消息在 DEDUP_WINDOW_S 内只发一次。

    背景：服务器侧 `NOTIFY_VIA_BRIDGE=1` 时，`send()` → 桥 → 桥内 `notify.send()`
    → 再次 POST 回桥，形成自递归；叠加 429 重试 3× 与 20s 超时兜底，实测
    23:41-23:42 产生约 1000 次 POST / 245×429。此闸门在**进程内**共享（含多线程），
    重复文本一经命中即被静默丢弃，从源头掐断逐字重复风暴。
    返回 True=放行、False=重复丢弃。
    """
    now = time.time()
    key = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
    last = _SENT_DEDUP.get(key)
    if last is not None and now - last < DEDUP_WINDOW_S:
        log.warning("dedup_suppressed len=%d age=%.1fs", len(text), now - last)
        return False
    if len(_SENT_DEDUP) > DEDUP_MAX_ENTRIES:
        for k, ts in sorted(_SENT_DEDUP.items(), key=lambda kv: kv[1])[:100]:
            _SENT_DEDUP.pop(k, None)
    return True


def _dedup_mark(text: str) -> None:
    """2026-09-13 审计修复：去重时间戳改为**发送成功后**记录（send 内调用）。
    旧实现发送前先记，首条失败后 120s 内重试被当重复吞掉且调用方拿到伪 True。"""
    _SENT_DEDUP[hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]] = time.time()


# -------------------------------------------------------------
# 外发唯一出口 Sink（2026-11-02，测试隔离 / 生产默认逐字节不变）
# -------------------------------------------------------------
# 治的病（实测）：2026-11-01 23:29 与 23:37，用户实收 3 条真实 Telegram——
#   「🚨 宇宙排程重生成失败（闸门7 自愈失效）… /tmp/universe_regen_test_/nonexistent.json」。
# 来源不是某个测试漏 mock，而是**告警链路没有测试隔离**：
#   `tests/test_universe_regen.py` 的「排程缺失」反控用例在 UNIVERSE_MODE=PIT 下
#   走到 `universe_regen._fail()` → `alert_error()` → `send()` → 直连 Telegram。
#   单独跑该模块时不加载 `tests/_gate15_guard.py`（那是 a00 才装的全量套件网），
#   于是**测试的失败路径把消息发给了人**。
#
# 现在所有外发**只经 `_deliver()` 这一个出口**，出口本身可被替换：
#   send() → _deliver(text, silent) → sink
#   sink 默认 = `_deliver_external()`（= 旧 send() 的正文本体：桥优先、直连兜底）
#   测试期  ⇒ sink 换成 `_null_sink()`：绝不触网，只记账 + log.warning。
#
# 开关（显式 env，**一个都不设 = 生产行为不变**）：
#   DSH_TEST_MODE=1  或  NOTIFY_SINK=null   ⇒ 测试模式（外发计数恒 0）
# 取值认不出（如 DSH_TEST_MODE=maybe / NOTIFY_SINK=typo）⇒ **按测试模式处理**
#   （fail-safe 方向：拿不准就不发——宁可漏发，也不要在测试里打扰人），
#   同时 log.warning + `ambiguous_env` 计数留痕（不静默）。
# 已认出的生产取值：DSH_TEST_MODE ∈ {0,false,no,off,空}、NOTIFY_SINK ∈
#   {空,default,external,telegram,bridge,auto}。
# 反方向也堵死：sink **抛异常时不回落真网**（见 _deliver），否则「替换 sink」
#   本身会变成一条新的外发缝。
_TEST_MODE_TRUE = frozenset(("1", "true", "yes", "on", "test"))
_TEST_MODE_FALSE = frozenset(("0", "false", "no", "off", ""))
_SINK_PROD_NAMES = frozenset(("", "default", "external", "telegram", "bridge", "auto"))
_SINK_NULL_NAMES = frozenset(("null", "none", "off", "0", "noop", "discard"))

# 外发记账：`delivery_stats()["external_calls"]` 是「外发计数」的唯一真源
# （机械锁 tests/test_notify_sink_isolation.py 断言测试模式下恒为 0）。
DELIVERY_STATS: Dict[str, int] = {
    "attempts": 0,        # send() 真正走到投递层的次数
    "external_calls": 0,  # 真的调用了桥/直连（**外发计数**）
    "suppressed": 0,      # 测试模式 / null sink 拦下的次数
    "sink_errors": 0,     # sink 抛异常（不回落真网）
    "ambiguous_env": 0,   # env 取值认不出、按测试模式处理的次数
    "selfcheck_alerts": 0,  # 启动期「告警被静音」自检绕开关发出的次数（见 audit_silent_test_mode）
}


def _env_flag(name: str) -> Optional[bool]:
    """三态解析 env：True / False / None（未设）。认不出的取值 ⇒ True（不外发）。"""
    raw = os.environ.get(name)
    if raw is None:
        return None
    v = str(raw).strip().lower()
    if v in _TEST_MODE_TRUE:
        return True
    if v in _TEST_MODE_FALSE:
        return False
    DELIVERY_STATS["ambiguous_env"] += 1
    log.warning("notify env %s=%r 无法识别 ⇒ 按测试模式处理（不发送，fail-safe）",
                name, raw)
    return True


def test_mode_active() -> bool:
    """当前进程是否处于「禁外发」测试模式。**默认（一个 env 都不设）= False**。"""
    if _env_flag("DSH_TEST_MODE"):
        return True
    raw = os.environ.get("NOTIFY_SINK")
    if raw is None:
        return False
    s = str(raw).strip().lower()
    if s in _SINK_NULL_NAMES:
        return True
    if s in _SINK_PROD_NAMES:
        return False
    DELIVERY_STATS["ambiguous_env"] += 1
    log.warning("notify env NOTIFY_SINK=%r 无法识别 ⇒ 按测试模式处理（不发送，fail-safe）", raw)
    return True


_SINK: Optional[Callable[[str, bool], bool]] = None


def set_sink(sink: Optional[Callable[[str, bool], bool]]) -> None:
    """替换外发 sink（测试用；传 None 恢复默认）。sink 签名 = (text, silent) -> bool。

    替换后 `send()` 不再触碰桥/直连；sink 抛异常也**不会**回落真网。
    """
    global _SINK
    _SINK = sink


def reset_sink() -> None:
    """恢复默认 sink（生产 = _deliver_external；测试模式 = _null_sink）。"""
    global _SINK
    _SINK = None


def delivery_stats() -> Dict[str, int]:
    """外发记账快照（只读副本）。测试模式下 `external_calls` 必须为 0。"""
    return dict(DELIVERY_STATS)


def _null_sink(text: str, silent: bool = False) -> bool:
    """测试模式 sink：只记账、不触网。返回 True = 「已投递到 null」，不是真发。"""
    DELIVERY_STATS["suppressed"] += 1
    log.warning("[notify-suppressed] 测试模式拦截外发 len=%d head=%s",
                len(text or ""), (text or "")[:80].replace("\n", " | "))
    return True


def _deliver_external(text: str, silent: bool = False) -> bool:
    """生产出口（旧 send() 的正文本体）：桥优先、直连兜底。外发计数在此自增。"""
    DELIVERY_STATS["external_calls"] += 1
    ok = False
    if os.environ.get("NOTIFY_VIA_BRIDGE") == "1":
        ok = _send_via_bridge(text, silent)
    if not ok:
        ok = _send_direct(text, silent)
    return ok


def _deliver(text: str, silent: bool = False) -> bool:
    """**唯一**外发出口：测试模式绝不触网；sink 异常不回落真网（fail-safe）。"""
    DELIVERY_STATS["attempts"] += 1
    in_test = test_mode_active()
    sink = _SINK
    if sink is None:
        sink = _null_sink if in_test else _deliver_external
    try:
        return bool(sink(text, silent))
    except Exception as e:  # noqa: BLE001 —— sink 坏了不等于可以绕过它
        DELIVERY_STATS["sink_errors"] += 1
        log.error("notify sink 异常 %s: %s —— 不回落真网（fail-safe）",
                  type(e).__name__, e)
        return False


# -------------------------------------------------------------
# 启动期自检：生产进程被静音时，必须自己叫出来（2026-11-02，安全项）
# -------------------------------------------------------------
# 治的病（真实风险）：`DSH_TEST_MODE=1` / `NOTIFY_SINK=null` 让外发计数恒为 0，
# 若被误写进生产 systemd drop-in ⇒ **生产告警被静音且无人察觉**
# （此前只有 log.warning 与计数，没有任何启动期检查）。
#
# ⚠️ 自指陷阱：告警必须走**不受该开关影响的路径**，否则等于没有。
# 所以这里直接调 `_deliver_external()`（桥→直连的真实出口），
# **不经 `_deliver()`**（sink 选择 + 测试模式判定）、**不经 `send()`**（去重/节流）。
_SELFCHECK_DONE = False


def _test_runner_marker() -> Optional[str]:
    """→ 命中的测试框架标记（None = 不在测试执行中）。"""
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return "PYTEST_CURRENT_TEST"
    env = (os.environ.get("DSH_ENV") or "").strip().lower()
    if env in ("test", "testing", "ci"):
        return "DSH_ENV=%s" % env
    for name in ("pytest", "unittest"):
        if name in sys.modules:
            return "sys.modules[%s]" % name
    return None


def production_context() -> Tuple[bool, str]:
    """→ (是否生产进程, 判据证据)。

    **会不会误伤测试**：测试上下文判定优先，且生产 `main.py` 从不 import
    unittest/pytest ⇒ 测试永远不会被当成生产；反过来，systemd 下跑测试
    （`INVOCATION_ID` 存在）也会先被测试上下文挡掉，不会给用户发告警。
    """
    marker = _test_runner_marker()
    if marker:
        return False, "测试上下文（%s）" % marker
    inv = (os.environ.get("INVOCATION_ID") or "").strip()
    if inv:
        return True, "systemd 服务进程（INVOCATION_ID=%s…）" % inv[:8]
    env = (os.environ.get("DSH_ENV") or "").strip().lower()
    if env in ("prod", "production"):
        return True, "DSH_ENV=%s" % env
    return False, "无生产上下文证据（非 systemd 进程且未设 DSH_ENV=prod）"


def muted_by() -> str:
    """→ 哪个 env 正在静音外发（空串 = 没被静音）。

    **判定一律用 `test_mode_active()`（唯一判据）**；本函数只负责说清是**哪个变量**，
    供告警正文使用。两处若给出不同答案，以 `test_mode_active()` 为准。
    """
    raw = os.environ.get("DSH_TEST_MODE")
    if raw is not None:
        v = str(raw).strip().lower()
        if v in _TEST_MODE_TRUE or v not in _TEST_MODE_FALSE:
            return "DSH_TEST_MODE=%r" % raw
    raw = os.environ.get("NOTIFY_SINK")
    if raw is not None:
        v = str(raw).strip().lower()
        if v in _SINK_NULL_NAMES or v not in _SINK_PROD_NAMES:
            return "NOTIFY_SINK=%r" % raw
    return ""


def audit_silent_test_mode(force: bool = False,
                           _prod: Optional[Tuple[bool, str]] = None) -> Dict[str, Any]:
    """启动期自检：**生产进程 + 禁外发开关** ⇒ 绕过该开关真实外发一条告警（每进程一次）。

    判据（两条都与「会不会误伤测试」有关，见 `production_context()` 与
    `_test_runner_marker()`）：

    - 测试上下文（`PYTEST_CURRENT_TEST` / `DSH_ENV∈{test,testing,ci}` /
      `sys.modules` 有 pytest|unittest）⇒ **不告警**；
    - 生产上下文（`INVOCATION_ID`（systemd 自动设，零配置）/ `DSH_ENV=prod`）
      ⇒ **告警**；
    - 两者都不是（交互 shell、运维脚本、本地手跑）⇒ 不告警，只记 debug：
      误伤一个正在做隔离实验的 shell 比漏报更糟。

    `_prod` 仅供测试注入上下文，生产调用方不要传。
    """
    global _SELFCHECK_DONE
    if _SELFCHECK_DONE and not force:
        return {"fired": False, "reason": "already_checked", "delivered": None}

    if not test_mode_active():
        _SELFCHECK_DONE = True
        return {"fired": False, "reason": "未检测到禁外发开关（生产告警通道正常）",
                "delivered": None}

    prod, evidence = _prod if _prod is not None else production_context()
    if not prod:
        _SELFCHECK_DONE = True
        return {"fired": False, "reason": "非生产上下文，不告警（%s）" % evidence,
                "delivered": None}

    _SELFCHECK_DONE = True
    DELIVERY_STATS["selfcheck_alerts"] += 1
    muted = muted_by() or "（取值认不出，已按测试模式处理）"
    text = (
        "🚨 【告警静音自检】生产进程处于测试模式，真实告警会被静音\n"
        "开关：%s\n"
        "进程：pid=%d；判据：%s\n"
        "本条**绕过该开关**发出（真实出口），否则自检等于没有。\n"
        "处置：从 systemd drop-in 删掉该变量 → daemon-reload → restart。\n"
        "（每个进程启动只发一次）"
        % (muted, os.getpid(), evidence)
    )
    log.error("告警静音自检触发：%s（%s）", muted, evidence)
    delivered = False
    try:
        delivered = bool(_deliver_external(text, False))
    except Exception as e:  # noqa: BLE001 —— 自检失败不得拖垮进程
        log.exception("告警静音自检外发异常（%s）", e)
    if not delivered:
        log.error("告警静音自检**外发失败**：生产告警仍被静音且无人知晓（%s）", muted)
    return {"fired": True, "muted_by": muted, "evidence": evidence,
            "delivered": delivered}


def send(text: str, silent: bool = False) -> bool:
    """基础消息发送（支持线上 SSH 桥与直连降级，4000 字符安全截断）。

    出口统一过一遍思维链剥离闸门（_strip_reasoning_preamble），确保推理过程
    永不出现在对外消息里。并过一层短窗口幂等去重（_dedup_should_send），
    防止自递归/重试产生逐字重复风暴。
    2026-09-13 审计修复：去重时间戳改为发送成功后记录——首条失败后的重试
    不再被当重复吞掉、调用方不再拿到伪成功。
    2026-11-02：正文本体移入 `_deliver_external()`，`send()` 只经 `_deliver()`
    单一出口（测试隔离见上方 Sink 段）。
    """
    text = _strip_reasoning_preamble(text)
    text = _truncate_text(text)
    if not _dedup_should_send(text):
        return True  # 重复 = 已成功投递过，不再触网
    ok = _deliver(text, silent)
    if ok:
        _dedup_mark(text)
    return ok


# -------------------------------------------------------------
# 多签名持久化磁盘节流 (state/alert_throttle.json)
# -------------------------------------------------------------

# 向后兼容旧版内存对象引用
_last_error: Dict[str, Any] = {"sig": "", "ts": 0.0, "suppressed": 0}


def _normalize_sig(text: str) -> str:
    """生成具备高鲁棒性的错误签名 Key。

    1. 剥离 16 进制内存地址 (0x7fff...) -> 0x#
    2. 剥离所有数字/周期号/重试次数 -> #
    3. 规范化空白字符
    4. 取前 300 字符计算 12 位 SHA-256 哈希
    """
    cleaned = (text or "").strip()
    cleaned = re.sub(r"0x[0-9a-fA-F]+", "0x#", cleaned)
    cleaned = re.sub(r"\d+(\.\d+)?", "#", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned)
    short_hash = hashlib.sha256(cleaned[:300].encode("utf-8")).hexdigest()[:12]
    return f"sig_{short_hash}"


def _err_sig(text: str) -> str:
    """向后兼容历史简单正则替换签名。"""
    return re.sub(r"\d+", "#", text or "")


def _throttle_file_path() -> Path:
    sdir = _get_state_dir()
    sdir.mkdir(parents=True, exist_ok=True)
    return sdir / "alert_throttle.json"


def _load_throttle_state() -> Dict[str, Any]:
    """读取节流状态落盘文件，跨进程与跨崩溃重启持久化。"""
    p = _throttle_file_path()
    try:
        if p.exists():
            with open(p, encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, dict):
                d.setdefault("version", "2.0")
                d.setdefault("updated_at", time.time())
                d.setdefault("tiers", {
                    "T1": {"signatures": {}},
                    "T2": {"signatures": {}},
                    "T3": {"signatures": {}},
                })
                # 同步回退全局 _last_error 字段
                if "sig" in d:
                    _last_error["sig"] = str(d.get("sig", ""))
                if "ts" in d:
                    _last_error["ts"] = float(d.get("ts", 0.0))
                if "suppressed" in d:
                    _last_error["suppressed"] = int(d.get("suppressed", 0))
                return d
    except Exception:
        pass
    return {
        "version": "2.0",
        "updated_at": time.time(),
        "sig": _last_error.get("sig", ""),
        "ts": _last_error.get("ts", 0.0),
        "suppressed": _last_error.get("suppressed", 0),
        "tiers": {
            "T1": {"signatures": {}},
            "T2": {"signatures": {}},
            "T3": {"signatures": {}},
        },
    }


def _save_throttle_state(data: Dict[str, Any]) -> None:
    """原子落盘保存节流状态文件 (.tmp + os.replace)，附带 LRU 容量限制。"""
    p = _throttle_file_path()
    try:
        # LRU 容量淘汰：单 Tier 最多保留 100 条最新签名
        tiers = data.setdefault("tiers", {})
        for tier_obj in tiers.values():
            if isinstance(tier_obj, dict):
                sigs = tier_obj.setdefault("signatures", {})
                if len(sigs) > MAX_THROTTLE_ENTRIES:
                    sorted_items = sorted(
                        sigs.items(),
                        key=lambda item: float(item[1].get("last_seen", 0.0)),
                    )
                    tier_obj["signatures"] = dict(sorted_items[-MAX_THROTTLE_ENTRIES:])

        data["updated_at"] = time.time()
        data["sig"] = _last_error.get("sig", "")
        data["ts"] = _last_error.get("ts", 0.0)
        data["suppressed"] = _last_error.get("suppressed", 0)

        tmp = str(p) + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, p)
    except Exception:
        pass


def _throttle_sync_read():
    """兼容旧版节流同步读取入口。"""
    _load_throttle_state()


def _throttle_sync_write():
    """兼容旧版节流同步写入入口。"""
    data = _load_throttle_state()
    _save_throttle_state(data)


def alert_error(text: str) -> bool:
    """无法自愈的错误 —— 必须告警（Tier 1 治理通道）。

    多签名持久化节流架构：
    1. 正则数字与内存地址归一化签名 (_normalize_sig)
    2. 30 分钟滑动窗口内同类签名只发一次，其余静默计数并落盘
    3. 窗口过期后同类错误复发，补报"此前30分钟同类告警已静默 N 次"
    4. 独立隔离多签名，彻底杜绝交替错误相互覆盖导致的告警风暴
    """
    now = time.time()
    sig_norm = _normalize_sig(text)
    legacy_sig = _err_sig(text)

    data = _load_throttle_state()
    t1_sigs = data.setdefault("tiers", {}).setdefault("T1", {}).setdefault("signatures", {})

    # 若测试重置了 _last_error 且磁盘文件不存在，重置内存字典
    if (
        _last_error.get("sig") == ""
        and _last_error.get("ts") == 0.0
        and _last_error.get("suppressed") == 0
        and not _throttle_file_path().exists()
    ):
        t1_sigs.clear()

    entry = t1_sigs.get(sig_norm)
    if entry is not None:
        last_sent = float(entry.get("last_sent", 0.0))
        if now - last_sent < THROTTLE_WINDOW_S:
            # 窗口内抑制：仅累加计数落盘
            entry["suppressed"] = int(entry.get("suppressed", 0)) + 1
            entry["last_seen"] = now
            entry["count"] = int(entry.get("count", 0)) + 1
            _last_error["sig"] = legacy_sig
            _last_error["ts"] = last_sent
            _last_error["suppressed"] = entry["suppressed"]
            _save_throttle_state(data)
            return False

        # 窗口已过期：同类错误复发，发出带静默汇总的补报
        # 2026-09-13 审计修复：发送成功才更新 last_sent/清零 suppressed——
        # 旧实现先记账后发送，首条失败后同类告警被 30 分钟静默
        prev_suppressed = int(entry.get("suppressed", 0))
        note = f"\n(注：此前30分钟同类告警已静默 {prev_suppressed} 次)" if prev_suppressed else ""
        ok = send(f"🚨 HK交易Agent 异常\n{text}{note}")
        if ok:
            entry["last_sent"] = now
            entry["last_seen"] = now
            entry["suppressed"] = 0
            entry["count"] = int(entry.get("count", 0)) + 1
            _last_error.update(sig=legacy_sig, ts=now, suppressed=0)
            _save_throttle_state(data)
        return ok

    # 首次出现该签名
    # 2026-09-13 审计修复：同上——先发送，成功才记 last_sent
    ok = send(f"🚨 【系统异常报警】\n{text}")
    t1_sigs[sig_norm] = {
        "raw_pattern": legacy_sig[:120],
        "first_seen": now,
        "last_sent": now if ok else 0.0,
        "last_seen": now,
        "count": 1,
        "suppressed": 0,
        "escalated": False,
    }
    _last_error.update(sig=legacy_sig, ts=now, suppressed=0)
    _save_throttle_state(data)
    return ok


def milestone(text: str) -> bool:
    """向后兼容接口：映射为 Tier 2 里程碑突破消息。"""
    return send(f"🎉 【里程碑突破】\n{text}")


def heartbeat(text: str) -> bool:
    """向后兼容接口：映射为 Tier 2 静音心跳消息。

    2026-10-25 用户令：心跳默认**关闭**。原本每轮（约 45 秒）一条，
    一天近 2000 条，把真正需要看的信息淹掉了。需要时用 NOTIFY_HEARTBEAT=1 打开。
    """
    if os.environ.get("NOTIFY_HEARTBEAT", "0") not in ("1", "true", "yes", "on"):
        log.debug("[notify] 心跳已关闭，跳过")
        return False
    return send(f"💓 【系统心跳】\n{text}", silent=True)


# -------------------------------------------------------------
# 董事会呼叫权 (D-013 / Tier 2 治理中枢)
# -------------------------------------------------------------

BOARD_DAILY_BUDGET = 3  # 每日呼叫预算（权利稀缺才有价值，防通知贬值）
BOARD_TAG_COOLDOWN_S = 6 * 3600  # 同主题 6 小时节流
# CEO 已学会不再打扰董事会时，偶尔会产生“无需呼叫”占位对象；直接拦截
_BOARD_PLACEHOLDER_TAGS = {"无需呼叫", "不呼叫", "无需", "none", "no_call", "无"}
_BOARD_PLACEHOLDER_TEXTS = {"无需呼叫", "不需要呼叫", "不呼叫", "无", "none", "no call"}

# CEO 内部战术自治范畴标签与关键词：自动拦截，绝不外发扰民（D-013 稀缺性铁律）
_CEO_AUTONOMY_TAGS = {
    "factor_pause", "param_tune", "strategy_reject", "routine_retry",
    "rollback", "demotion", "tuning", "ceo_heal", "closure_guard",
    "factor_governance", "params_search"
}
_CEO_AUTONOMY_KEYWORDS = (
    "拟冻结", "暂停", "冻结", "停止开发", "暂停因子", "因子暂停",
    "调参", "微调参数", "优化参数", "策略淘汰", "常规重试",
    "自进化回滚", "参数约束", "降级到strategy", "淘汰策略",
    "参数搜索", "回测过滤", "因子预算"
)


def _board_counters_path() -> Path:
    sdir = _get_state_dir()
    sdir.mkdir(parents=True, exist_ok=True)
    return sdir / "board_calls.json"


def _board_counters() -> Dict[str, Any]:
    p = _board_counters_path()
    try:
        if p.exists():
            with open(p, encoding="utf-8") as f:
                c = json.load(f)
        else:
            c = {}
    except (OSError, ValueError):
        c = {}
    today = time.strftime("%Y-%m-%d")
    if c.get("date") != today:  # 跨日重置: 昨日 deferred 转 carryover (次日补报)
        c = {
            "date": today,
            "count": 0,
            "tags": {},
            "deferred": {},
            "carryover": c.get("deferred") or {},
        }
    c.setdefault("deferred", {})
    c.setdefault("carryover", {})
    c.setdefault("tags", {})
    return c


def _save_board_counters(c: Dict[str, Any]) -> None:
    p = _board_counters_path()
    tmp = str(p) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(c, f, ensure_ascii=False, indent=2)
    os.replace(tmp, p)


def board(text: str, tag: str = "general", high: bool = False) -> bool:
    """董事会呼叫：系统**自主判断**需要通知监管人时使用（D-013 授予的权利）。

    稀缺性设计：
    - 每日全局预算 3 次（进程重启不重置，计数落盘）；
    - 同 tag 6 小时节流；
    - high=True 为紧急呼叫，绕过预算与节流（仅限安全轨/数据完整性级事件）；
    - 预算满的呼叫不静默丢弃：记入当日 deferred 落盘，跨日后随 carryover
      合并为一条补报摘要发送（预算/节流语义不变，信息不丢）。
    """
    _t = (text or "").strip()
    _tag_clean = (tag or "").strip().lower()

    if _tag_clean in _BOARD_PLACEHOLDER_TAGS or _t in _BOARD_PLACEHOLDER_TEXTS or _t.startswith("无需呼叫"):
        log.info("board_call 占位/无需呼叫，不发董事会: tag=%s text=%s", tag, _t[:50])
        return False

    # CEO 内部战术自治范围拦截（即使 LLM 误写为“请董事会批复”也强行拦截）。
    # 诚信修复（Worker G）：被拦截呼叫不静默丢弃——记入当日 deferred 落盘，
    # 跨日随 carryover 合并补报（与上方 docstring"信息不丢"承诺一致；
    # 仍不进入董事会实时通道，保持 D-013 战术自治不扰民语义）。
    if not high:
        if _tag_clean in _CEO_AUTONOMY_TAGS or any(k in _t for k in _CEO_AUTONOMY_KEYWORDS):
            _c = _board_counters()
            _d = _c.setdefault("deferred", {})
            _dkey = "拦截:" + _tag_clean
            _d[_dkey] = _d.get(_dkey, 0) + 1
            _save_board_counters(_c)
            log.info(
                "board_call CEO战术自治范围拦截(不打扰董事会,已记入补报队列[%s]×%d): tag=%s text=%s",
                _dkey, _d[_dkey], tag, _t[:80],
            )
            return False

    c = _board_counters()
    now = time.time()

    # 昨日本被抑制的呼叫 → 合并补报（不计当日预算；发送失败回滚待下次）
    carry = c.get("carryover") or {}
    if carry and not high:
        c["carryover"] = {}
        _save_board_counters(c)
        items = "、".join(f"{t}×{n}" for t, n in sorted(carry.items()))
        try:
            send(
                "📋 董事会呼叫补报（昨日未外发 {} 条：预算抑制/节流/战术拦截合并计数）\n"
                "{}\n"
                "详情见 agent.log 的 board_call 记录".format(sum(carry.values()), items)
            )
        except Exception:  # noqa: BLE001 补报失败不丢账，下次再试
            c["carryover"] = carry
            _save_board_counters(c)

    if not high:
        if c["count"] >= BOARD_DAILY_BUDGET:
            d = c.setdefault("deferred", {})
            d[tag] = d.get(tag, 0) + 1
            _save_board_counters(c)
            log.info(
                "board_call 预算已满(%d/%d)，记入待补报[%s]×%d",
                c["count"],
                BOARD_DAILY_BUDGET,
                tag,
                d[tag],
            )
            return False
        if now - float(c["tags"].get(tag, 0)) < BOARD_TAG_COOLDOWN_S:
            log.info("board_call 同主题节流中 [%s]，本次不发送", tag)
            return False

    ok = send("📣 董事会呼叫[{}]\n{}".format(tag, text))
    if ok:
        c["count"] = c.get("count", 0) + 1
        c["tags"][tag] = now
        _save_board_counters(c)
    return ok


# -------------------------------------------------------------
# 4-Tier 统一治理路由入口与显式辅助函数
# -------------------------------------------------------------

def _parse_tier(tier: Any) -> int:
    """将多种输入类型的 tier 转换为标准整数 1..4。"""
    if isinstance(tier, int):
        return tier
    if isinstance(tier, NotificationTier):
        return int(tier.value)
    if isinstance(tier, str):
        t = tier.strip().upper()
        if t in ("1", "T1", "TIER1", "TIER_1", "CRITICAL", "T1-CRITICAL"):
            return TIER_1_CRITICAL
        if t in ("2", "T2", "TIER2", "TIER_2", "DIGEST", "MILESTONE", "T2-DIGEST"):
            return TIER_2_DIGEST
        if t in ("3", "T3", "TIER3", "TIER_3", "HEAL", "CEO", "CEO_HEAL", "T3-CEO-HEAL"):
            return TIER_3_CEO_HEAL
        if t in ("4", "T4", "TIER4", "TIER_4", "DEBUG", "TELEMETRY", "T4-DEBUG"):
            return TIER_4_DEBUG
    return TIER_4_DEBUG


def send_tier(
    tier: Union[int, str, NotificationTier],
    text: str,
    tag: str = "general",
    high: bool = False,
    **kwargs: Any,
) -> bool:
    """4-Tier 统一治理分级路由入口。

    - Tier 1 (Board Critical): 董事会紧急决议与红线呼叫（绕过预算，30分钟多签名节流，响铃）
    - Tier 2 (Board Digest): 董事会定期纪要/里程碑（受每日3次预算与同主题6h冷却控制）
    - Tier 3 (CEO Autonomous Self-Healing): CEO 闭环自主自愈（零 Telegram，内部拦截与修复）
    - Tier 4 (System Debug & Telemetry): 本地高频遥测（零网络开销，写入本地日志）
    """
    t_int = _parse_tier(tier)

    if t_int == TIER_1_CRITICAL:
        return t1_critical(text, category=tag, **kwargs)
    elif t_int == TIER_2_DIGEST:
        silent = kwargs.get("silent", not high)
        if tag in ("milestone", "里程碑"):
            return milestone(text)
        elif tag in ("heartbeat", "心跳"):
            return heartbeat(text)
        return board(text, tag=tag, high=high)
    elif t_int == TIER_3_CEO_HEAL:
        return t3_heal(
            incident_type=tag,
            text=text,
            context=kwargs.get("context"),
            remediate_fn=kwargs.get("remediate_fn"),
        )
    elif t_int == TIER_4_DEBUG:
        t4_debug(text, logger_name=kwargs.get("logger_name", "notify"))
        return True
    else:
        log.warning("Unknown notification tier: %s, fallback to Tier 4", tier)
        t4_debug(text)
        return True


def t1_critical(text: str, category: str = "system", context: Optional[dict] = None) -> bool:
    """Tier 1 董事会紧急呼叫（致命停机、风控破线、安全越界、3次自愈失败）。"""
    if not (text.startswith("🚨") or text.startswith("⚠️") or text.startswith("🛑")):
        msg = f"🚨 [T1-CRITICAL] [{category}]\n{text}"
    else:
        msg = text
    return alert_error(msg)


def t2_digest(text: str, tag: str = "digest", silent: bool = True, title: str = "") -> bool:
    """Tier 2 董事会定期纪要与简报（受每日预算与主题节流管控）。"""
    content = f"{title}\n{text}" if title else text
    return board(content, tag=tag, high=False)


def t2_milestone(text: str, tag: str = "milestone", title: str = "") -> bool:
    """Tier 2 战略与演化里程碑（突破新生态位、显著进化跃迁）。"""
    content = f"{title}\n{text}" if title else text
    return milestone(content)


def t3_heal(
    incident_type: str,
    text: str,
    context: Optional[dict] = None,
    remediate_fn: Optional[Callable[[dict], bool]] = None,
) -> bool:
    """Tier 3 CEO 自主自愈拦截接口（静默处置、自动修复，连续失败升级 T1）。"""
    now = time.time()
    sig_norm = _normalize_sig(f"{incident_type}:{text}")

    data = _load_throttle_state()
    t3_sigs = data.setdefault("tiers", {}).setdefault("T3", {}).setdefault("signatures", {})
    entry = t3_sigs.get(sig_norm)
    if entry is None:
        entry = {
            "raw_pattern": f"{incident_type}:{text[:100]}",
            "first_seen": now,
            "last_remediated": now,
            "remediation_attempts": 1,
            "remediation_success": 0,
            "remediation_failed": 0,
            "last_action": incident_type,
            "escalated_to_t1": False,
        }
        t3_sigs[sig_norm] = entry
    else:
        entry["remediation_attempts"] = int(entry.get("remediation_attempts", 0)) + 1
        entry["last_remediated"] = now

    # A-1 修复（2026-09-13）：**无 remediate_fn ≠ 自愈成功**。
    # 旧实现 success=True 为默认值，使一切"仅登记事件、并未执行任何修复"的调用点
    # （self_improve 执行失败/回滚、graph 闭合守卫）都被伪报为"已自愈"，
    # 从而把真实故障静音——这是"投降陷阱"的技术温床。
    # 新语义：未提供修复器 = 未修复 = 失败，并据此累计失败、达阈值升级 T1。
    if remediate_fn is not None:
        try:
            success = bool(remediate_fn(context or {}))
        except Exception as e:
            log.warning("t3_heal remediate_fn error=%s", e)
            success = False
    else:
        success = False

    if success:
        entry["remediation_success"] = int(entry.get("remediation_success", 0)) + 1
    else:
        entry["remediation_failed"] = int(entry.get("remediation_failed", 0)) + 1

    # 连续失败升级 T1：旧 docstring 承诺但实现从未落地的缺口（A-1 一并补齐）
    escalated = False
    fails = int(entry.get("remediation_failed", 0))
    if not success and not entry.get("escalated_to_t1") and fails >= T3_ESCALATE_AFTER:
        entry["escalated_to_t1"] = True
        escalated = True

    _save_throttle_state(data)
    log.info(
        "t3_heal autonomous_remediation incident=%s success=%s attempts=%s failed=%s escalated=%s text=%s",
        incident_type, success, entry.get("remediation_attempts"), fails, escalated, text[:100],
    )
    if escalated:
        # 静默自愈连续失败达阈值 → 必须升级为 Tier-1 董事会呼叫，不再静默掩盖
        try:
            alert_error("[T3→T1] 自愈连续失败升级\n"
                        f"incident={incident_type} 已失败 {fails} 次仍未修复\n{text[:500]}")
        except Exception as _e:  # noqa: BLE001
            log.warning("t3_heal escalate alert failed: %s", _e)
    return success


def t4_debug(text: str, logger_name: str = "notify") -> None:
    """Tier 4 本地调试日志与遥测数据（写入本地日志，零网络调用）。"""
    dlog = logging.getLogger(logger_name)
    dlog.debug("[T4-DEBUG] %s", text)


# -------------------------------------------------------------
# 策略生命周期广播与 6 字段全透明披露 (Day 3 Module 4 规范)
# -------------------------------------------------------------
# ⚠️ 命名空间澄清（B-2 修复 2026-09-13）：此处的 `tier=1|2` 是**策略生命周期**语义，
# 与上方 `send_tier()` 的**通知治理 Tier(1-4)** 是**两个互不相干的命名空间**：
#   · 通知治理 Tier（唯一权威路由）：1=董事会紧急 2=董事会纪要 3=CEO静默自愈 4=调试
#   · 策略生命周期 Level：L1=孵化池(broadcast_incubation) L2=交付库(broadcast_production)
# 历史文档曾用 Tier 0-3 描述通知治理，与代码 1-4 完全错位，已废弃；见
# docs/NOTIFICATION_AND_GOVERNANCE_TAXONOMY.md（已按代码 1-4 重写）。
# 切勿把 `broadcast_strategy_report(tier=1)` 传入 `send_tier(1)`——含义相反。

TIER_INCUBATION_HEADER = "【🧪 孵化池·新物种探索】"
TIER_PRODUCTION_HEADER = "【🏆 交付库·策略正式入库】"


def _extract_name_and_metrics(strategy_target: Any, metrics: Optional[Dict[str, Any]] = None) -> Tuple[str, Dict[str, Any]]:
    """从策略对象/条目/字典中提取标准化名称与指标字典。"""
    if isinstance(strategy_target, dict):
        m = dict(metrics or {})
        if "metrics" in strategy_target and isinstance(strategy_target["metrics"], dict):
            combined_m = dict(strategy_target["metrics"])
            combined_m.update(m)
            m = combined_m
        name = strategy_target.get("id") or strategy_target.get("key")
        if not name and "spec" in strategy_target and isinstance(strategy_target["spec"], dict):
            s = strategy_target["spec"]
            name = f"{s.get('template', '?')}@{s.get('symbol', 'BTCUSDT')}@{s.get('tf', '15m')}"
        if not name:
            name = str(strategy_target.get("template", "Strategy"))
        return name, m
    return str(strategy_target), dict(metrics or {})


def format_6fields(
    metrics: Dict[str, Any],
    supervisor_verdict: Optional[str] = None,
    time_span: Optional[str] = None,
) -> List[str]:
    """格式化 6 字段全透明指标列表：
    1. 总回测时间跨度与日历日天数 (Total backtest time span & calendar days)
    2. 总交易样本笔数 N 与日均/年化交易频率 (Total trades count N & average daily trade rate)
    3. 真实样本胜率 (Win rate)
    4. 真实单笔盈亏比 (True single-trade payoff ratio)
    5. 获利因子 PF (Profit Factor)
    6. 监管定性与 OOS 风控裁决 (Supervisor qualitative OOS risk verdict)
    """
    m = metrics or {}

    # 1. 回测时段跨度与日历天数
    if time_span:
        span_str = str(time_span).strip()
    elif "time_span" in m:
        span_str = str(m["time_span"]).strip()
    elif "start_date" in m and "end_date" in m:
        s_d, e_d = str(m["start_date"]), str(m["end_date"])
        cal_days = int(m.get("calendar_days") or 0)
        if cal_days > 0:
            span_str = f"{s_d} ~ {e_d} (共 {cal_days} 个日历日 / {cal_days/365.25:.2f} 年)"
        else:
            span_str = f"{s_d} ~ {e_d}"
    else:
        years = float(m.get("years", 5.0) or 5.0)
        cal_days = int(m.get("calendar_days", round(years * 365.25)) or round(years * 365.25))
        span_str = f"全样本回测跨度: {years:.2f} 年 (共 {cal_days} 个日历日)"

    # 2. 交易笔数 N 与交易频率
    trades = int(m.get("trades", 0) or 0)
    cal_days_num = float(m.get("calendar_days") or (float(m.get("years", 5.0) or 5.0) * 365.25) or 1826.0)
    daily_rate = trades / max(cal_days_num, 1.0)
    tpy = float(m.get("trades_per_year") or (daily_rate * 365.25))
    trade_str = f"N = {trades} 笔 (日均 {daily_rate:.2f} 笔 / 年化 {tpy:.1f} 笔)"

    # 3. 胜率
    wr = float(m.get("win_rate", 0.0) or 0.0)
    wr_str = f"{wr * 100:.1f}%" if wr <= 1.0 else f"{wr:.1f}%"

    # 4. 真实单笔盈亏比
    payoff = float(m.get("payoff_ratio", m.get("payoff", 0.0)) or 0.0)
    avg_win = float(m.get("avg_win", 0.0) or 0.0)
    avg_loss = abs(float(m.get("avg_loss", 0.0) or 0.0))
    if payoff <= 0.0 and avg_loss > 1e-6:
        payoff = avg_win / avg_loss
    if avg_win > 0.0 or avg_loss > 0.0:
        if avg_win < 1.0 and avg_loss < 1.0:
            payoff_str = f"{payoff:.2f}:1 (均赢 {avg_win*100:+.2f}% / 均亏 -{avg_loss*100:.2f}%)"
        else:
            payoff_str = f"{payoff:.2f}:1 (均赢 {avg_win:.2f} / 均亏 -{avg_loss:.2f})"
    else:
        payoff_str = f"{payoff:.2f}:1"

    # 5. 获利因子 PF
    pf = float(m.get("profit_factor", 0.0) or 0.0)
    pf_str = f"{pf:.2f}"

    # 6. 监管定性与 OOS 风控裁决
    # 诚信原则（Worker G 审计修复）：验收官裁决缺失时必须如实标注"未验收"，
    # 严禁自动生成任何"放行/验收通过"式文案——宁可广播缺席，不可伪造在场。
    verdict = supervisor_verdict or m.get("supervisor_verdict") or m.get("supervisor") or m.get("oos_verdict")
    if not verdict:
        verdict = "验收官裁决缺失（LLM 不可用）——未验收"
    verdict_str = str(verdict).strip()

    return [
        f"1. 回测时段跨度: {span_str}",
        f"2. 交易样本总量: {trade_str}",
        f"3. 真实样本胜率: {wr_str}",
        f"4. 真实单笔盈亏比: {payoff_str}",
        f"5. 获利因子 PF: {pf_str}",
        f"6. 监管定性与OOS风控裁决: {verdict_str}",
    ]


def format_scale_line(m: Dict[str, Any]) -> str:
    """孵化推送第 3 行：把**已算出来但此前从不播报**的尺度证据补上。

    动机（法证复核）：`build_strategy_broadcast_text` 的 Tier-1 路径只播报
    `胜率/PF/N/OOS_S/MDD` 五个点估计，且其中四个取自**全区间**口径、`OOS_S`
    取自样本外，混窗口且不标窗口名（本函数第 3 行专治此病）。
    与此同时回测层每轮都在算 `oos_max_drawdown` / `oos_trades` /
    `return_skewness` / `oos_kurtosis` / `cvar5` / `worst5_bars`，这些字段
    随后被 `population._snapshot_of` 的白名单丢弃，**永远到不了能看的人眼里**。

    本行不改任何门禁、不参与 fitness，只做"已算出的数照实披露"。

    诚实纪律：字段缺失一律留空，**绝不代填 0**（D-015）。
    """
    if not isinstance(m, dict):
        return ""

    def _num(v: Any):
        """转 float；缺失/非法/NaN 一律返回 None（留空，绝不代填 0，D-015）。"""
        try:
            x = float(v)
        except (TypeError, ValueError):
            return None
        return None if x != x else x

    def _pct(v: Any, label: str, warn: float = -0.40) -> str:
        x = _num(v)
        if x is None:
            return ""
        body = f"{label}{x*100:+.1f}%" if abs(x) <= 1.0 else f"{label}{x:+.2f}%"
        # 越线加 ⚠：让红线在推送里一眼可见，而不是埋在报告第 40 行
        return body + "⚠" if x < warn else body

    parts: List[str] = []
    for item in (_pct(m.get("is_max_drawdown"), "IS回撤"),
                 _pct(m.get("oos_max_drawdown"), "OOS回撤")):
        if item:
            parts.append(item)
    for label, key, pat in (("OOS_N", "oos_trades", "{:.0f}"),
                            ("OOS_WR", "oos_win_rate", "{:.1%}"),
                            ("OOS_PF", "oos_profit_factor", "{:.2f}"),
                            ("OOS_E", "oos_net_expected_payoff", "{:+.3f}"),
                            ("E", "net_expected_payoff", "{:+.3f}"),
                            ("偏度", "return_skewness", "{:+.2f}"),
                            ("峰度", "return_kurtosis", "{:.1f}"),
                            ("CVaR5", "cvar5", "{:+.4f}"),
                            ("最差5柱", "worst5_bars", "{:+.4f}")):
        v = m.get(key)
        if v is None:
            continue
        if key == "worst5_bars":
            try:
                parts.append(f"{label}{min(float(x) for x in v):+.4f}")
            except (TypeError, ValueError):
                pass
            continue
        s = ""
        x = _num(v)
        if x is not None:
            try:
                s = pat.format(x)
            except (ValueError, KeyError):
                s = ""
        if s:
            parts.append(f"{label}{s}")

    return ("🪟 " + " · ".join(parts)) if parts else ""


def build_strategy_broadcast_text(
    tier: int,  # 1 for Incubation, 2 for Production
    strategy_target: Any,
    metrics: Optional[Dict[str, Any]] = None,
    supervisor_verdict: Optional[str] = None,
    time_span: Optional[str] = None,
    cycle: Optional[int] = None,
    note: Optional[str] = None,
) -> str:
    """构建携带 6 字段全透明披露的标准 2-Tier 广播文本。"""
    strategy_name, m = _extract_name_and_metrics(strategy_target, metrics)
    if tier == 1:
        header = TIER_INCUBATION_HEADER
        tag_line = "⚠️ 状态: 孵化池探索中 (未入生产交付库)"
    elif tier == 2:
        header = TIER_PRODUCTION_HEADER
        tag_line = "🛡️ 状态: 生产交付库认证出线 (Validated Production Deliverable)"
    else:
        header = "【📊 策略研究简报】"
        tag_line = f"状态: Tier-{tier}"

    cyc_str = f" | Cycle {cycle}" if cycle is not None else ""

    # ── Tier 1（孵化池）紧凑形态（2026-09-11 精简）──────────────────────────
    # 原 Tier-1 与 Tier-2 共用同一套"边框 + 6 字段全透明披露 + 辅助全景"模板，
    # 单条约 15 行。但孵化池探索按轮触发，绝大多数候选**永远不会被交付**，
    # 逐条打全套指标等于拿手机屏刷噪音（用户反馈"又臭又长"）。
    # 而 Tier-2（认证出线）恰恰相反：罕见、需审计、是 D-028 全透明披露的适用对象，
    # 必须保留完整 6 字段。故此处按层分形——只在 Tier-1 走紧凑路径。
    if tier == 1:
        params = ((strategy_target or {}).get("spec") or {}).get("params") if \
            isinstance(strategy_target, dict) else {}
        if not params and isinstance(strategy_target, dict):
            params = strategy_target.get("params") or {}
        parts = []
        for f in (params.get("factors") or []):
            w = f.get("weight")
            nm = str(f.get("name") or "")
            if nm:
                parts.append(f"{nm}{'' if w is None else f' {w}'}")
        combo = " + ".join(parts) if parts else (strategy_name or "?")
        tf = (strategy_target or {}).get("spec", {}).get("tf") if \
            isinstance(strategy_target, dict) else None
        gate = params.get("state_gate")
        loc = " ".join([x for x in (tf, gate) if x]) or ""
        n = m.get("trades")
        wr = m.get("win_rate")
        pf = m.get("profit_factor")
        bits = []
        if wr is not None:
            bits.append(f"胜率{float(wr)*100:.1f}%")
        if pf is not None:
            bits.append(f"PF{float(pf):.2f}")
        if n is not None:
            bits.append(f"N{n}")
        if m.get("oos_sharpe") is not None:
            bits.append(f"OOS_S{float(m['oos_sharpe']):.2f}")
        if m.get("max_drawdown") is not None:
            dd = float(m["max_drawdown"])
            bits.append(f"MDD{dd*100:.1f}%" if abs(dd) <= 1.0 else f"MDD{dd:.2f}%")
        # 窗口标注（2026-09-14 法证复核）：原第 2 行把**全区间**的胜率/PF/N/MDD
        # 与**样本外**的 OOS_S 并列，同一条消息里混了两种口径却不标窗口名，
        # 读者无法判断 `MDD-68.5%` 说的是哪个时段——而 IS/OOS 已实证是同一时段
        # 的干净切分（is_trades + oos_trades == trades，12/12 成立），
        # 同一个候选会同时存在"全区间MDD"、"IS回撤"、"OOS回撤"三个**互不相同
        # 且都正确**的数（拼接曲线的回撤可以深于任一子段：IS 段末创新高、
        # OOS 段自该高点起跌）。故此处只标注口径，不改任何数值。
        _line2 = "　" + " · ".join(bits)
        if bits:
            # 先标 OOS_S，再标全区间字段；用 (?<![\w]) 保证只命中**开头**，
            # 不会把 "OOS_S" 里的 S、或 "全区间PF" 里的 PF 二次改写。
            _line2 = re.sub(r"(?<![\w])OOS_S", "样本外OOS_S", _line2)
            for _tok, _lab in (("胜率", "全区间胜率"), ("PF", "全区间PF"),
                               ("N", "全区间N"), ("MDD", "全区间MDD")):
                _line2 = re.sub(r"(?<![\w])" + _tok, _lab, _line2, count=1)
        line1 = f"🧪 孵化 | c{cycle} | {combo}" + (f" @{loc}" if loc else "")
        line2 = _line2
        # 第 3 行：尺度证据（窗口分明 + 尾部/分布）。缺字段该行整体消失，不占屏。
        line3 = format_scale_line(m)
        tail = "\n（孵化池探索中，未入交付库；完整披露仅在认证出线时发送）"
        if line3:
            tail = "\n" + line3 + tail
        if note:
            tail += f"\n📌 {note}"
        return f"{line1}\n{line2}{tail}"

    lines = [
        f"{header} {strategy_name}{cyc_str}",
        f"{tag_line}",
    ]
    if note:
        lines.append(f"📌 备注/导语: {note}")

    lines.append("────────────────────────")
    lines.append("📊 【6 字段全透明指标披露】")
    fields = format_6fields(m, supervisor_verdict=supervisor_verdict, time_span=time_span)
    lines.extend(fields)
    lines.append("────────────────────────")

    # 附加关键风控指标 (Sharpe, OOS_Sharpe, MDD, R^2, RF, Excess Sharpe)
    extra_items = []
    if "sharpe" in m and m["sharpe"] is not None:
        extra_items.append(f"Sharpe={float(m['sharpe']):.2f}")
    if "oos_sharpe" in m and m["oos_sharpe"] is not None:
        extra_items.append(f"OOS_Sharpe={float(m['oos_sharpe']):.2f}")
    if "excess_sharpe" in m and m["excess_sharpe"] is not None:
        extra_items.append(f"Excess_S={float(m['excess_sharpe']):.2f}")
    if "max_drawdown" in m and m["max_drawdown"] is not None:
        mdd = float(m['max_drawdown'])
        extra_items.append(f"MDD={mdd*100:.1f}%" if abs(mdd) <= 1.0 else f"MDD={mdd:.2f}%")
    if "equity_r2" in m and m["equity_r2"] is not None:
        extra_items.append(f"R²={float(m['equity_r2']):.2f}")
    if "recovery_factor" in m and m["recovery_factor"] is not None:
        extra_items.append(f"RF={float(m['recovery_factor']):.2f}")
    if extra_items:
        lines.append(f"📈 辅助全景: {' | '.join(extra_items)}")

    return "\n".join(lines)


def broadcast_incubation(
    strategy_target: Any,
    metrics: Optional[Dict[str, Any]] = None,
    supervisor_verdict: Optional[str] = None,
    time_span: Optional[str] = None,
    cycle: Optional[int] = None,
    note: Optional[str] = None,
) -> bool:
    """【🧪 孵化池·新物种探索】广播通道（用于中间态探索与进化突破）。

    D-049（2026-09-13，管理员授权自主决策）：孵化观测属**探索态**信息。
    依 HANDOFF §6"每轮是否值得打断人"的裁决收窄——非静默打断（Tier-1 push）
    仅保留三类：①策略通过终审出线（broadcast_production）；②资金风险事件
    （已验证策略掉回/回撤红线）；③引擎死亡/升级呼叫（t3_heal escalate）。
    孵化广播仍发送进 Telegram 时间线（信息不丢、可回溯），但 silent=True
    不产生推送提示音，摘要由每日报告承载。
    """
    _ok, _why = _has_positive_gain(_extract_name_and_metrics(strategy_target, metrics)[1])
    if not _ok:
        log.info("[notify] 孵化播报跳过（无正向收益）：%s", _why)
        return False
    text = build_strategy_broadcast_text(
        tier=1,
        strategy_target=strategy_target,
        metrics=metrics,
        supervisor_verdict=supervisor_verdict or "[孵化观测] 候选探索阶段，保持多样性繁育",
        time_span=time_span,
        cycle=cycle,
        note=note,
    )
    return send(text, silent=True)


def broadcast_production(
    strategy_target: Any,
    metrics: Optional[Dict[str, Any]] = None,
    supervisor_verdict: Optional[str] = None,
    time_span: Optional[str] = None,
    cycle: Optional[int] = None,
    directive: Optional[str] = None,
) -> bool:
    """Tier 2: 【🏆 交付库·策略正式入库】广播通道（严格限定全门禁认证出线策略）。"""
    # 诚信原则（Worker G 审计修复）：裁决缺失时不再自动生成"[放行] 验收官放行"
    # 伪造文案，交由 format_6fields 如实标注"未验收"；默认导语同样不得在
    # 无裁决可引时宣称"Supervisor 验收"——宁可广播缺席，不可伪造在场。
    _m = _extract_name_and_metrics(strategy_target, metrics)[1]
    _has_verdict = bool(
        supervisor_verdict or _m.get("supervisor_verdict") or _m.get("supervisor") or _m.get("oos_verdict")
    )
    text = build_strategy_broadcast_text(
        tier=2,
        strategy_target=strategy_target,
        metrics=metrics,
        supervisor_verdict=supervisor_verdict,
        time_span=time_span,
        cycle=cycle,
        note=directive or (
            "通过终审硬核门禁与 Supervisor 验收" if _has_verdict
            else "验收官裁决缺失——本轮未完成验收"
        ),
    )
    return send(text)


def broadcast_strategy_report(
    tier: int,
    strategy_target: Any,
    metrics: Optional[Dict[str, Any]] = None,
    supervisor_verdict: Optional[str] = None,
    time_span: Optional[str] = None,
    cycle: Optional[int] = None,
    note: Optional[str] = None,
) -> bool:
    """统一 2-Tier 策略报告广播接口。"""
    if tier == 1:
        return broadcast_incubation(
            strategy_target=strategy_target,
            metrics=metrics,
            supervisor_verdict=supervisor_verdict,
            time_span=time_span,
            cycle=cycle,
            note=note,
        )
    elif tier == 2:
        return broadcast_production(
            strategy_target=strategy_target,
            metrics=metrics,
            supervisor_verdict=supervisor_verdict,
            time_span=time_span,
            cycle=cycle,
            directive=note,
        )
    else:
        text = build_strategy_broadcast_text(
            tier=tier,
            strategy_target=strategy_target,
            metrics=metrics,
            supervisor_verdict=supervisor_verdict,
            time_span=time_span,
            cycle=cycle,
            note=note,
        )
# -------------------------------------------------------------
# 结构停滞告警抑制与历史墓碑隔离 (Day 4 Forensic Remediation)
# -------------------------------------------------------------

def _stagnation_entry_parts(v: Any) -> Tuple[int, int, bool]:
    """拆解 structure_reject 条目 → (count, last_cyc, 是否有有效 last_cyc)。

    D-063（2026-09-25 用户令「实现墓碑标记」）：真机实测生产台账 427 条中 **58 条是
    裸 int 或缺 `last_cyc`**（D-062 之前的历史数据）。旧实现
    `int(v.get("last_cyc", 0)) if isinstance(v, dict) else 0` 对这类条目返回 0，
    而过滤条件是 `last_cyc > 0 and …` ⇒ **永不过期**，于是 single:sma_cross×18 /
    combo:sma_cross|* 在 cycle 2655 仍被当作"活跃停滞"告警——它们实际停在 cycle 500 前后，
    距今 2000+ 轮。这不是告警，是**僵尸回声**：陈旧伤疤冒充当前病灶，误导验收判断
    （2026-09-25 用户已被此误导一次）。

    返回 has_last_cyc=False 的条目由调用方按"无时间戳 ⇒ 无法证明活跃"处理
    （保守：宁可少报也不报僵尸；active_recheckable=False 表示**不可证活跃**）。
    """
    if isinstance(v, dict):
        n = int(v.get("count", 0) or 0)
        raw_lc = v.get("last_cyc", None)
        try:
            last_cyc = int(raw_lc) if raw_lc is not None else 0
        except (TypeError, ValueError):
            last_cyc = 0
        return n, last_cyc, last_cyc > 0
    try:
        return int(v), 0, False
    except (TypeError, ValueError):
        return 0, 0, False


def _is_archived(v: Any) -> bool:
    """D-063：墓碑标记位（标记而非删除，保审计）。"""
    return bool(isinstance(v, dict) and v.get("archived") is True)


def filter_active_stagnation(
    structure_reject: Dict[str, Any],
    current_cycle: int = 0,
    rolling_window: int = 24,
    banned_set: Optional[Set[str]] = None,
) -> List[Tuple[str, int]]:
    """从 structure_reject 台账中过滤：已熔断/已禁用、已墓碑、超出滚动窗口的历史墓碑。

    D-063 起新增两条排除（均**只影响告警面**，不改台账数据）：
      ① `archived is True` 的墓碑条目 —— 已判定"淡出活跃窗口"，不再重复告警；
      ② **无有效 `last_cyc`** 的条目 —— 无时间戳即无法证明其活跃性（生产实测 58 条
         属此类），按不可证活跃排除。
    底层 all-time cumulative counts 完整保留于 state.json 与 template_rejection.json。
    """
    if not structure_reject or not isinstance(structure_reject, dict):
        return []

    if banned_set is None:
        try:
            import template_breaker
            banned_set = template_breaker.banned_templates()
        except Exception:
            banned_set = set()

    active_items = []
    for fam, v in structure_reject.items():
        # 0. D-063：墓碑条目直接排除（已宣告淡出告警视野）
        if _is_archived(v):
            continue
        # 1. 过滤已熔断/已禁用的模板 (如 rsi_reversion, liquidity_grab)
        is_banned = False
        for b_tpl in banned_set:
            if b_tpl in fam:
                is_banned = True
                break
        if is_banned:
            continue

        # 2. 滚动窗口过滤 + 无时间戳条目（僵尸回声）排除
        n, last_cyc, has_lc = _stagnation_entry_parts(v)
        if not has_lc:
            # 无 last_cyc ⇒ 无法证明它是"最近窗口内"的活跃停滞（D-063）。
            # 这类条目仍完整留在台账里，只是不再冒充当前告警。
            continue
        if current_cycle > 0 and (current_cycle - last_cyc > rolling_window):
            continue

        if n >= 3:
            active_items.append((fam, n))

    return sorted(active_items, key=lambda x: -x[1])


def explain_stagnation_exclusions(
    structure_reject: Dict[str, Any],
    current_cycle: int = 0,
    rolling_window: int = 24,
    banned_set: Optional[Set[str]] = None,
    limit: int = 8,
) -> Dict[str, str]:
    """给出被排除条目的**可观测原因**（D-063：排除必须可见，否则又变成静默失效）。

    返回 {结构族: 原因}，最多 limit 条。供日志/审计引用。
    """
    if not structure_reject or not isinstance(structure_reject, dict):
        return {}
    if banned_set is None:
        try:
            import template_breaker
            banned_set = template_breaker.banned_templates()
        except Exception:
            banned_set = set()
    out: Dict[str, str] = {}
    for fam, v in structure_reject.items():
        if _is_archived(v):
            out[fam] = "墓碑（已宣告淡出告警视野；生成侧未停止）"
        elif any(b in fam for b in banned_set):
            out[fam] = "已熔断/已禁用"
        else:
            n, last_cyc, has_lc = _stagnation_entry_parts(v)
            if not has_lc:
                out[fam] = "无 last_cyc（无法证明活跃，僵尸回声）"
            elif current_cycle > 0 and (current_cycle - last_cyc > rolling_window):
                out[fam] = "陈旧（距今 %d 轮 > 窗口 %d）" % (current_cycle - last_cyc, rolling_window)
        if len(out) >= limit:
            break
    return out


def mark_stale_families_tombstoned(
    state: Dict[str, Any],
    current_cycle: int = 0,
    stale_cycles: int = 24,
    path: Optional[str] = None,
) -> int:
    """D-063（用户令「实现墓碑标记，停止失败族群继演化」）：把陈旧失败族群**墓碑化**。

    墓碑 = 在台账条目上打 `archived/archived_at_cyc/archived_reason` 标记，
    **绝不删除**（删除会毁掉 D-062 的烧透判据与全部审计链）。

    判定口径（三条任一即墓碑化，与告警排除口径**同源**以免两套标准打架）：
      ① 距今 > stale_cycles 且 count ≥ 3（陈旧且曾被反复拒）
      ② 无有效 `last_cyc` 且 count ≥ 3（无法证明活跃的僵尸条目，生产 58 条）
    已是墓碑的条目幂等跳过。返回本次新增墓碑数。

    ⚠️ **口径更正（D-092）**：本函数 docstring 上面那句用户原话「停止失败族群继演化」
    **并未被实现**。实际效果只有 `archived/archived_at_cyc/archived_reason` 三个标记，
    而这三个标记的**全仓消费方无一在生成侧**——只在告警、报告、LLM 提示词里。
    **本函数不停止任何演化**，只把族群移出告警视野（该结论不变）。
    ⚠️ **D-096 更正**：原文引的「机械生成侧停止 = `population.py:701`」是**错引**——该行位于
    `purge_unhealthy_entries`（`population.py:676`）内，而该函数在 `agent/` 内**零调用点**；活的机械生成侧门见 `nodes/strategy.py:154 _normalize`。
    `archived_reason` 是**只写字段**（全仓零读取），改文案不产生任何行为影响。
    """
    if not isinstance(state, dict):
        return 0
    sr = state.get("structure_reject")
    if not isinstance(sr, dict):
        return 0
    cyc = int(current_cycle or state.get("cycle") or 0)
    marked = 0
    for fam, v in list(sr.items()):
        if _is_archived(v):
            continue
        n, last_cyc, has_lc = _stagnation_entry_parts(v)
        if n < 3:
            continue
        if has_lc:
            if cyc <= 0 or (cyc - last_cyc) <= stale_cycles:
                continue
            reason = "陈旧失败族群：最后被拒于 cycle %d，距今 %d 轮（> %d），已封存（仅移出告警视野，生成侧未停止）" % (
                last_cyc, max(0, cyc - last_cyc), stale_cycles)
        else:
            reason = "失败族群无 last_cyc（无法证明仍活跃），已封存（仅移出告警视野，生成侧未停止）"
        if isinstance(v, dict):
            newv = dict(v)
        else:
            newv = {"count": n}
        newv["archived"] = True
        newv["archived_at_cyc"] = cyc
        newv["archived_reason"] = reason
        sr[fam] = newv
        marked += 1
    if marked and path:
        try:
            from state import write_json_atomic
            write_json_atomic(path, state)
        except Exception:  # noqa: BLE001
            pass
    return marked


def format_stagnation_banner(
    structure_reject: Dict[str, Any],
    current_cycle: int = 0,
    rolling_window: int = 24,
    banned_set: Optional[Set[str]] = None,
    limit: int = 3,
) -> str:
    """格式化活跃结构停滞⚠️警报横幅。若无活跃停滞结构则返回空字符串。"""
    active = filter_active_stagnation(
        structure_reject,
        current_cycle=current_cycle,
        rolling_window=rolling_window,
        banned_set=banned_set,
    )[:limit]
    if not active:
        return ""
    stuck_str = "、".join(f"{fam}x{n}" for fam, n in active)
    return f"; 结构停滞⚠️{stuck_str}(同结构连续被拒，必须换新因子或新组合，别再微调参数！)"


# 导入即跑一次启动期自检（生产 + 误设开关 = 真实外发一条；其余情况静默空转）。
# 放在模块末尾：函数与常量都已定义完；导入完成即代表「进程启动期」。
try:
    SELFTEST_AT_IMPORT = audit_silent_test_mode()
except Exception:  # noqa: BLE001 —— 自检坏不得拖垮 notify 的其余功能
    SELFTEST_AT_IMPORT = {"fired": False, "reason": "selfcheck_crashed", "delivered": None}
    log.exception("启动期告警静音自检异常（不影响本模块其余功能）")


if __name__ == "__main__":
    msg = sys.argv[1] if len(sys.argv) > 1 else "notify.py 自检"
    ok = send(msg)
    print("sent" if ok else "FAILED")
    sys.exit(0 if ok else 1)
