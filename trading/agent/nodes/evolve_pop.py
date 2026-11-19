"""evolve 种群维护子系统（D-1 纯机械拆分，2026-09-13）。

内容：漏斗收紧/裁剪/防清零、审计与意见台账、复核降级、漂移退役、
对照/出场/在位指标刷新、候选入库。
本文件由 evolve.py 逐字搬移生成，函数体零改动；公开符号由 facade `evolve.py` 重导出。
"""

# ==== 原 evolve.py 头部逐字复制（导入与常量，保证模块自洽）====
"""进化节点 = 种群管理器：保存/丢弃 + 终审验证 + 漂移退役 + 选择。

收敛闭环的最后一段：把所有本轮回测纳入种群（保存），对照通过的再走终审
（OOS/置换/锁定），通过者晋升 validated；衰减者退役；种群按适应度排名并裁剪。
"""
import ast
import os
import shutil

import config
from config import (CODE_VERSION, D_BACKTESTS, D_EVOLUTION, D_KNOWLEDGE_ENTRIES,
                    D_STRATEGIES,
                    FUNNEL, HIGH_FREQ_TPY, INPLACE_EVERY, INPLACE_MAX_VARIANTS,
                    INPLACE_SL_GRID, INPLACE_TP_GRID, INPLACE_TRAIL_GRID,
                    KEEP_BACKTEST_CYCLES, KEEP_LESSONS, KEEP_STRATEGY_CYCLES,
                    RISK_RULE, VALIDATE_RULE)
import deliver
import factors
import logging
import llm
import notify
import params
import population
import template_breaker
import universe
import ceo_controls
from state import now_iso, read_json, slugify, today_str, write_json_atomic

log = logging.getLogger("evolve")

POP_CAP = 200
ALLOWED_TFS = ("5m", "15m", "1h", "4h")   # D-001 禁区：≥1d 一律不允许
GATE_REJECT_COOLDOWN = FUNNEL.get("gate_reject_cooldown", 8)
GATE_REJECT_PENALTY = FUNNEL.get("gate_reject_penalty", 1.5)

# ==== 跨子系统依赖（拆分引入的唯一新连接，纯 import，无逻辑改动）====
from evolve_gate import _load_rows, _spec_has_frozen




def _reject_penalty(state, key):
    """D-003 相对竞争（软降级，非硬杀）：同一假设近 N 轮在终审门被拒过，
    则验证槽位排序按"离上次拒绝越近惩罚越大"降级，把有限槽位让给新假设；
    冷却期一过自动恢复同权竞争。返回要减去的适应度惩罚。"""
    lc = state.get("rejected_at_gate", {}).get(key)
    if lc is None:
        return 0.0
    age = state["cycle"] - int(lc)
    if age <= 0 or age >= GATE_REJECT_COOLDOWN:
        return 0.0
    return GATE_REJECT_PENALTY * (1 - age / GATE_REJECT_COOLDOWN)

def _keep_ratio(state):
    """漏斗收紧（D-003）：随世代线性收紧，卡在 floor 下限。"""
    g = max(0, state.get("generation", 1) - 1)
    r = FUNNEL["keep_ratio_start"] - g * FUNNEL["tighten_step"]
    return max(FUNNEL["keep_ratio_floor"], r)

def _cand_floor(state):
    """防清零下限随世代收紧（D-003 漏斗不断收紧）：保留下限从 start 随世代压向 min，
    否则一旦候选数≥24，keep 永远被 floor 顶住=漏斗失效（囤蛊而非养蛊）。
    纯机制参数（防种群清零的安全下限），不是筛选门槛。"""
    g = max(0, state.get("generation", 1) - 1)
    floor = FUNNEL["cand_floor_start"] - g * FUNNEL["cand_floor_step"]
    return max(FUNNEL["cand_floor_min"], int(round(floor)))

