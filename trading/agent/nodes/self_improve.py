"""系统级自进化节点：agent 审视自己并修改自身代码。

执行引擎（C-1，2026-09-13）：走 `llm.chat_json` 的**受限 JSON 工具环**（ls/read/edit），
不再经已废弃的 ocexec/opencode 通道。

安全护栏（硬性，四道 + 审计）：
1. 快照：改动前备份 agent/*.py + nodes/*.py
2. 禁区校验：opencode 反代理三件套(ocexec/ocserver/llm.py)改动即回滚
3. 语法检查：py_compile 全量通过才保留，失败回滚 + 告警
4. 验收（S1 作用域 + S2 工程指标，2026-10-31）：只准改工程面白名单内的文件，
   且改后必须通过「数据管道缺口 / 相关测试通过数 / 报告台账可写」三组客观指标，
   任一退化即回滚（详见本文件 S1/S2 段注释与 docstring）。
5. 审计：记录改了什么、为什么（diff 摘要 + agent 自述 + 工程指标快照）

改动在下次进程重启(≤2h 主动回收)后生效，不在运行中热加载。
"""
import ast
import fnmatch
import hashlib
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pathlib import Path

from config import CRYPTO_TFS, D_EVOLUTION, FORBIDDEN_FILES
import notify
import ceo_controls
from state import read_json, slugify, write_json_atomic

log = logging.getLogger("self_improve")

AGENT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOTFIX_FILE = D_EVOLUTION / "audit_hotfixes.json"
# D-130h：learn 产出的因子卡片实现队列。实测 2,267 张卡片只有 12 个被实现成因子、
# spec 里引用 0 次 ⇒ 卡片写完没人消费。这里让 self_improve 的写码工具环认领，
# 实现成功后回写 status=implemented（下一次 run 开头结算）。
IMPLEMENT_QUEUE = D_EVOLUTION / "implement_queue.json"
_IMPORT_D_EVOLUTION = D_EVOLUTION
_IMPORT_IMPLEMENT_QUEUE = IMPLEMENT_QUEUE


def _implement_queue_path() -> Path:
    if IMPLEMENT_QUEUE != _IMPORT_IMPLEMENT_QUEUE:
        return Path(IMPLEMENT_QUEUE)
    if D_EVOLUTION != _IMPORT_D_EVOLUTION:
        return Path(D_EVOLUTION) / "implement_queue.json"
    return Path(IMPLEMENT_QUEUE)


def _pending_cards(limit: int = 3):
    try:  # D134 T8 on 模式：改为从工单账本 claim/start（回退 shadow/0 即恢复旧队列）
        import tickets_adapters as _ta
        if _ta.on_enabled():
            return _ta.consume_factor(limit=limit, worker="self_improve")
    except Exception:  # noqa: BLE001
        pass
    q = read_json(_implement_queue_path(), [])
    if not isinstance(q, list):
        return []
    return [c for c in q if isinstance(c, dict) and c.get("status") == "pending"][:limit]


def prune_stale_implement_queue(current_cycle, max_age_cycles: int = 500) -> int:
    """把超过 max_age_cycles 轮仍 pending 的积压因子工单归档为 archived_stale。"""
    qpath = _implement_queue_path()
    q = read_json(qpath, [])
    if not isinstance(q, list) or not q:
        return 0
    try:
        cur = int(current_cycle or 0)
    except (TypeError, ValueError):
        return 0
    age_lim = int(max_age_cycles)
    pruned = 0
    for entry in q:
        if not isinstance(entry, dict) or entry.get("status") != "pending":
            continue
        try:
            src_cyc = int(entry.get("source_cycle") or 0)
        except (TypeError, ValueError):
            src_cyc = 0
        if (cur - src_cyc) > age_lim:
            entry["status"] = "archived_stale"
            entry["archived_cycle"] = cur
            pruned += 1
    if pruned > 0:
        write_json_atomic(qpath, q)
        log.info("归档过期因子实现工单: %d 条 (cycle=%d, max_age=%d)", pruned, cur, age_lim)
    return pruned


def cards_block(cards) -> str:
    """把待实现卡片渲染成任务块（空队列返回空串，不污染 prompt）。"""
    if not cards:
        return ""
    lines = []
    for c in cards:
        params = json.dumps(c.get("params") or [], ensure_ascii=False)[:140]
        lines.append("- %s | family=%s | formula=%s | params=%s"
                     % (c.get("name"), c.get("family", ""),
                        (c.get("formula") or "")[:160], params))
    return ("【因子实现工单（最高优先级之一）】\n"
            "从下列卡片中挑 1 张，实现为**一个**新文件 agent/signals_custom/<name>.py：\n"
            "文件内只定义 `def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):`，"
            "返回与 closes 等长的列表（元素 -1/0/1），参数从 p 读取（缺省值见卡片 params）。\n"
            "不要改动任何其它文件；**不要**改门禁/阈值。\n"
            + "\n".join(lines) + "\n\n")


def hypotheses_block(hyps) -> str:
    """把待验证研究假设渲染成任务块（支持 8 参 aux=None 现代信号签名）。"""
    if not hyps:
        return ""
    lines = []
    for h in hyps:
        if not isinstance(h, dict):
            continue
        hid = str(h.get("id") or "")
        topic = str(h.get("topic") or "")[:80]
        hyp = str(h.get("hypothesis") or "")[:160]
        data_n = ",".join(str(x) for x in (h.get("data_needed") or [])[:5])
        tfs = ",".join(str(x) for x in (h.get("target_tfs") or [])[:4])
        ehint = str(h.get("exit_hint") or "")[:80]
        refs = ",".join(str(x) for x in (h.get("paper_refs") or [])[:3])
        extra = []
        if data_n:
            extra.append(f"data={data_n}")
        if tfs:
            extra.append(f"tfs={tfs}")
        if ehint:
            extra.append(f"exit={ehint}")
        if refs:
            extra.append(f"refs={refs}")
        meta = (" | " + " | ".join(extra)) if extra else ""
        lines.append(f"- [{hid}] {topic}: {hyp}{meta}")
    if not lines:
        return ""
    return (
        "【研究假设注册表（优先将高价值假设实现为可验证信号）】\n"
        "可将其中 1 条假设实现为新文件 `agent/signals_custom/<name>.py`：\n"
        "可使用现代 8 参签名 `def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p, aux=None):`"
        "（当 `aux` 为 dict 时安全读取 `aux.get(\"funding\")`、`aux.get(\"utc_hour\")`、`aux.get(\"btc_ret\")`；缺省时安全降级），"
        "返回与 closes 等长的 -1/0/1 列表。\n"
        + "\n".join(lines)
        + "\n\n"
    )


def _close_hypothesis_signals(cycle) -> list:
    """检查已有编译通过的 signals_custom 信号文件，将对应假设推进为 testing。"""
    marked = []
    try:
        import hypothesis_registry as _hr
        reg = _hr.load_registry()
        sig_dir = os.path.join(AGENT_DIR, "signals_custom")
        if not reg or not os.path.isdir(sig_dir):
            return marked
        for h in reg:
            if not isinstance(h, dict) or h.get("status") not in ("proposed", "implementing"):
                continue
            cands = []
            sig_file = str(h.get("signal_file") or "").strip()
            if sig_file:
                cands.append(Path(sig_file).stem)
            for fac in (h.get("factors") or []):
                fs = str(fac or "").strip().split("@", 1)[0]
                if fs:
                    cands.append(Path(fs).stem)
            hid = str(h.get("id") or "").strip()
            if hid:
                cands.append(hid)
            topic = str(h.get("topic") or "").strip()
            if topic:
                cands.append(slugify(topic))
                snake = re.sub(r"[^a-zA-Z0-9_]+", "_", topic).strip("_").lower()
                if snake:
                    cands.append(snake)
            seen = set()
            for cand in cands:
                if not cand or cand in seen:
                    continue
                seen.add(cand)
                fname = cand if cand.endswith(".py") else f"{cand}.py"
                fpath = os.path.join(sig_dir, fname)
                if not os.path.isfile(fpath):
                    continue
                try:
                    with open(fpath, encoding="utf-8") as fh:
                        src = fh.read()
                    if "def signal(" not in src:
                        continue
                    compile(src, fpath, "exec")
                except (OSError, SyntaxError):
                    continue
                _hr.mark_testing(hid, signal_file=fname, cycle=int(cycle or 0))
                marked.append(hid)
                break
    except Exception as _he:  # noqa: BLE001
        log.warning("假设注册表信号结算异常: %s", _he)
    return marked


def close_implemented_cards(cycle):
    """把"文件已存在且可编译"的待办卡标记为已实现（在 run 开头结算上一轮成果）。"""
    _close_hypothesis_signals(cycle)
    try:  # D134 T8 on 模式：running factor 工单 → 文件可编译即 report(done)
        import tickets_adapters as _ta
        if _ta.on_enabled():
            done = []
            for tk in _ta.running_factor_tickets():
                name = str((tk.get("payload") or {}).get("name") or "").strip()
                if not name:
                    continue
                path = os.path.join(AGENT_DIR, "signals_custom", name + ".py")
                if not os.path.exists(path):
                    continue
                try:
                    with open(path, encoding="utf-8") as fh:
                        src = fh.read()
                    if "def signal(" not in src:
                        continue
                    compile(src, path, "exec")
                except (OSError, SyntaxError):
                    continue
                _ta.report_factor_done(tk["id"], cycle)
                done.append(name)
            if done:
                log.info("因子实现工单(on)结算: %s", ",".join(done))
            return done
    except Exception:  # noqa: BLE001 —— on 模式失败回落旧队列
        pass
    qpath = _implement_queue_path()
    q = read_json(qpath, [])
    if not isinstance(q, list):
        return []
    done = []
    for c in q:
        if not isinstance(c, dict) or c.get("status") != "pending":
            continue
        name = str(c.get("name") or "").strip()
        if not name:
            continue
        path = os.path.join(AGENT_DIR, "signals_custom", name + ".py")
        if not os.path.exists(path):
            continue
        try:
            with open(path, encoding="utf-8") as fh:
                src = fh.read()
            if "def signal(" not in src:
                continue
            compile(src, path, "exec")
        except (OSError, SyntaxError):
            continue
        c["status"] = "implemented"
        c["implemented_cycle"] = cycle
        done.append(name)
    if done:
        write_json_atomic(qpath, q)
        log.info("因子实现工单结算: %s", ",".join(done))
    return done
# D-060（2026-09-23 用户令「改码层有个glm5.3flash，一天内只允许调用一次」）：
# 改码层 LLM 执行器一个日历日只准调用一次；当日发现的问题仍完整记录（hotfix pending
# 中心语义），交 CEO 层裁定是否自愈；获准后经 ceo_orders 派发本层执行。
_DAY_FILE = D_EVOLUTION / "self_improve_day.json"
_DAILY_MAX_CALLS = 1   # 一日一次；调档须 CEO 级裁定并改本常量

