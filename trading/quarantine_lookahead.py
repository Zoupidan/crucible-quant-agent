"""前视因子隔离器（c1122 事故处置，2026-09-11）。

用途：把经**源码级 AST 前视扫描**确认含未来函数索引的因子，从注册表中物理隔离，
并把引用这些因子的策略从种群中摘出（保留完整审计痕迹，不静默删除）。

设计原则：
  1. 自验证——不信任硬编码黑名单，隔离前对每个文件重新跑一次 AST 扫描，
     只有确实命中 `future_index_violations` 的才动；扫描器说干净的一律不碰。
  2. 可追溯——被隔离的因子文件移入 `signals_custom/_quarantined_lookahead/`，
     注册表条目与种群条目原样写入 `evolution/lookahead_quarantine.json`，
     同时把警告写进 `lessons.json` / `ceo_orders.json`。
  3. 可回滚——所有动作只做文件移动与 JSON 改写，账本里保留了原始条目，
     人工复核后可还原。绝不删除任何文件内容。

用法：
    python3 quarantine_lookahead.py [--root /home/ubuntu/trading] [--dry-run]
"""
import argparse
import ast
import json
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

QUARANTINE_SUBDIR = "_quarantined_lookahead"


def load_json(p, default):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_json(p, obj, indent=1):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = str(p) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=indent)
    os.replace(tmp, str(p))