def _prune_population(pop, state):
    """养蛊+收紧漏斗+生态位容量管理（D-003/D-009）：
    已验证永久保留但限制单生态位过饱和垄断；候选按生态位小生境容量+复合适应度排序淘汰；
    禁区周期(≥1d)直接剔除（D-001 绝对底线）；cand_floor(随世代收紧)防种群清零；
    D-020/P5：携带冻结基因的候选（含 combo 内层冻结模板）直接清理，不留历史遗产。
    标的：由硬编码单标的 BTCUSDT 改为 **agent/universe.py 单一真源**
    （2026-09-18 U 项；FIXED 模式下取值相同，行为不变）。"""
    pop = [e for e in pop if not _spec_has_frozen(e.get("spec") or {})]
    # D-016/c650-1 硬编码安全轨：beta伪装（超额 Sharpe <= 0）直接从种群清除，
    # 不论 status 或 fitness 多高——跑不赢买入持有的策略没有存活资格。
    pop = [e for e in pop
           if (e.get("metrics") or {}).get("excess_sharpe") is None
           or float((e.get("metrics") or {}).get("excess_sharpe", 0)) > 0.0]
    for e in pop:
        if e.get("spec"):
            # 2026-09-18 U 项：由硬编码 "BTCUSDT" 改为 universe 单一真源。
            # FIXED 模式下 primary_symbol() == "BTCUSDT" ⇒ 与改动前逐处等价。
            #
            # ── D-080（2026-09-28，用户令「开放标地」）**这是最后一道真锁** ──
            # 改前：无条件把所有候选的标的改写成 primary_symbol() ⇒ 搜索空间被压回 1 个标的。
            #   而 `population.py`（读 `legal_symbols()`）与 `evolve_gate.py`
            #   （`r.get("symbol") or primary_symbol()`）**早已支持多标的** ——
            #   唯独此处仍在覆写，导致上游辛苦展开的多标的候选在此被抹平。
            #   （`config.py:560` 那段注释说三处都还是硬编码，**已过期**：另两处 2026-09-18 已改。）
            # 改后：**候选自带且合法的标的予以保留**；不合法/缺失才回落 primary_symbol()。
            #   ⇒ 行为等价性：单标的宇宙（UNIVERSE_FIXED 只有 1 个）下**逐处等价**，
            #     因为那唯一的标的就等于 primary_symbol()。
            _d080_legal = set(universe.legal_symbols())
            _d080_cur = (e["spec"].get("symbol") or "").strip().upper()
            if _d080_cur not in _d080_legal:
                e["spec"]["symbol"] = universe.primary_symbol()
    # CEO 自主控制：暂停名单只影响新生成，退役名单可直接从种群移除
    _ctrl = ceo_controls.load_controls()
    _paused = list(_ctrl.get("paused") or []) + list(_ctrl.get("factor_paused") or [])
    _retire = list(_ctrl.get("retire") or [])
    def _ceo_blocked(spec, key):
        tpl = (spec or {}).get("template", "")
        for p in _paused:
            p = str(p or "")
            if p and (tpl == p or tpl.startswith(p)):
                return True
        for r in _retire:
            r = str(r or "")
            if r and (key == r or tpl == r or tpl.startswith(r)):
                return True
        return False
    pop = [e for e in pop if not _ceo_blocked(e.get("spec") or {}, e.get("key", ""))]
    validated = [e for e in pop if e.get("status") == "validated" and e["spec"].get("tf") in ALLOWED_TFS]
    cands = [e for e in pop if e.get("status") != "validated" and e["spec"].get("tf") in ALLOWED_TFS]

    # 已验证策略在不同生态位均衡保留 (单生态位最多 8 条，防单一均线霸占全种群)
    validated_capped = population.rank_by_niche_capacity(validated, max_per_niche=8, pop_cap=150)

    keep = max(_cand_floor(state), int(round(_keep_ratio(state) * len(cands))))
    keep = min(keep, max(0, POP_CAP - len(validated_capped)))

    selected_cands = population.select_candidates(cands, keep, current_cycle=state.get("cycle", 1))
    return validated_capped + selected_cands

def _audit(record):
    """可审计目标：每个晋升/丢弃决策写结构化审计记录。"""
    import time as _t
    path = D_EVOLUTION / "audit.json"
    recs = read_json(path, [])
    record["at"] = _t.strftime("%Y-%m-%d %H:%M:%S")
    recs.append(record)
    write_json_atomic(path, recs[-1000:])

def _record_opinion(rec):
    """审查意见账本（2026-08-23 监管指令）：审批层（验收官/复盘）的**完整意见**单独留痕。

    第一性原理：淘汰/掉回的 verdict 只有一比特信息，意见（为什么、指向哪个家族/
    哪类市场状态、下轮该怎么改）才是可泛化的进化条件。audit.json 里的 why 会被截断、
    会混在千条机械记录里；意见账本按 kind 结构化存放，供执行层与知识库消费。"""
    import time as _t
    rec.setdefault("at", _t.strftime("%Y-%m-%d %H:%M:%S"))
    path = D_EVOLUTION / "review_opinions.json"
    recs = read_json(path, [])
    recs.append(rec)
    write_json_atomic(path, recs[-600:])