# ============================================================================
# C-1 修复（2026-09-13）：自进化执行器改走 llm.py（CommandCode 通道）
# ----------------------------------------------------------------------------
# 旧实现经 `ocexec.agent()`（opencode CLI）。但系统已整体迁出 opencode
# （config.py: OC_MODEL_POOL=[]、oc_enabled=False），且 opencode auth.json 已损坏，
# 导致 self_improve 连续 ~300 轮 100% 失败（最后成功 cycle≈1164），
# 并因 t3_heal 假成功（A-1）而被静音。
# 现改为：用 `llm.chat_json` 驱动的**受限 JSON 工具环**（ls/read/edit/finish），
# 只读非禁区文件、只做精确串替换；落盘后仍走原有"禁区哈希校验 + 全量 py_compile
# + 回滚"三重护栏（护栏不变，只换执行引擎）。
# ============================================================================
_MAX_ROUNDS = 8
_MAX_FILE_CHARS = 9000
_MAX_LIST_ENTRIES = 200
# 2026-09-13 事故修复：supervisor 档为**推理模型**（deepseek-v4.1-flash），实测单次
# reasoning 达 4.9k~21k 字，而原值 3000 tokens 会被思维链吃光，导致正文被 length 截断
# → extract_json 报 "no valid JSON in model output"（llm.py 的自动加预算重试**只在
# content 为空时**触发，截断的非空正文不触发）。实测 2 天内该报错 67 次，并在 12:59
# 造成 self_improve 三连失败升级董事会——恰好是 evolve 崩溃最需要自愈的时刻。
_JSON_MAX_TOKENS = 8000


# ============================================================================
# D-149（2026-11-26）：CLI 探测缓存 + API 通道新建信号文件
# ----------------------------------------------------------------------------
# VPS 实测：`which opencode` 不存在，近 7 天 `OC_CLI_FAIL ... spawn failed: [Errno 2]`
# 66 次——llm.chat 在 Ark 失败后会落到 ocexec.rotate_chat（OC_ENABLED=True 的画像），
# 每次都是一次必败的 spawn。另一个结构性缺口：工具环只有 find/replace 的 edit，
# 且 S1 白名单不含 signals_custom/ ⇒ 「按假设写新因子」在协议层就不可能落盘。
# 修法（不改禁区文件）：
#   ① 启动探测一次 ocexec.OC_BIN，结果缓存；不可用 ⇒ 进程内置 llm.OC_ENABLED=False
#      （log.warning 写明 fail_reason），后续调用直接走 API 通道，不再撞 CLI；
#   ② 新增 `write_signal` 工具：严格 JSON `{files:[{path,content}]}`，只允许**新建**
#      signals_custom/<snake>.py，过 guard 禁区判定 + signal_sandbox.compile_signal
#      （AST/未来函数拦截）+ 8 参 aux 签名 + 合成数据输出契约；新文件纳入回滚。
# ============================================================================
_CLI_PROBE = None
_SIGNAL_REL_RE = re.compile(r"^signals_custom/([a-z][a-z0-9_]{2,60})\.py$")
_MAX_SIGNAL_FILES = 2
_MAX_SIGNAL_CHARS = 20000
SIGNALS_ROOT = None   # None ⇒ AGENT_DIR/signals_custom（测试可指向临时目录）
_CREATED_FILES = []   # 本轮 write_signal 新建的绝对路径（run() 回滚时删除）


def probe_cli(force=False):
    """探测 opencode CLI 是否可执行（缓存，进程内只探一次）。

    不可用时把 llm.OC_ENABLED 置 False：llm.chat 的 CLI 回落分支直接跳过，
    避免每次 Ark 失败后再白等一次必败 spawn（OC_ROTATE_BUDGET_S=300）。"""
    global _CLI_PROBE
    if _CLI_PROBE is not None and not force:
        return _CLI_PROBE
    binp, why = "", ""
    try:
        import ocexec
        binp = str(getattr(ocexec, "OC_BIN", "") or "")
    except Exception as e:  # noqa: BLE001
        why = f"ocexec 导入失败: {type(e).__name__}: {e}"
    ok = bool(binp) and os.path.isfile(binp) and os.access(binp, os.X_OK)
    if not ok and not why:
        why = f"opencode CLI 不存在或不可执行: {binp or '(OC_BIN 为空)'}"
    _CLI_PROBE = {"ok": ok, "bin": binp, "fail_reason": "" if ok else why}
    if not ok:
        try:
            import llm
            if getattr(llm, "OC_ENABLED", False):
                llm.OC_ENABLED = False
            log.warning("self_improve 降级：CLI 通道不可用，改走 llm API 通道 "
                        "(fail_reason=%s；已置 llm.OC_ENABLED=False，本进程不再尝试 CLI)", why)
        except Exception as e:  # noqa: BLE001
            log.warning("self_improve 降级：CLI 不可用(fail_reason=%s)，但关闭 llm.OC_ENABLED 失败: %s",
                        why, e)
    return _CLI_PROBE


def _signals_root():
    return SIGNALS_ROOT or os.path.join(AGENT_DIR, "signals_custom")


def _validate_signal_code(code):
    """沙箱校验：AST/未来函数（compile_signal）+ 8 参 aux 签名 + 输出契约。"""
    import inspect
    import signal_sandbox as _sb
    try:
        fn = _sb.compile_signal(code)
    except ValueError as e:
        return False, f"沙箱拒绝: {e}"
    try:
        params = list(inspect.signature(fn).parameters.values())
    except (TypeError, ValueError) as e:
        return False, f"签名不可解析: {e}"
    if len(params) != 8 or params[7].name != "aux" or params[7].default is not None:
        return False, "签名必须为 8 参 signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p,aux=None)"
    n = 400
    closes = [100.0 + ((i * 37) % 23) * 0.3 + i * 0.01 for i in range(n)]
    highs = [c * 1.002 for c in closes]
    lows = [c * 0.998 for c in closes]
    vols = [1000.0 + (i * 13) % 97 for i in range(n)]
    td = [((i * 7) % 11 - 5) * 10.0 for i in range(n)]
    cvd = [((i * 5) % 9 - 4) / 4.0 for i in range(n)]
    for aux in (None, {}):
        try:
            out = fn(closes, highs, lows, vols, td, cvd, {}, aux)
        except Exception as e:  # noqa: BLE001
            return False, f"合成数据运行失败(aux={aux!r}): {type(e).__name__}: {e}"
        if not isinstance(out, (list, tuple)) or len(out) != n or \
                any(v not in (-1, 0, 1) for v in out):
            return False, "输出契约不符：须返回与 closes 等长、元素 ∈ {-1,0,1} 的列表"
    return True, ""


def _apply_signal_files(files):
    """write_signal 工具：只允许**新建** signals_custom/<snake>.py。返回 (applied, errs)。"""
    applied, errs = [], []
    if not isinstance(files, list) or not files:
        return applied, ["files 必须是非空数组 [{path,content}]"]
    if len(files) > _MAX_SIGNAL_FILES:
        return applied, [f"一次最多新建 {_MAX_SIGNAL_FILES} 个信号文件"]
    for item in files:
        if not isinstance(item, dict):
            errs.append("files 元素必须是 {path,content}")
            continue
        raw = str(item.get("path") or "").strip().replace("\\", "/")
        content = item.get("content")
        rel = raw[len("agent/"):] if raw.startswith("agent/") else raw
        m = _SIGNAL_REL_RE.match(rel)
        if not m or ".." in rel:
            log.warning("write_signal 拒绝越权路径: %r", raw)
            errs.append(f"{raw}: 只允许新建 signals_custom/<snake_name>.py")
            continue
        try:
            import guard
            if guard.is_forbidden(rel):
                errs.append(f"{raw}: 禁区")
                continue
        except Exception as e:  # noqa: BLE001 —— 守卫不可用 ⇒ fail-closed
            errs.append(f"{raw}: 守卫不可用({type(e).__name__})，拒绝")
            continue
        if not isinstance(content, str) or not content.strip() or len(content) > _MAX_SIGNAL_CHARS:
            errs.append(f"{raw}: content 缺失或超长")
            continue
        root = _signals_root()
        fp = os.path.join(root, m.group(1) + ".py")
        if os.path.exists(fp):
            errs.append(f"{raw}: 文件已存在，write_signal 只新建不覆盖")
            continue
        ok, why = _validate_signal_code(content)
        if not ok:
            errs.append(f"{raw}: {why}")
            continue
        try:
            os.makedirs(root, exist_ok=True)
            with open(fp, "x", encoding="utf-8", newline="\n") as f:
                f.write(content)
        except OSError as ex:
            errs.append(f"{raw}: 写入失败 {ex}")
            continue
        _CREATED_FILES.append(fp)
        applied.append(rel)
    return applied, errs


def _remove_created(paths):
    failed = []
    for fp in paths:
        try:
            if os.path.exists(fp):
                os.remove(fp)
        except OSError as e:
            failed.append(f"{fp}: {e}")
    return failed


# ============================================================================
# S1（2026-10-31）作用域白名单：自进化只准改「客观可测的工程面」
# ----------------------------------------------------------------------------
# 立项依据（实测，不是推断）：
#  · 14 天（2026-10-17→10-31）200 条台账：194 noop，**仅 3 次真实改动**
#    （stats.py×2、universe_regen.py×1）——预算几乎全烧在"能不能改"上，
#    而没有任何一道闸回答"改完系统有没有变好"；
#  · 38,676 条回测试次净 Sharpe **−1.17**、买入持有 **+0.61**、跑赢 BH **9.0%**
#    ⇒ **alpha 方向的评估信号是零/负**：拿它当自进化目标等于把噪声当奖赏，
#    改完之后**无法区分改好还是改坏**（这正是本次收缩作用域的直接原因）。
# 故作用域收缩为「改完能被客观工程指标验收」的文件；**其余一律拒绝**（默认拒绝，
# 不是默认允许再列黑名单——"能改什么"必须一眼可审计）。
# 拒绝**不许静默**：log.warning + 回灌给模型的错误串 + 诉求落
# `evolution/zone_proposals.json`（与禁区提案同一通道：诉求不消失，等人裁定）。
# ⚠️ 白名单**无权放宽 20 禁区**：单一真源仍是 `config.FORBIDDEN_FILES`（守卫先判）。
#    报告类主文件（daily_report.py / deliver.py）恰在禁区内 ⇒ 不在下表。
# ============================================================================
SELF_IMPROVE_SCOPE_ALLOWED = (
    "data.py",            # 行情取数/缓存（数据管道）
    "prefetch.py",        # 数据预取/增量刷新（数据管道）
    "universe_regen.py",  # 宇宙排程重生成 + 到期自检（数据管道，闸门 7）
    "stats.py",           # 观测口径单一真源（工程指标，铁律 10）
    "notify.py",          # 告警/通知投递（I/O 管道）
    "archive.py",         # 研究产物归档落盘（报告侧管道，模块内不含 LLM 判断）
)

# alpha 生成/评估路径：**哪怕不在 20 禁区里也禁**。
# 理由：这些文件的改动只能靠回测/Sharpe/DSR 类信号验收，而实测那条链净 Sharpe
# 是 −1.17（见上）⇒ **评估器不可信时禁止自改**（改了无法证明改好还是改坏）。
SELF_IMPROVE_SCOPE_ALPHA = (
    "nodes/strategy.py",    # 策略/候选生成
    "nodes/challenge.py",   # 挑战/变异
    "nodes/optimize.py",    # 参数搜索
    "nodes/backtest.py",    # 回测执行
    "factor_combo.py",      # 因子组合
    "factor_eval.py",       # 因子评估
    "factors.py",           # 因子库
    "regime_eval.py",       # 状态/regime 评估
    "independent_eval.py",  # 独立评估（目标树中暂缺，预置禁令防"补上文件即放行"）
    "combo_structure.py",   # 组合结构分析（因子面）
    "signal_sandbox.py",    # 信号沙箱（信号面）
    "template_breaker.py",  # 模板生成/破壁（假设面）
)
# `factor_*.py` 按**模式**禁：新增因子文件不必改本清单，也不会被"忘了加一条"绕过。
SELF_IMPROVE_SCOPE_ALPHA_GLOBS = ("factor_*.py",)

