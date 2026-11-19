"""角色权限与证据隔离（Role Separation & Evidence Compartmentalization）。

2026-09-11 c1122 前视事故后建立。对应真实公司的岗位分工与信息隔离：

    生成层（Worker）  —— 研究/策略岗：按**因子文档语义**组合策略
    终审层（CEO）     —— 风控/合规岗：**必须看到实现代码**，对最终交付负责
    审计层（Auditor） —— 独立复核岗：全量读取，但无批准权（只出证据与裁定）

事故教训（为什么必须有这个模块）：
  1. **CEO 看不到代码**：c1007 的 supervisor 在推理里明确写下「因子均基于历史微观结构
     数据，无未来数据嫌疑」，而该组合恰好含 `closes[i+1]`。它不是在敷衍——它**手上根本
     没有源码**。给它指标数字却要它判断代码级前视，等于让合规官盲审。
  2. **Worker 看得到太多没好处**：让生成层直接读因子实现，会诱导照抄既有写法
     （包括泄漏写法），也让生成层有机会逆向门禁阈值做针对性规避。
  3. **静默降级**：任何一层"拿不到信息"都必须显式失败，而不是用默认值假装履职。

因此本模块把"谁能看什么"变成**代码级契约**（而不是 prompt 里的一句请求），
并提供 `assert_ceo_pack_complete()` 作为回归护栏：任何重构若再次把源码从 CEO 证据包里
丢掉，会直接抛错，而不是悄悄退化成"凭指标猜"。
"""
import os
from typing import Any, Dict, List

# ---------------- 角色 ----------------
ROLE_WORKER = "worker"      # 策略生成/因子组合
ROLE_CEO = "ceo"            # 终审验收（交付前最后一道关）
ROLE_AUDITOR = "auditor"    # 独立审计（只出证据与裁定，无批准权）

# ---------------- 权限矩阵 ----------------
# 每一项都是一个"信息类别"，不是具体文件。加类别时必须同步更新 _build_* 与自检。
PERMISSION_MATRIX: Dict[str, Dict[str, bool]] = {
    ROLE_WORKER: {
        # 组合策略所需的**文档语义**：名称/族/适用状态/失效条件/理由/参数 schema
        "factor_metadata": True,
        # 因子实现源码：不给。生成层按文档语义组合即可；给了会诱导照抄既有写法
        # （含历史泄漏写法），并可能被用来逆向门禁阈值。
        "factor_source": False,
        # 门禁阈值与其内部实现：不给。防止针对性规避（specification gaming）。
        "gate_internals": False,
        # CEO 控制面（暂停/豁免/优先级）：不给。
        "ceo_controls": False,
        # 逐笔成交台账：不给（可被用来对指标做逆向拟合）。
        "trade_ledger": False,
    },
    ROLE_CEO: {
        "factor_metadata": True,
        # **必须给**：终审的职责就是对实现负责。c1122 的直接死因就是缺这一项。
        "factor_source": True,
        "gate_internals": True,
        "ceo_controls": True,
        "trade_ledger": True,
    },
    ROLE_AUDITOR: {
        "factor_metadata": True,
        "factor_source": True,
        "gate_internals": True,
        "ceo_controls": True,
        "trade_ledger": True,
    },
}


def may(role: str, info_class: str) -> bool:
    """该角色是否有权读取某类信息（未声明一律拒绝，fail-closed）。"""
    return bool(PERMISSION_MATRIX.get(role, {}).get(info_class, False))


def _registry():
    try:
        import signal_sandbox
        return signal_sandbox.load_registry(), signal_sandbox.signals_dir()
    except Exception:  # noqa: BLE001
        return {}, None


def _factor_entry(name: str):
    """定位因子：返回 (entry, path)。找不到返回 ({}, None)。"""
    reg, sigdir = _registry()
    base = str(name or "").split("@")[0]
    entry = reg.get(name) or reg.get(base) or {}
    path = None
    if sigdir and entry.get("file"):
        cand = os.path.join(sigdir, entry["file"])
        if os.path.exists(cand):
            path = cand
    if path is None and sigdir:
        cand = os.path.join(sigdir, base + ".py")
        if os.path.exists(cand):
            path = cand
    return entry, path