def _review_demotion(spec, metrics, why, cyc):
    """掉回定性复盘（supervisor 档）：掉回是信息密度最高的进化证据，必须产出意见。

    机械 why 常是守卫存根（如"锁定集近邻区域已测过"），不含任何关于策略本身的认识。
    由验收官对照掉回前后的真实指标做定性归因：真实退化 or 簿记副作用 or 守卫误伤，
    并产出给执行层的 lesson 与可入知识库的认识。LLM 失败降级为 None，绝不阻塞主循环。"""
    m = metrics or {}
    prompt = (
        "你是量化研究验收官。一个此前通过全部机械验证门(OOS/置换/锁定集)的已验证策略"
        f"刚刚在 cycle {cyc} 掉回候选池。\n"
        f"策略: {spec.get('template')}@{spec.get('symbol')}@{spec.get('tf')}\n"
        f"掉回直接原因: {why}\n"
        f"最近一次回测指标: 胜率{m.get('win_rate')} 盈亏比{m.get('profit_factor')} "
        f"Sharpe{m.get('sharpe')} OOS_Sharpe{m.get('oos_sharpe')} "
        f"OOS_PF{m.get('oos_profit_factor')} 回撤{m.get('max_drawdown')} "
        f"Range_PF{m.get('range_pf')} K_regime{m.get('k_regime')} 年化单数{m.get('trades_per_year')}\n"
        "从第一性原理做定性复盘（禁止重新计算指标，禁止空话套话），只输出 JSON：\n"
        '{"nature":"真实退化|簿记副作用|守卫误伤|证据不足",'
        '"diagnosis":"两三句诊断，必须引用上面的具体数字",'
        '"lesson":"给策略生成层的一条可操作经验(指向结构/家族/市场状态层面，不是调参数)",'
        '"knowledge":{"name":"简短中文名","family":"策略家族","idea":"一两句原理性认识",'
        '"market_state":"适用市场状态","invalidation":"失效条件"} 或 null}\n'
        "注意：若掉回原因是防重测/锁定集守卫或重复提交覆盖（策略本身指标未恶化），"
        "nature 应判'簿记副作用'或'守卫误伤'，lesson 应指向流程/生成层去重，而非否定策略本身。"
    )
    try:
        out = llm.chat_json([{"role": "user", "content": prompt}],
                            max_tokens=500, tier="supervisor", reasoning="brief")
        if not isinstance(out, dict) or "nature" not in out:
            return None
        out.setdefault("diagnosis", "")
        out.setdefault("lesson", "")
        k = out.get("knowledge")
        if not (isinstance(k, dict) and k.get("name") and k.get("idea")):
            out["knowledge"] = None
        return out
    except Exception:  # noqa: BLE001 —— 意见是增值项，失败不影响记账与通知
        return None

def _long_ctrl_keep():
    """`c*-ctrl` 目录的长保留量（tail retention），来自环境变量
    `KEEP_BACKTEST_CTRL_CYCLES`，缺省 240。

    为什么读环境而不是 `config.py`：`config.py` 在 D-046 冻结清单内，本项改动的
    授权范围被限定在 `evolve_pop.py` + `agent.env`；环境变量还带来即时回滚能力
    （设成与 KEEP_BACKTEST_CYCLES 相同即恢复旧行为，设 0 亦同）。
    `agent.env` 由 `config.py` 在导入时注入 `os.environ`，故此处调用期读取有效。
    """
    try:
        return max(0, int(os.environ.get("KEEP_BACKTEST_CTRL_CYCLES", "240")))
    except (TypeError, ValueError):
        return 240


def _prune_dirs(base, keep, long_suffix="-ctrl", long_keep=None):
    """按**周期号数值**排序保留最近 keep 个目录，其余删除。

    ⚠️ 2026-09-14 事故修复③（D-046 授权）：排序键原为 `p.name`（**字典序**），
    与 09-13 `_prune_files` 修复② 同源。当时只改了文件版、漏了两行之上的目录版，
    且 tests/test_cleanup_pruning.py 把「目录清理(_prune_dirs)语义不变」写进契约，
    等于把该缺陷锁死。

    cycle 跨过 999→1000 后 "c1670" < "c997"（第 2 字符 '1'(0x31) < '9'(0x39)），
    于是 keep=10 保留的是 9-06 遗留的 c997/c998/c999 系，**删掉的恰好是当轮产物**：
    实测 14:52 `backtests/` 有 14 个目录（含 c1670 系 4 个）→ 15:05 只剩 10 个，
    c1670 系全灭，算术恰为 14 - keep(10) = 4。cycle≥1000 的回测产物自 9-07 起
    每轮被删（9-07..9-13 目录数为 0），`backtests/` 冻结在 9-06 状态，
    连带 `nodes/audit.py`（RECENT_CYCLES=4）因 `if not p.exists(): continue`
    静默失明、日报 `cycles_24h` 恒为 0。
    回归护栏 test_07_numeric_order_across_digit_boundary。

    ⚠️ 2026-09-14 保留策略修复④（董事会指令）：修好排序只解决"删错人"，
    没解决"留太短"。`nodes/daily_report.py::get_past_24h_stats` 按 mtime 扫
    `bt_dir.glob("c*-ctrl")` 读 `controlled.json` 统计 24 小时窗口，而
    journal 实测真实速率为 **162 轮/24h**；keep=10 个目录 = 每轮 4 个目录 ≈ **2.5 轮
    ≈ 22 分钟**，故 `cycles_24h`/`candidates_tested_24h`/`rejections_24h` 永远
    比真值低约 50–80 倍（实测修复后为 1，真值 162）。

    全量产物撑满 24h 需 162 × ≈48MB ≈ **7.8GB**（可用仅 9.7GB）——不可行，
    且系统**没有任何组件**需要 24h 的全量产物。而日报唯一数据源是 `c*-ctrl`
    里的 `controlled.json`，单轮仅 1–5MB，240 轮 ≈ **0.5–1.2GB**，可行。

    故对 `long_suffix`（默认 `-ctrl`）匹配的目录改用 `long_keep` 长保留，
    其余目录仍用 `keep`；更早的 tail 之外一律丢弃（董事会："前面的统计丢了也无所谓"）。
    `long_keep <= keep` 时退化为单一分组，即旧的纯 keep 行为（回滚路径）。
    回归护栏 test_08_ctrl_long_retention_keeps_tail。
    """
    import re as _re
    if not base.exists() or keep <= 0:
        return
    if long_keep is None:
        long_keep = _long_ctrl_keep()
    num_rx = _re.compile(r"(\d+)")

    def _cycle_key(name):
        m = num_rx.search(name)
        return (int(m.group(1)) if m else -1, name)

    names = [p.name for p in base.iterdir() if p.is_dir() and p.name.startswith("c")]
    if long_keep > keep:
        longs = sorted((n for n in names if n.endswith(long_suffix)), key=_cycle_key)
        others = sorted((n for n in names if not n.endswith(long_suffix)), key=_cycle_key)
        victims = list(others[:-keep]) + list(longs[:-long_keep])
    else:
        victims = sorted(names, key=_cycle_key)[:-keep]
    for name in victims:
        shutil.rmtree(base / name, ignore_errors=True)


