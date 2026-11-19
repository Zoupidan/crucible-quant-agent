"""回测节点：拉起独立 Worker 子进程执行本批策略（进程隔离）。

每批一个全新 python 子进程，跑完即销毁；父进程带硬超时强杀。
"""
import logging
import os
import subprocess
import sys

import config
from config import BACKTEST_TIMEOUT_S, D_BACKTESTS, D_STRATEGIES
from state import read_json

log = logging.getLogger("backtest")

AUTH_SIDECAR_SUFFIX = ".auth.json"


def _read_auth_sidecar(cycle):
    """读授权集侧车（R4 §8-5/§8-6，2026-10-30）：**backtest 不得自解析**。

    返回 `(authorized|None, status)`，status ∈ `ok / missing_initial / missing_after`。

    为什么不能在这里调 `select_for_cycle`：本函数与 `_gate_authorized_symbols` 原本
    各自解析一次，而 strategy 与 backtest 是**两个进程**；`agent.env` 若在中间被改
    （c13853 实测 22:16:10），两侧看到不同授权集 ⇒ 丢弃 11/22 但 22 行全入台账。
    现改为只读 strategy 落盘的侧车。

    缺失语义（R4 §8-5）：
      · `missing_initial`：侧车不存在且**上一轮也没有** ⇒ 首次引导（刚部署 / `--reset`
        归 cycle 1）⇒ 调用方关闭门控并置 `universe_ok=unknown`，**不得 raise**
        （否则部署后必炸、`--reset` 必炸）；
      · `missing_after`：侧车不存在但**上一轮有** ⇒ 异常缺失（被删 / 写失败）⇒ 调用方 raise。

    R4 实测裁剪在 `evolve.py:533-542`，pattern `c\\d+\\.json` **不匹配**
    `cNNNN.auth.json`（`re.match` 返回 None）⇒ 侧车永不被裁，故"缺失"只可能是上述两种。
    """
    p = D_STRATEGIES / ("c%03d%s" % (int(cycle), AUTH_SIDECAR_SUFFIX))
    rec = None
    try:
        if p.exists():
            rec = read_json(p)
    except Exception as e:  # noqa: BLE001
        log.warning("[d055-auth] 侧车读取失败 cycle=%s: %s: %s",
                    cycle, type(e).__name__, e)
        rec = None
    if isinstance(rec, dict) and rec.get("symbols"):
        return sorted(str(s) for s in rec["symbols"]), "ok"
    prev_p = D_STRATEGIES / ("c%03d%s" % (int(cycle) - 1, AUTH_SIDECAR_SUFFIX))
    if prev_p.exists():
        return None, "missing_after"
    return None, "missing_initial"


def _record_trials_ledger(state, prev, outdir, authorized=None):
    """把本批**所有已算出绩效指标**的候选写入试验台账（DSR 门禁 N/V 的测量来源）。

    为什么落在这一层：done.json 的 `results` 是本轮**完整**试验集——包含随后会被
    challenge/optimize 的性能型 pre-gate（TPY>=120、E>=E_GATE、赔率>=P_FLOOR）丢弃的候选。
    这些候选的夏普已被算出并参与了横截面比较，按 Bailey & Lopez de Prado (2014) 属于
    E[max] 的候选集，必须计入 N；漏记正是 PBO 论文 §5.2 所称 "file drawer problem"，
    会**系统性低估**过拟合（file-drawer 偏差方向已知：乐观）。

    台账故障绝不可阻断回测主链路——此处只吞异常并告警。DSR 门禁自身的
    trials_ledger.derive_dsr_inputs() 带独立 fail-loud 护栏，不会因此静默放松。
    """
    try:
        import trials_ledger
        summary = trials_ledger.record_results(
            prev.get("results"), cycle=state.get("cycle"), stage="backtest",
            source=outdir.name, universe_symbols=authorized)
        agg = trials_ledger.aggregate()
        log.info("[DSR] 试验台账登记 %d 条(本批) / 累计N=%d / 保留样本=%d / 已裁剪=%d / "
                 "var_raw=%.4f var_robust=%s (winsor_diag=%s) n_nonzero=%d",
                 summary.get("recorded", 0), agg.get("n", 0), agg.get("n_retained", 0),
                 agg.get("n_pruned", 0), agg.get("var_raw", 0.0),
                 (("%.4f" % agg["var_robust"]) if agg.get("var_robust") is not None else "n/a"),
                 (("%.4f" % agg["var_winsor"]) if agg.get("var_winsor") is not None else "n/a"),
                 agg.get("n_nonzero", 0))
    except Exception as e:  # noqa: BLE001  台账是旁路记账，不得影响回测
        log.warning("[DSR] 试验台账登记失败(不阻断回测主链路): %s: %s",
                    type(e).__name__, e)

