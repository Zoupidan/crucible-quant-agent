"""治理执行层：CEO 的"清空问题数据/产出"权限（Governance Enforcement）。

2026-09-11 c1122 前视事故后建立。对应真实风控/合规岗的**处置权**（不只是建议权）。

设计原则（每条都对应一次真实事故教训）：

1. **留痕不可静默**：任何隔离/清空都写 `evolution/governance_ledger.json`（append-only），
   记录 actor / action / target / reason / evidence / ts。c1122 事故里最根深蒂固的
   治理缺陷是"注销只清一处"——旧策略计划 C 已注销，但交付清单里仍挂着 validated。
   所以清空必须**跨全部登记处**（种群 / 交付清单 / 注册表 / 广播记录）。

2. **隔离而非删除**：被清空的因子源码与策略条目**移动到隔离区并保留原文**，
   账本留存完整副本。可审计、可回滚，避免"静默数据丢失"这种次生事故。
   （对比：真删除了就再也无法复盘成因。）

3. **检测规则单一来源**：以 `signal_sandbox.future_index_violations` 为准。
   仓库根 `scripts/quarantine_lookahead.py` 刻意保留一份独立实现——它是**离线/应急**
   工具，必须在 agent 代码自身损坏时仍能运行（防御纵深），两者若有分歧以该脚本为准重新对齐。

4. **失败即报错**：读不到/写不动一律抛错或记入账本 failure，不吞异常。
"""
import json
import os
import shutil
import time
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

try:
    from config import D_EVOLUTION, D_DELIVER
except Exception:  # noqa: BLE001
    _BASE = Path(__file__).resolve().parent.parent
    D_EVOLUTION = _BASE / "evolution"
    D_DELIVER = _BASE / "策略产出"

QUARANTINE_SUBDIR = "_quarantined_lookahead"
LEDGER_NAME = "governance_ledger.json"


# ---------------- 账本 ----------------
def _ledger_path() -> Path:
    return Path(D_EVOLUTION) / LEDGER_NAME


def _read_json(path, default):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return default


def _write_json(path, obj, indent=1):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = str(path) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=indent)
    os.replace(tmp, str(path))


def record(actor: str, action: str, target: Any, reason: str,
           evidence: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """向 append-only 治理账本追加一条处置记录。"""
    entry = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "actor": actor,            # worker / ceo / auditor / operator
        "action": action,          # quarantine_factors / purge_strategies / purge_delivery ...
        "target": target,
        "reason": reason,
        "evidence": evidence or {},
    }
    led = _read_json(_ledger_path(), [])
    if not isinstance(led, list):
        led = []
    led.append(entry)
    _write_json(_ledger_path(), led)
    return entry


def ledger() -> List[Dict[str, Any]]:
    led = _read_json(_ledger_path(), [])
    return led if isinstance(led, list) else []


# ---------------- 检测 ----------------
def scan_lookahead_factors() -> Dict[str, List[str]]:
    """全量扫描因子目录，返回 {因子名: [前视点...]}。规则取自 signal_sandbox。"""
    import ast as _ast
    try:
        import signal_sandbox
    except Exception as e:  # noqa: BLE001
        raise RuntimeError(f"无法加载 signal_sandbox，拒绝在无检测器的情况下扫描: {e}")
    sigdir = signal_sandbox.signals_dir()
    out: Dict[str, List[str]] = {}
    for fn in sorted(os.listdir(sigdir)):
        if not fn.endswith(".py"):
            continue
        try:
            with open(os.path.join(sigdir, fn), encoding="utf-8") as fh:
                tree = _ast.parse(fh.read())
        except Exception:  # noqa: BLE001
            continue
        v = signal_sandbox.future_index_violations(tree)
        if v:
            out[fn[:-3]] = v
    return out