def _prune_files(base, keep, pattern=r"c\d+\.json"):
    """2026-09-13 管理员指令补漏：_prune_dirs 只删**目录**，而 strategies/ 的
    cNNN.json 与 evolution/ 的 cNNN-analysis.json 是**文件**——清理钩子对其
    从未生效（实测 strategies 堆到 865 个 vs 上限 20）。按**周期号数值**排序保留
    最近 keep 个，其余删除。pattern 为精确正则（防 cNNN-analysis.json /
    council_*.json 这类同名前缀文件被误删——tests/test_cleanup_pruning.py 锁定）。

    ⚠️ 2026-09-13 事故修复②：排序键原为 `p.name`（**字典序**）。cycle 跨过 999→1000
    后字典序与数值序背离（"c1500" < "c980"，因第 2 字符 '1' < '9'），导致
    "保留最近 keep 个"反向退化为"保留最旧的一批"，并删掉**当轮**的产物：
    keep=20 实测保留 c980..c999 而删除 strategies/c1505.json；keep=30 保留
    c970..c999 而删除 evolution/c1505-analysis.json。现改为按名字里的周期号数值排序
    （取不到数字则回退名字序），回归护栏 test_05/test_06_numeric_order_across_digit_boundary。
    """
    import re as _re
    if not base.exists() or keep <= 0:
        return
    rx = _re.compile(pattern)
    num_rx = _re.compile(r"(\d+)")

    def _cycle_key(p):
        m = num_rx.search(p.name)
        return (int(m.group(1)) if m else -1, p.name)

    files = sorted((p for p in base.iterdir()
                    if p.is_file() and rx.match(p.name)),
                   key=_cycle_key)
    for p in files[:-keep]:
        try:
            p.unlink()
        except OSError:
            pass


def _drift_retire(state, pop):
    """已验证假设漂移退役 + D-007 日落退役门禁：当前表现严重退化 → retired，并给出原因。

    退役是"竞争自然淘汰"机制（O-002），必须记账——supervisor 低频审计（D-004）
    才能看到已验证策略为什么从种群消失，而不是凭空蒸发。

    D-007 日落门禁（宪法硬性）：老策略在最新行情中严重退化——
      - 抗震荡指数 K_regime < 0.95
      - OOS 获利因子 PF < 1.05（样本外持续失血）
      - D-014 批复①：全样本 MDD > 45%（董事会回撤风险预算）
      - 叠加原有：全样本 PF<1.0、胜率<35%、震荡市 Range_PF<0.60
    即果断标 retired 移出活跃种群，释放生态位配额。"""
    retired = []
    for e in pop:
        if e.get("status") != "validated":
            continue
        spec = e["spec"]
        if spec.get("template") == "rotation":
            continue  # 轮动复检成本高，暂手动
        try:
            import backtest_lib
            rows, _ = _load_rows(spec["symbol"], spec["tf"])
            m = backtest_lib.run_backtest(rows, spec, mode="search")
            why = None
            if m["profit_factor"] < 1.0:
                why = f"日落退役(全样本盈亏比{m['profit_factor']}<1.0)"
            elif m["win_rate"] < 0.35:
                why = f"日落退役(全样本胜率{m['win_rate']:.0%}<35%)"
            elif m.get("range_pf") is not None and m.get("range_trades", 0) >= 10 and float(m["range_pf"]) < 0.60:
                why = f"日落退役(震荡市失血 Range_PF={float(m['range_pf']):.2f}<0.60)"
            elif m.get("k_regime") is not None and float(m["k_regime"]) < 0.95:
                why = f"日落退役(抗震荡指数 K_regime={float(m['k_regime']):.3f}<0.95)"
            elif m.get("oos_profit_factor") is not None and float(m["oos_profit_factor"]) < 1.05:
                why = f"日落退役(OOS PF={float(m['oos_profit_factor']):.2f}<1.05)"
            elif m.get("max_drawdown") is not None \
                    and float(m["max_drawdown"]) < -float(ceo_controls.risk_rule().get("mdd_retire", RISK_RULE.get("mdd_retire", 0.45))):
                # D-014 批复①（董事会 2026-08-24 / 2026-08-27 修订）：全样本 MDD 超出董事会/CEO 回撤风险预算 (45%)
                # → 退役并记账留因（并入既有日落门禁，不另建一次性清洗机制）
                mdd_retire_limit = float(ceo_controls.risk_rule().get("mdd_retire", RISK_RULE.get("mdd_retire", 0.45)))
                why = (f"D-014回撤退役(全样本MDD={float(m['max_drawdown']):.0%}"
                       f"<-{mdd_retire_limit:.0%}风险预算)")
            if why:
                e["status"] = "retired"
                e["retired_at_cycle"] = state["cycle"]
                e["retired_why"] = why
                retired.append({"key": e["key"], "why": why})
        except Exception as _exc:  # noqa: BLE001
            # D-113：方向是**显式化不是退役**（承 D-110 的「方向不可照抄」与 D-112 的
            # 「短窗口是真数据」）。读不到回测证据 ≠ 策略已退化；按退役处理会把一次
            # 瞬时取数失败/字段缺失变成**永久删除一个已验证的好策略**（且发生在无人
            # 值守的机器上，事后只有 retired_why 可追）——那比不退役更坏。
            # 修前这里是全函数唯一的裸 `pass`（无日志、无声明），失败与「未触发日落
            # 门禁」在返回值上**完全不可区分**。
            log.warning("[DRIFT-RETIRE] 退役判定失败 %s@%s：%s: %s —— 本轮不判退役",
                        e.get("key"), spec.get("symbol"),
                        type(_exc).__name__, _exc)
    return retired