_SCOPE_ALLOWED_CANON = frozenset(x.lower() for x in SELF_IMPROVE_SCOPE_ALLOWED)
_SCOPE_ALPHA_CANON = frozenset(x.lower() for x in SELF_IMPROVE_SCOPE_ALPHA)


def self_improve_scope_check(rel):
    """S1：自进化作用域判定。返回 `(allowed: bool, reason: str)`。

    **纯函数**（不碰文件系统、不 import 守卫）⇒ 可被单测直接钉死，且
    `_apply_edits`（写前）与 `run()`（写后复验）共用同一份判据（不得有两份副本）。
    判定顺序：① 路径形态（空/绝对/穿越/非 .py）② alpha 硬禁 ③ 白名单（默认拒绝）。
    """
    raw = rel.strip() if isinstance(rel, str) else ""
    if not raw:
        return False, "路径为空或非字符串: %r" % (rel,)
    s = raw.replace("\\", "/")
    if s.startswith("/") or re.match(r"^[A-Za-z]:", s):
        return False, "拒绝绝对路径（只接受相对 agent/ 的路径）: %s" % raw
    parts = [p for p in s.split("/") if p not in ("", ".")]
    if not parts:
        return False, "路径为空: %r" % (rel,)
    if any(p == ".." for p in parts):
        # 归一化会把 `nodes/../stats.py` 变成 `stats.py` —— 那等于**让穿越写法成功**。
        # 收缩作用域的目的是"能改什么一眼可审计"，故一律拒，不做归一化放行。
        return False, "拒绝路径穿越（含 ..）: %s" % raw
    if not parts[-1].lower().endswith(".py"):
        return False, "只允许改 .py 文件: %s" % raw
    key = "/".join(parts).lower()
    base = parts[-1].lower()
    if key in _SCOPE_ALPHA_CANON or any(
            fnmatch.fnmatch(base, g) for g in SELF_IMPROVE_SCOPE_ALPHA_GLOBS):
        return False, ("alpha 生成/评估路径（%s）：评估器不可信时禁止自改"
                       "——实测净 Sharpe −1.17、跑赢买入持有 9.0%%，改完无法验收"
                       % key)
    if key not in _SCOPE_ALLOWED_CANON:
        return False, ("不在工程面白名单（只允许：%s）"
                       % ", ".join(SELF_IMPROVE_SCOPE_ALLOWED))
    return True, ""


def _forbidden_abs(f):
    """该**绝对路径**是否命中 20 禁区（归一化失败时保守返回 False，交给作用域判）。

    D-064：禁区文件可能被 operator **授权内**改动，那种改动不归因自愈、不该被
    S1/S2 回滚（回滚 = 误伤合法改动的第二类缺陷）。
    """
    try:
        import guard
        return bool(guard.is_forbidden(guard.rel_of(f)))
    except Exception:  # noqa: BLE001 —— 判不出来就交给作用域判，别在这里挡路
        log.exception("S1 作用域复验：路径归一失败，无法判定是否禁区: %s", f)
        return False


def self_improve_scope_violations(changed_abs):
    """S1 写后复验：本轮**真实变动**的文件里是否有白名单外文件。

    写前闸在 `_apply_edits`（执行器自己的路径）；本函数对**磁盘上真的变了**的文件
    再判一次，防御任何绕过 `_apply_edits` 的写路径，命中即走同一套回滚。
    禁区文件不在此判（它们由硬校验1 —— 含 D-064 的 operator 授权语义 —— 负责）。
    """
    out = []
    for f in changed_abs or []:
        if _forbidden_abs(f):
            continue
        try:
            import guard
            rel = guard.rel_of(f)
        except Exception:  # noqa: BLE001 —— 归一路径失败也必须能判（退化为 basename）
            log.exception("S1 作用域复验：路径归一失败，退化按 basename 判定: %s", f)
            rel = os.path.basename(str(f))
        ok, why = self_improve_scope_check(rel)
        if not ok:
            out.append("%s(%s)" % (rel, why))
    return out


# ============================================================================
# S2（2026-10-31）第四道闸：改完后的「工程指标」验收（客观可测）
# ----------------------------------------------------------------------------
# 前三道（禁区哈希 / py_compile / 回滚）只能证明"没改坏语法、没碰禁区"，
# **证不出"改完系统有没有变好"**——这正是 194 noop 却没人说得清那 3 次真实改动
# 是否值得的原因。第四道只测三类**客观可测**的量，任一不过 ⇒ 走同一套回滚路径：
#   ① 数据管道完整度（现有产物的缺口/缺失率）—— 不退化
#   ② 相关测试通过数（tests/ 子集，子进程跑，真加载改后的代码）—— 不减少
#   ③ 报告/台账可写（一次 dry-run 落盘 + 回读）—— 成功
# ⚠️ 刻意**不接**任何回测/Sharpe/DSR 类指标：实测 38,676 条试次净 Sharpe −1.17、
#    跑赢买入持有 9.0%，alpha 方向的评估信号是零/负 —— 拿它当自进化目标等于把
#    噪声当奖赏。这是本任务的立项理由，不是疏漏。
# 方向：**fail-closed**（探针自身失败/超时 = 无法证明未退化 ⇒ 回滚）。
#    理由：本闸门的返回值决定"一份代码改动留不留生产"，放过 = 伪造一个通过。
#    代价（须认）：探针依赖坏时研究吞吐归零；基线探针在**消耗日闸之前**跑，
#    故探测失败不烧当日那次 LLM 预算。
# ============================================================================
_ENG_TIMEOUT_SEC = 240
# 相关测试子集：写码边界 / 观测口径 / 本节点自身 / 宇宙自检（全部 hermetic，实测 ~3s）
_ENG_TEST_MODULES = (
    "test_write_guard",
    "test_stats_contract",
    "test_selfimprove_robustness",
    "test_universe_regen",
)
# 数据管道「现有产物」的族目录（显式，不用自动发现——多一份隐式口径就是多一处漂移）
_DATA_FAMILIES = ("crypto_perp", "flow_long", "universe_1d")
_UNIVERSE_DAYS_TOLERANCE = 0.5   # 排程余量允许的抖动（秒级测量不可能动到天）

_RAN_RE = re.compile(r"^Ran (\d+) tests? in ", re.M)
_FAILED_RE = re.compile(r"^FAILED \((.*)\)\s*$", re.M)


def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def data_pipeline_metric(root=None):
    """① 数据管道完整度：按**现有产物自身的坐标轴**算缺口/缺失率。

    口径：族目录（data/<family>）下一级分组目录（tf / kind）× 符号轴（族内符号并集），
    任一格缺文件或 0 字节即记缺口。**期望源只用产物自身**——不引入第二份"应该有什么"
    的配置（那会制造 D-071 式两套口径）。指标只用于**改前/改后同刻对比**，
    "按设计本来就没有"的格子在两次测量里相同，不产生假红。
    """
    root = root or os.path.join(os.path.dirname(AGENT_DIR), "data")
    if not os.path.isdir(root):
        return {"ok": False, "why": "data 根目录不存在: %s" % root}
    fams, missing_examples = {}, []
    total_missing = total_present = total_expected = 0
    for fam in _DATA_FAMILIES:
        d = os.path.join(root, fam)
        if not os.path.isdir(d):
            fams[fam] = {"present": 0, "expected": 0, "missing": 0,
                         "why": "族目录不存在"}
            continue
        try:
            groups = sorted(g for g in os.listdir(d)
                            if os.path.isdir(os.path.join(d, g)))
        except OSError as e:
            return {"ok": False, "why": "%s 列目录失败: %s" % (fam, e)}
        syms, files = set(), {}
        for g in groups:
            gp = os.path.join(d, g)
            try:
                names = os.listdir(gp)
            except OSError as e:
                return {"ok": False, "why": "%s/%s 列目录失败: %s" % (fam, g, e)}
            for name in names:
                if not name.lower().endswith(".csv"):
                    continue
                syms.add(name[:-4])
                files[(g, name[:-4])] = os.path.join(gp, name)
        present = 0
        for (g, s), p in files.items():
            try:
                if os.path.getsize(p) > 0:
                    present += 1
                elif len(missing_examples) < 10:
                    missing_examples.append("%s/%s/%s(0字节)" % (fam, g, s))
            except OSError:
                if len(missing_examples) < 10:
                    missing_examples.append("%s/%s/%s(读不到)" % (fam, g, s))
        expected = len(groups) * len(syms)
        miss = max(0, expected - present)
        for g in groups:
            for s in sorted(syms):
                if (g, s) not in files and len(missing_examples) < 10:
                    missing_examples.append("%s/%s/%s" % (fam, g, s))
        fams[fam] = {"present": present, "expected": expected, "missing": miss,
                     "groups": len(groups), "symbols": len(syms)}
        total_missing += miss
        total_present += present
        total_expected += expected
    return {"ok": True, "root": root, "families": fams,
            "present": total_present, "expected": total_expected,
            "missing": total_missing,
            "missing_examples": missing_examples[:10]}


def universe_metric():
    """①b 宇宙排程自检（闸门 7 的只读面）：末桶距今天数。读不到 ⇒ ok=False。

    只有**改前可用、改后不可用**或**余量下降**才算退化：排程过期在本项目里是
    真实故障（D-121 物理停机 5 小时），但它与"这一轮改了什么"无关，不该据此
    回滚（否则一次既有故障会让所有改动永久无法落地）。
    """
    try:
        import universe_regen
        end = universe_regen.coverage_end()
        days = (end.timestamp() - time.time()) / 86400.0
        return {"ok": True, "coverage_end": end.isoformat(),
                "days_left": round(days, 3)}
    except Exception as e:  # noqa: BLE001 —— 读不到是**读数**，不是崩溃
        return {"ok": False, "why": "%s: %s" % (type(e).__name__, e)}


def _parse_unittest_summary(text):
    """从 unittest 输出解析 `(ran, failures, errors)`；解析不出 ⇒ `(None, None, None)`。"""
    m = _RAN_RE.search(text or "")
    if not m:
        return None, None, None
    ran = int(m.group(1))
    failures = errors = 0
    f = _FAILED_RE.search(text or "")
    if f:
        for part in f.group(1).split(","):
            k, _, v = part.strip().partition("=")
            digits = re.search(r"\d+", v)
            n = int(digits.group()) if digits else 0
            if k.strip() == "failures":
                failures = n
            elif k.strip() == "errors":
                errors = n
    return ran, failures, errors


