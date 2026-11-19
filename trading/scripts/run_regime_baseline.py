#!/usr/bin/env python3
"""条件内评估基线 v2（裁定书《条件内评估 v2》D7/D8）—— 一条命令产出全部数字。

用法（生产根 `/home/ubuntu/trading`）::

    python3 scripts/run_regime_baseline.py                  # 扫全部主轮次目录
    python3 scripts/run_regime_baseline.py --dirs c14093,c14094,c14095,c14096
    python3 scripts/run_regime_baseline.py --max-cycle 14096

纪律
----
* **只读**：只读 `backtests/c<digits>/done.json` 与 `data/crypto_perp/{tf}/{sym}.csv`，
  **不写任何文件**（没有 `--out`；输出全在 stdout，便于贴进报告复核）。
* 不改任何门禁阈值、不引入新判据：分组/窗口/判定一律委托
  `agent/regime_eval.py`（其中 `_trade_stats` 来自 `backtest_lib`）。
* 两种分类口径**并列**给出，绝不静默替换：
    · 主口径 **B** `factor_combo.classify_market_states`（ER>=0.42）
      —— `state_gate` 在运行时**真正生效**的那一个（`factor_combo._post_synthesis`
      → `apply_regime_gating`），故评价与策略遵守的规则**同源**（裁定 1）；
    · 诊断口径 **A** `backtest_lib.state_labels`（ER>=0.35）
      —— `done.json` 里 `state_edge` 的口径，**诊断口径，不作判据**（裁定 1）。
  两者都在同一套窗口/归属/判定代码上跑（`regime_eval.compute_primary` /
  `regime_eval.compute`），所以两表之差**只**可能来自分类器，不来自实现。
* `inner_tpy_norm = inner_n / (在条件内停留的年数)`（裁定 4）；全窗归一的
  `inner_tpy_window` 只作**观测值**，不再作为否决依据。
* **输入只从冻结快照读**（地基第二块 R1）：`evolve` 每小时裁剪 `backtests/`，
  直接读 live 目录 ⇒ 下午就拿不到早上的输入，而脚本过去**不会报错**、只会
  对着别的数据再出一份数。故本脚本**不再扫 live `backtests/`**，而是：
    1. 用 `--snapshot DIR`（或环境变量 `TRADING_ANALYSIS_SNAPSHOT`）指定冻结快照，
       省略时取搜索面里**最新**的一份（`analysis_inputs.discover`）；
    2. 点名的 cycle 不在快照里 ⇒ **exit 3 + 「输入已丢失」**（绝不静默跳过）；
    3. 快照的 `window_rows` 与当前代码不一致 ⇒ **exit 3**（口径漂了就不可比）。
  先冻结再分析：
      python3 scripts/freeze_snapshot.py            # 产出 docs/delivery/snapshot_<tag>/
      python3 scripts/run_regime_baseline.py        # 自动用最新快照
* 产物头部带 R3 溯源四字段（`generated_at` / `source_head` / `input_snapshot` /
  `script`），并**原样披露**快照与 live 的差集（`live` 有几轮没被冻结）。
"""
import argparse
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
if AGENT not in sys.path:
    sys.path.insert(0, AGENT)

import backtest_lib  # noqa: E402
import config  # noqa: E402
import factor_combo  # noqa: E402
import regime_eval  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analysis_inputs as ai  # noqa: E402  输入只走这一条路（R1）

SCRIPT_PATH = os.path.abspath(__file__)

E_GATE_MIN = 0.20              # 与 `evolve_gate` 的 VALIDATE_RULE["min_expectancy_r"] 同值（只做对照，不参与判定）
TPY_MIN = regime_eval.TPY_NORM_GATE   # 120：与门禁 TPY 线同值（只做对照，不参与判定）