def _refresh_comparison_metrics(pop):
    """D-001 对照补齐：为缺失'跑赢买入持有'对照指标的条目补算 excess/bh 指标。

    excess_sharpe/bh_sharpe 机制上线前入库的旧条目（含已验证）metrics 缺这些字段，
    导致每日审计(audit._validated_picture)显示"超额S=?"，D-001
    '跑不赢买入持有没意义'的对照无法闭合、beta 伪装无法被观测。此处用同一 OOS
    口径(mode=search)重测并**只补缺失字段、不覆盖已有值**；证据纪律不变
    （O-003 样本外；run_backtest 的 search 模式物理截断锁定段）。纯观测补齐，
    非筛选、非淘汰，不改变已验证状态。

    2026-09-12 口径修正（红队指出，T2 收尾）：
    原实现用 `cost_stress=True` 跑**一次**回测，把 excess_sharpe/bh_sharpe（基成本
    口径的 full 窗字段）与 cost_oos_ratio/flips_negative（压力成本口径的 OOS
    派生字段）从同一次压力回测里一起取出。后果：这批条目的 excess_sharpe 建立在
    **压力成本**基准上，而种群中其它条目的同名字段来自 **基成本** main 路径
    （run_backtest 默认 cost_stress=False，见 backtest_lib.py:1763-1765：
    压力口径 = FEE_BPS*2.5 + 滑点）—— 同名指标两套成本基准并排，跨条目不 comparable，
    审计对照失真。现按字段真实口径拆开取：
      · excess_sharpe / bh_sharpe / bh_total_return → 基成本 search（与 main 一致）
      · cost_oos_ratio / flips_negative             → cost_sensitivity()（其正典产出）
    两个字段族各自单一真源，杜绝成本基准混用。
    """
    import backtest_lib
    refreshed = 0
    for e in pop:
        spec = e.get("spec") or {}
        if spec.get("template") == "rotation":
            continue
        # 注意：不能用 `m = e.get("metrics") or {}` —— 当 metrics 缺失或为空 dict
        # （falsy）时会新建临时 dict，所有补齐写入被丢进垃圾对象，函数返回
        # refreshed=1 却什么都没落到条目上（静默失效）。实测复现：
        # pop=[{"metrics":{}}] → refreshed=1 但 metrics 仍为空。
        # 故这里显式取"真实存在的 dict"并保证回写。
        if not isinstance(e.get("metrics"), dict):
            e["metrics"] = {}
        m = e["metrics"]
        # 三类字段各自判定是否缺失（任一缺失即需补测）
        need_base = (m.get("excess_sharpe") is None or m.get("bh_sharpe") is None
                     or m.get("bh_total_return") is None)
        need_cost = (m.get("cost_oos_ratio") is None
                     or m.get("flips_negative") is None)
        if not (need_base or need_cost):
            continue
        try:
            rows, _ = _load_rows(spec["symbol"], spec.get("tf", "4h"))
        except Exception as exc:  # noqa: BLE001 —— 载数失败不阻塞
            # D-116：显式化，不改方向。载数失败时下面两个补测根本跑不到，本条的
            # base+cost 字段族**一起**留在缺失态。缺失不是「伪造一个通过」：
            #   · need_base/need_cost 每轮重算 ⇒ 下轮自动重试，不是终态；
            #   · fitness() 只读 is_* 字段，不读本函数写的任何一个键；
            #   · evolve_gate 的成本安全轨是现算 cost_sensitivity，不读存量；
            #   · audit._validated_picture 对缺失已写「未测成本 / 超额S=?」。
            # 故按 D-113/D-114 的方向只补可见性，不改成 fail-closed：
            # 把「没补上」当成「补坏了」去阻断，会让整个补测面在一次网络抖动后
            # 静默消失，而那正是本函数要防的静默失效。
            # ⚠️ 告警量：最坏情况每条每轮一条（population=10）。不做进程内去重——
            #   「只说过一次」本身就是一类需要自证的机制，先按铁律 14③ 留全量痕迹。
            log.warning(
                "evolve_pop._refresh_comparison_metrics 载数失败，跳过本条补测：key=%s symbol=%s tf=%s "
                "exc=%s: %s；base 字段族与 cost 字段族均留缺失（各字段下轮重试）",
                e.get("key"), spec.get("symbol"), spec.get("tf", "4h"),
                type(exc).__name__, exc,
            )
            continue
        changed = False
        # ① 基成本基准的对照字段：与 main 流水线同口径（不加 cost_stress）
        if need_base:
            try:
                rb = backtest_lib.run_backtest(rows, spec, mode="search")
                for k in ("excess_sharpe", "bh_sharpe", "bh_total_return"):
                    if m.get(k) is None and rb.get(k) is not None:
                        m[k] = rb[k]
                        changed = True
            except Exception as exc:  # noqa: BLE001
                # D-116：显式化，不改方向（理由同上面的载数失败分支）。缺的是
                # 「与买入持有同窗口的对照」三项；缺失时 audit 显示「超额S=?」，
                # 拿不到就不能断言跑赢——这已经是诚实读数。点名到底缺哪几项，
                # 否则「补测跑了但没补上」与「压根没跑」在日志上无从区分。
                miss = [k for k in ("excess_sharpe", "bh_sharpe", "bh_total_return")
                        if m.get(k) is None]
                log.warning(
                    "evolve_pop._refresh_comparison_metrics 基成本对照补测失败：key=%s symbol=%s tf=%s "
                    "exc=%s: %s；仍缺 %s（下轮重试，不改已验证状态）",
                    e.get("key"), spec.get("symbol"), spec.get("tf", "4h"),
                    type(exc).__name__, exc, miss,
                )
        # ② 压力成本敏感度字段：唯一正典产出为 cost_sensitivity()
        if need_cost:
            try:
                cs = backtest_lib.cost_sensitivity(rows, spec)
                for k in ("cost_oos_ratio", "flips_negative"):
                    if m.get(k) is None and cs.get(k) is not None:
                        m[k] = cs[k]
                        changed = True
            except Exception as exc:  # noqa: BLE001
                # D-116：显式化，不改方向。缺 cost_oos_ratio / flips_negative 时
                # **不能**当成「压力成本下没翻负」——那正是 deliver.py:406
                # bool(m.get("flips_negative", False)) 会做的事（缺失读成通过）。
                # 本函数不改方向（不改成 fail-closed：门禁侧 evolve_gate:590 是
                # 现算 cost_sensitivity，不读存量 ⇒ 门禁本身没有被绕过），
                # 但把「没测到」显式喊出来，让 deliver 那条读法不再是唯一可见面。
                miss = [k for k in ("cost_oos_ratio", "flips_negative")
                        if m.get(k) is None]
                log.warning(
                    "evolve_pop._refresh_comparison_metrics 压力成本补测失败：key=%s symbol=%s tf=%s "
                    "exc=%s: %s；仍缺 %s（下轮重试；缺 flips_negative **不等于**压力未翻负）",
                    e.get("key"), spec.get("symbol"), spec.get("tf", "4h"),
                    type(exc).__name__, exc, miss,
                )
        if changed:
            refreshed += 1
    return refreshed