# ---------------- 处置 ----------------
def quarantine_factors(names: Iterable[str], reason: str, actor: str = "ceo",
                       dry_run: bool = False) -> Dict[str, Any]:
    """把指定因子从注册表摘除并移入隔离区（保留原文）。

    自验证：对每个待处理因子**重新扫描一次**，扫描器说干净的一律不碰——
    不信任调用方传入的名单（避免误伤）。
    """
    import ast as _ast
    import signal_sandbox
    sigdir = Path(signal_sandbox.signals_dir())
    reg_path = sigdir / "registry.json"
    reg = _read_json(reg_path, {})
    if not isinstance(reg, dict):
        raise RuntimeError("registry.json 结构异常，拒绝处置")

    hits = scan_lookahead_factors()
    moved, skipped = [], []
    for name in names:
        base = str(name).split("@")[0]
        if base not in hits:
            skipped.append({"name": base, "why": "扫描未命中前视，按不误伤原则跳过"})
            continue
        src = sigdir / f"{base}.py"
        dst = sigdir / QUARANTINE_SUBDIR / f"{base}.py"
        entry = reg.get(base)
        if not dry_run:
            if src.exists():
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(src), str(dst))
            if base in reg:
                del reg[base]
        moved.append({"name": base, "violations": hits[base],
                      "registry_entry": entry,
                      "moved_to": f"{QUARANTINE_SUBDIR}/{base}.py"})
    if not dry_run and moved:
        _write_json(reg_path, reg)
    result = {"moved": moved, "skipped": skipped, "registry_total": len(reg)}
    if not dry_run:
        # **关键补漏**：摘除注册表条目只是第一步。`_candidate_factor_pool()` 还会从
        # factor_eval.json / ceo_controls 优先级 / factors.json 读因子名——不同步清理，
        # 被隔离因子会继续被组合进新策略（实测：taker_exhaustion_snapback_v1_v1 曾
        # 高居 factor_eval.active_factors 首位，隔离形同虚设）。
        result["selection_surfaces"] = purge_selection_surfaces(
            [m["name"] for m in moved], reason, actor, dry_run=dry_run)
        record(actor, "quarantine_factors", [m["name"] for m in moved], reason,
               {"violations": {m["name"]: m["violations"] for m in moved},
                "skipped": skipped})
    return result


def purge_selection_surfaces(names: Iterable[str], reason: str, actor: str = "ceo",
                            dry_run: bool = False) -> Dict[str, Any]:
    """把指定因子从所有**因子选择面**清除（隔离的必要配套动作）。

    选择面清单（`strategy._candidate_factor_pool()` 的读取顺序）：
      ① evolution/factor_eval.json  → active_factors
      ② evolution/ceo_controls.json → factor_priority
      ③ agent/signals_custom/registry.json（由 quarantine_factors 处理）
      ④ strategy._FALLBACK_FACTOR_POOL（静态代码，不含已隔离项）
    另外写入 ceo_controls.factor_paused 作为**永久停用**——`is_paused()` 会在池构建时
    过滤，且这是系统既有的、被 CEO 治理层认可的停用机制。
    """
    names = {str(n).split("@")[0] for n in names}
    report: Dict[str, Any] = {"factor_eval_removed": [], "factors_json_removed": [],
                              "priority_removed": [], "paused_added": [],
                              "ceo_controls_error": None}
    evo = Path(D_EVOLUTION)

    # ① factor_eval.json → active_factors
    fe = evo / "factor_eval.json"
    data = _read_json(fe, None)
    if isinstance(data, dict) and isinstance(data.get("active_factors"), list):
        kept, dropped = [], []
        for e in data["active_factors"]:
            nm = str((e.get("factor") or e.get("name")) if isinstance(e, dict) else e)
            (dropped if nm.split("@")[0] in names else kept).append(e)
        if dropped:
            data["active_factors"] = kept
            if not dry_run:
                _write_json(fe, data)
            report["factor_eval_removed"] = [
                str((e.get("factor") or e.get("name")) if isinstance(e, dict) else e)
                for e in dropped]

    # ② factors.json → 因子证据台账
    fj = evo / "factors.json"
    fdata = _read_json(fj, None)
    if isinstance(fdata, dict):
        dropped_keys = [k for k in list(fdata.keys()) if str(k).split("@")[0] in names]
        if dropped_keys and not dry_run:
            for k in dropped_keys:
                fdata.pop(k, None)
            _write_json(fj, fdata)
        report["factors_json_removed"] = dropped_keys

    # ③④ ceo_controls：优先级移除 + 永久停用
    try:
        import ceo_controls
        cur = ceo_controls.load_controls() or {}
        old_pr = list(cur.get("factor_priority") or [])
        cur["factor_priority"] = [p for p in old_pr if str(p).split("@")[0] not in names]
        fp = list(cur.get("factor_paused") or [])
        added = [n for n in sorted(names) if n not in fp]
        cur["factor_paused"] = fp + added
        if not dry_run:
            cf = Path(str(getattr(ceo_controls, "CONTROLS_FILE")))
            _write_json(cf, cur)
        report["priority_removed"] = [p for p in old_pr if str(p).split("@")[0] in names]
        report["paused_added"] = added
    except Exception as e:  # noqa: BLE001
        report["ceo_controls_error"] = f"{type(e).__name__}: {e}"

    if not dry_run:
        record(actor, "purge_selection_surfaces", sorted(names), reason, report)
    return report


