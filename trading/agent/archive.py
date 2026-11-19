"""研究结果归档（Research Archive）—— 2026-09-11 c1122 事故后建立。

定位：HK 研发端**自包含**的结果存放处。
  - **不是交付通道**：不推送、不与 BNK 自动同步、不生成供外部引擎自动发现的
    entry.py。只把系统算出的结果写成自描述快照，供人或任何后续消费者读取。
  - **不写需求文档**：见下方铁律 1。

三条铁律（每条都对应一次真实教训）：

  1. **需求由代码推导，绝不用文档。**
     任何"用散文写、由 LLM 去核对"的要求都会退化成打勾——c1122 就是这么发生的：
     CEO prompt 里明明写着"检查前视/未来函数"，它却模式匹配出"无未来数据嫌疑"而放行。
     若改用一份"参数需求文档"让 CEO 判读，等于把同一个洞换个位置再开一遍。
     事实是**根本不需要文档**：策略所需输入序列是 spec 的纯函数——
     registry.json 的 `sig_args` 已完整记录每个插件因子的签名元数
     （实测 847/847 全部存在：705 个 =7、142 个 =5，零缺失），直接算即可，不经 LLM。

  2. **未知即不可交付（fail-closed）。**
     因子不在册 / `sig_args` 缺失 → `required_inputs()` 返回 ok=False，
     而不是猜一个默认值。猜错会让下游按错误假设消费数据。

  3. **本模块不含 LLM 判断。**
     不 import llm，不产生"评估/建议/置信度"类主观字段。
     这里只有事实：算出来的需求、因子的来源与源码哈希、指标原值。
"""
import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    from config import D_EVOLUTION, D_DATA
except Exception:  # noqa: BLE001
    _BASE = Path(__file__).resolve().parent.parent
    D_EVOLUTION = _BASE / "evolution"
    D_DATA = _BASE / "data"

ARCHIVE_DIRNAME = "research_archive"

# 因子签名元数 → 额外所需的输入序列。
# 引擎 dispatch_signal 的双约定：5 参吃 OHLCV；7 参额外拿到 (taker_delta, cvd_norm)。
_FLOW_INPUTS = ("taker_delta", "cvd_norm")
_OHLCV_INPUTS = ("highs", "lows", "volumes")


def archive_dir() -> Path:
    return Path(D_EVOLUTION).parent / ARCHIVE_DIRNAME


def _registry():
    try:
        import signal_sandbox
        return signal_sandbox.load_registry(), signal_sandbox
    except Exception:  # noqa: BLE001
        return {}, None


def _sha256_file(path) -> Optional[str]:
    try:
        with open(path, "rb") as fh:
            return hashlib.sha256(fh.read()).hexdigest()[:16]
    except OSError:
        return None


def factor_provenance(spec: Dict[str, Any]) -> List[Dict[str, Any]]:
    """逐个因子给出**可核实**的来源信息（不含任何主观判断）。

    返回每项：name / registered / sig_args / cycle / source_file / source_sha256。
    `registered=False` 表示该因子不在注册表（例如已被前视隔离）→ 下游必须按不可信处理。
    """
    reg, sb = _registry()
    out: List[Dict[str, Any]] = []
    params = (spec or {}).get("params") or {}
    names = []
    for f in (params.get("factors") or []):
        n = str((f or {}).get("name") or "")
        if n:
            names.append(n)
    if not names:
        tpl = str((spec or {}).get("template") or "")
        if tpl:
            names.append(tpl)
    for name in names:
        base = name.split("@")[0]
        entry = reg.get(name) or reg.get(base)
        rec: Dict[str, Any] = {"name": name, "registered": entry is not None,
                               "sig_args": None, "cycle": None,
                               "source_file": None, "source_sha256": None}
        if entry is not None:
            rec["sig_args"] = entry.get("sig_args")
            rec["cycle"] = entry.get("cycle")
            rec["source_file"] = entry.get("file")
            if sb is not None and entry.get("file"):
                p = os.path.join(sb.signals_dir(), entry["file"])
                rec["source_sha256"] = _sha256_file(p)
        out.append(rec)
    return out


