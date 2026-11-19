#!/usr/bin/env python3
"""清理 `evolution/factors.json` 中**不可达**的因子台账条目（地基审计 D1）。

## 为什么这些条目是不可达的（源码级证明，不是估计）

台账的 key 形如 `{template}@{tf}`（见 `factors.family_factor`）。
全仓**唯一**的读取点是 `nodes/optimize.py:410`：

    fsc = factors.family_factor(fmap, fam[0], fam[1]) / 100.0

而 `fam` 来自该节点自己的分组：
    families.setdefault((r["template"], r.get("tf", "15m")), []).append(r)
且本次进入该分组的候选**已在前置门被过滤**为
`r["template"] in factor_combo.MULTIFACTOR_TEMPLATES`（D-091 起为三族）。

⇒ `fam[0]` 恒为**多因子族之一** ⇒ **只有 `factor_combo@* / factor_rank@* /
factor_consensus@*` 键会被读取**。实测线上 460 条条目中只有 4 条是 `factor_combo@*`，
其余 456 条（`rsi_reversion@*` / `sma_cross@*` / `ema_cross@*` / `momentum@*` /
各种插件名@tf…）**永远不会被读取**。

## 为什么必须清掉而不是留档观察

1. 这 456 条的 score 有 99.6% 已是 0.0，history 共 11,040 条**全部**是
   `stale_decay`（无信息）；
2. 其 key 指向的家族多数已被 `FROZEN_TEMPLATES` / `template_breaker` 宣告失效；
3. **它们会污染审计展示**：`nodes/audit.py:306` 调 `factors.summary(factors.load(), top=3)`
   按 score 取"最高分因子"，于是审计报告里会列出**根本不可达**的家族当"最强因子"。

## 纪律

- 默认 **dry-run**，必须显式 `--apply` 才写盘；
- 写盘前把原文件**归档**到 `evolution/_purged_<stamp>/`，并落一份 README 说明判据；
- 只删不可达 key，保留多因子族键；不做任何"重算/修复"（那需要重评，属独立工作）。
"""
import argparse
import json
import os
import shutil
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
_BASE = os.environ.get("TRADING_HOME", os.path.dirname(_HERE))
LEDGER = os.path.join(_BASE, "evolution", "factors.json")

# 可达 key 前缀**从族集合派生**（D-091），不写第二份字面量。
# 此前硬编码 `"factor_combo@"`：三族一上线，这个脚本就会把 `factor_rank@*` /
# `factor_consensus@*` 当成"不可达"清掉 —— 判据与 docstring 脱节（D-071 同类失效），
# 而且是**静默**的：清完照样打印成功。
def _reachable_prefixes():
    try:
        sys.path.insert(0, os.path.join(_BASE, "agent"))
        import factor_combo
        fams = factor_combo.MULTIFACTOR_TEMPLATES
    except Exception:  # noqa: BLE001 —— 拿不到真源时必须响亮失败，不能默默按单族清
        raise SystemExit("无法导入 factor_combo.MULTIFACTOR_TEMPLATES（真源），拒绝执行："
                         "宁可不动台账，也不能按猜的族集合删数据。TRADING_HOME=%s" % _BASE)
    return tuple("%s@" % f for f in fams)


REACHABLE_PREFIXES = _reachable_prefixes()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true", help="真正写盘（默认只预览）")
    a = ap.parse_args()

    if not os.path.exists(LEDGER):
        print("台账不存在：%s" % LEDGER)
        return 2
    with open(LEDGER, encoding="utf-8") as f:
        d = json.load(f)
    if not isinstance(d, dict):
        print("台账结构异常（预期 dict，实为 %s）—— 拒绝操作" % type(d).__name__)
        return 2

    keep = {k: v for k, v in d.items() if k.startswith(REACHABLE_PREFIXES)}
    drop = {k: v for k, v in d.items() if not k.startswith(REACHABLE_PREFIXES)}

    print("台账: %s" % LEDGER)
    print("  原始条目      : %d" % len(d))
    print("  可达(保留)    : %d  %s" % (len(keep), sorted(keep)))
    print("  不可达(清理)  : %d" % len(drop))
    if drop:
        import collections
        pref = collections.Counter(k.split("@")[0] for k in drop)
        print("  不可达 key 的模板前缀 top10:")
        for k, v in pref.most_common(10):
            print("    %-34s %d" % (k, v))

    if not a.apply:
        print()
        print("  （dry-run，未写盘。确认后加 --apply）")
        return 0

    stamp = time.strftime("%Y%m%d_%H%M%S")
    arch = os.path.join(_BASE, "evolution", "_purged_%s" % stamp)
    os.makedirs(arch, exist_ok=True)
    shutil.copy2(LEDGER, os.path.join(arch, "factors.json.purged"))
    with open(os.path.join(arch, "README.md"), "w", encoding="utf-8") as f:
        f.write(
            "# 因子台账不可达条目清理（%s）\n\n"
            "## 判据（源码级，非估计）\n\n"
            "`factors.json` 的 key 形如 `{template}@{tf}`；全仓唯一读取点是\n"
            "`nodes/optimize.py:410` 的 `factors.family_factor(fmap, fam[0], fam[1])`，\n"
            "而该分组的 `fam[0]` 恒为**多因子族之一**（optimize 前置门已过滤\n"
            "`template in factor_combo.MULTIFACTOR_TEMPLATES`，D-091 起为三族）。\n"
            "⇒ 只有 `%s` 键可达。本文件的前缀集合也从同一真源派生，\n"
            "**不写第二份字面量**（D-090）。\n\n"
            "## 为何必须清理\n\n"
            "1. 被清理条目 score 99.6%% 已为 0.0，history 共 11040 条全为 `stale_decay`；\n"
            "2. key 指向的家族多数已被 FROZEN_TEMPLATES / template_breaker 宣告失效；\n"
            "3. `nodes/audit.py:306` 的 `factors.summary(..., top=3)` 会把它们当\n"
            "   「最高分因子」列进审计报告，污染审计展示。\n\n"
            "## 处置\n\n"
            "保留 %d 条可达（%s）；移除 %d 条不可达。原文件完整留档于此目录。\n"
            # 占位符顺序 = 文本出现顺序：① stamp（标题）② 前缀集合（判据段）
            # ③ 保留条数 ④ 保留键 ⑤ 移除条数。
            % (stamp, " / ".join(REACHABLE_PREFIXES), len(keep),
               ", ".join(sorted(keep)), len(drop)))

    tmp = LEDGER + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(keep, f, ensure_ascii=False, indent=1)
    os.replace(tmp, LEDGER)
    print()
    print("  已写盘：保留 %d 条；原文件归档于 %s" % (len(keep), arch))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