def _refresh_exit_evidence(pop):
    """D-007 逐轮再评估：给仍缺 OOS 出场证据的止损候选补测 exit_review。

    老库条目（exit_review 机制上线前入库）没有 OOS 出场复盘数据，因此 D-007
    出场质量软项对它们形同虚设——靠"没测过"躲过"止损过早"惩罚，霸占种群前排。
    此处用同一 OOS 口径重新测量（backtest_lib.exit_review 仅统计 OOS 段出场，
    证据纪律 O-003 只准来自样本外），让出场复盘证据真正进入相对竞争。
    不设任何固定门槛：只是补齐缺失的样本外证据。
    """
    import backtest_lib
    refreshed = 0
    for e in pop:
        if e.get("status") != "candidate":
            continue
        spec = e.get("spec") or {}
        if spec.get("template") == "rotation":
            continue
        params = spec.get("params") or {}
        if not (isinstance(params, dict) and (float(params.get("sl") or 0) > 0
                                              or float(params.get("trail") or 0) > 0)):
            continue  # 只有带止损/移动止损的候选才适用出场复盘
        m = e.get("metrics")
        if not isinstance(m, dict):
            # 不能写 `or {}`：falsy 空 dict 会生成临时对象，补齐结果被丢弃
            # 而函数仍报 refreshed（静默失效）。此处显式建并回写。
            m = {}
            e["metrics"] = m
        if m.get("exit_review"):
            continue
        try:
            rows, _ = _load_rows(spec["symbol"], spec.get("tf", "4h"))
            r = backtest_lib.run_backtest(rows, spec, mode="search")
            er = r.get("exit_review") or {}
            if er:
                m["exit_review"] = er
                refreshed += 1
        except Exception:  # noqa: BLE001 —— 单个补测失败不阻塞
            continue
    return refreshed


