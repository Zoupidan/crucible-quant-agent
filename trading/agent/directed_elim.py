"""D-155a：定向假设候选在 optimize / control / worker_pipeline 被淘汰时的记账工具。

为什么单独成模块：`trials_ledger.py` 有行数守卫（868 行，D-124）与 20+ 条行位锚点，
不在其中插行；这里按 `trials_ledger.record_discard` 的**同一文件、同一行格式**追加，
只多一个 `hyp_id` 字段，供 `hypothesis_registry._prestage_detail` 按 `r["hyp_id"]`
精确命中（optimize/control 的变体参数已变，仅凭 key 无法与 spec_key 对上）。

纯记账：不改变任何淘汰判据；任何异常只 log.warning，不向调用方抛。
"""
import datetime
import json
import logging
import re

import trials_ledger as _tl

log = logging.getLogger("directed_elim")

#: 与 hypothesis_registry._HYP_DIRECTED_RE 同一正则（内联：避免节点层反向依赖 registry）。
_HYP_DIRECTED_RE = re.compile(r"\[HYP-DIRECTED\]\s*(hyp_[0-9A-Za-z]+)")


def directed_hyp_id(obj):
    """从候选 dict/str 解析定向假设 id；非定向返回空串。"""
    if isinstance(obj, dict):
        if obj.get("hyp_id"):
            return str(obj["hyp_id"]).strip()
        spec = obj.get("spec") if isinstance(obj.get("spec"), dict) else {}
        texts = [obj.get("rationale"), spec.get("rationale"), obj.get("lineage"), obj.get("key")]
    else:
        texts = [obj]
    for t in texts:
        m = _HYP_DIRECTED_RE.search(str(t or ""))
        if m:
            return m.group(1)
    return ""


def record_discard(cycle, key, reason, stage, hyp_id=None):
    """与 trials_ledger.record_discard 同文件同格式追加一行，额外带 `hyp_id`。"""
    try:
        _tl.ledger_dir().mkdir(parents=True, exist_ok=True)
        row = {
            "cycle": int(cycle) if isinstance(cycle, (int, float)) else None,
            "key": key, "stage": stage, "reason": str(reason)[:500],
            "ts": datetime.datetime.now().isoformat(timespec="seconds"),
        }
        if hyp_id:
            row["hyp_id"] = str(hyp_id)
        with open(_tl.discards_path(), "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        return True
    except Exception as e:  # noqa: BLE001  记账失败不得影响淘汰判定
        log.warning("directed_elim.record_discard 失败(已忽略): %s: %s", type(e).__name__, e)
        return False


def record_directed_elim(cycle, cand, stage, detail="", logger=None):
    """若 cand 是定向候选：记一行 `[HYP-DIRECTED-ELIM]` 日志 + stage 丢弃（带 hyp_id 与关键指标）。"""
    try:
        hid = directed_hyp_id(cand)
        if not hid:
            return False
        c = cand if isinstance(cand, dict) else {}
        why = (f"{stage}:hyp_id={hid} {detail} sharpe={c.get('sharpe')} "
               f"E={c.get('net_expected_payoff')} trades={c.get('trades')} "
               f"tpy={c.get('trades_per_year')}").strip()
        (logger or log).info("[HYP-DIRECTED-ELIM] cycle=%s %s", cycle, why)
        return record_discard(cycle, _tl.key_of(c), why, stage, hyp_id=hid)
    except Exception as e:  # noqa: BLE001
        log.warning("directed_elim.record_directed_elim 失败(已忽略): %s: %s", type(e).__name__, e)
        return False