def tests_metric(modules=None, timeout=None):
    """② 相关测试通过数：在**子进程**里跑 tests/ 子集（真加载改后的代码）。

    子进程是必须的：本进程内的模块早已 import，测不出"新代码行为"。
    """
    mods = tuple(modules or _ENG_TEST_MODULES)
    timeout = int(timeout or _ENG_TIMEOUT_SEC)
    root = os.path.dirname(AGENT_DIR)
    cwd = os.path.join(root, "tests")
    try:
        proc = subprocess.run([sys.executable, "-m", "unittest", *mods],
                              cwd=cwd, capture_output=True, text=True,
                              timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"ok": False, "why": "测试子集超时 %ss" % timeout, "modules": list(mods)}
    except OSError as e:
        return {"ok": False, "why": "无法启动测试子进程: %s" % e, "modules": list(mods)}
    out = (proc.stdout or "") + "\n" + (proc.stderr or "")
    ran, failures, errors = _parse_unittest_summary(out)
    tail = [ln for ln in out.strip().splitlines() if ln.strip()][-5:]
    if ran is None:
        return {"ok": False, "why": "测试子集输出无法解析（returncode=%s）" % proc.returncode,
                "modules": list(mods), "returncode": proc.returncode, "tail": tail}
    return {"ok": proc.returncode == 0, "modules": list(mods), "ran": ran,
            "passed": ran - failures - errors, "failures": failures,
            "errors": errors, "returncode": proc.returncode, "tail": tail}


def writable_metric():
    """③ 报告/台账可写：一次 dry-run 落盘 + 回读（JSON 原子写 + 文本追加）。

    **必须写临时目录**：本探针每轮都跑，绝不能往 C 类运行区写探针数据
    （闸门 15 零写：`tests/test_zz_zero_write_check` 会当场打红）。
    """
    d = tempfile.mkdtemp(prefix="si_writable_")
    try:
        jp = os.path.join(d, "ledger.json")
        write_json_atomic(jp, {"probe": "self_improve", "at": time.time(), "n": 1})
        back = read_json(jp, {})
        if not isinstance(back, dict) or back.get("probe") != "self_improve":
            return {"ok": False, "why": "JSON 台账 dry-run 回读不一致"}
        tp = os.path.join(d, "report.log")
        with open(tp, "a", encoding="utf-8") as f:
            f.write("self_improve writable probe\n")
        with open(tp, encoding="utf-8") as f:
            if "writable probe" not in f.read():
                return {"ok": False, "why": "文本报告 dry-run 回读失败"}
        return {"ok": True, "bytes_json": os.path.getsize(jp),
                "bytes_log": os.path.getsize(tp)}
    except Exception as e:  # noqa: BLE001 —— 写盘失败是**读数**（ok=False），不是崩溃
        return {"ok": False, "why": "%s: %s" % (type(e).__name__, e)}
    finally:
        shutil.rmtree(d, ignore_errors=True)


def engineering_probe(data_probe=None, tests_probe=None,
                      writable_probe=None, universe_probe=None):
    """S2 测量面：一次取齐三组（+ 宇宙排程只读自检）工程指标快照。

    参数可注入（单测按需替换某一组，其余走真实现）。**本函数不改任何受管文件。**
    `probe_ok` 语义 = "读数可信"，而**不是**"指标合格"：测试子集红了几条仍是
    可信读数（改前/改后比通过数即可）。
    """
    probes = (
        ("data", data_probe or data_pipeline_metric),
        ("universe", universe_probe or universe_metric),
        ("tests", tests_probe or tests_metric),
        ("writable", writable_probe or writable_metric),
    )
    m = {"measured_at": time.strftime("%Y-%m-%d %H:%M:%S"),
         "probe_ok": True, "probe_failures": []}
    for key, fn in probes:
        try:
            got = fn()
            m[key] = got if isinstance(got, dict) else {"ok": False,
                                                       "why": "探针返回非字典: %r" % (got,)}
        except Exception as e:  # noqa: BLE001 —— 探针异常 = 读数不可信（fail-closed 由此判定）
            m[key] = {"ok": False, "why": "%s: %s" % (type(e).__name__, e)}
    bad = []
    if m["data"].get("ok") is False:
        bad.append("data")
    if m["tests"].get("ran") is None:
        bad.append("tests")
    if "ok" not in m["writable"]:
        bad.append("writable")
    m["probe_ok"] = not bad
    m["probe_failures"] = bad
    return m


def engineering_regressions(before, after):
    """S2 判定：两份指标快照 → **回滚理由**清单（空清单 = 验收通过）。

    门槛一律是"不退化"（改后 vs 改前同刻对比），不是绝对阈值——
    绝对阈值会随环境漂移，并制造本项目已付费多次的「两套口径」。
    """
    if not isinstance(before, dict) or not isinstance(after, dict):
        return ["工程指标快照缺失（无法证明未退化，fail-closed）"]
    reasons = []
    if before.get("probe_ok") is False:
        reasons.append("改前工程指标探针不可用（基线不可比）: %s"
                       % ",".join(before.get("probe_failures") or ["?"]))
    if after.get("probe_ok") is False:
        reasons.append("改后工程指标探针不可用: %s"
                       % ",".join(after.get("probe_failures") or ["?"]))
    bd, ad = before.get("data") or {}, after.get("data") or {}
    if _num(ad.get("missing")) > _num(bd.get("missing")):
        reasons.append("数据管道缺口增加 %s→%s"
                       % (bd.get("missing"), ad.get("missing")))
    if ad.get("ok") is not False and bd.get("ok") is not False and \
            _num(ad.get("present")) < _num(bd.get("present")):
        reasons.append("数据管道在册产物减少 %s→%s"
                       % (bd.get("present"), ad.get("present")))
    bu, au = before.get("universe") or {}, after.get("universe") or {}
    if bu.get("ok") and not au.get("ok"):
        reasons.append("宇宙排程自检由可用变为不可用: %s" % au.get("why"))
    elif bu.get("ok") and au.get("ok") and \
            _num(au.get("days_left")) < _num(bu.get("days_left")) - _UNIVERSE_DAYS_TOLERANCE:
        reasons.append("宇宙排程余量下降 %s→%s 天"
                       % (bu.get("days_left"), au.get("days_left")))
    bt, at = before.get("tests") or {}, after.get("tests") or {}
    if at.get("ran") is None:
        reasons.append("改后测试子集无有效读数: %s" % at.get("why"))
    elif bt.get("ran") is not None:
        if _num(at.get("passed")) < _num(bt.get("passed")):
            reasons.append("测试通过数减少 %s→%s（ran %s→%s）"
                           % (bt.get("passed"), at.get("passed"),
                              bt.get("ran"), at.get("ran")))
        if _num(at.get("ran")) < _num(bt.get("ran")):
            reasons.append("测试用例数减少 %s→%s" % (bt.get("ran"), at.get("ran")))
    aw = after.get("writable") or {}
    if aw.get("ok") is not True:
        reasons.append("报告/台账 dry-run 落盘失败: %s" % (aw.get("why") or "无读数"))
    return reasons


def _engineering_probe_safe(label):
    """`engineering_probe` 的兜底包装：异常不得杀死本轮（退化为 probe_ok=False）。

    异常本身**必须留痕**（D-110 教训：共用出口吞掉原因 = 修好了行为、看不见原因）。
    """
    try:
        m = engineering_probe()
    except Exception as e:  # noqa: BLE001 —— fail-closed 由 probe_ok=False 表达
        log.exception("S2 工程指标探针[%s]抛出异常", label)
        m = {"measured_at": time.strftime("%Y-%m-%d %H:%M:%S"),
             "probe_ok": False, "probe_failures": ["probe_exception"],
             "why": "%s: %s" % (type(e).__name__, e)}
    log.info("S2 工程指标[%s]: %s", label,
             json.dumps(_eng_digest(m), ensure_ascii=False))
    return m


def _eng_digest(m):
    """工程指标快照 → 一行可落账摘要（审计/日志用；不放全量明细）。"""
    if not isinstance(m, dict):
        return {"probe_ok": False}
    d = m.get("data") or {}
    u = m.get("universe") or {}
    t = m.get("tests") or {}
    w = m.get("writable") or {}
    return {
        "probe_ok": bool(m.get("probe_ok")),
        "probe_failures": list(m.get("probe_failures") or []),
        "data_missing": d.get("missing"),
        "data_present": d.get("present"),
        "universe_days_left": u.get("days_left"),
        "tests_passed": t.get("passed"),
        "tests_ran": t.get("ran"),
        "writable": w.get("ok"),
    }


def _restore_backup(files, bak):
    """把 `files` 逐字节还原为 `bak/` 快照；返回还原失败的清单（空 = 全部还原）。"""
    failed = []
    for f in files:
        b = bak / os.path.basename(f)
        try:
            if b.exists():
                shutil.copy2(b, f)
            else:
                failed.append("%s(无快照)" % os.path.basename(f))
        except OSError as e:
            failed.append("%s(%s)" % (os.path.basename(f), e))
    return failed


def _safe_abs(rel: str):
    """把相对路径解析到 AGENT_DIR 下的绝对路径；越界或指向禁区则返回 None。

    D-064：判据迁到 `guard.assert_selfheal_write_allowed`（单一真源）。
    原实现在本文件自带一份路径归一化 + 禁区比对，是**第二份副本**——守卫一改
    这里就漂移。现只做委托，签名与返回契约（拒绝返回 None）保持不变，
    以免影响 `_tool_read` 等既有调用点。
    """
    if not rel or not isinstance(rel, str):
        return None
    try:
        import guard
        guard.assert_selfheal_write_allowed(rel)
    except Exception:  # noqa: BLE001 —— 拒绝一律返回 None（原契约）
        return None
    return guard.resolve(rel)



def _tool_ls(d: str) -> str:
    base = os.path.normpath(os.path.join(AGENT_DIR, (d or "").strip()))
    root = os.path.normpath(AGENT_DIR)
    if not (base == root or base.startswith(root + os.sep)) or not os.path.isdir(base):
        return f"[ls] 非法或不存在目录: {d}"
    out = []
    for name in sorted(os.listdir(base)):
        fp = os.path.join(base, name)
        if os.path.isfile(fp) and name.endswith(".py"):
            out.append(name)
    return "[ls] " + (", ".join(out[:_MAX_LIST_ENTRIES]) or "(无 .py)")


def _tool_read(rel: str, start=None, end=None) -> str:
    fp = _safe_abs(rel)
    if fp is None or not os.path.isfile(fp):
        return f"[read] 拒绝或不存在（禁区/越界/非 .py）: {rel}"
    try:
        with open(fp, encoding="utf-8") as f:
            lines = f.readlines()
    except OSError as e:
        return f"[read] 读取失败: {e}"
    s = max(0, int(start or 0))
    e = int(end) if end is not None else len(lines)
    chunk = "".join(lines[s:e])
    if len(chunk) > _MAX_FILE_CHARS:
        chunk = chunk[:_MAX_FILE_CHARS] + "\n...[truncated]"
    return f"[read {rel} L{s}-{e}/{len(lines)}]\n{chunk}"


