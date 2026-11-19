"""验收仪器清单（Instrument Registry）：把"验证工具"当一等公民管理。

## 为什么需要它（本项目真实教训，不是假想需求）

本项目反复出现「**仪器静默失效**」—— 验证工具本身不再有效，却没有任何机制提醒：

| 实例 | 事实 |
|---|---|
| `positive_control`（正对照） | 写于 F1（`factor_combo._persist_direction`）之前。其标定假设"hold=5 使每次注入恰 1 笔"在 F1 之后**不再成立**（实测 2.05 笔/注入），而**无人察觉**。后果：该仪器随后给出过"**管线过度门禁或已坏死**"的**假阳**结论，把我引向"调门禁"的错误方向（正是投降陷阱）。 |
| `factor_eval` | 孤儿模块，产物 `factor_eval.json` **永不刷新** ⇒ 搜索面退化成"846 个因子均匀抽样、其中仅 5 个有评估"。 |
| `audit_lookahead` / `canary` | 前视审计 / 对抗自检工具，**从未接线、从未运行**。 |

**根因**：验收仪器的有效性**依赖于它所检验的核心组件**，但没有任何地方记录
「该仪器是在**哪一版**核心组件上验收通过的」。核心组件一改，仪器就可能在无声中失效，
而它给出的结论（尤其是否决性结论）会被当成事实。

## 本模块做什么

1. **登记**每个验收仪器：验证什么、**依赖哪些核心文件**、如何运行、期望结论；
2. 计算其**依赖指纹**（依赖文件内容的 SHA-256），与「上次验收时的指纹」比对；
3. 指纹不一致 ⇒ 标记 `STALE`（需重新验收）；从未验收 ⇒ `UNVERIFIED`；
4. CLI：`--status` 看清单、`--accept <name>` 在人工验收通过后登记新指纹。

**不做什么**：它**不自动运行**仪器（正对照要 200+ 秒且属于人工判读），
只负责**"该仪器是否还配得上被信任"**这一元问题。
"""
import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import config  # noqa: E402

ACCEPTED_PATH = config.D_EVOLUTION / "instrument_registry_accepted.json"

# ── 仪器登记表 ────────────────────────────────────────────────────────────
# 每项：
#   deps      —— **决定其结论是否仍然成立**的核心文件（相对 trading/ 的路径）。
#               核心改了就标 STALE：这不是"测试失败"，而是"仪器需重新验收"。
#   verifies  —— 它能证明/证伪的那一句话（应当是可判定的）。
#   run       —— 人工重跑的命令。
#   expect    —— 期望看到什么（人工判据）。
INSTRUMENTS = {
    "positive_control": {
        "module": "positive_control.py",
        "deps": ["agent/positive_control.py", "agent/backtest_lib.py",
                 "agent/factor_combo.py"],
        "verifies": "管线能否识别并放行一个满足宪法前提（非对称赔率）的真实 edge，"
                    "同时拒绝无 edge 的噪声",
        "run": "python3 agent/positive_control.py --bars 105000",
        "expect": "【总判定】✅ 管线具备区分度：真 edge 通过、噪声被拒",
        "why_deps": "信号语义（factor_combo 的持久化/脉冲）与撮合/成本（backtest_lib）"
                    "直接决定该仪器的标定是否仍然成立 —— F1 就是这样把它作废的",
    },
    "canary": {
        "module": "canary.py",
        "deps": ["agent/canary.py", "agent/config.py", "agent/nodes/evolve.py"],
        "verifies": "对抗性金丝雀：关键门禁在被人为削弱/短路时能否自曝",
        "run": "python3 agent/canary.py",
        "expect": "全部金丝雀用例通过；任一失败即门禁被削弱",
        "why_deps": "金丝雀断言的是 evolve 的门禁行为与 config 的门槛常量",
    },
    "audit_lookahead": {
        "module": "audit_lookahead.py",
        "deps": ["agent/audit_lookahead.py", "agent/backtest_lib.py",
                 "agent/factor_combo.py", "agent/nodes/audit.py"],
        "verifies": "引擎与因子层是否存在前视（未来函数）——含 853 个插件因子的源码级扫描",
        "run": "python3 agent/audit_lookahead.py",
        "expect": "=== 未来函数审计全部通过 ===（13 项：T1a~T9b，含 T9b 无插件因子含前视索引）",
        # 2026-09-12 说明：此前把它记作"无 __main__、从未运行"是**误判**——
        # 它是**模块级可执行**脚本（审计代码在模块顶层），故
        #   · 不能 import（导入即执行整段审计并可能 sys.exit）⇒ 没有模块调用它；
        #   · 但 `python3 agent/audit_lookahead.py` **可以正常运行**。
        # 实测 13 项全部通过，其中 T9a/T9b 覆盖全部 853 个插件因子。
        # 现已以**子进程**方式接入 `nodes/audit.py` 的每日审计项。
        "why_deps": "前视判定依赖撮合时序、因子取值口径、以及 audit 节点是否仍在调用它",
    },
    "factor_eval": {
        "module": "factor_eval.py",
        "deps": ["agent/factor_eval.py", "agent/factor_combo.py",
                 "agent/nodes/strategy.py"],
        "verifies": "活跃因子选择面（IC/IR 排序 + 去冗余）仍能约束搜索池",
        "run": "python3 agent/factor_eval.py --tf 15m --bars 100000 --write",
        "expect": "active_factors 非空且策略池尺寸被其约束（非 849）",
        "why_deps": "选择面的**消费端**在 strategy；因子取值口径在 factor_combo",
    },
    "combo_structure": {
        "module": "combo_structure.py",
        "deps": ["agent/combo_structure.py", "agent/factor_combo.py",
                 "agent/config.py"],
        "verifies": "组合是否真的多因子（零激活配重/无共激活/恒反向/完全冗余）"
                    "以及结构可信度先验",
        "run": "python3 agent/combo_structure.py",
        "expect": "打印结构失效清单；空对照无失效项",
        "why_deps": "结论依赖因子序列口径与 STRUCTURAL_CREDIBILITY 常量",
    },
    "trials_ledger": {
        "module": "trials_ledger.py",
        "deps": ["agent/trials_ledger.py", "agent/backtest_lib.py"],
        "verifies": "DSR 门禁的 n_trials / var_trials 由**测量**得出而非硬编码",
        "run": "（无 __main__；由 backtest_lib 内部调用）",
        "expect": "台账累计 N > 0 且 var_trials 非 fallback",
        "why_deps": "台账记录的是 backtest_lib 每次试验的夏普",
    },
}