def scan_future_violations(tree):
    """与 signal_sandbox.future_index_violations 同逻辑的独立实现。

    刻意不 import signal_sandbox：隔离器必须在 signal_sandbox 被改坏时依然可信，
    且线上/本地两侧都要能独立运行。两处实现若有分歧，以本文件为准重新对齐。
    """
    INPUT = frozenset(("closes", "highs", "lows", "volumes", "taker_delta", "cvd_norm"))
    OUTPUT = frozenset(("out",))
    off = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.For) and isinstance(node.target, ast.Name):
            it = node.iter
            if isinstance(it, ast.Call) and isinstance(it.func, ast.Name) \
                    and it.func.id == "range" and it.args:
                a = it.args[0]
                if isinstance(a, ast.Constant) and isinstance(a.value, (int, float)) \
                        and not isinstance(a.value, bool) and a.value >= 1:
                    off.add(node.target.id)

    def is_future(idx):
        if not isinstance(idx, ast.BinOp) or not isinstance(idx.op, ast.Add):
            return False
        for side, other in ((idx.left, idx.right), (idx.right, idx.left)):
            if isinstance(side, ast.Name) and side.id == "i":
                if isinstance(other, ast.Constant) and isinstance(other.value, (int, float)) \
                        and not isinstance(other.value, bool) and other.value > 0:
                    return True
                if isinstance(other, ast.Name) and other.id in off:
                    return True
        return False

    bad = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name):
            base = node.value.id
            if (base in INPUT or base in OUTPUT) and is_future(node.slice):
                try:
                    txt = ast.unparse(node.slice)
                except Exception:
                    txt = "?"
                bad.append(f"{base}[{txt}]")
    return sorted(set(bad))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=None, help="trading 根目录（默认脚本上两级）")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    root = Path(args.root) if args.root else Path(__file__).resolve().parent.parent
    agent = root / "agent"
    sigdir = agent / "signals_custom"
    evo = root / "evolution"
    reg_path = sigdir / "registry.json"
    pop_path = evo / "population.json"

    print(f"root       = {root}")
    print(f"agent dir  = {agent}")
    print(f"dry-run    = {args.dry_run}")
    print()

    if not sigdir.is_dir():
        print("ERROR: signals_custom not found"); return 1
    reg = load_json(reg_path, {})
    if not isinstance(reg, dict):
        print("ERROR: registry.json 结构异常"); return 1

    # ---- 1. 全量扫描，自验证黑名单 ----
    hits = {}
    for fn in sorted(os.listdir(sigdir)):
        if not fn.endswith(".py"):
            continue
        path = sigdir / fn
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        v = scan_future_violations(tree)
        if v:
            hits[fn[:-3]] = {"file": fn, "violations": v}

    print(f"扫描完成：signals_custom 中 {len(hits)} 个因子含前视索引")
    for name, info in sorted(hits.items()):
        print(f"  - {name:44s} {', '.join(info['violations'])}")
    print()
    if not hits:
        print("无需隔离。"); return 0

    ledger_path = evo / "lookahead_quarantine.json"
    ledger = load_json(ledger_path, {})
    if not isinstance(ledger, dict):
        ledger = {}
    ledger.setdefault("incident", "c1122 closes[i+1] 前视事故（2026-09-11）")
    q_factors = ledger.setdefault("quarantined_factors", {})
    q_strategies = ledger.setdefault("quarantined_strategies", [])
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")

    # ---- 2. 隔离因子文件 + 注销注册表条目 ----
    qdir = sigdir / QUARANTINE_SUBDIR
    moved = []
    for name, info in sorted(hits.items()):
        src = sigdir / info["file"]
        dst = qdir / info["file"]
        entry = reg.get(name)
        q_factors[name] = {
            "quarantined_at": now,
            "reason": "源码级 AST 前视索引：" + ", ".join(info["violations"]),
            "file_moved_to": f"{QUARANTINE_SUBDIR}/{info['file']}",
            "registry_entry": entry,
            "source_excerpt": src.read_text(encoding="utf-8")[:2000],
        }
        if name in reg:
            del reg[name]
        if not args.dry_run:
            qdir.mkdir(parents=True, exist_ok=True)
            if src.exists():
                shutil.move(str(src), str(dst))
        moved.append(name)
        print(f"  [隔离] {name} -> {QUARANTINE_SUBDIR}/{info['file']} (registry 条目已摘除)")

    # ---- 3. 摘出引用这些因子的策略 ----
    pop = load_json(pop_path, [])
    leaky = set(hits.keys())
    kept, kicked = [], []
    for e in (pop if isinstance(pop, list) else []):
        spec = (e or {}).get("spec") or {}
        fnames = set()
        for f in ((spec.get("params") or {}).get("factors") or []):
            n = str((f or {}).get("name") or "").split("@")[0]
            if n:
                fnames.add(n)
        bad = sorted(fnames & leaky)
        if bad:
            kicked.append({
                "key": e.get("key"), "cycle": e.get("cycle"), "status": e.get("status"),
                "leaky_factors": bad,
                "metrics_snapshot": e.get("metrics"),
                "quarantined_at": now,
            })
        else:
            kept.append(e)

    print()
    print(f"种群条目：总 {len(pop) if isinstance(pop, list) else 0} → 保留 {len(kept)} / 摘出 {len(kicked)}")
    for k in kicked:
        m = k.get("metrics_snapshot") or {}
        print(f"  [摘出] c{k.get('cycle')} {k.get('status'):10s} PF={m.get('profit_factor')} "
              f"WR={m.get('win_rate')} via {','.join(k['leaky_factors'])}")

    # 并入账本（按 key+cycle 去重，保留首次隔离时间）
    seen = {(x.get("key"), x.get("cycle")) for x in q_strategies}
    for k in kicked:
        if (k.get("key"), k.get("cycle")) not in seen:
            q_strategies.append(k)

    if not args.dry_run:
        save_json(reg_path, reg)
        save_json(pop_path, kept)
        save_json(ledger_path, ledger)

    # ---- 4. 警告回流：lessons.json + ceo_orders.json ----
    if not args.dry_run:
        lessons = load_json(evo / "lessons.json", [])
        if not isinstance(lessons, list):
            lessons = []
        for name in moved:
            lessons.append({"text": (
                f"[前视隔离/c1122] 因子 {name} 因源码级未来函数索引被物理隔离"
                f"（{', '.join(hits[name]['violations'])}）。"
                f"原因果双算门对其误判 causality_match=1.0——门已加固为 AST 硬拦截+未来扰动探针。"
                f"此后任何读取 i+k(k>0) 或写入 out[i+k] 的因子一律拒绝注册。")})
        for k in kicked:
            lessons.append({"text": (
                f"[前视隔离/c1122] 策略 c{k.get('cycle')}（{k.get('status')}）因引用被隔离因子"
                f" {','.join(k['leaky_factors'])} 已从种群摘出；其账面指标"
                f" PF={(k.get('metrics_snapshot') or {}).get('profit_factor')} 判定为前视假象，不得作为晋升依据。")})
        save_json(evo / "lessons.json", lessons[-60:])

        orders = load_json(evo / "ceo_orders.json", [])
        if not isinstance(orders, list):
            orders = []
        orders.append({
            "cycle": 0, "priority": "critical",
            "task": ("【c1122 前视事故·强制警告】CEO 终审层此前为 fail-open：验收官不可用时"
                     "以 '(supervisor不可用,按机械验证通过)' 静默放行（c1122 即此路径晋升）。"
                     "已改为 fail-closed + 因子源码级前视硬门 + 极端指标硬门。"
                     "全层警告一次：worker 生成器、sandbox 因果门、evolve 终审、deliver 打包、"
                     "audit 审计任一层若再让含前视的因子进入 validated，视为重大失职。"),
        })
        save_json(evo / "ceo_orders.json", orders)

    print()
    print("账本：", ledger_path)
    print("警告：lessons.json + ceo_orders.json 已写入")
    print("DRY-RUN，未落盘" if args.dry_run else "已完成隔离")
    return 0


if __name__ == "__main__":
    sys.exit(main())