# ──────────────────────────────────────────────────────────────────────────────
# 只读 IO
# ──────────────────────────────────────────────────────────────────────────────
def _scan_dirs(snap, dirs_opt, max_cycle):
    """要评估的 cycle 清单 —— **只来自冻结快照**（R1：不碰 live `backtests/`）。

    主轮次 = 快照里的 `c<digits>`（快照在冻结时就已排除 `-opt/-ctrl/-challenge`
    衍生目录，口径与旧实现一致，见 `freeze_snapshot.live_cycles`）。

    点名了快照里没有的 cycle ⇒ `InputLostError`（**不跳过、不静默降级**）：
    「少算了 4 轮」与「算了 6 轮」在产物上必须长得不一样。
    """
    have = snap.cycle_ids()
    if dirs_opt:
        want = [x.strip() for x in dirs_opt.split(",") if x.strip()]
        ai.require_cycles(snap, [int(w[1:]) if w[0] in "cC" else int(w) for w in want])
        names = set(want)
        cyc_list = [c for c in have if ("c%d" % c) in names]
    else:
        cyc_list = list(have)
    if max_cycle is not None:
        cyc_list = [c for c in cyc_list if c <= max_cycle]
    return [("c%d" % c, c) for c in sorted(cyc_list)]


def _check_windows(snap, pairs):
    """快照记录的 `window_rows` 必须与当前代码一致，否则口径漂了 ⇒ **拒绝出数**。

    为什么 fail-closed：`window` 变了而输入没变，等于拿旧数据按新口径算 ——
    数字看着正常、其实两套语义混在一张表里（D-071 的同类失效）。
    """
    recorded = (snap.manifest.get("windows") or {}) if isinstance(snap.manifest, dict) else {}
    diffs = []
    for _sym, tf in sorted(set(pairs)):
        was = recorded.get(str(tf))
        now = config.window_rows(str(tf))
        if was is not None and int(was) != int(now):
            diffs.append("%s: 快照=%s 当前=%s" % (tf, was, now))
    if diffs:
        raise ai.InputLostError(
            "**输入口径已漂移**：快照冻结时的 `config.window_rows` 与当前代码不一致（%s）。\n"
            "旧快照按旧口径切片、新代码按新口径解释 ⇒ 混算出来的数不可比、也不可复现。\n"
            "处置：重新冻结一份快照再分析（旧快照保留，作为历史证据）。\n%s"
            % ("；".join(diffs), ai.freeze_hint()))


_frame_cache = {}


def _load_frame(snap, sym, tf):
    """读**快照里冻结的**行情窗口 → 回测 search 段的三条序列。

    与旧实现（读 `data/crypto_perp/{tf}/{sym}.csv` 再截尾窗）**同源同口径**：
    `freeze_snapshot.slice_market` 用的就是 `config.window_rows(tf)` 截的同一批行，
    `regime_eval.search_rows` 的截断照旧在这里做。差别只有一个 —— 行是**冻结的**，
    不会随着 prefetch 追加而滑动，故重跑逐位相同。
    """
    key = (sym, tf)
    if key in _frame_cache:
        return _frame_cache[key]
    rows = snap.read_bars_rows(sym, tf)      # 缺失/被篡改 ⇒ 抛 InputLostError
    rows = regime_eval.search_rows(rows)
    frame = ([float(r["close"]) for r in rows],
             [float(r["high"]) for r in rows],
             [float(r["low"]) for r in rows])
    _frame_cache[key] = frame
    return frame


_labels_cache = {}


def _load_labels(snap, sym, tf):
    """按 (sym, tf) 缓存两套分类器的标签（一次算好，逐候选复用）。

    与"逐候选重新 `classify`"**逐位等价**：标签只依赖 `closes`（`highs/lows` 不参与），
    同一份 frame 下重复调用返回同一结果。缓存只是省掉 O(候选数) 次全序列扫描
    （5m 满窗 8.9 万 bar，实测逐候选重算是本脚本 2 分钟耗时的主因）。
    """
    key = (sym, tf)
    if key in _labels_cache:
        return _labels_cache[key]
    closes, highs, lows = _load_frame(snap, sym, tf)
    pair = (regime_eval.classify_factor_combo(closes, highs, lows),   # B 主口径
            regime_eval.classify(closes, highs, lows))                # A 诊断口径
    _labels_cache[key] = pair
    return pair