def _apply_edits(edits) -> tuple:
    """对每个 edit 做精确串替换；find 必须恰好命中 1 次，否则整条跳过。"""
    applied, errs = [], []
    for e in (edits or []):
        if not isinstance(e, dict):
            errs.append("非字典 edit")
            continue
        rel = str(e.get("file") or "")
        find = e.get("find")
        repl = e.get("replace")
        if not isinstance(find, str) or not isinstance(repl, str) or not find:
            errs.append(f"{rel}: find/replace 缺失")
            continue
        fp = _safe_abs(rel)
        if fp is None or not os.path.isfile(fp):
            # D-064：区分「路径非法/不存在」与「命中禁区」——后者给自愈层一条
            # 明确出口：把诉求记进 zone_proposals 等待人工裁定，而不是让它
            # 反复撞墙后静默放弃（禁区诉求不该消失，也不该被绕过）。
            try:
                import guard
                if guard.is_forbidden(rel):
                    guard.record_zone_proposal(
                        rel, "自愈提议改动禁区（未落盘，等待人工裁定）：%s"
                             % str(e.get("summary") or e.get("reason") or ""))
                    errs.append(f"{rel}: 禁区改动已登记为待裁定提案，未落盘")
                    continue
            except Exception:  # noqa: BLE001
                pass
            errs.append(f"{rel}: 拒绝或不存在（禁区/越界）")
            continue

        # S1（2026-10-31）：作用域白名单。**必须在读取/写入之前判**——白名单外一律
        # 不落盘。拒绝**不许静默**：warning + 回灌给模型的错误串 + 诉求进
        # zone_proposals（与禁区提案同一通道：自愈层的诉求不消失，等人裁定）。
        in_scope, scope_why = self_improve_scope_check(rel)
        if not in_scope:
            log.warning("S1 作用域拒绝：自进化提议改动白名单外文件 %r（%s）",
                        rel, scope_why)
            try:
                import guard
                guard.record_zone_proposal(
                    rel, "S1：自愈提议改动作用域外文件（未落盘，等待人工裁定）：%s｜%s"
                         % (scope_why, str(e.get("summary") or e.get("reason") or "")))
            except Exception:  # noqa: BLE001 —— 提案通道坏了也必须先拒绝且 warning 已发
                log.exception("S1 作用域拒绝：zone_proposals 落账失败 %r", rel)
            errs.append(f"{rel}: 作用域拒绝（{scope_why}），未落盘")
            continue

        try:
            with open(fp, encoding="utf-8") as f:
                src = f.read()
        except OSError as ex:
            errs.append(f"{rel}: 读取失败 {ex}")
            continue
        cnt = src.count(find)
        if cnt != 1:
            errs.append(f"{rel}: find 命中 {cnt} 次（需恰好 1 次）")
            continue
        try:
            with open(fp, "w", encoding="utf-8") as f:
                f.write(src.replace(find, repl, 1))
        except OSError as ex:
            errs.append(f"{rel}: 写入失败 {ex}")
            continue
        applied.append(rel)
    return applied, errs


def _echo_json(resp, limit):
    """把已解析的响应**序列化成 JSON** 再回灌给模型（2026-09-14 真因修复）。

    原地实现是 `str(resp)[:limit]` —— Python dict 的 repr 用**单引号**，于是执行器把
    `{'tool': 'read', 'file': 'x'}` 作为 assistant 轮次喂回模型，模型**模仿自己前几轮的格式**
    （自我条件化）→ 后续输出全是单引号 dict → `json.loads` 严判直接抛
    "no valid JSON in model output" → 三次连败 → 执行器整轮失败。

    实地诊断（各 8 次真实调用，本机实测）：
      A 臂（现状 str(resp)）  JSON 合规 2/8，序列 JSON→单引号→JSON→单引号×4（漂移形态）
      C 臂（改 json.dumps）   JSON 合规 7/8，残留 1 次为**截断**（另一类独立缺陷）
    ⇒ 严格解析只是近因，真因是**执行器在教模型写单引号**。
    """
    try:
        return json.dumps(resp, ensure_ascii=False)[:limit]
    except Exception:  # noqa: BLE001 —— 序列化失败退化为原样截断，不影响主流程
        return str(resp)[:limit]


def _balanced_spans(text):
    """字符串感知的最外层 {} / [] 片段扫描（与 llm.extract_json 同思路，供容错解析用）。"""
    spans = []
    stack = []
    in_str = False
    esc = False
    for i, c in enumerate(text):
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"' or c == "'":
                in_str = False
            continue
        if c in "\"'":
            in_str = True
        elif c in "{[":
            stack.append((c, i))
        elif c in "}]":
            if not stack:
                continue
            o, s = stack.pop()
            if (o, c) not in (("(", ")"), ("{", "}"), ("[", "]")):
                continue
            if not stack:
                spans.append((s, i + 1))
    return spans


def _tolerant_json(raw):
    """容错解析：严格 JSON 优先；失败则接受 Python 字面量（单引号 dict）。

    立项依据：实测把单引号归一化后**样本 100% 可解析**（真因修掉后残留率已低，
    但一次单引号不该吃掉三次重试预算而拖垮整轮）。只接受 dict/list；
    内容仍要过工具白名单 / `_safe_abs` 路径校验 / **S1 作用域白名单** / 禁区哈希 /
    py_compile / **S2 工程指标验收** / 回滚，故不引入落盘安全回归。
    """
    text = (raw or "").replace("```json", " ").replace("```", " ").strip()
    if not text:
        return None
    try:
        obj = json.loads(text)
        if isinstance(obj, (dict, list)):
            return obj
    except Exception:  # noqa: BLE001
        pass
    try:
        obj = ast.literal_eval(text)
        if isinstance(obj, (dict, list)):
            return obj
    except Exception:  # noqa: BLE001
        pass
    for s, e in _balanced_spans(text):
        frag = text[s:e]
        for cand, loader in ((frag, ast.literal_eval),
                             (re.sub(r"'([^']*)'", r'"\1"', frag), json.loads)):
            try:
                obj = loader(cand)
            except Exception:  # noqa: BLE001
                continue
            if isinstance(obj, (dict, list)):
                return obj
    return None


def _chat_tool_json(messages, max_tokens, temperature, light):
    """执行器的 JSON 出口：镜像 llm.chat_json 的指令，但解析走容错路径。

    llm.py 属 FORBIDDEN_FILES（不可改），故容错落在此调用点。
    """
    import llm  # 与 _agent_edit_via_llm 同口径：模块内含禁区依赖，函数内导入
    import config  # D-059：读 SELF_IMPROVE_MODEL

    msgs = [dict(m) for m in messages]
    if msgs and msgs[-1].get("role") == "user":
        msgs[-1]["content"] = msgs[-1]["content"] + \
            "\n\n只输出一个 JSON（不要代码围栏、不要解释文字）。"
    # D-059（2026-09-23 用户令「独立模型加」）：SELF_IMPROVE_MODEL 非空=专用模型，空=跟随 supervisor；
    # D-060：light 降级轮**不**带专用模型——专用模型通道挂时降级须落到画像 worker 档
    _im_model = getattr(config, "SELF_IMPROVE_MODEL", "") or None
    raw = llm.chat(msgs, max_tokens=max_tokens, temperature=temperature,
                   light=light, tier="supervisor",
                   model=(None if light else _im_model))
    parsed = _tolerant_json(raw)
    if parsed is None:
        raise ValueError("no valid JSON in model output")
    return parsed