def required_inputs(spec: Dict[str, Any]) -> Dict[str, Any]:
    """**代码推导**该策略所需的数据输入（纯函数，不经 LLM）。

    返回:
      {"ok": True,  "inputs": ["closes", ...], "unknown_factors": [], "basis": "..."}
      {"ok": False, "inputs": None, "unknown_factors": [...], "basis": "..."}

    ok=False 的含义是"无法确定需求"→ 按不可交付处理（fail-closed），
    绝不回退到"默认只需要 OHLCV"这种猜测。
    """
    spec = spec or {}
    params = spec.get("params") or {}
    template = str(spec.get("template") or "")
    factors = params.get("factors") or []

    # ── 情况 A：多因子组合（D-003 唯一合规形态）→ 取全部因子需求的并集 ──
    if factors:
        inputs = {"closes"}
        unknown: List[str] = []
        args_seen: List[int] = []
        needs_ohlcv = False
        for f in factors:
            name = str((f or {}).get("name") or "")
            if not name:
                continue
            prov = factor_provenance({"params": {"factors": [{"name": name}]}})
            rec = prov[0] if prov else {}
            if not rec.get("registered"):
                unknown.append(name)
                continue
            sa = rec.get("sig_args")
            if sa is None:
                unknown.append(name)
                continue
            args_seen.append(int(sa))
            needs_ohlcv = True          # 组合路径一律经 _derive_ohlcv 取真实 OHLCV
            if int(sa) >= 7:
                inputs.update(_FLOW_INPUTS)
        if unknown:
            return {"ok": False, "inputs": None, "unknown_factors": unknown,
                    "basis": f"因子不在册/无 sig_args，需求不可推导（{len(unknown)} 个）：{unknown[:4]}"}
        if needs_ohlcv:
            inputs.update(_OHLCV_INPUTS)
        return {"ok": True, "inputs": sorted(inputs), "unknown_factors": [],
                "basis": f"factor_combo 需求并集；因子 sig_args={sorted(set(args_seen))}"}

    # ── 情况 B：内置菜单模板 → 以引擎自己的声明为准（backtest_lib._OHLCV_TEMPLATES）──
    if template:
        needs_ohlcv = False
        try:
            import backtest_lib
            needs_ohlcv = template in getattr(backtest_lib, "_OHLCV_TEMPLATES", frozenset())
        except Exception:  # noqa: BLE001
            # 拿不到引擎声明时不猜：明确标为不可推导
            return {"ok": False, "inputs": None, "unknown_factors": [template],
                    "basis": "无法读取 backtest_lib._OHLCV_TEMPLATES，菜单模板需求不可推导"}
        inputs = {"closes"} | (set(_OHLCV_INPUTS) if needs_ohlcv else set())
        return {"ok": True, "inputs": sorted(inputs), "unknown_factors": [],
                "basis": f"菜单模板 {template}；引擎声明需真实 OHLCV={needs_ohlcv}"}

    return {"ok": False, "inputs": None, "unknown_factors": [],
            "basis": "spec 既无 factors 也无 template，无法推导需求"}


def strategy_record(entry: Dict[str, Any], status: Optional[str] = None) -> Dict[str, Any]:
    """把一个策略条目转成自描述归档记录（事实字段，无主观评语）。"""
    entry = entry or {}
    spec = entry.get("spec") or {}
    req = required_inputs(spec)
    return {
        "key": entry.get("key"),
        "cycle": entry.get("cycle"),
        "status": status or entry.get("status"),
        "spec": spec,
        "metrics": entry.get("metrics"),
        "required_inputs": req,
        "factor_provenance": factor_provenance(spec),
        "supervisor_reason": entry.get("supervisor_reason"),
    }


def write_snapshot(pop: List[Dict[str, Any]], state: Dict[str, Any] = None,
                   best_per_cycle: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """把当前结果落盘为一份自描述快照（**归档，不是通道**）。

    写入 `<trading>/research_archive/`（与 `策略产出/`、`evolution/` 同级）：
      - `latest.json`          —— 最新快照（人可读，可直接比对）
      - `snapshots/cNNNN.json` —— 按轮次留存，便于回溯
    只读 population / state，不修改任何既有账本，不触发任何外发。
    """
    state = state or {}
    cyc = int(state.get("cycle") or 0)
    records = []
    for e in (pop or []):
        try:
            records.append(strategy_record(e))
        except Exception as exc:  # noqa: BLE001 —— 单条失败不阻塞归档
            records.append({"key": (e or {}).get("key"), "error": f"{type(exc).__name__}: {exc}"})

    validated = [r for r in records if r.get("status") == "validated"]
    # 因需求不可推导而**不可交付**的条目（fail-closed 的可观测面）
    undeliverable = [r.get("key") for r in records
                     if isinstance(r.get("required_inputs"), dict)
                     and not r["required_inputs"].get("ok")]

    snap = {
        "archived_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "cycle": cyc,
        "counts": {"total": len(records), "validated": len(validated),
                   "undeliverable": len(undeliverable)},
        "undeliverable_keys": undeliverable,
        "population": records,
        "best_per_cycle": best_per_cycle,
        "notes": [
            "本目录是 HK 研发端的**结果归档**，不是交付通道：不推送、不同步、不生成外部引擎入口。",
            "required_inputs 由 archive.required_inputs() 从 registry.sig_args 机械推导，"
            "不含任何 LLM 判断；ok=false 表示需求不可推导，按不可交付处理。",
        ],
    }

    out = archive_dir()
    (out / "snapshots").mkdir(parents=True, exist_ok=True)
    try:
        latest = out / "latest.json"
        tmp = str(latest) + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            # default=str：metrics 可能含 numpy 标量等非 JSON 原生类型，
            # 不能让单个数值类型问题打挂整轮归档（口径不变，仅序列化兜底）。
            json.dump(snap, fh, ensure_ascii=False, indent=1, default=str)
        os.replace(tmp, str(latest))
        if cyc:
            per = out / "snapshots" / f"c{cyc:04d}.json"
            tmp2 = str(per) + ".tmp"
            with open(tmp2, "w", encoding="utf-8") as fh:
                json.dump(snap, fh, ensure_ascii=False, indent=1, default=str)
            os.replace(tmp2, str(per))
    except (OSError, TypeError, ValueError) as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}
    return {"ok": True, "path": str(out / "latest.json"), "cycle": cyc,
            "counts": snap["counts"]}