def _tpy_norm(tag):
    """`inner_tpy_norm`（B 标签有；A 标签是 v1 结构、只有同式的 `inner_tpy`）。"""
    v = tag.get("inner_tpy_norm")
    return v if v is not None else tag.get("inner_tpy")


def _pct(vals, q):
    """线性插值分位（numpy 默认口径）。空集返回 None。"""
    if not vals:
        return None
    s = sorted(vals)
    if len(s) == 1:
        return s[0]
    pos = (len(s) - 1) * float(q)
    lo = int(pos)
    hi = min(lo + 1, len(s) - 1)
    frac = pos - lo
    return s[lo] * (1.0 - frac) + s[hi] * frac


# ──────────────────────────────────────────────────────────────────────────────
# 扫描
# ──────────────────────────────────────────────────────────────────────────────
def _collect(snap, dirs, verbose=False):
    """返回 (rows, stats)。rows 每条 = 一条候选的评估记录（两种口径都在里面）。

    `st["done_sha1"]` 现在是**快照清单里记的 sha1**，不是现场算的 —— 现场算只能
    证明"此刻磁盘上是什么"，无法证明"与出数时是同一份"。
    """
    rows = []
    st = {
        "total": 0, "no_gate_key": 0, "gate_not_in_regimes": 0, "gated": 0,
        "frame_missing": 0, "dirs": [d for d, _c in dirs],
        "gate_hist": {}, "tpl_hist": {}, "tf_hist": {},
        "done_sha1": {d: snap.sha1_of(c) for d, c in dirs},
    }
    for name, cyc in dirs:
        done = snap.read_done(cyc)           # 逐文件校验 sha1；不符 ⇒ SnapshotIntegrityError
        for idx, r in enumerate(done.get("results") or []):
            if not isinstance(r, dict) or "error" in r:
                continue
            st["total"] += 1
            params = r.get("params") or {}
            gate = params.get("state_gate") if isinstance(params, dict) else None
            if gate is None:
                st["no_gate_key"] += 1
                continue
            if str(gate) not in regime_eval.REGIMES:
                st["gate_not_in_regimes"] += 1
                st["gate_hist"][str(gate)] = st["gate_hist"].get(str(gate), 0) + 1
                continue
            st["gated"] += 1
            st["gate_hist"][str(gate)] = st["gate_hist"].get(str(gate), 0) + 1
            st["tpl_hist"][str(r.get("template"))] = st["tpl_hist"].get(str(r.get("template")), 0) + 1
            st["tf_hist"][str(r.get("tf"))] = st["tf_hist"].get(str(r.get("tf")), 0) + 1
            sym, tf = str(r.get("symbol")), str(r.get("tf"))
            try:
                labels_b, labels_a = _load_labels(snap, sym, tf)
            except ai.InputLostError:
                raise        # 输入丢失/被篡改**不许**降级成"行情缺失跳过"（R1 的判据）
            except Exception as e:  # noqa: BLE001  单数据集缺失不拖垮全表
                st["frame_missing"] += 1
                if verbose:
                    print("[warn] %s@%s 行情不可用: %s: %s" % (sym, tf, type(e).__name__, e),
                          file=sys.stderr)
                continue
            # 主口径 B（裁定 1）：`factor_combo.classify_market_states` —— state_gate 真正生效的口径
            primary = regime_eval.compute_primary_with_labels(r, labels_b, str(gate))
            # 诊断口径 A：`backtest_lib.state_labels` —— **诊断口径，不作判据**
            diag = regime_eval.compute_with_labels(r, labels_a, str(gate))
            rows.append({
                "dir": name, "symbol": sym, "tf": tf, "template": r.get("template"),
                "gate": str(gate), "params": params,
                "key": regime_eval.candidate_key(r, idx),
                "full_E": float(r.get("expected_payoff_r") or 0.0),
                "full_pf": float(r.get("profit_factor") or 0.0),
                "full_tpy": float(r.get("trades_per_year") or 0.0),
                "full_trades": int(r.get("trades") or 0),
                "ppy": float(r.get("ppy") or 0.0),
                "primary": primary, "diag": diag,
            })
    return rows, st