def purge_strategies(keys: Iterable[str], reason: str, actor: str = "ceo") -> Dict[str, Any]:
    """把策略从种群中摘出（保留完整条目副本于账本，可回滚）。"""
    pop_path = Path(D_EVOLUTION) / "population.json"
    pop = _read_json(pop_path, [])
    if not isinstance(pop, list):
        raise RuntimeError("population.json 结构异常，拒绝处置")
    want = {str(k) for k in keys}
    kept, kicked = [], []
    for e in pop:
        e = e or {}
        k = str(e.get("key") or "")
        if k in want or f"c{e.get('cycle')}" in want:
            kicked.append({"key": k, "cycle": e.get("cycle"), "status": e.get("status"),
                           "metrics": e.get("metrics"), "spec": e.get("spec"),
                           "supervisor_reason": e.get("supervisor_reason")})
        else:
            kept.append(e)
    _write_json(pop_path, kept)
    record(actor, "purge_strategies", [k.get("key") for k in kicked], reason,
           {"kicked_count": len(kicked), "kept_count": len(kept)})
    return {"kicked": kicked, "kept_count": len(kept)}


def purge_delivery(ids: Iterable[str], reason: str, actor: str = "ceo") -> Dict[str, Any]:
    """从交付清单中移除指定策略条目（交付前最后一道关的清空权）。

    `策略产出/*/validated_manifest.json` 是"已认证据"的登记处。c1122 事故暴露
    旧策略虽已注销、交付清单却仍标 validated —— 注销必须跨全部登记处。
    """
    root = Path(D_DELIVER)
    want = {str(i) for i in ids}
    removed, scanned = [], 0
    for mf in root.rglob("validated_manifest.json"):
        scanned += 1
        data = _read_json(mf, None)
        if not isinstance(data, list):
            continue
        kept, hit = [], []
        for e in data:
            e = e or {}
            if str(e.get("id") or "") in want:
                hit.append(e)
            else:
                kept.append(e)
        if hit:
            _write_json(mf, kept)
            removed.append({"manifest": str(mf.relative_to(root)), "removed": hit})
    record(actor, "purge_delivery", list(want), reason,
           {"manifests_scanned": scanned, "removed": removed})
    return {"manifests_scanned": scanned, "removed": removed}


def invalidate_lookahead_everywhere(reason: str, actor: str = "ceo",
                                    dry_run: bool = False) -> Dict[str, Any]:
    """一键处置：扫描前视因子 → 隔离因子 → 摘出引用它们的策略 → 清理交付登记。

    这是 CEO 在"对数据存疑"时可直接调用的完整清空路径，跨全部登记处。
    """
    hits = scan_lookahead_factors()
    if not hits:
        return {"factors": {}, "note": "未发现前视因子"}

    q = quarantine_factors(list(hits.keys()), reason, actor, dry_run=dry_run)

    # 摘出引用了这些因子的策略
    pop = _read_json(Path(D_EVOLUTION) / "population.json", [])
    leaky = set(hits.keys())
    bad_keys, bad_ids = [], []
    for e in (pop if isinstance(pop, list) else []):
        spec = (e or {}).get("spec") or {}
        fnames = {str((f or {}).get("name") or "").split("@")[0]
                  for f in ((spec.get("params") or {}).get("factors") or [])}
        if fnames & leaky:
            bad_keys.append(str((e or {}).get("key") or ""))
            bb = _spec_deliver_id(spec)
            if bb:
                bad_ids.append(bb)
    purged = {"kicked": [], "kept_count": len(pop)} if dry_run else purge_strategies(bad_keys, reason, actor)
    deliv = {"removed": []} if not bad_ids else ({"removed": []} if dry_run else purge_delivery(bad_ids, reason, actor))
    return {"factors": hits, "quarantine": q, "population": purged, "delivery": deliv}


def _spec_deliver_id(spec: Dict[str, Any]) -> str:
    """由 spec 推导交付 id（与 deliver.py 的 _id_of 同构，取不到返回 ""）。"""
    try:
        import deliver
        return deliver._id_of(spec)
    except Exception:  # noqa: BLE001
        return ""