def _gate_authorized_symbols(results, cycle, authorized=None):
    """宇宙准入门控：只放行当轮授权标的的结果（D-055，2026-09-22）。

    R4 §8-6/§8-7（2026-10-30）：授权集由调用方**传入**（来自 `_read_auth_sidecar`），
    本函数**不再自解析授权集**——否则它就是第 5 个时变调用点。

    `authorized is None` = 首次引导（见 `_read_auth_sidecar`）：**门控关闭**、放行全部、
    且调用方须把 `universe_ok` 记为 `unknown`（绝不记 `false`，否则 32,205 行历史被伪造）。

    返回 `(kept, dropped_symbols, authorized_symbols)`。
    """
    if authorized is None:
        log.error("[d055-auth] 授权集未知（侧车缺失·首次引导）：本 cycle 门控关闭，"
                  "放行全部 %d 条结果；universe_ok=unknown，不得据此判定越界",
                  len(results))
        return list(results), [], set()
    authorized = set(str(s) for s in authorized)
    kept = [r for r in results if str(r.get("symbol")) in authorized]
    dropped = sorted({str(r.get("symbol")) for r in results} - authorized)
    if dropped:
        log.warning("[d055] 宇宙门控丢弃 %d/%d 条非当轮授权标的结果（授权=%s，丢弃=%s）",
                    len(results) - len(kept), len(results),
                    sorted(authorized), dropped[:8])
    return kept, dropped, authorized