# run_backtest 主路径能导出的 IS 字段（用于回填完成判据）。
# 排除项及理由：
#   cost_is_ratio / flips_negative_is / is_base / is_stress —— cost_sensitivity 专项产物，
#     主路径不产出；缺失是正常的，不等于"证据不足"。
#   bh_is_total_return / is_m_tail / is_recovery_factor 等 —— 由 IS 块派生，主路径有；
#     但历史回测结果里可能因旧版本缺失，故仍纳入需补集。
_JUDGEABLE_IS = frozenset((
    "is_sharpe", "is_total_return", "is_sortino", "is_max_drawdown",
    "is_trades", "is_trades_per_year", "is_years", "is_avg_hold_days",
    "is_win_rate", "is_win_rate_long", "is_win_rate_short",
    "is_profit_factor", "is_long_profit_factor", "is_short_profit_factor",
    "is_avg_win", "is_avg_loss", "is_payoff_ratio",
    "is_equity_r2", "is_k_ratio", "is_pos_slope_ratio", "is_k_smooth",
    "is_k_regime", "is_range_pf", "is_range_trades", "is_range_wr",
    "is_bull_pf", "is_bull_trades", "is_bull_wr",
    "is_bear_pf", "is_bear_trades", "is_bear_wr",
    "is_excess_sharpe", "bh_is_sharpe",
    "is_worst_trade", "is_max_consec_stops", "is_exit_review",
))