def factor_metadata(name: str) -> Dict[str, Any]:
    """因子的**文档语义**（Worker 与 CEO 都可读）。绝不含实现代码。"""
    entry, _ = _factor_entry(name)
    return {
        "name": name,
        "market_state": entry.get("market_state"),
        "invalidation": entry.get("invalidation"),
        "rationale": entry.get("rationale"),
        "params": entry.get("params"),
        "cycle": entry.get("cycle"),
    }


def factor_source(name: str, max_chars: int = 2000) -> str:
    """因子**实现源码**（仅 CEO / Auditor 可读）。"""
    _, path = _factor_entry(name)
    if not path:
        return ""
    try:
        with open(path, encoding="utf-8") as fh:
            return fh.read()[:max_chars]
    except OSError:
        return ""


def worker_evidence_pack(spec: Dict[str, Any]) -> Dict[str, Any]:
    """生成层可见的证据包：只有因子文档语义，**不含源码**。"""
    params = (spec or {}).get("params") or {}
    names = [str((f or {}).get("name") or "")
             for f in (params.get("factors") or [])]
    return {
        "role": ROLE_WORKER,
        "factor_metadata": [factor_metadata(n) for n in names if n],
        "factor_source": None,      # 显式置 None，而不是省略键——便于自检发现越权
    }


def ceo_evidence_pack(spec: Dict[str, Any], max_chars: int = 4000) -> Dict[str, Any]:
    """终审层证据包：**必须包含每个因子的实现源码**。

    这是 c1122 的直接修复——终审官此前只拿到指标数字与因子名，因此把一个
    含 `closes[i+1]` 的组合判为"无未来数据嫌疑"。现在源码是证据包的必备项，
    并由 `assert_ceo_pack_complete()` 做回归护栏。
    """
    params = (spec or {}).get("params") or {}
    names = [str((f or {}).get("name") or "")
             for f in (params.get("factors") or [])]
    names = [n for n in names if n]
    used, sources = 0, []
    for n in names:
        src = factor_source(n, max_chars=1800)
        if not src:
            sources.append({"name": n, "source": None, "note": "源码缺失——按不可信处理"})
            continue
        if used + len(src) > max_chars:
            sources.append({"name": n, "source": None,
                            "note": "超预算省略——请以缺失源码同样从严"})
            continue
        used += len(src)
        sources.append({"name": n, "source": src})
    return {
        "role": ROLE_CEO,
        "factor_metadata": [factor_metadata(n) for n in names],
        "factor_source": sources,
    }


def assert_ceo_pack_complete(pack: Dict[str, Any]) -> None:
    """回归护栏：CEO 证据包缺源码即报错。

    存在的意义是**防止历史重演**——c1122 的真正死因不是 LLM 判断力不足，而是
    证据链里根本没有源码。任何未来重构若无心丢掉了 factor_source，
    必须在调用点立刻炸掉，而不是静默退化成"凭指标猜"。
    """
    if not isinstance(pack, dict):
        raise ValueError("CEO 证据包必须是 dict")
    if pack.get("role") != ROLE_CEO:
        raise ValueError(f"证据包角色错误: {pack.get('role')!r} != {ROLE_CEO!r}")
    srcs = pack.get("factor_source")
    if not isinstance(srcs, list) or not srcs and pack.get("factor_metadata"):
        raise ValueError("CEO 证据包缺失 factor_source 字段（终审必须能看到实现）")


def render_for_prompt(pack: Dict[str, Any]) -> str:
    """把证据包渲染成终审 prompt 片段（源码必现）。"""
    lines: List[str] = []
    metas = pack.get("factor_metadata") or []
    if metas:
        lines.append("【因子文档语义】")
        for m in metas:
            lines.append(f"- {m.get('name')}: 适用={m.get('market_state')} "
                         f"失效={m.get('invalidation')} 理由={m.get('rationale')}")
    srcs = pack.get("factor_source") or []
    if srcs:
        lines.append("")
        lines.append("【因子真实源码（逐行审计义务，重点排查 i+k 前视与 out[i+k] 写入）】")
        for s in srcs:
            if s.get("source"):
                lines.append(f"### {s['name']}\n```python\n{s['source'].strip()}\n```")
            else:
                lines.append(f"### {s['name']}\n（{s.get('note') or '源码不可得'}）")
    return "\n".join(lines)