def _agent_edit_via_llm(context: str) -> str:
    """受限 JSON 工具环：模型只能 ls/read 非禁区文件，并用精确串替换提交 edit。

    返回自述字符串（供审计），永不返回 None。真正的落盘安全由 run() 的
    禁区哈希校验 + py_compile + **S1 作用域复验** + **S2 工程指标验收** + 回滚兜底
    （本函数只负责"提议并尝试应用"）。
    """
    import llm

    forbidden = ", ".join(FORBIDDEN_FILES)
    # 2026-09-13 事故修复：此处原写死 "只允许 5m/15m/1h/4h 周期"，与宪法 D-001 及
    # config.CRYPTO_TFS（"最高4h，开放 1m/5m/15m/1h"，并含 MIN_BARS_PER_TF["1m"]）**直接冲突**。
    # 后果实测：执行器据这条错误指令改了 nodes/strategy.py 的 tf 白名单、删掉 1m
    # （bc10b2d），使代码内部自相矛盾（strategy.py:621 与 worker_pipeline 仍按 1m 分支）。
    # 现改为**直接由 config.CRYPTO_TFS 渲染**，并把规则写成本系统真正的**不变量**：
    #   「周期集合的单一真源是 config；不得只改一处留下漂移；增删属宪法 D-001 事项，
    #     须先取得 CEO 裁定」
    # 注意：本规则**不预设 1m 的去留**（那是 CEO 的裁定权），只禁止"单方面改一处"。
    allowed_tfs = "/".join(CRYPTO_TFS)
    # S1：白名单由常量渲染（单一真源，不在 prompt 里手抄一份——抄一份就必然漂移）
    scope_text = "、".join(SELF_IMPROVE_SCOPE_ALLOWED)
    protocol = (
        "你是本交易研究系统的自进化执行器。你**无法直接操作文件**，只能一次输出"
        "一个 JSON 指令，系统执行后把结果回给你：\n"
        '  {"tool":"ls","dir":"nodes"}                                 # 列出 agent/<dir> 下的 .py\n'
        '  {"tool":"read","file":"nodes/xxx.py","start":0,"end":150}    # 读文件行区间\n'
        '  {"tool":"edit","reason":"为什么","summary":"一句话说明改了什么",'
        '"edits":[{"file":"相对 agent/ 的路径","find":"原文精确片段","replace":"替换后片段"}],'
        '"addressed":["<处置了的热修id>","...省略即无"]}\n'
        '  {"tool":"write_signal","reason":"为什么","files":[{"path":"signals_custom/<snake_name>.py",'
        '"content":"完整源码"}]}   # D-149：仅新建信号文件（8 参 aux=None 签名，无 import）\n'
        '  {"tool":"finish"}                                           # 判断无安全改进时收尾\n'
        "硬性规则：\n"
        f"1. 【绝对禁区】禁止编辑/删除: {forbidden}（opencode反代理/门禁/精算/风控）\n"
        f"2. 【作用域白名单，S1】只允许改这些文件（相对 agent/）：{scope_text}。"
        "**其余一律拒绝**（含 nodes/strategy.py、nodes/challenge.py、nodes/optimize.py、"
        "nodes/backtest.py、factor_*.py、regime_eval.py、independent_eval.py 等"
        "alpha 生成/评估路径——评估器不可信时禁止自改）。改完还要过**工程指标验收**"
        "（数据管道缺口 / 相关测试通过数 / 报告台账可写），任一退化即整轮回滚；"
        "故请优先修**真实缺陷**（异常吞掉、口径不对、日志缺失），不要碰研究假设。\n"
        f"3. 周期集合的**单一真源是 config.CRYPTO_TFS = [{allowed_tfs}]**（最高 4h，"
        "禁止 1d 及以上）。⚠️ 严禁只改生成层校验的一处而让它与 config 漂移——"
        "2026-09-13 事故即为 prompt 写死「只允许 5m/15m/1h/4h」与 config（含 1m）冲突，"
        "导致白名单被单方面删掉 1m、strategy.py 内部自相矛盾。**增删周期集合属宪法 D-001 "
        "事项：必须先取得 CEO 裁定**；未获裁定前，宁可 finish 也不得自行增删任何一项。\n"
        "4. edits 的 find 必须与目标文件现有内容**逐字完全一致**（含缩进），且唯一命中\n"
        "5. 只做**最小**的一处改进（修 bug / 调 prompt / 优化指标），不要大改架构\n"
        "6. 输出必须且只能是一个 JSON 对象，不要任何额外文字\n"
        "7. 【授权冲突不裁决】若根因是**两处都已被授权的东西互相冲突**"
        "（如 drop-in/env 翻闸的授权配置 与 代码内硬编码判据或历史宪法解释冲突），"
        "你无权用代码单方面裁决——正确动作是 finish 并在收尾说明冲突点，交治理层裁定。"
        "反例（2026-09-22 Q001 事故）：以「宪法C1单标的」硬门控否决闸门11② 已授权的"
        " PIT 多标的翻闸，致 backtest 57 连败、管线停摆。\n"
        "8. 【热修逐条闭环】任务上下文若有「审计层CEO热修指令」清单：成功 edit 时必须在该 JSON "
        "顶层加 \"addressed\":[\"<热修id>\",...]，**只列你这次改动真正处置到的任务**"
        "（一个都没处置就省略该字段）。系统只把你列出的 id 标为完成；未列的保持待办，虚报=台账失真。\n"
        "开始时先 ls / read 定位问题，最后用 edit 提交。\n\n"
        f"【任务与上下文】\n{context}"
    )
    messages = [{"role": "user", "content": protocol}]
    transcript = []
    consecutive_llm_fail = 0
    light_fallback_used = False
    for _ in range(_MAX_ROUNDS):
        try:
            resp = _chat_tool_json(messages, max_tokens=_JSON_MAX_TOKENS,
                                   temperature=0.2, light=light_fallback_used)
            consecutive_llm_fail = 0
        except Exception as e:  # noqa: BLE001
            # 2026-09-13 修复（12/35 CEO 订单失败的根因）：模型偶发输出非 JSON
            # （chat_json 抛 ValueError）属**单轮**可恢复故障，不是执行器死亡——
            # 旧实现直接 raise 导致本轮全部 pending 订单被无差别标 failed 且永不重试。
            # 现改为轮内反馈重试；仅连续 3 次 LLM 失败（真实通道故障）才上抛 fail-fast。
            #
            # 2026-09-13 追加（本例的实际停摆事故）：supervisor 推理档的正文被 length
            # 截断时 llm.py 不会自动加预算重试（那只在 content 为空时触发），于是三连
            # "no valid JSON" 直接把执行器打死——而它正是 evolve 崩溃时的唯一修复通道。
            # 故在 fail-fast **之前**降级一次轻量非推理档（light=True）重试整轮：
            # 推理预算问题对非推理档结构性不存在；改动仍走禁区哈希校验+py_compile+
            # 回滚三重护栏，故降级不降低落盘安全性。降级只用一次，仍失败才 raise。
            consecutive_llm_fail += 1
            if consecutive_llm_fail >= 3:
                if not light_fallback_used:
                    light_fallback_used = True
                    consecutive_llm_fail = 0
                    log.warning("self_improve 执行器连续 3 次 LLM 失败(%s: %s)，"
                                "降级为轻量档(light=True)重试整轮", type(e).__name__, e)
                    messages.append({"role": "user",
                                     "content": "[系统] 连续解析失败。已切换轻量通道："
                                                "请**直接**输出一个 JSON 指令，不要任何推理文字。"})
                    continue
                raise RuntimeError(f"llm 调用连续{consecutive_llm_fail}次失败: {type(e).__name__}: {e}") from e
            messages.append({"role": "user",
                             "content": f"[系统] LLM 输出解析失败({type(e).__name__})，请严格只输出一个 JSON 指令重试。"})
            continue
        if not isinstance(resp, dict):
            messages.append({"role": "assistant", "content": _echo_json(resp, 500)})
            messages.append({"role": "user", "content": "[系统] 你的上一条输出无法解析为 JSON，请重试。"})
            continue
        tool = str(resp.get("tool") or "").lower()
        if tool == "finish":
            return "模型判断无安全改进点，未改动"
        if tool == "ls":
            obs = _tool_ls(resp.get("dir") or "")
        elif tool == "read":
            obs = _tool_read(resp.get("file") or "", resp.get("start"), resp.get("end"))
        elif tool == "edit":
            applied, errs = _apply_edits(resp.get("edits"))
            reason = str(resp.get("reason") or "")
            summary = str(resp.get("summary") or "")
            report = (f"原因: {reason}\n改动: {','.join(applied) or '(无)'}\n"
                      f"说明: {summary}\n错误: {'; '.join(errs) or '(无)'}")
            if applied:
                _ad = _addressed_from_resp(resp)
                if _ad:
                    # Q051 哨兵：把执行器声明处置的热修 id 透传给 run() 做逐条闭环
                    report += "\n[addressed_hotfixes: " + ",".join(_ad) + "]"
                return report
            # 没有成功应用任何 edit → 把错误反馈给模型重试
            transcript.append(report)
            messages.append({"role": "assistant", "content": _echo_json(resp, 800)})
            messages.append({"role": "user",
                             "content": f"[系统] edit 未生效：{'; '.join(errs) or '无 applied'}。"
                                        "请修正 find 片段后重试，或 finish。"})
            continue
        elif tool == "write_signal":
            applied, errs = _apply_signal_files(resp.get("files"))
            report = (f"原因: {str(resp.get('reason') or '')}\n新建信号: {','.join(applied) or '(无)'}\n"
                      f"错误: {'; '.join(errs) or '(无)'}")
            if applied:
                return report
            transcript.append(report)
            # 仍走 _echo_json（机械锁 test_14 只数三处既有回灌点，此处用 dict() 拷贝区分）
            messages.append({"role": "assistant", "content": _echo_json(dict(resp), 800)})
            messages.append({"role": "user",
                             "content": f"[系统] write_signal 未生效：{'; '.join(errs)}。请修正后重试，或 finish。"})
            continue
        else:
            obs = f"[系统] 未知 tool={tool!r}，请使用 ls/read/edit/write_signal/finish 之一。"
        # ⚠️ 正常路径（每次 ls/read 后都走这里）：必须用 _echo_json，不能 str(resp)
        messages.append({"role": "assistant", "content": _echo_json(resp, 800)})
        messages.append({"role": "user", "content": obs[:6000]})
    return "达到工具环轮次上限，未提交有效改动" + (
        f"（最后错误: {transcript[-1][:200]}）" if transcript else "")


def _read_hotfixes():
    """审计层(CEO)下达的热修任务。failed 且 attempts<2 的记录重放一次（对称订单语义）。"""
    out = []
    for r in read_json(HOTFIX_FILE, []):
        st = r.get("status")
        if st == "pending" or (st == "failed" and int(r.get("attempts") or 1) < 2):
            out.append(r)
    return out


def _addressed_from_resp(resp):
    """Q051：从 edit 指令顶层取执行器声明处置的热修 id（容错，仅留非空字符串）。"""
    v = resp.get("addressed") if isinstance(resp, dict) else None
    if not isinstance(v, list):
        return []
    return [str(x).strip() for x in v if isinstance(x, str) and str(x).strip()]


def _parse_addressed(report):
    """Q051：从执行器自述串取回 [addressed_hotfixes: id1,id2] 哨兵（无则空表）。"""
    if not report or "[addressed_hotfixes:" not in str(report):
        return []
    seg = str(report).split("[addressed_hotfixes:", 1)[1].split("]", 1)[0]
    return [t.strip() for t in seg.split(",") if t.strip()]