def _refresh_is_metrics(pop):
    """IS 窗证据回填（2026-09-12 选择-验证集污染修复的**硬前置**）。

    为什么必须原子同行：`population.fitness` 已改为只读 `is_` 前缀字段（选择面
    唯一合法证据来源，见 population.py 文件头契约）。但历史 `population.json`
    条目**从不持久化 is_ 字段**（旧 `population.entry` 的 metrics 元组没有它们），
    实测：10/10 条只有 1 个 is_ 字段（仅 is_sharpe），重算后 2/10 归零、其余全部劣化。
    若不回填就切换 fitness，首次生成后**所有历史条目会被排成 0.0 并相互并列**，
    rank_composite/select_candidates 直接在噪声上排名。

    本函数复用 `_refresh_comparison_metrics` 的既有模式：以同一 `mode="search"` 口径
    重测，**只补缺失字段、不覆盖已有值**（观测性补齐，非筛选、非淘汰、不改状态）。
    重测后由调用方 `population.recompute_fitness` 重算 fitness。
    """
    import backtest_lib
    # 完成判据（2026-09-12 对抗审查修正，原判据过宽）：
    # 原实现只看 is_profit_factor 单键，只要有它就整条跳过 —— 现网 10 条中 6 条
    # 恰好只有 1 个陈旧 is_ 字段，因此被永久跳过、其余 40 个永不补齐，
    # 与完整条目同轮排名时被判处死（fitness 0.0 vs 0.4153）。
    # 现改为「要求 BACKTEST 导出的 IS 字段全部齐备」，缺任一项即需补测。
    _need_is = frozenset(
        f for f, w in backtest_lib.FIELD_WINDOW.items() if w == "is")
    _have_extra = frozenset(("cost_is_ratio", "flips_negative_is"))
    refreshed = 0
    for e in pop:
        spec = e.get("spec") or {}
        if spec.get("template") == "rotation":
            continue
        m = e.get("metrics")
        if not isinstance(m, dict):
            # 同上：不能用 `or {}`（falsy 空 dict → 临时对象 → 回填静默丢失）。
            m = {}
            e["metrics"] = m
        # 齐备性判据：run_backtest 主路径能导出的 IS 字段（不含 cost_* 专项产物，
        # 后者需 cost_sensitivity 才能得到，缺失不构成 fitness 证据不足）
        _missing = [k for k in _need_is
                    if k in _JUDGEABLE_IS and m.get(k) is None]
        if not _missing:
            continue
        try:
            rows, _ = _load_rows(spec.get("symbol", "BTCUSDT"), spec.get("tf", "4h"))
            # ⚠️ 必须 cost_stress=False（生产口径）。cost_stress=True 会把 eff_fee_bps
            # 抬到 FEE_BPS*2.5 并**把压力成本结果写进主指标字段**（实测同一候选：
            # cost_stress=False → full pf=1.21/is_pf=1.08；True → full pf=0.02/is_pf=0.03）。
            # 选择面适应度必须用与生产回测节点（worker.py 默认口径）一致的成本基准；
            # 压力成本是**终审门禁**的独立检查，不能混进适应度输入。
            r = backtest_lib.run_backtest(rows, spec, mode="search")
        except Exception as exc:  # noqa: BLE001 —— 单个补测失败不阻塞
            # D-116：显式化，不改方向。注意本 try 同时包住 _load_rows 与
            # run_backtest（:575-581），**刻意不拆开**：拆开会改变「回测失败时下面
            # cost_sensitivity 那一段还跑不跑」的行为，而本条的承诺是只加可见性。
            # 代价是日志分不出是哪一个依赖挂了——如实写出来，别编一个精确的原因。
            # 缺失方向：fitness() 读这些 is_ 字段时 `or 0.0`，缺证据被读成中性，
            # 不是「伪造一个通过」⇒ 不改 fail-closed。
            log.warning(
                "evolve_pop._refresh_is_metrics 载数或 IS 回测失败（两个依赖合并在同一个"
                " try 内，故不区分）：key=%s symbol=%s tf=%s exc=%s: %s；is_ 字段仍缺 %s"
                "（下轮重试；fitness 把缺证据读成 0.0 中性，不是判负）",
                e.get("key"), spec.get("symbol", "BTCUSDT"), spec.get("tf", "4h"),
                type(exc).__name__, exc, sorted(_missing),
            )
            continue
        changed = False
        for k, v in r.items():
            # 只搬 IS 窗字段，且只补不覆盖
            if k.startswith("is_") and m.get(k) is None and v is not None:
                m[k] = v
                changed = True

        # 成本韧性乘子 `_cost_keep` 的证据补测（对抗审查 2026-09-12 修复）。
        # `cost_is_ratio` 由 cost_sensitivity() 产出，run_backtest() 不产出 ——
        # 若不在此补测，_cost_keep 将恒返回中性 1.0（乘子静默失效）。
        # 必须用默认参数调用：传 base_oos 会让 is_ratio 恒为 1.0，等于没修。
        if m.get("cost_is_ratio") is None:
            try:
                cs = backtest_lib.cost_sensitivity(rows, spec)
                for k in ("cost_is_ratio", "flips_negative_is",
                          "is_base", "is_stress"):
                    if m.get(k) is None and cs.get(k) is not None:
                        m[k] = cs.get(k)
                        changed = True
            except Exception as exc:  # noqa: BLE001 —— 成本专项失败不阻塞 IS 回填
                # D-116：显式化，不改方向。**本文件里后果最重的一处**：补不上
                # cost_is_ratio ⇒ population._cost_keep 恒返回中性 1.0（缺证据读成
                # 「成本韧性正常」）⇒ fitness 乘子静默失效，而 population.py:108 的
                # 注释正是为此写的。IS 字段已补上、本次仍算 changed，**函数返回值不会
                # 暴露这次失败**——只有这里能看见。
                miss = [k for k in ("cost_is_ratio", "flips_negative_is",
                                    "is_base", "is_stress") if m.get(k) is None]
                log.warning(
                    "evolve_pop._refresh_is_metrics 成本专项补测失败：key=%s symbol=%s tf=%s "
                    "exc=%s: %s；仍缺 %s ⇒ _cost_keep 恒取中性 1.0，fitness 成本乘子"
                    "本轮静默失效（不是判负，也不是判过）",
                    e.get("key"), spec.get("symbol", "BTCUSDT"), spec.get("tf", "4h"),
                    type(exc).__name__, exc, miss,
                )

        if changed:
            refreshed += 1
    return refreshed

def _upsert_candidate(pop, entry):
    """在位保护（对抗审计 L0-5，2026-08-23）：candidate 不得覆盖同 key 的 validated。

    c359→c361 / c364→c372 两起掉回事故的根因即此：同 key 重测/重审被拒后，
    candidate 结果无条件 upsert 覆盖在位 validated。修复语义——
    已验证条目只吸收新测量（metrics/cycle/fitness 重算），status 与晋升身份保持；
    真实退化只能走 _drift_retire 的真实回测证据，不能被簿记副作用推翻。
    其余情形与 population.upsert 行为一致。"""
    for i, e in enumerate(pop):
        if e["key"] == entry["key"]:
            if e.get("status") == "validated":
                if entry.get("metrics"):
                    e["metrics"] = entry["metrics"]
                e["cycle"] = entry.get("cycle", e.get("cycle"))
                try:
                    population.recompute_fitness([e])
                except Exception as exc:  # noqa: BLE001 —— 指标不全时保留旧适应度，绝不炸主循环
                    # D-116：显式化，不改方向。方向本身是对的：保留旧适应度 = 陈旧值，
                    # 既不是 0 也不是新算出来的值 ⇒ 不构成「伪造一个通过」。
                    # 但静默保留意味着**排名用的是上一轮的分数而无人知道**，
                    # 且本分支直接 return，看不到任何别的出口会报这件事。
                    log.warning(
                        "evolve_pop._upsert_candidate 适应度重算失败，保留旧适应度（陈旧非伪造）："
                        "key=%s exc=%s: %s；本条排名本轮仍按旧 fitness=%s 计算",
                        e.get("key"), type(exc).__name__, exc, e.get("fitness"),
                    )
                return pop
            pop[i] = entry
            return pop
    pop.append(entry)
    return pop