# ──────────────────────────────────────────────────────────────────────────────
# 汇总
# ──────────────────────────────────────────────────────────────────────────────
def _summarize(rows, key):
    """对一种口径汇总（key = "primary"（B 主口径）/ "diag"（A 诊断口径））。"""
    ok = [x for x in rows if x[key]["status"] == "ok"]
    spec = [x for x in ok if x[key]["specificity_ok"]]
    e_ok = [x for x in spec if (x[key]["inner_E"] or 0.0) >= E_GATE_MIN]
    e_tpy = [x for x in e_ok if (_tpy_norm(x[key]) or 0.0) >= TPY_MIN]
    pf_spec = [x[key]["inner_pf"] for x in spec if x[key]["inner_pf"] is not None]
    pf_all = [x[key]["inner_pf"] for x in ok if x[key]["inner_pf"] is not None]
    # 观测值：全窗归一的 TPY（**不再作为否决依据**）
    e_tpy_win = [x for x in e_ok if (x[key]["inner_tpy_window"] or 0.0) >= TPY_MIN]
    zero_loss_blocked = [
        x for x in ok
        if (x[key]["inner_n"] >= 30 and x[key]["inner_zero_loss"]
            and (x[key]["inner_E"] or 0.0) > 0.0 and not x[key]["specificity_ok"])
    ]
    # 「门控到底约束了多少成交」——inner 占评估窗成交的比例（诊断：state_gate 是
    # 方向门，但 `_persist_direction` + 止损后任意 bar 重入会让仓位跨过行情切换）
    inner_share = [x[key]["inner_n"] / float(x[key]["trades_window"])
                   for x in ok if x[key]["trades_window"] > 0]
    gate_time_share = [x[key]["inner_bars"] / float(x[key]["n_bars"] - x[key]["warm"])
                       for x in ok if x[key]["n_bars"] > x[key]["warm"]]
    return {
        "ok": ok, "spec": spec, "e_ok": e_ok, "e_tpy": e_tpy,
        "e_tpy_win": e_tpy_win, "pf_spec": pf_spec, "pf_all": pf_all,
        "zero_loss_blocked": zero_loss_blocked,
        "inner_share": inner_share, "gate_time_share": gate_time_share,
        "full_e_ok": [x for x in ok if x["full_E"] >= E_GATE_MIN],
        "full_e_ok_in_spec": [x for x in spec if x["full_E"] >= E_GATE_MIN],
        "full_pf_above1": [x for x in ok if x["full_pf"] > 1.0],
        "frame_agree": [x for x in ok if x[key]["trades_window"] == x[key]["trades_reported"]],
        "insufficient": [x for x in rows if x[key]["status"] == "insufficient"],
    }


def _fmt(v, nd=2):
    if v is None:
        return "—"
    if isinstance(v, float):
        return ("%%.%df" % nd) % v
    return str(v)