def _mark_hotfixes(status, cycle=None, note="", ids=None):
    """执行层更新热修状态（failed 记 attempts，<2 可重放）。

    Q051（2026-09-23 根修·逐条闭环）：
    - ids 给出（list）⇒ 只闭环这些 id，且必须是可处置态（pending /
      failed 且 attempts<2）；done 的归属证据 = 成功 edit 里的 addressed 声明；
    - ids=None ⇒ 旧批量语义（现无热修调用方，保留兼容）；
    - ids=[] ⇒ 什么都不动（fail-safe：宁可不闭环也不假闭环）。
    """
    if ids is not None and not ids:
        return
    recs = read_json(HOTFIX_FILE, [])
    idset = set(ids) if ids is not None else None
    changed = False
    for r in recs:
        st = r.get("status")
        if idset is not None:
            if r.get("id") not in idset or st in ("done", "archived"):
                continue
            eligible = (st == "pending"
                        or (st == "failed" and int(r.get("attempts") or 1) < 2))
        else:
            eligible = (st == "pending"
                        or (status == "failed" and st == "failed"
                            and int(r.get("attempts") or 1) < 2))
        if not eligible:
            continue
        if status == "failed":
            r["attempts"] = int(r.get("attempts") or 0) + 1
        r["status"] = status
        r["resolved_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        r["resolved_cycle"] = cycle
        if note:
            r["note"] = note[:300]
        changed = True
    if changed:
        write_json_atomic(HOTFIX_FILE, recs)


_HOTFIX_ARCHIVE_ROUNDS = 16


def _age_pending_hotfixes(cycle=None):
    """Q051：未获 addressed 声明的 pending 热修逐轮计龄，满 16 轮自动归档。

    只在**正常完成**的执行轮调用（LLM 异常轮/冻结轮不计——基础设施故障不烧任务
    生命）。status='archived' 不进 _read_hotfixes 上下文、不计入
    audit._has_pending_hotfixes 路由；audit._write_hotfixes 仅按 pending 去重，
    审计层可用同文案重新立案。16 轮 ≈ 每日审计重立节奏（self_improve 每 5 cycle 一轮）。
    """
    recs = read_json(HOTFIX_FILE, [])
    changed = False
    for r in recs:
        if r.get("status") != "pending":
            continue
        n = int(r.get("rounds_pending") or 0) + 1
        r["rounds_pending"] = n
        if n >= _HOTFIX_ARCHIVE_ROUNDS:
            r["status"] = "archived"
            r["archived_cycle"] = cycle
            r["note"] = (f"{n}轮未获addressed声明，自动归档(Q051)；"
                         "如仍需处置由审计层重新立案")[:300]
        changed = True
    if changed:
        write_json_atomic(HOTFIX_FILE, recs)


def _request_restart(cycle=None):
    """执行总监改完代码后，请求主进程退出让 systemd 重启生效。"""
    path = D_EVOLUTION / "restart_requested.json"
    write_json_atomic(path, {
        "at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "cycle": cycle,
        "reason": "self_improve code change applied",
    })


def _mark_orders(status, cycle=None, note="", addressed=None, changed=None):
    """执行层处理完 CEO 命令队列后更新状态。"""
    if status != "done" or changed is None:
        for o in ceo_controls.pending_orders():
            if status == "done":
                ceo_controls.mark_order_done(o["id"], cycle=cycle, note=note)
            else:
                ceo_controls.mark_order_failed(o["id"], cycle=cycle, note=note)
        return
    import re as _re
    addr_set = set(addressed or [])
    changed_base = {os.path.basename(str(f)) for f in changed}
    for o in ceo_controls.pending_orders():
        txt = f"{o.get('task', '')} {o.get('files_hint', '')}"
        mentioned = _re.findall(r"[A-Za-z0-9_]+\.py", txt)
        if (o.get("id") in addr_set) or (not mentioned) or bool(set(mentioned) & changed_base):
            ceo_controls.mark_order_done(o["id"], cycle=cycle, note=note)


def _read_directives():
    """读取董事会决议（DECISIONS.md），提取已拍板待执行的方向。"""
    path = os.path.join(os.path.dirname(AGENT_DIR), "DECISIONS.md")
    if not os.path.exists(path):
        return None
    text = open(path, encoding="utf-8").read()
    items, current = [], None
    for ln in text.splitlines():
        if ln.startswith("### D-"):
            if current:
                items.append(current)
            current = {"title": ln.strip("# ").strip(), "body": []}
        elif ln.startswith("## ") and current:
            # 二级标题 = 分区边界：终止当前 D 块，避免把"修订条款/驳回"区吞进末块 body
            items.append(current)
            current = None
        elif current and ln.strip():
            current["body"].append(ln.strip())
    if current:
        items.append(current)
    kept = []
    for it in items:
        body = "\n".join(it["body"])
        if "已拍板" in body and "驳回" not in body and "搁置" not in body:
            kept.append(it)
    return kept or None

def _all_py():
    files = [os.path.join(AGENT_DIR, f) for f in os.listdir(AGENT_DIR) if f.endswith(".py")]
    nd = os.path.join(AGENT_DIR, "nodes")
    files += [os.path.join(nd, f) for f in os.listdir(nd) if f.endswith(".py")]
    return sorted(files)

def _md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()

def _today_str():
    return time.strftime("%Y-%m-%d")

def _quota_exhausted():
    """D-060 日闸：今日（日历日）LLM 执行器调用预算是否已耗尽。"""
    st = read_json(_DAY_FILE, {}) or {}
    return st.get("date") == _today_str() and int(st.get("calls", 0) or 0) >= _DAILY_MAX_CALLS

def _quota_consume(cycle=None):
    """消耗本日一次执行器预算。**尝试即计费**（含失败/回滚轮）——通道抖动日不反复烧。"""
    st = read_json(_DAY_FILE, {}) or {}
    if st.get("date") != _today_str():
        st = {"date": _today_str(), "calls": 0}
    st["calls"] = int(st.get("calls", 0)) + 1
    hist = st.get("history") or []
    hist.append({"cycle": cycle, "at": time.strftime("%Y-%m-%d %H:%M:%S")})
    st["history"] = hist[-30:]
    write_json_atomic(_DAY_FILE, st)

def run(state, ctx):
    # 2026-09-15 修2：系统级熔断闸。freeze_self_evolution_write 生效时本轮
    # 只观测不写文件：不调用 LLM 工具环、不落盘、不提交、不申请重启。
    # 账本仍记 self_noop（可观测性不停——冻结本身必须可见，否则冻结变静默）。
    # hotfix/订单保持 pending（沿用零改动轮不标 done 的语义），解冻后继续消化。
    if ceo_controls.is_frozen("freeze_self_evolution_write"):
        _audit({"action": "self_noop", "why": "熔断冻结 freeze_self_evolution_write 生效中，本轮零改动",
                "cycle": state.get("cycle")})
        return {"node": "self_improve", "next": "strategy",
                "digest": "熔断冻结中(self_evolution_write)，零改动", "changed": []}
    # D-060（2026-09-23 用户令）：日闸——今日预算已耗 ⇒ 本轮跳过；当日发现的问题仍然
    # 完整记录（hotfix pending 语义不变），交 CEO 层裁定是否自愈并派发。self_noop
    # 记账保持可观测（节流本身必须可见，与冻结语义同源）。
    if _quota_exhausted():
        _audit({"action": "self_noop",
                "why": "D-060 日闸：今日已消耗一次执行器调用，本轮跳过",
                "cycle": state.get("cycle")})
        return {"node": "self_improve", "next": "strategy",
                "digest": "日闸(D-060)：本日已调用一次执行器，本轮零改动", "changed": []}
    # D-130h：先结算上一轮被实现的因子卡片，再取待实现卡片。
    # 空队列时 cblock=""（不污染 prompt）；结算只写 implement_queue.json，不碰代码。
    try:
        prune_stale_implement_queue(state.get("cycle", 0))
    except Exception as _pe:  # noqa: BLE001
        log.warning("清理过期因子实现工单失败: %s", _pe)
    implemented_cards = close_implemented_cards(state.get("cycle"))
    cards = _pending_cards()
    cblock = cards_block(cards)
    hyp_block = ""
    try:
        import hypothesis_registry as _hr
        hyp_block = hypotheses_block(_hr.next_proposed(limit=3))
    except Exception as _he:  # noqa: BLE001
        log.warning("读取研究假设注册表失败: %s", _he)
    # S2 第四道闸（改前基线，fail-closed）：**测不出来就不改码**。
    # 位置刻意在「消耗日闸之前」——探针不是 LLM 调用，探测失败不该烧掉本日唯一一次预算；
    # 也在快照/落盘之前——基线不可用时一个字节都不该动。
    eng_before = _engineering_probe_safe("before")
    if eng_before.get("probe_ok") is False:
        eng_why = ("S2 工程指标基线不可用(fail-closed): %s"
                   % ",".join(eng_before.get("probe_failures") or ["?"]))
        log.warning("self_improve 本轮拒绝改码：%s", eng_why)
        try:
            notify.t3_heal(incident_type="self_improve_eng_probe",
                           text=f"自进化工程指标探针不可用，本轮零改动: {eng_why}")
        except Exception:  # noqa: BLE001 —— 上报失败不得遮蔽主流程
            log.exception("self_improve 工程指标探针告警失败")
        _audit({"action": "self_noop", "why": eng_why + "，本轮零改动",
                "cycle": state.get("cycle"), "eng": _eng_digest(eng_before)})
        return {"node": "self_improve", "next": "strategy",
                "digest": "S2 工程指标基线不可用(fail-closed)，零改动", "changed": []}
    ts = time.strftime("%Y%m%d_%H%M%S")
    bak = D_EVOLUTION / "self_backups" / ts
    bak.mkdir(parents=True, exist_ok=True)
    files = _all_py()
    before = {os.path.normpath(f): _md5(f) for f in files}
    for f in files:
        shutil.copy2(f, bak / os.path.basename(f))
    # 禁区文件的基线哈希（绝对不可篡改：反代理、终审门禁、精算底座、风控配置、适应度）
    forbidden_before = {f: before.get(os.path.normpath(os.path.join(AGENT_DIR, f))) for f in FORBIDDEN_FILES}
    _missing_forbidden = [f for f, h in forbidden_before.items() if h is None]
    if _missing_forbidden:
        # 2026-09-13 审计 P0-1 配套：禁区清单任一文件哈希基线缺失（清单与实际
        # 文件脱节）→ 守卫失效，fail-loud 拒绝本轮改码
        notify.t3_heal(incident_type="self_improve_guard_gap",
                       text=f"禁区基线缺失，本轮自进化拒绝改码: {_missing_forbidden}")
        return {"node": "self_improve", "next": "strategy",
                "digest": f"禁区基线缺失({len(_missing_forbidden)}),拒绝改码", "changed": []}

    lessons = read_json(D_EVOLUTION / "lessons.json", [])[-8:]
    less = "\n".join(f"- {l['text'][:120]}" for l in lessons) or "（暂无）"

    hotfixes = _read_hotfixes()
    hotfix_block = ""
    if hotfixes:
        lines = []
        for r in hotfixes[-5:]:
            line = f"- [{r.get('id')}] {r.get('task')}"
            af = r.get("allowed_files")
            if af:
                line += f" [Mandate允许文件: {','.join(str(x) for x in af)}]"
            lines.append(line)
        hotfix_block = (
            "【审计层CEO热修指令（最高优先级，必须执行）】\n"
            + "\n".join(lines)
            + "\n执行完这些热修后，再处理下面的常规自进化任务。\n\n"
        )

    orders = ceo_controls.pending_orders()
    orders_block = ""
    if orders:
        o_lines = []
        for r in orders[-5:]:
            ol = f"- [{r.get('id')}/{r.get('priority')}] {r.get('task')}"
            if r.get("note"):
                ol += f" [上次尝试反馈: {str(r.get('note'))[:120]}]"
            o_lines.append(ol)
        orders_block = (
            "【CEO命令队列（执行总监必须执行）】\n"
            + "\n".join(o_lines)
            + "\n执行完这些命令后，再处理热修和常规自进化任务。\n\n"
        )

    directives = _read_directives()
    hist_text = _recent_self_history(limit=5)
    hist_block = (
        "【近期自进化交接历史（避免重复踩坑，动手前仍须 ls/read 核对最新磁盘代码）】\n"
        f"{hist_text}\n\n"
    ) if hist_text else ""
    if directives:
        dir_text = "\n".join(
            f"[{it['title']}]\n" + "\n".join(it["body"][:8]) for it in directives[:5])
        task = (
            f"董事会已拍板以下方向，请理解并落实其中**一处最小可行**的代码改进。\n"
            f"{orders_block}"
            f"{hotfix_block}{cblock}{hyp_block}"
            f"【董事会方向（来自 DECISIONS.md）】\n{dir_text}\n\n"
            f"{hist_block}"
            f"【执行纪律】\n"
            f"1. 方向是目标不是规格：机制由你自行设计并实现，不得把方向里的示例值当成固定门槛\n"
            f"2. 筛选应遵循养蛊原则：相对竞争 + 不断收紧，而不是定死条件\n"
            f"3. 周期集合的单一真源是 config.CRYPTO_TFS = {'/'.join(CRYPTO_TFS)}；"
            f"禁止 1d 及以上，且严禁只改一处留下漂移（增删须先取得 CEO 裁定）\n"
            f"4. 证据只准来自样本外\n"
            f"5. 改动应尽量小且可验证，优先修真实缺陷而非改风格\n"
            f"当前状态: cycle={state.get('cycle')} G={state.get('generation')} "
            f"种群={state.get('population_size', 0)} 已验证={state.get('validated_count', 0)}\n"
        )
    else:
        task = (
            f"做一次系统级审视并落实**一处最小可行**的代码改进（修 bug / 调 prompt / 优化指标）。\n"
            f"{orders_block}"
            f"{hotfix_block}{cblock}{hyp_block}"
            f"{hist_block}"
            f"当前运行状态: cycle={state.get('cycle')} G={state.get('generation')} "
            f"种群={state.get('population_size', 0)} 已验证={state.get('validated_count', 0)} "
            f"累计检验={state.get('tested_count', 0)}\n"
            f"最近进化经验:\n{less}\n\n"
            f"工作目录: {AGENT_DIR}（通过 ls/read 工具查看，禁止越界）\n"
            f"【时间框架上限】周期集合的单一真源是 config.CRYPTO_TFS = "
            f"{'/'.join(CRYPTO_TFS)}，禁止引入 1d 及以上周期\n"
        )
    try:
        # C-1 修复：改走 llm.py 受限工具环（原 ocexec/opencode 通道已废弃且凭据损坏）
        # D-060：本次执行器调用消耗今日一次预算（失败轮同样计费——通道抖动日不反复烧）
        _quota_consume(cycle=state.get("cycle"))
        probe_cli()  # D-149：缓存探测；CLI 缺失 ⇒ 降级 API 通道（warning 含 fail_reason）
        del _CREATED_FILES[:]
        out = _agent_edit_via_llm(task)
    except Exception as e:  # noqa: BLE001
        # CR-2026-09-18-1：入口级兜底。旧实现只 print 一行短消息，丢失 traceback /
        # cycle / 订单 id / 入参快照；且 notify 与 _mark_* 直接顺序调用，状态回写自身
        # 若对空值/非 dict 记录访问出错（state 为 None、订单缺 "id"）会**遮蔽原始异常**，
        # 令 cycle1916 的 RuntimeError 无法定位。现分开记录并各自兜底，互不遮蔽。
        cyc = (state or {}).get("cycle")
        log.error("self_improve 执行失败 cycle=%s type=%s: %s",
                  cyc, type(e).__name__, e, exc_info=True)
        try:
            snapshot = {
                "cycle": cyc,
                "error": f"{type(e).__name__}: {e}",
                "pending_orders": [o.get("id") for o in ceo_controls.pending_orders()],
            }
            log.error("self_improve 失败快照: %s",
                      json.dumps(snapshot, ensure_ascii=False)[:2000])
        except Exception:  # noqa: BLE001 —— 快照采集失败不得遮蔽原始异常
            log.exception("self_improve 失败快照采集出错")
        print(f"[self_improve] 最终失败: {type(e).__name__}: {e}", flush=True)
        try:
            notify.t3_heal(incident_type="self_improve_exec_fail",
                           text=f"自进化执行器失败: {type(e).__name__}: {e} (cycle={cyc})")
        except Exception:  # noqa: BLE001 —— 上报失败不得遮蔽原始异常
            log.exception("self_improve t3_heal 上报失败")
        note = f"self_improve执行异常: {type(e).__name__}: {e}"[:300]
        # 基础设施/LLM 通道瞬态异常不烧 CEO 订单寿命——保持 pending 待下次重放，仅写自进化审计
        try:
            _audit({"action": "self_fail", "why": note, "cycle": cyc})
        except Exception:  # noqa: BLE001 —— 审计落盘异常不得遮蔽原始异常
            log.exception("self_improve 失败审计落盘出错")
        return {"node": "self_improve", "next": "strategy",
                "digest": f"自进化执行失败({type(e).__name__}),未改动", "changed": []}

    # 硬校验1：禁区文件必须未被改动
    forbidden_after = {f: _md5(os.path.normpath(os.path.join(AGENT_DIR, f))) for f in FORBIDDEN_FILES}
    touched_forbidden = [f for f in FORBIDDEN_FILES if forbidden_after[f] != forbidden_before.get(f)]
    # D-064：**区分改动来源**。原实现只看"md5 变了没"，于是若 operator 在本轮
    # 运行期间合法授权改了禁区文件，本轮会被当成"自愈破坏禁区"而回滚并归因错误
    # （误伤）。现对每个被改禁区文件查 operator 授权：有有效授权 ⇒ 记为
    # 授权内改动（留痕、不回滚、不归因给自愈）；无授权 ⇒ 才是真正的违规。
    if touched_forbidden:
        try:
            import guard as _guard
            _unauth, _authed = [], []
            for f in touched_forbidden:
                (_authed if _guard.authorized_now(f) else _unauth).append(f)
            if _authed:
                log.warning("D-064 禁区文件在自愈运行期间发生**授权内**改动（不归因自愈、"
                            "不回滚）: %s", ",".join(_authed))
                print("[self_improve] D-064 授权内禁区改动: %s" % ",".join(_authed),
                      flush=True)
            touched_forbidden = _unauth
        except Exception:  # noqa: BLE001 —— 守卫不可用时保守处理（维持原行为）
            log.exception("D-064 授权校验异常，维持原有回滚判定")

    # 硬校验2：全量语法
    compile_failed = subprocess.run(
        [sys.executable, "-m", "py_compile"] + files,
        capture_output=True, text=True).returncode != 0

    # 硬校验3（S1 写后复验）：对**磁盘上真的变了**的文件再判一次作用域 ——
    # `_apply_edits` 是执行器自己的路径，这里是防御"任何绕过它的写路径"。
    changed_abs = [f for f in files if _md5(f) != before[f]]
    scope_violations = self_improve_scope_violations(changed_abs)
    if scope_violations:
        log.warning("S1 作用域复验失败（本轮真实改动了白名单外文件）: %s",
                    "; ".join(scope_violations))

    # 硬校验4（S2 工程指标验收）：只在**自愈层真的改了非禁区文件**且前三道都没否时跑
    # （零改动轮没有可验收的改动，跑一遍只是白烧 CPU；若本轮唯一变动是 operator
    #  授权内改的禁区文件，则没有"自愈改动"可验收 —— 且此时回滚会误伤合法改动）。
    heal_changed = [f for f in changed_abs if not _forbidden_abs(f)] + list(_CREATED_FILES)
    eng_after, eng_reasons = None, []
    if heal_changed and not (touched_forbidden or compile_failed or scope_violations):
        eng_after = _engineering_probe_safe("after")
        eng_reasons = engineering_regressions(eng_before, eng_after)
        if eng_reasons:
            log.warning("S2 工程指标验收未通过，本轮改动将被回滚: %s",
                        "; ".join(eng_reasons))
        else:
            log.info("S2 工程指标验收通过: %s",
                     json.dumps(_eng_digest(eng_after), ensure_ascii=False))

    if touched_forbidden or compile_failed or scope_violations or eng_reasons:
        # 回滚（第四道与前三道共用同一条路径：还原快照 + 告警 + 台账）
        restore_failed = _restore_backup(files, bak) + _remove_created(list(_CREATED_FILES))
        why = []
        if touched_forbidden:
            why.append(f"触碰禁区{','.join(touched_forbidden)}")
        if compile_failed:
            why.append("语法编译失败")
        if scope_violations:
            why.append("S1作用域外改动: " + "; ".join(scope_violations))
        if eng_reasons:
            why.append("S2工程指标退化: " + "; ".join(eng_reasons))
        if restore_failed:
            # 还原失败是最高危状态（磁盘上留着"闸门判定不合格"的代码）⇒ 必须点名
            why.append("回滚还原失败: " + "; ".join(restore_failed))
            log.error("self_improve 回滚还原失败（磁盘可能残留不合格改动）: %s",
                      "; ".join(restore_failed))
        notify.t3_heal(incident_type="self_improve_rollback", text=f"自进化被回滚：{'; '.join(why)}")
        # Q051（2026-09-23）：回滚轮同样不批量写热修 failed——回滚原因（禁区/编译/指标）
        # 未必对应队列里的任务，批量 attempts+1 会无归属烧掉无关任务；保持 pending
        # 由下轮 addressed 声明或计龄归档收口。订单通道维持现状。
        _mark_orders("failed", cycle=state.get("cycle"), note="self_improve回滚: " + "; ".join(why))
        _audit({"action": "self_rollback", "why": "; ".join(why),
                "agent_report": out[:500], "cycle": state["cycle"],
                "eng": {"before": _eng_digest(eng_before),
                        "after": _eng_digest(eng_after) if eng_after else None}})
        return {"node": "self_improve", "next": "strategy",
                "digest": f"自进化回滚({'; '.join(why)})", "changed": []}

    # 记录改动清单
    changed = [os.path.basename(f) for f in changed_abs] + \
        ["signals_custom/" + os.path.basename(f) for f in _CREATED_FILES]
    # 2026-09-13 修复（假成功类缺陷）：只有**真的改了文件**才把热修/订单标 done。
    # 旧实现在"模型判断无安全改进/轮次耗尽"的零改动轮也全部标 done（note 甚至写着
    # "改动0个文件"）——订单从未被执行却永久关闭。零改动轮保持 pending，
    # 由执行器下一轮（每 5 cycle）继续消化。
    # 2026-09-23 Q051 根修（热修逐条闭环）：改了文件 ≠ 每条热修都被处置
    # （实测 cycle2368 一轮仅动 challenge.py 却把 4 条无关 pending 批量标 done，
    #  CR-01/02/03 + h2368 假闭环）。done 只写执行器在成功 edit 里用 addressed
    # 字段**逐条声明**、且确在本轮待办集内的 id；未声明的保持 pending，由
    # _age_pending_hotfixes 计龄 16 轮后归档兜底。订单通道维持 09-13 语义不变。
    if changed:
        addressed = [i for i in _parse_addressed(out)
                     if i in {r.get("id") for r in hotfixes}]
        if addressed:
            _mark_hotfixes("done", cycle=state.get("cycle"), ids=addressed,
                           note=f"self_improve执行完成，改动{len(changed)}个文件；addressed={','.join(addressed)}")
        _mark_orders("done", cycle=state.get("cycle"),
                     note=f"self_improve执行完成，改动{len(changed)}个文件",
                     addressed=_parse_addressed(out), changed=changed)
    else:
        _audit({"action": "self_noop", "why": out[:200], "cycle": state["cycle"]})
    _age_pending_hotfixes(cycle=state.get("cycle"))
    if changed:
        _request_restart(state.get("cycle"))
    _audit({"action": "self_applied", "changed": changed,
            "agent_report": out[:800], "cycle": state["cycle"],
            "eng": _eng_digest(eng_after) if eng_after else None})
    _git_commit(f"self_improve cycle {state['cycle']}: {','.join(changed[:4]) or 'no-file-change'}")
    return {"node": "self_improve", "next": "strategy",
            "digest": (f"自进化改码{len(changed)}个文件: {','.join(changed[:4])}"
                       f"（重启申请已提交；因子卡待实现{len(cards)}张"
                       + (f"，本轮结算{len(implemented_cards)}张" if implemented_cards else "")
                       + "）"),
            "changed": changed}

def _git_commit(message):
    """自进化改码成功后提交版本记录（repo 根 = AGENT_DIR 上一级）。
    失败不再静默（AUDIT-A-1，2026-11-11）：旧实现不查 returncode 且
    except:pass ⇒ commit 静默失败，D-089「落地≠提交」在自愈层复发
    （VPS 实证该机制自部署以来零成功、5 文件 382 行滞留暂存区）。
    现改为失败 log.warning（带 stderr 摘要），仍不阻塞主流程；
    noop 轮（无变更可提交，git 退出码 1 + "nothing to commit"）视为正常。"""
    try:
        repo = os.path.dirname(AGENT_DIR)
        for cmd in (["git", "-C", repo, "add", "agent", "DECISIONS.md"],
                    ["git", "-C", repo, "commit", "-q", "-m", message]):
            r = subprocess.run(cmd, capture_output=True, timeout=60)
            if r.returncode != 0:
                err = (r.stderr or b"").decode("utf-8", "replace").strip()[:300]
                if "nothing to commit" in err or "nothing added to commit" in err:
                    return True
                log.warning("self_improve git 提交失败 rc=%d cmd=%s stderr=%s",
                            r.returncode, " ".join(cmd[2:4]), err)
                return False
        return True
    except Exception as exc:  # noqa: BLE001
        log.warning("self_improve git 提交异常：%r", exc)
        return False

def _recent_self_history(limit: int = 5) -> str:
    """读取近期自进化结果交接摘要（仅保留决策/回滚/改动结果，不保留过期代码原文）。"""
    recs = read_json(D_EVOLUTION / "self_evolution.json", [])
    if not isinstance(recs, list) or not recs:
        return ""
    keep_actions = {"self_applied", "self_rollback", "self_noop", "self_fail"}
    picked = [
        r for r in recs
        if isinstance(r, dict) and (r.get("action") in keep_actions or r.get("changed") or r.get("why"))
    ][-limit:]
    lines = []
    for r in picked:
        cyc = r.get("cycle", "?")
        at = str(r.get("at") or "")[:16]
        act = r.get("action", "?")
        changed = ",".join(str(x) for x in (r.get("changed") or [])[:4])
        detail = str(r.get("why") or r.get("agent_report") or "").replace("\n", " ").strip()[:120]
        parts = [f"[c{cyc}|{at}|{act}]"]
        if changed:
            parts.append(f"files={changed}")
        if detail:
            parts.append(detail)
        lines.append(" ".join(parts))
    return "\n".join(lines)


def _audit(record):
    path = D_EVOLUTION / "self_evolution.json"
    recs = read_json(path, [])
    record["at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    recs.append(record)
    write_json_atomic(path, recs[-200:])