def run(state, ctx):
    specs_path = D_STRATEGIES / f"c{state['cycle']:03d}.json"
    outdir = D_BACKTESTS / f"c{state['cycle']:03d}"
    outdir.mkdir(parents=True, exist_ok=True)
    done = outdir / "done.json"
    prev = read_json(done)
    if not (prev and prev.get("done") and prev.get("ok", 0) > 0):
        # 断点续跑：仅当已有"成功过的完整批次"才复用，失败批次重跑
        proc = subprocess.Popen(
            [sys.executable, os.path.join(os.path.dirname(os.path.dirname(
                os.path.abspath(__file__))), "worker.py"),
             str(specs_path), str(outdir)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            start_new_session=True)
        try:
            _out, err = proc.communicate(timeout=BACKTEST_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            # 杀整个进程组：Pool 孙进程不杀会变孤儿继续吃内存，放大后续批次不稳定
            import signal
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass
            _out, err = proc.communicate()
            raise RuntimeError(
                f"worker 超时({BACKTEST_TIMEOUT_S}s，已击杀进程组)；"
                f"stderr尾部: {(err or '')[-800:]}")
        if proc.returncode != 0:
            raise RuntimeError(f"worker exit={proc.returncode}: {err[-800:]}")
        prev = read_json(done)
    if not prev or not prev.get("done"):
        raise RuntimeError("worker 未产出 done.json")

    # 授权集：**只读侧车、只读一次**（R4 §8-6）。缺侧车按"上一轮有无"分诊（§8-5）。
    _authorized, _auth_status = _read_auth_sidecar(state.get("cycle", 0))
    if _auth_status == "missing_after":
        raise RuntimeError(
            "授权集侧车异常缺失（cycle=%s 无侧车但上一轮有）：疑似被删/写失败；"
            "拒绝回落自解析 `select_for_cycle`（那会成为第 5 个时变调用点）。"
            "处置：确认 strategies/ 目录与 strategy 阶段是否正常落盘后重试。"
            % state.get("cycle", 0))
    if _auth_status == "missing_initial":
        log.error("[d055-auth] 侧车缺失且上一轮也无（首次引导/`--reset`）：本 cycle "
                  "门控关闭、results 全放行、universe_ok=unknown（不得记 false）")

    # 试验台账：在"完整试验集"出现的第一现场登记（含后续被 pre-gate 丢弃者）。
    # R4 §8-6：同一份 _authorized 同时喂台账与门控，不得二次解析。
    _record_trials_ledger(state, prev, outdir, authorized=_authorized)

    # 宇宙准入门控（D-055）：只放行**当轮授权标的**的结果。
    # 授权集来自侧车（见 _read_auth_sidecar）；台账登记在门控之前完成（DSR 的 N 不受影响）。
    prev["results"], _dropped_syms, _authorized_kept = _gate_authorized_symbols(
        prev.get("results") or [], state.get("cycle", 0), authorized=_authorized)

    ok = [r for r in prev["results"] if "error" not in r]
    if not ok:
        # 全批失败时必须带出真实原因：worker 已把每条候选的报错写进 r["error"]，
        # 只报“数据不可用？”会把代码/配置类故障伪装成数据故障，导致误判与空转重试。
        errs = [str(r.get("error", "?")) for r in prev["results"]]
        uniq = []
        for e in errs:
            if e not in uniq:
                uniq.append(e)
        n_specs = int(prev.get("specs", 0) or 0)
        if n_specs == 0:
            raise RuntimeError(
                "本批spec为0(c%03d.json缺失或为空)——上游strategy节点未产出任何候选，"
                "backtest无输入，问题不在回测本身" % state["cycle"])
        if _dropped_syms and not prev["results"]:
            # 过滤后一无所剩 ⇒ spec 生成与回测两阶段见到了**不同的授权集**
            # （UNIVERSE_MODE/排程在两阶段之间突变）——真配置异常，fail-loud；
            # 不是"上游越界"，两阶段各自都在执行自己拿到的授权。
            raise RuntimeError(
                "宇宙门控丢弃全部%d条：当轮授权标的集与 spec 生成时不一致"
                "（现授权=%s，被丢弃=%s）——疑似 UNIVERSE_MODE/宇宙排程在 strategy"
                " 与 backtest 之间发生变更，属配置突变，非上游越界；请重跑本 cycle"
                " 或核对 drop-in env" % (
                    sum(1 for _ in _dropped_syms), sorted(_authorized),
                    sorted(_dropped_syms)[:8]))
        if not prev["results"]:
            raise RuntimeError(
                "worker产出done.json但results为空(0条，去重原因0类，specs=%d)："
                "worker静默丢弃全部候选，疑似worker内部异常或数据加载失败，"
                "请检查 %s 的输出日志" % (n_specs, outdir))
        raise RuntimeError(
            "本批全部回测失败(%d条，去重原因%d类，specs=%d，门控丢弃=%d)：%s" % (
                len(errs), len(uniq), n_specs, len(_dropped_syms),
                " | ".join(uniq[:3])[:800]))
    lines = [f"{r['template']}@{r['symbol']}@{r.get('tf', '1d')} p={r['params']}: "
             f"胜率{r.get('win_rate', 0):.0%} 盈亏比{r.get('profit_factor', 0)} "
             f"换手{r.get('trades_per_year', 0):.0f}单/年(均持{r.get('avg_hold_days', 0):.0f}天) "
             f"回撤{r.get('max_drawdown', 0):.0%} OOS_S{r.get('oos_sharpe')}" for r in ok]
    stat_valid = [r for r in ok if int(r.get("trades", 0) or 0) >= 100]
    if stat_valid:
        best = max(stat_valid, key=lambda r: (r.get("profit_factor", 0), r.get("win_rate", 0)))
        best_str = f"{best['template']}@{best['symbol']}@{best.get('tf','1d')} (n={best.get('trades')}) 胜率{best.get('win_rate', 0):.0%}/盈亏比{best.get('profit_factor', 0)}"
    else:
        best = max(ok, key=lambda r: (r.get("profit_factor", 0), r.get("win_rate", 0)))
        best_str = f"{best['template']}@{best['symbol']}@{best.get('tf','1d')} [⚠️小样本仅{best.get('trades')}笔] 胜率{best.get('win_rate', 0):.0%}/盈亏比{best.get('profit_factor', 0)}"

    # 条件内评估打标（DoD「条件内评估 v1」D2）：**只追加字段**，不改既有字段、不改门控行为。
    # 必须放在 results 定稿之后、返回之前（下游 analyze/门禁读到的就是带标的结果）。
    _attach_regime_tags(prev["results"], state.get("cycle"))
    # 条件内评估 v2（裁定 D6/D7/D8）：主口径升级为 factor_combo + 原子落盘侧车。
    # 旁路：**任何**异常只 log.warning，绝不阻断回测主链路（D6 硬约束；
    # 这里再包一层：侧车与打标都是旁路，不能因为它们把一轮回测报废）。
    try:
        _regime_eval_v2(prev["results"], state.get("cycle"), outdir)
    except Exception as e:  # noqa: BLE001  旁路绝不可拖垮主链路
        log.warning("[regime_eval] v2 侧车/主口径整体失败(不阻断回测主链路) cycle=%s: %s: %s",
                    state.get("cycle"), type(e).__name__, e)

    # 从 config 读取杠杆与目标风险参数（若可用）
    lev_cfg = getattr(config, "LEVERAGE_CONFIG", {})
    risk_cfg = getattr(config, "RISK_RULE", {})
    target_risk = lev_cfg.get("target_risk_pct", risk_cfg.get("target_risk_pct", 0.025))
    max_lev = lev_cfg.get("max_leverage", 100.0)

    return {
        "node": "backtest", "next": "analyze",
        "digest": (f"回测{prev['specs']}个/成功{prev['ok']}个/{prev['elapsed_s']}s → {outdir.name}/results.csv; "
                   f"目标风险{target_risk:.1%}/杠杆上限{max_lev:.0f}x; "
                   f"最佳: {best_str}"),
        "results": prev["results"], "outdir": str(outdir), "best": best,
        "detail": "\n".join(lines),
        "target_risk_pct": target_risk,
        "max_leverage": max_lev,
    }


# ==============================================================================
# 条件内评估打标（DoD「条件内评估 v1」D2，2026-10-31）—— **只追加字段**
#
# 为什么落在这层而不是 worker：本交付的可改文件清单只允许追加 `nodes/backtest.py`
# （`worker.py` 不在其中）。这里按 (symbol, tf) **每个数据集只加载一次行情**，算完
# 标签即释放，峰值内存 ≈ 一个数据集的 closes/highs/lows（5m 满窗 105k×3 个 float）。
# worker 刚跑完同一批数据集 ⇒ `data.get_bars` 命中窗口快路径，不联网、不刷新缓存。
#
# 三条纪律：
#   ① 只**新增**键 `regime_eval`，绝不删除/覆盖既有字段；
#   ② 不写任何运行态文件（`done.json` **原样保留**，一个字节都不动）——理由：单个
#      `done.json` 实测 26~39 MB（`trades_detail` 占绝大部分），为落一个 ~300B 的标签把它
#      整份重写一遍，代价与风险都不成立；且本轮没有任何消费方（门禁接入是下一阶段，需
#      `guard.grant`）。离线复算走 `scripts/run_regime_baseline.py`（从 `done.json` + CSV
#      重算同一份标签），节点只在内存里给本轮结果打标；
#   ③ 打标是旁路：任何异常只告警、绝不阻断回测主链路（与 `_record_trials_ledger`
#      同一条纪律）。
# 逃生开关：环境变量 `TRADING_REGIME_TAG=0` 可整体关闭（只读 env，不改 config、
# 不动任何门禁阈值）。
# ==============================================================================
REGIME_TAG_ENV = "TRADING_REGIME_TAG"


def _regime_tag_enabled():
    """打标开关（默认开）。只读 env，不改任何配置真源。"""
    return str(os.environ.get(REGIME_TAG_ENV, "1")).strip().lower() not in (
        "0", "off", "false", "no")


def _attach_regime_tags(results, cycle=None):
    """给 `results` 追加条件内/外指标字段 `regime_eval`（只追加，不覆盖既有键）。

    归属与门控同源：`regime_eval.classify` → `factor_combo.classify_market_states`
    （= `state_gate` 实际生效时用的那个分类器），交易按**入场 bar** 归属
    （DoD §2 归属判据）。返回打标条数（纯诊断，调用方不得据此改变管线行为）。
    """
    if not _regime_tag_enabled():
        log.info("[regime_eval] 打标关闭(%s=0)，跳过 cycle=%s", REGIME_TAG_ENV, cycle)
        return 0
    try:
        import regime_eval
        import data
    except Exception as e:  # noqa: BLE001  旁路模块不可用不得阻断回测
        log.warning("[regime_eval] 模块不可用，跳过打标: %s: %s", type(e).__name__, e)
        return 0
    gated = {}
    for r in results or []:
        if not isinstance(r, dict) or "error" in r:
            continue
        p = r.get("params") or {}
        gate = p.get("state_gate") if isinstance(p, dict) else None
        if gate is None or str(gate) not in regime_eval.REGIMES:
            continue
        gated.setdefault((str(r.get("symbol")), str(r.get("tf"))), []).append((r, str(gate)))
    if not gated:
        log.info("[regime_eval] cycle=%s 无有效门控候选，跳过打标", cycle)
        return 0
    tagged = 0
    for (sym, tf), items in sorted(gated.items()):
        try:
            rows, note = data.get_bars(sym, tf, window=config.window_rows(tf))
            if not rows:
                raise RuntimeError("行情不可用(%s)" % (note,))
            rows = regime_eval.search_rows(rows)
            closes = [float(x["close"]) for x in rows]
            highs = [float(x["high"]) for x in rows]
            lows = [float(x["low"]) for x in rows]
        except Exception as e:  # noqa: BLE001  单数据集失败不拖累其他数据集
            log.warning("[regime_eval] %s@%s 行情不可用，本数据集跳过打标: %s: %s",
                        sym, tf, type(e).__name__, e)
            continue
        for r, gate in items:
            try:
                r["regime_eval"] = regime_eval.compute(r, closes, highs, lows, gate)
                tagged += 1
            except Exception as e:  # noqa: BLE001  单条失败不影响其他候选
                log.warning("[regime_eval] %s@%s 打标失败: %s: %s",
                            sym, tf, type(e).__name__, e)
        del rows, closes, highs, lows
    log.info("%s cycle=%s 打标 %d 条 / 门控候选 %d 条 / 数据集 %d 个",
             regime_eval.digest(results), cycle, tagged,
             sum(len(v) for v in gated.values()), len(gated))
    return tagged



# ==============================================================================
# 条件内评估 v2（2026-10-31 裁定书 D6/D7/D8）—— **纯追加**，不改上面任何一行
#
# 为什么追加而不是改上面那三行：
#   ① 硬约束「`regime_eval.py` 与测试只允许追加」+ v1 DoD §A「`backtest.py` 的 diff
#      只有追加（除新增调用行）」⇒ 本段**一行旧代码都没动**，只在 `run()` 里多一行调用；
#   ② v1 的 `_attach_regime_tags`（A 口径）保持原样继续跑，其标签原样搬到
#      `regime_eval_diag`（**诊断口径，不作判据**），主口径 `regime_eval` 由本段覆盖；
#   ③ 代价是同一批行情被加载两次（实测 9 个数据集 +4.6s 读盘 / +1.0s B 分类，
#      单轮 ~12 分钟 ⇒ 单轮开销 <1%）。换来的是"旧代码逐字未改"，可审计性优先。
#
# 三条纪律（与 v1 同一条）：
#   ① 只新增键 `regime_eval` / `regime_eval_diag`，绝不删除/覆盖既有字段；
#   ② **不重写 `done.json`**（26~44MB，为 ~10KB 标签整份重写不成立）；标签落**侧车**
#      `backtests/c<cycle>/regime_eval.json`（原子写，复用 `state.write_json_atomic`）；
#   ③ 旁路：任何异常只 `log.warning` 可见化，绝不阻断回测主链路、绝不静默 except pass。
# 逃生开关与 v1 同一个：`TRADING_REGIME_TAG=0` 可整体关闭（含侧车）。
# ==============================================================================
REGIME_SIDECAR_NAME = "regime_eval.json"


def _keep_diag(r):
    """把 v1 的 A 口径标签原样搬进 `regime_eval_diag`（诊断口径，不作判据）。"""
    tag = r.get("regime_eval")
    if isinstance(tag, dict):
        tag.setdefault("classifier", "state_labels")
        r["regime_eval_diag"] = tag


def _regime_primary_tags(results, cycle=None):
    """D7：把内存标签从 A 口径升级为 B 口径（主口径），A 原样留作诊断。

    返回升级条数（纯诊断，调用方不得据此改变管线行为）。
    """
    if not _regime_tag_enabled():
        log.info("[regime_eval] 打标关闭(%s=0)，跳过主口径升级 cycle=%s",
                 REGIME_TAG_ENV, cycle)
        return 0
    try:
        import regime_eval
        import data
    except Exception as e:  # noqa: BLE001  旁路模块不可用不得阻断回测
        log.warning("[regime_eval] 主口径模块不可用，跳过升级 cycle=%s: %s: %s",
                    cycle, type(e).__name__, e)
        return 0
    gated = {}
    for r in results or []:
        if not isinstance(r, dict) or "error" in r:
            continue
        p = r.get("params") or {}
        gate = p.get("state_gate") if isinstance(p, dict) else None
        if gate is None or str(gate) not in regime_eval.REGIMES:
            continue
        gated.setdefault((str(r.get("symbol")), str(r.get("tf"))), []).append((r, str(gate)))
    if not gated:
        log.info("[regime_eval] cycle=%s 无有效门控候选，主口径无需升级", cycle)
        return 0
    upgraded = 0
    for (sym, tf), items in sorted(gated.items()):
        try:
            rows, note = data.get_bars(sym, tf, window=config.window_rows(tf))
            if not rows:
                raise RuntimeError("行情不可用(%s)" % (note,))
            rows = regime_eval.search_rows(rows)
            closes = [float(x["close"]) for x in rows]
            highs = [float(x["high"]) for x in rows]
            lows = [float(x["low"]) for x in rows]
        except Exception as e:  # noqa: BLE001  单数据集失败不拖累其他数据集
            log.warning("[regime_eval] %s@%s 行情不可用，主口径无法评估：本数据集 %d 条"
                        "标记 insufficient: %s: %s", sym, tf, len(items), type(e).__name__, e)
            for r, gate in items:
                _keep_diag(r)
                r["regime_eval"] = regime_eval.primary_blank(
                    gate, "行情不可用(%s: %s)" % (type(e).__name__, e))
            continue
        try:
            labels = regime_eval.classify_factor_combo(closes, highs, lows)
        except Exception as e:  # noqa: BLE001  分类器失败同上，不阻断
            log.warning("[regime_eval] %s@%s 主口径分类器失败，本数据集 %d 条标记 "
                        "insufficient: %s: %s", sym, tf, len(items), type(e).__name__, e)
            for r, gate in items:
                _keep_diag(r)
                r["regime_eval"] = regime_eval.primary_blank(
                    gate, "主口径分类器失败(%s: %s)" % (type(e).__name__, e))
            continue
        for r, gate in items:
            _keep_diag(r)
            try:
                r["regime_eval"] = regime_eval.compute_primary_with_labels(r, labels, gate)
                upgraded += 1
            except Exception as e:  # noqa: BLE001  单条失败不影响其他候选
                log.warning("[regime_eval] %s@%s 主口径打标失败: %s: %s",
                            sym, tf, type(e).__name__, e)
                r["regime_eval"] = regime_eval.primary_blank(
                    gate, "主口径打标失败(%s: %s)" % (type(e).__name__, e))
        del rows, closes, highs, lows
    return upgraded


def _write_regime_sidecar(items, cycle, outdir):
    """D6：原子落盘 `backtests/c<cycle>/regime_eval.json`。

    **不碰 `done.json`**（本函数只写这一个文件名）。写入走
    `state.write_json_atomic`（tmp 唯一化 + fsync + os.replace，与项目其余落盘同一实现），
    失败只 `log.warning` 并返回 False —— 侧车是旁路产物，**不得阻断回测主链路**。
    """
    try:
        import regime_eval
        from state import write_json_atomic
    except Exception as e:  # noqa: BLE001
        log.warning("[regime_eval] 侧车模块不可用，跳过落盘 cycle=%s: %s: %s",
                    cycle, type(e).__name__, e)
        return False
    path = os.path.join(os.fspath(outdir), REGIME_SIDECAR_NAME)
    payload = regime_eval.sidecar_payload(cycle, items)
    try:
        write_json_atomic(path, payload)
    except Exception as e:  # noqa: BLE001  侧车写失败绝不阻断回测
        log.warning("[regime_eval] 侧车落盘失败(不阻断回测主链路) %s: %s: %s",
                    path, type(e).__name__, e)
        return False
    try:
        size = os.path.getsize(path)
    except OSError:
        size = -1
    log.info("[regime_eval] 侧车已落盘 %s（%d 字节 / %d 条 / classifier=%s）",
             path, size, len(items), payload["classifier"])
    return True


def _regime_eval_v2(results, cycle, outdir):
    """D6+D7+D8 统一入口：升级主口径标签 → 原子落盘侧车。**绝不阻断回测主链路**。

    返回侧车 `items`（关闭打标时返回 None）；落盘失败不影响返回值——
    "落盘了没有"看 `_write_regime_sidecar` 的返回值与日志，不在本函数里掩盖。
    """
    if not _regime_tag_enabled():
        log.info("[regime_eval] 打标关闭(%s=0)，跳过 v2 侧车 cycle=%s",
                 REGIME_TAG_ENV, cycle)
        return None
    try:
        import regime_eval
    except Exception as e:  # noqa: BLE001
        log.warning("[regime_eval] regime_eval 不可用，跳过 v2 侧车 cycle=%s: %s: %s",
                    cycle, type(e).__name__, e)
        return None
    upgraded = 0
    try:
        upgraded = _regime_primary_tags(results, cycle)
    except Exception as e:  # noqa: BLE001  升级整体失败 ⇒ 仍落盘已有标签，不丢证据
        log.warning("[regime_eval] 主口径升级整体失败(继续用已有标签落盘) cycle=%s: %s: %s",
                    cycle, type(e).__name__, e)
    items = []
    try:
        for idx, r in enumerate(results or []):
            if not isinstance(r, dict) or "error" in r:
                continue
            p = r.get("params") or {}
            gate = p.get("state_gate") if isinstance(p, dict) else None
            if gate is None or str(gate) not in regime_eval.REGIMES:
                continue
            tag = r.get("regime_eval") if isinstance(r.get("regime_eval"), dict) else None
            items.append(regime_eval.sidecar_item(r, tag, fallback=idx))
    except Exception as e:  # noqa: BLE001  规约失败也要把已收的写下去
        log.warning("[regime_eval] 侧车 items 规约失败(写入已收集的 %d 条) cycle=%s: %s: %s",
                    len(items), cycle, type(e).__name__, e)
    ok = _write_regime_sidecar(items, cycle, outdir)
    log.info("[regime_eval] v2 cycle=%s 主口径升级 %d 条 / 侧车 %d 条 / 落盘=%s",
             cycle, upgraded, len(items), ok)
    return items