def _table(title, s, st, key):
    lines = ["### %s" % title, "",
             "| 项 | 值 |", "|---|---|"]
    lines.append("| 扫描候选总数（主轮次目录） | **%d** |" % st["total"])
    lines.append("| 其中带有效 `state_gate`（∈REGIMES） | **%d** |" % st["gated"])
    lines.append("| 其中 `state_gate=vol_squeeze`（no_gate，不评估） | %d |" % st["gate_not_in_regimes"])
    lines.append("| 其中无 `state_gate` | %d |" % st["no_gate_key"])
    lines.append("| 行情缺失跳过 | %d |" % st["frame_missing"])
    lines.append("| 可评估（`status=ok`） | **%d** |" % len(s["ok"]))
    lines.append("| `insufficient`（口径不可复现/样本不足） | %d |" % len(s["insufficient"]))
    lines.append("| **`specificity_ok=True`** | **%d** |" % len(s["spec"]))
    lines.append("| 其中 **`inner_E>=0.20`** ← 核心数字 | **%d** |" % len(s["e_ok"]))
    lines.append("| 其中 `inner_E>=0.20` 且 **`inner_tpy_norm>=120`** | **%d** |" % len(s["e_tpy"]))
    lines.append("| （同上，但 TPY 用全窗归一 = 观测值，不作判据） | %d |" % len(s["e_tpy_win"]))
    lines.append("| 条件内 pf P10/P50/P90（`specificity_ok` 集，n=%d） | %s / %s / %s |"
                 % (len(s["pf_spec"]), _fmt(_pct(s["pf_spec"], .10)),
                    _fmt(_pct(s["pf_spec"], .50)), _fmt(_pct(s["pf_spec"], .90))))
    lines.append("| 条件内 pf P10/P50/P90（全部可评估，n=%d） | %s / %s / %s |"
                 % (len(s["pf_all"]), _fmt(_pct(s["pf_all"], .10)),
                    _fmt(_pct(s["pf_all"], .50)), _fmt(_pct(s["pf_all"], .90))))
    lines.append("| 全样本 `E>=0.20`（同一批可评估候选，n=%d） | **%d** |"
                 % (len(s["ok"]), len(s["full_e_ok"])))
    lines.append("| 全样本 `E>=0.20`（限于 `specificity_ok` 的 %d 个） | %d |"
                 % (len(s["spec"]), len(s["full_e_ok_in_spec"])))
    lines.append("| 全样本 `PF>1.0`（同一批可评估候选） | %d |" % len(s["full_pf_above1"]))
    lines.append("| 零亏损被反作弊口径挡下（`inner_E>0` 但 PF=0.0） | %d |"
                 % len(s["zero_loss_blocked"]))
    lines.append("| 交易集一致性（`trades_window == result.trades`） | %d / %d |"
                 % (len(s["frame_agree"]), len(s["ok"])))
    lines.append("| 条件内成交占评估窗成交的比例 P10/P50/P90 | %s / %s / %s |"
                 % (_fmt(_pct(s["inner_share"], .10), 3), _fmt(_pct(s["inner_share"], .50), 3),
                    _fmt(_pct(s["inner_share"], .90), 3)))
    lines.append("| 条件成立的 bar 占评估窗的比例 P10/P50/P90 | %s / %s / %s |"
                 % (_fmt(_pct(s["gate_time_share"], .10), 3),
                    _fmt(_pct(s["gate_time_share"], .50), 3),
                    _fmt(_pct(s["gate_time_share"], .90), 3)))
    return lines


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="条件内评估基线 v2（只读；输入只从冻结快照读，见 R1）")
    ap.add_argument("--dirs", default=None,
                    help="逗号分隔的主轮次目录名（如 c14085,c14086）；缺省=快照内全部")
    ap.add_argument("--max-cycle", type=int, default=None, help="只扫 cycle <= 该值")
    ap.add_argument("--snapshot", default=None,
                    help="冻结快照目录（缺省=搜索面里最新的一份；环境变量 "
                         "TRADING_ANALYSIS_SNAPSHOT 亦可）")
    ap.add_argument("--verbose", action="store_true", help="把行情缺失等告警打到 stderr")
    args = ap.parse_args(argv)

    t0 = time.time()
    # ── R1：先拿可信输入。拿不到就 exit 3，**绝不**回退到 live backtests/ ──────
    try:
        snap = ai.resolve(args.snapshot)
        dirs = _scan_dirs(snap, args.dirs, args.max_cycle)
        if not dirs:
            print("快照 %s 里没有匹配的主轮次（检查 --dirs/--max-cycle）" % snap.root,
                  file=sys.stderr)
            return 2
        # 窗口口径按**快照已冻的行情对子**校验（不另做一遍全量 JSON 遍历：
        # 未冻结的对子会在 `_collect` 里由 read_bars_rows 直接抛「快照不全」）
        _check_windows(snap, snap.market_pairs())
        rows, st = _collect(snap, dirs, verbose=args.verbose)
    except ai.InputLostError as e:
        print("[输入已丢失] %s" % e, file=sys.stderr)
        return 3
    prim = _summarize(rows, "primary")
    diag = _summarize(rows, "diag")
    drift = ai.live_drift(snap)
    prov = ai.provenance(SCRIPT_PATH, snapshot=snap)

    print("# 条件内评估基线 v2（自动生成，勿手改数字）")
    print()
    print("\n".join(ai.header_lines(prov, note="脚本契约：只读；不写任何运行态文件")))
    print("- 耗时：%.1fs" % (time.time() - t0))
    print("- 扫描目录（%d 个，**全部来自快照**）：%s"
          % (len(st["dirs"]), ", ".join(st["dirs"])))
    print("- 快照 `fidelity=%s` / `integrity=%s` / `frozen_at=%s` / `source_head=%s`"
          % (snap.fidelity, snap.integrity, snap.frozen_at, snap.source_head))
    if snap.fidelity != "verbatim":
        print("- ⚠ **该快照是瘦身版（fidelity=%s）**：字段被裁过，数字只能与同版本快照比，"
              "**不得**当成全保真结果引用" % snap.fidelity)
    print("- 快照 vs live：live 现有 %d 轮，其中 **%d 轮未被冻结**（未纳入本表）%s；"
          "快照里 %d 轮已从 live 消失（被裁剪）"
          % (len(drift["live_cycles"]), len(drift["not_frozen"]),
             ("：%s" % ", ".join("c%d" % c for c in drift["not_frozen"][:12])) if drift["not_frozen"] else "",
             len(drift["gone_from_live"])))
    print("- 每个 cycle 的 `done.json` sha1（快照清单记的）：")
    for d in st["dirs"]:
        print("  - `%s` → `%s`" % (d, st["done_sha1"][d]))
    print("- 冻结的行情窗口：%s"
          % ", ".join("%s@%s(rows=%d)" % (e["symbol"], e["tf"], e["rows"])
                      for e in (snap.manifest.get("market") or [])))
    print("- 带门控候选的周期分布：%s" % (st["tf_hist"] or {}))
    print("- 带门控候选的模板分布：%s" % (st["tpl_hist"] or {}))
    print("- 带门控候选的状态门分布：%s" % (st["gate_hist"] or {}))
    print()

    print("\n".join(_table(
        "表 1 · **主口径 B**：`factor_combo.classify_market_states`"
        "（ER>=0.42，= `state_gate` 运行时真源；裁定 1 指定为判据口径）",
        prim, st, "primary")))
    print()
    print("\n".join(_table(
        "表 2 · **诊断口径 A，不作判据**：`backtest_lib.state_labels`"
        "（ER>=0.35，= `done.json:state_edge` 口径；裁定 1 降级为诊断）",
        diag, st, "diag")))
    print()

    # ── v2 对账：两套口径并列 + 交集 ──────────────────────────────────────
    pk = set(x["key"] for x in prim["e_ok"])
    dk = set(x["key"] for x in diag["e_ok"])
    pt = set(x["key"] for x in prim["e_tpy"])
    dt = set(x["key"] for x in diag["e_tpy"])
    print("## v2 对账（裁定 1 / 裁定 4）：A 口径 vs B 口径并列")
    print()
    print("| 项 | B 主口径（判据） | A 诊断口径（不作判据） |")
    print("|---|---|---|")
    print("| 可评估 | %d | %d |" % (len(prim["ok"]), len(diag["ok"])))
    print("| `specificity_ok=True` | **%d** | %d |" % (len(prim["spec"]), len(diag["spec"])))
    print("| **`inner_E>=0.20`** | **%d** | %d |" % (len(prim["e_ok"]), len(diag["e_ok"])))
    print("| **`inner_E>=0.20` 且 `inner_tpy_norm>=120`** | **%d** | %d |"
          % (len(prim["e_tpy"]), len(diag["e_tpy"])))
    print("| （观测值）同上门槛但 TPY 用全窗归一 | %d | %d |"
          % (len(prim["e_tpy_win"]), len(diag["e_tpy_win"])))
    print("| 全样本 `E>=0.20`（同一批可评估候选） | %d | %d |"
          % (len(prim["full_e_ok"]), len(diag["full_e_ok"])))
    print()
    print("- 两口径 `inner_E>=0.20` 的**交集**：**%d** 条（B=%d / A=%d，并集 %d）"
          % (len(pk & dk), len(pk), len(dk), len(pk | dk)))
    print("- 两口径 `inner_E>=0.20 且 inner_tpy_norm>=120` 的**交集**：**%d** 条（B=%d / A=%d）"
          % (len(pt & dt), len(pt), len(dt)))
    print("- 只在 B 出现（仅主口径召回）：%d 条；只在 A 出现（仅诊断口径召回）：%d 条"
          % (len(pk - dk), len(dk - pk)))
    print("- 口径差（`specificity_ok` 结论不一致）：%d 条"
          % len([x for x in rows if x["primary"]["specificity_ok"] != x["diag"]["specificity_ok"]]))
    print()

    # ── 核心问答 ──────────────────────────────────────────────────────────
    print("## 核心问答：改成条件内评估后，通过 E 门的候选从几变成几")
    print()
    print("- 全样本口径（`result.expected_payoff_r >= 0.20`，同一批可评估候选）：**%d**"
          % len(prim["full_e_ok"]))
    print("- 条件内口径（`specificity_ok=True` 且 `inner_E>=0.20`）：**%d**（B 主口径）／%d（A 诊断口径）"
          % (len(prim["e_ok"]), len(diag["e_ok"])))
    print("- 再加 `inner_tpy_norm>=120`（裁定 4 的新口径）：**%d**（B）／%d（A）"
          % (len(prim["e_tpy"]), len(diag["e_tpy"])))
    print("- 覆盖率：带门控 %d 条中可评估 %d 条（%.1f%%），其余见 `insufficient` 明细"
          % (st["gated"], len(prim["ok"]),
             100.0 * len(prim["ok"]) / max(st["gated"], 1)))
    print("- 两个集合不相交？全样本 `E>=0.20` 的 %d 条里，同时 `specificity_ok=True` 的 **%d** 条"
          "（B）/%d 条（A）"
          % (len(prim["full_e_ok"]), len(prim["full_e_ok_in_spec"]),
             len(diag["full_e_ok_in_spec"])))
    fe = sorted(x["full_E"] for x in prim["spec"])
    print("- `specificity_ok` 集的全样本 E：P50=%s / max=%s（门槛 0.20）"
          % (_fmt(_pct(fe, .50), 3), _fmt(fe[-1] if fe else None, 3)))
    print()

    # ── B 主口径的逐条明细（裁定 4 要求：这 3 条的 inner_tpy_norm 与是否 >=120）──
    print("## 明细 · B 主口径 `inner_E>=0.20` 的候选（逐条可复核）")
    print()
    if prim["e_ok"]:
        print("| dir | symbol | tf | gate | inner_n | outer_n | inner_pf | outer_pf | inner_E | "
              "**inner_tpy_norm** | ≥120? | inner_tpy(全窗·观测) | specificity_ok |")
        print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
        for x in sorted(prim["e_ok"], key=lambda y: -(y["primary"]["inner_E"] or 0)):
            t = x["primary"]
            norm = t["inner_tpy_norm"]
            print("| %s | %s | %s | %s | %d | %d | %s | %s | %s | **%s** | **%s** | %s | %s |" % (
                x["dir"], x["symbol"], x["tf"], x["gate"], t["inner_n"], t["outer_n"],
                _fmt(t["inner_pf"]), _fmt(t["outer_pf"]), _fmt(t["inner_E"], 3),
                _fmt(norm, 1), "是" if (norm or 0) >= TPY_MIN else "否",
                _fmt(t["inner_tpy_window"], 1), t["specificity_ok"]))
        print()
        print("全样本 TPY（`result.trades_per_year`，门禁现行分母）供对照：%s"
              % ", ".join("%s@%s=%s" % (x["symbol"], x["tf"], _fmt(x["full_tpy"], 1))
                          for x in sorted(prim["e_ok"], key=lambda y: -(y["primary"]["inner_E"] or 0))))
        print()
        n_ge = sum(1 for x in prim["e_ok"] if (x["primary"]["inner_tpy_norm"] or 0) >= TPY_MIN)
        print("⇒ 这 **%d** 条里，`inner_tpy_norm>=120` 的 **%d** 条；被 TPY 归一挡下的 **%d** 条。"
              % (len(prim["e_ok"]), n_ge, len(prim["e_ok"]) - n_ge))
    else:
        print("（无）")
    print()

    # ── 两口径交集逐条（谁只在 B、谁只在 A）────────────────────────────────
    e_by_key = {x["key"]: x for x in rows}
    both = sorted(pk & dk)
    if both or (pk - dk) or (dk - pk):
        print("## 两口径 `specificity_ok=True` 且 `inner_E>=0.20`（e_ok 集）的成员逐条")
        print()
        print("| 归属 | dir | symbol | tf | gate | B・spec | B・inner_E | B・inner_tpy_norm | "
              "A・spec | A・inner_E | A・inner_tpy_norm |")
        print("|---|---|---|---|---|---|---|---|---|---|---|")
        for grp, ks in (("交集", both), ("只在 B(主)", sorted(pk - dk)), ("只在 A(诊断)", sorted(dk - pk))):
            for k in ks:
                x = e_by_key[k]
                p, d = x["primary"], x["diag"]
                print("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
                    grp, x["dir"], x["symbol"], x["tf"], x["gate"],
                    p.get("specificity_ok"), _fmt(p.get("inner_E"), 3), _fmt(_tpy_norm(p), 1),
                    d.get("specificity_ok"), _fmt(d.get("inner_E"), 3), _fmt(_tpy_norm(d), 1)))
        print()

    # 全样本 E>=0.20 的候选是谁（与条件内召回集合做对照）
    print("## 全样本 `E>=0.20` 的候选（判据只看 `result.expected_payoff_r`，不看 `specificity_ok`）")
    print()
    if prim["full_e_ok"]:
        print("| dir | symbol | tf | gate | 全样本E | 全样本PF | 全样本TPY | inner_n | inner_E(B) | specificity_ok(B) |")
        print("|---|---|---|---|---|---|---|---|---|---|")
        for x in sorted(prim["full_e_ok"], key=lambda y: -y["full_E"]):
            t = x["primary"]
            print("| %s | %s | %s | %s | %s | %s | %s | %d | %s | %s |" % (
                x["dir"], x["symbol"], x["tf"], x["gate"], _fmt(x["full_E"], 3),
                _fmt(x["full_pf"]), _fmt(x["full_tpy"], 1), t["inner_n"],
                _fmt(t["inner_E"], 3), t["specificity_ok"]))
    else:
        print("（无）")
    print()

    # 不可评估的原因分布（不掩饰）
    if prim["insufficient"]:
        print("## `insufficient` 明细（B 主口径，共 %d 条）" % len(prim["insufficient"]))
        print()
        kinds = {}
        for x in prim["insufficient"]:
            note = str(x["primary"]["note"]).split("（")[0]
            kinds[note] = kinds.get(note, 0) + 1
        for k, v in sorted(kinds.items(), key=lambda kv: -kv[1]):
            print("- %s：%d 条" % (k, v))
        print()
        print("| dir | symbol | tf | gate | 说明 |")
        print("|---|---|---|---|---|")
        for x in prim["insufficient"]:
            print("| %s | %s | %s | %s | %s |" % (
                x["dir"], x["symbol"], x["tf"], x["gate"], x["primary"]["note"]))
        print()
    print("- 总耗时：%.1fs" % (time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