def _sha256_of(path: Path) -> str:
    try:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()
    except OSError:
        return "MISSING"


def fingerprint(name: str, base: Path = None) -> str:
    """仪器依赖指纹 = 各依赖文件 (路径, 哈希) 的稳定串联后再哈希。"""
    base = base or config.BASE
    spec = INSTRUMENTS.get(name) or {}
    parts = []
    for rel in spec.get("deps") or []:
        p = Path(base) / rel
        parts.append("%s=%s" % (rel, _sha256_of(p)))
    return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()[:16]


def _load_accepted() -> dict:
    try:
        with open(ACCEPTED_PATH, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _save_accepted(d: dict) -> None:
    ACCEPTED_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = str(ACCEPTED_PATH) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tmp, ACCEPTED_PATH)


def status(name: str = None, base: Path = None) -> list:
    """返回 [{name, state, fingerprint, accepted_at, verifies, ...}]。

    state ∈ {VERIFIED, STALE, UNVERIFIED}
    """
    accepted = _load_accepted()
    out = []
    for nm, spec in INSTRUMENTS.items():
        if name and nm != name:
            continue
        fp = fingerprint(nm, base)
        rec = accepted.get(nm) or {}
        if not rec:
            st = "UNVERIFIED"
        elif rec.get("fingerprint") != fp:
            st = "STALE"
        else:
            st = "VERIFIED"
        out.append({"name": nm, "state": st, "fingerprint": fp,
                    "accepted_fingerprint": rec.get("fingerprint"),
                    "accepted_at": rec.get("accepted_at"),
                    "accepted_note": rec.get("note"),
                    "verifies": spec.get("verifies"), "run": spec.get("run"),
                    "expect": spec.get("expect"),
                    "changed_deps": _changed_deps(nm, rec, base)})
    return out


def _changed_deps(name: str, rec: dict, base: Path = None) -> list:
    """列出相对上次验收发生了变化的依赖文件（用于告诉人"究竟什么变了"）。"""
    base = base or config.BASE
    old = rec.get("dep_hashes") or {}
    if not old:
        return []
    changed = []
    for rel in INSTRUMENTS.get(name, {}).get("deps") or []:
        now = _sha256_of(Path(base) / rel)
        if old.get(rel) != now:
            changed.append(rel)
    return changed


def accept(name: str, note: str = "", base: Path = None) -> bool:
    """人工验收通过后登记当前指纹。"""
    if name not in INSTRUMENTS:
        return False
    base = base or config.BASE
    accepted = _load_accepted()
    deps = INSTRUMENTS[name].get("deps") or []
    accepted[name] = {
        "fingerprint": fingerprint(name, base),
        "dep_hashes": {rel: _sha256_of(Path(base) / rel) for rel in deps},
        "accepted_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "note": note,
    }
    _save_accepted(accepted)
    return True


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--accept", metavar="NAME")
    ap.add_argument("--note", default="")
    a = ap.parse_args(list(sys.argv[1:] if argv is None else argv))

    if a.accept:
        ok = accept(a.accept, a.note)
        print("已登记验收指纹: %s" % a.accept if ok else "未知仪器: %s" % a.accept)
        return 0 if ok else 2

    rows = status()
    if a.json:
        print(json.dumps(rows, ensure_ascii=False, indent=1))
        return 0

    print("=" * 104)
    print("验收仪器清单（VERIFIED=依赖未变；STALE=核心组件已改，需重新验收；UNVERIFIED=从未验收）")
    print("=" * 104)
    order = {"STALE": 0, "UNVERIFIED": 1, "VERIFIED": 2}
    for r in sorted(rows, key=lambda x: (order.get(x["state"], 9), x["name"])):
        print("  [%-10s] %-18s fp=%s" % (r["state"], r["name"], r["fingerprint"]))
        print("       验证: %s" % (r["verifies"] or "")[:96])
        if r["changed_deps"]:
            print("       ⚠ 自上次验收已变更: %s —— **本仪器的既往结论需重新确认**"
                  % ", ".join(r["changed_deps"]))
        if r["state"] == "UNVERIFIED":
            print("       重跑: %s" % (r["run"] or "—"))
            print("       期望: %s" % (r["expect"] or "—"))
    n_stale = sum(1 for r in rows if r["state"] == "STALE")
    n_unv = sum(1 for r in rows if r["state"] == "UNVERIFIED")
    print()
    print("  STALE=%d  UNVERIFIED=%d  VERIFIED=%d" %
          (n_stale, n_unv, len(rows) - n_stale - n_unv))
    return 1 if (n_stale or n_unv) else 0


if __name__ == "__main__":
    raise SystemExit(main())
