"""每日早8点 CEO 自主撰写 24 小时投研日报模块。

设计规范：
1. 每日早 8 点（本地时间 UTC+8）对过去 24 小时的工作做全景总结。
2. 通知文本由 CEO 大模型（deepseek-v4-pro）自主撰写，严禁千篇一律的死板模板。
3. 文风：通俗生动的大白话、直奔核心、零官话废话、高信息密度。
4. 容灾：LLM 异常时优雅降级为紧凑的高密度精简事实报表，绝不漏报。
5. 纯 Python 3.11 标准库（Rule D-006）。
"""
import datetime
import json
import logging
import os
import sys
import time
from pathlib import Path

AGENT_DIR = Path(__file__).resolve().parent
if str(AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(AGENT_DIR))

import config
import llm
import notify
import state as st
import stats

log = logging.getLogger("daily_report")


def get_past_24h_stats(state=None):
    """观测快照 —— **唯一入口是 `stats.collect()`（D-064）**。

    D-064 之前本函数自带三套口径，全部是错的：
      ① `cnt >= 3` 判停滞：读**全时累计**台账且不认 D-063 墓碑 ⇒ 每天报同一批
         2000 轮前的旧账（实测 108/107/96，距今 1799/2278/1946 轮）；
      ② `item.get("reason")`：`nodes/control.py` 落盘用的是 **`why` 键**，
         该键从不存在 ⇒ 24h 内 48 个候选 100% 塌成 `{"未通过": 48}`；
      ③ Token 段直接取 `token_usage.summary()`：那是"当日首个 add() 之后到此刻"，
         而本函数在 08:04:31 被调用、基线 08:00:29 已建立 ⇒ 只覆盖 4 分钟。

    现在全部委托 `stats.collect()`，口径与告警面/审计面同源。
    本函数只保留 CEO 文案需要的补充项（闭门会议指令 + 蒸馏经验）。
    """
    if state is None:
        state = st.load()

    snap = stats.collect(state)

    # 4. 最近闭门会议指令
    ceo_orders = []
    orders_file = getattr(config, "D_EVOLUTION", AGENT_DIR.parent / "evolution") / "ceo_orders.json"
    if orders_file.exists():
        try:
            orders_data = json.loads(orders_file.read_text(encoding="utf-8"))
            if isinstance(orders_data, list):
                ceo_orders = orders_data[-3:]
        except Exception:
            pass

    # 5. 闭门会议蒸馏经验（战法与禁忌）
    distilled_info = {}
    try:
        import council_distill
        distilled_info = council_distill.load_distilled()
    except Exception:
        pass

    snap["ceo_orders"] = ceo_orders
    # D-064 关键：`taboo_patterns` 是**CEO 禁令文本**，不是实测拒因。
    # 此前它与 rejections_24h 平级喂给 LLM，LLM 于是把禁令当"昨天卡在哪"的答案
    # 编进日报（实测出现"120单/负偏态微止盈/DSR"这类查无实据的描述）。
    # 现在改名并显式标注性质，prompt 里也单列，物理隔断。
    snap["council_taboos"] = {
        "taboo_patterns": distilled_info.get("taboo_patterns", [])[:5],
        "breakthrough_heuristics": distilled_info.get("breakthrough_heuristics", [])[:5],
        "active_target_factors": distilled_info.get("active_target_factors", [])[:5],
        "note": ("以上是闭门会议沉淀的**禁令与启发式文本**（历史共识），"
                 "**不是过去24h的实测拒因**。实测拒因见 window_24h.control_reasons "
                 "与 final_gate.recent_rejections。禁止把禁令当战况汇报。"),
    }
    return snap



def generate_ceo_report_text(stats_data):
    """由 CEO 大模型（deepseek-v4-pro）以大白话自主撰写 24 小时日报。

    D-064 重写 prompt。旧 prompt 的数据块标题写死"过去24小时系统实测数据"（带【】）
    然后把 **全时累计台账 + 4 分钟 token 窗口 + CEO 禁令文本**一起倒给 LLM ——
    prompt 自己在撒谎，LLM 只能编。实测失真产物：
      · "47个全灭"（其实是 control 邻点稳健性对照，且混进 1 个 pass）
      · "108/107/96 停滞"（2000 轮前的历史累计，且三条早已墓碑）
      · "120单/负偏态微止盈/DSR"（CEO 禁令原文，被当成实测拒因）
    新 prompt 按 `stats.collect()` 的**物理分栏**组织，每栏标注口径，
    并给出**禁止编造 + 缺数据就说缺**的硬约束。
    """
    w24 = stats_data.get("window_24h") or {}
    gate = stats_data.get("final_gate") or {}
    hist = stats_data.get("history_cum") or {}
    cost = stats_data.get("cost_period") or {}

    # ---- 喂给 LLM 的数据：三个口径分栏 + 每栏自带口径说明 ----
    payload = {
        "A_滚动24h实测": {
            "窗口": "%s ~ %s" % (w24.get("start"), w24.get("end")),
            "回测轮次": w24.get("cycles_tested", 0),
            "候选数": w24.get("candidates", 0),
            "control对照结论分布": w24.get("by_verdict", {}),
            "control对照拒因分布": w24.get("control_reasons", {}),
            "control拒因原文样本": w24.get("reason_samples", []),
            "verdict含义": w24.get("verdict_semantics", {}),
            "仍在被拒的活跃结构": w24.get("active_stagnation", []),
            "_口径警告": ("verdict 来自 control 节点的**邻点稳健性对照**（参数是不是刀锋），"
                          "**不是终审门的判决**。别把它说成'终审全部否决'。"),
        },
        "B_终审门真实拒因": {
            "近窗口被终审门否决的条目": gate.get("recent_rejections", []),
            "_口径警告": ("这才是'候选为什么被最终否决'的答案，取自 state.structure_reject"
                          "台账近 24 轮活跃条目（已排除历史墓碑）。"),
        },
        "C_历史累计_非24h": {
            "已封存族群（台账留档）": (hist.get("tombstoned_families") or [])[:6],
            "_口径警告": ("这些是**历史累计**被拒次数（可高达上百次）且**已封存**——"
                          "封存=仅移出告警/门禁视野，**生成侧并未停止**，别当成已停烧。"
                          "**绝对不能当成过去24h的战况或停滞**。要报就写'历史累计/已封存'。"),
        },
        "D_算力账_上一个完整周期": {
            "窗口": "%s ~ %s" % (cost.get("window"), cost.get("window_end")),
            "调用次数": cost.get("calls", 0),
            "token": {"in": cost.get("input_tokens", 0),
                      "out": cost.get("output_tokens", 0),
                      "cache_read": cost.get("cache_read", 0),
                      "cache_hit_pct": cost.get("cache_hit_pct"),
                      "total": cost.get("total_tokens", 0)},
            "各模型": cost.get("by_model", {}),
            "成本": cost.get("cost", {}),
            "订阅": cost.get("plan", {}),
            "_口径警告": ("窗口=上一个完整日报周期（08:00→次日08:00），**不是滚动24h**。"
                          "成本按 DeepSeek 官方 API 定价折算：cost.usd 为峰值估值、"
                          "cost.off_peak_usd 为错峰半价估值、cost.cache_saved_usd 为缓存命中节省；"
                          "实付月费是订阅费，两者别混。"),
        },
        "E_闭门会议_禁令文本_非实测": stats_data.get("council_taboos", {}),
        "G_换手成本剖面_历史累计": stats_data.get("cost_curve_summary") or "",
        "G2_跑赢被动基准_历史累计": stats_data.get("passive_baseline_summary") or "",
        # ⚠️ 口径警告逐字保留在 note 栏里：这一栏的窗口是**进程启动以来**，
        # 而本服务会自回收（>110 分钟）⇒ 读数下降可能是**重启**，不是好转。
        "H_LLM腿健康度_进程启动以来": {
            "摘要": stats_data.get("llm_health_summary") or "",
            "口径说明": stats_data.get("llm_health_note") or "",
            "分层": (stats_data.get("llm_health") or {}).get("by_tier", {}),
            "缺层": (stats_data.get("llm_health") or {}).get("degraded_tiers", []),
        },
        # D-118：`change_governance` 此前**只被测试读**——下面 9 个分栏一个都不含它
        # ⇒ 改码治理面在人工面（日报 / 降级简报）完全不可见，正是 D-115「装了没上膛」。
        # 铁律 10：只**委托** `stats.explain_change_governance`，此处不自建任何判据。
        "I_禁区改动留痕_非24h": _governance_section(stats_data),
        "F_系统水位": {
            "cycle": stats_data.get("cycle"),
            "generation": stats_data.get("generation"),
            "population_size": stats_data.get("population_size"),
            "validated_count": stats_data.get("validated_count"),
        },
    }

    prompt = (
        "你是量化投研团队的合伙人/CEO，现在是早晨，请你直接在群里用大白话向老板汇报过去 24h 的工作。\n\n"
        f"【实测数据（已按口径分栏，栏名即口径）】：\n"
        f"{json.dumps({**payload, **_d124_payload(stats_data)}, ensure_ascii=False, separators=(',', ':'))}\n\n"
        "【铁律：数据纪律】\n"
        "0. **禁止编造任何数字或原因**。数据里没有的，就说\"暂无实测数据\"，绝不推测、绝不补全。\n"
        "   历史上就是这么出的事故：把 CEO 禁令文本当成昨天的实测拒因，把 2000 轮前的\n"
        "   历史累计当成今天的停滞战况，把 control 邻点对照当成终审判决。\n"
        "1. A 栏是滚动 24h 实测；C 栏是**历史累计**（已封存），两者**绝对不可混用**。\n"
        "2. 讲\"被卡在哪\"时：终审门的真实原因引 B 栏；control 对照的原因引 A 栏并说明是\n"
        "   \"参数邻点对照（非终审）\"。E 栏禁令只是共识文本，**不是战况**，最多说\"闭门会议定的红线是…\"。\n"
        "3. 引用任何数字时必须带上它的口径（例：\"近24h 12 次被终审门按在锁定集近邻\"）。\n"
        "4. I 栏是**改码治理留痕**（禁区授权 / 守卫裁决 / 待裁禁区提案，**非24h**）。"
        "它若显示「不可读」或来源缺失，**照实说「读不到」**，"
        "**严禁**改写成「禁区没被改过」——读不到留痕 ≠ 没有留痕。\n"
        "5. J/K 两栏是**近30天**（**不是 24h**，也不是历史累计）：J 是试次级分布，K 是**产出面**（终审动作计数 / 交付物 / 种群样本外读数）。"
        "**若 K 栏显示窗口内 `validate`=0 或「窗口内无交付」，必须直说不粉饰**——这是老板最关心的一件事。"
        "任一栏显示「读不到」，照实说「读不到」，**严禁**改写成「没有产出」或「没赚钱」——读不到 ≠ 没有。\n\n"
        "【撰写要求】\n"
        "1. **自己动脑子判断**过去 24h 最值得老板花 30 秒看的 1~3 件真事；**严禁按固定小标题抄表、凑字数或套模板**，每天结构随重点自由组织。\n"
        "2. 重点突出、有判断、有取舍：\n"
        "   - 开门见山一句话定性昨天是真突破、原地空转还是撞墙卡死（K 栏近30天 `validate`=0 或无交付必须直说）；\n"
        "   - 只抓真正卡脖子的 1~2 个根因或关键进展讲透（区分 B 栏终审门 vs A 栏 control 非终审邻点对照），没出事的历史旧账和正常指标略过；\n"
        "   - 算力账用一句话按 **DeepSeek 官方 API 定价**（报出 `usd` 峰值 / `off_peak_usd` 错峰半价估值与 `cache_saved_usd` 缓存命中省下多少）对比实付订阅月费算清经济账；\n"
        "   - 给出今天你拍板要推进的动作或需要老板裁定的事。\n"
        "3. **字数 180~350 字**，短句直白，少用甚至不用多余 emoji，严禁官话套话。直接输出汇报正文，不要多余引言。"
    )

    try:
        report_text = llm.chat(
            [{"role": "user", "content": prompt}],
            max_tokens=1200,
            tier="supervisor",
            reasoning="brief",
        )
        if report_text and len(report_text.strip()) > 80:
            return report_text.strip()
    except Exception as e:
        log.warning("CEO大模型撰写日报异常，启用优雅降级: %s", e)

    return _fallback_fact_sheet(stats_data)


def _governance_section(stats_data):
    """`change_governance` 的渲染件：**只委托** `stats.explain_change_governance`。

    铁律 10：观测口径只在 `agent/stats.py` 实现，本函数**不自建判据**——它连
    「可读 / 不可读」都不自己判断，那句话由 `explain_*` 说。列表只做**截断**。

    ⚠️ 三个状态必须分开，混同即是同一个缺陷（「空」与「读不到」不是一件事）：
      ① 键**不在**快照里 ⇒ 「本栏没进快照」，**不得**读成「禁区没被改过」；
      ② 键在而 `available=False` ⇒ 读数不可读，理由由 `unavailable_reason` 给出；
      ③ 键在且可读 ⇒ 人话摘要 + 授权概览 + 裁决/提案明细 + **三态**来源可读性。
    ⚠️ `exists` 必须原样透出 `true/false/**读不到**`（`stats` 侧的三态，见 D-117）：
    在这一层把它压成布尔 = 把刚修好的失效原样下沉一层。
    ⚠️ 本段必须 fail-safe：降级路径存在的全部意义是「LLM 挂了照样出得来」，
    渲染期抛异常时宁可念「不可读」，不整页挂掉。
    """
    try:
        gov = (stats_data or {}).get("change_governance")
        if not isinstance(gov, dict):
            return {"摘要": "本栏**未进入统计快照**（`collect()` 无 `change_governance` 键）"
                             "——这不等于「禁区没被改过」，只等于**没有这一栏**。",
                    "_口径警告": "键缺失 = 没测到，不是测了没改。"}
        return {
            "摘要": stats.explain_change_governance(gov),
            "口径说明": gov.get("note") or "",
            "授权概览": gov.get("guard") or {},
            "近窗口守卫裁决": (gov.get("recent_decisions") or [])[:6],
            "待裁定禁区提案": (gov.get("pending_zone_proposals") or [])[:6],
            "来源可读性": {lbl: (info or {}).get("exists")
                           for lbl, info in (gov.get("sources") or {}).items()},
            "_口径警告": ("「允许与拒绝全留痕」取自 `evolution/write_guard_audit.json` 的"
                         "**有界环形**、**非24h**；`zone_proposals.json` **不存在 = 当前"
                         "没有待裁提案**（常态，不是读不到）。取舍以摘要里的「可读/不可读」为准。"),
        }
    except Exception as _e:  # noqa: BLE001 —— 静默降级同罪，故把原因念出来
        return {"摘要": "禁区改动留痕不可读（%s: %s）——空留痕不是「没改过」，是**没测到**"
                        % (type(_e).__name__, _e),
                "_口径警告": "本段在**渲染期**失败，不是数据本身为空。"}


def _fallback_fact_sheet(stats_data):
    """优雅降级：高密度事实简报（LLM 不可用时）。**同样遵守口径纪律**：
    只渲染 `stats.collect()` 已分栏的实测值，每行自带口径标注，绝不填补推测。

    ⚠️ 2026-09-30 更正：本 docstring 原写「只用 A/B/C/D 四栏」——**早已过时**
    （D-097 的换手剖面先加了一段，D-101 加被动基准对照，D-107 再加 LLM 腿健康度，
    D-118 再加禁区改动留痕，D-124 再加「近30天试次级读数」与「近30天产出面」，现为**十三段**）。判据与 docstring 不一致是 D-071 同类失效，
    此处按实现改正，
    不再让注释自述一个并不存在的栏数；`口径声明` 那一行的段数由
    `tests/test_d107_llm_health_wiring.py` 机械锁住，改段落不改那行会当场打红。
    """
    w24 = stats_data.get("window_24h") or {}
    gate = stats_data.get("final_gate") or {}
    hist = stats_data.get("history_cum") or {}
    cost = stats_data.get("cost_period") or {}

    cyc = stats_data.get("cycle", 0)
    gen = stats_data.get("generation", 0)
    val = stats_data.get("validated_count", 0)
    pop = stats_data.get("population_size", 0)

    # B 栏优先
    gate_lines = "、".join(
        "%s(%s)" % (r.get("family", "?")[:24], str(r.get("why", ""))[:34])
        for r in (gate.get("recent_rejections") or [])[:3]
    ) or "无（终审门近窗口无新增否决）"

    ctl = w24.get("control_reasons") or {}
    ctl_lines = " | ".join("%s:%d次" % (k, v) for k, v in ctl.items()) or "无对照拒因样本"

    act = "、".join("%s×%d" % (a.get("family", "?")[:24], a.get("rejected_times", 0))
                    for a in (w24.get("active_stagnation") or [])[:3]) or "无活跃停滞"

    tomb = hist.get("tombstoned_families") or []
    tomb_str = ("、".join("%s(历史累计%d次/已封存)" % (t.get("family", "?")[:20],
                                                     t.get("count_alltime", 0))
                          for t in tomb[:3]) or "无") if tomb else "无"

    _c = cost.get("cost") or {}
    usd = _c.get("usd")
    off_peak_usd = _c.get("off_peak_usd")
    cache_saved = _c.get("cache_saved_usd")
    cr_tok = int(cost.get("cache_read", 0) or 0)
    cr_pct = cost.get("cache_hit_pct")
    if usd is not None:
        if off_peak_usd is not None and off_peak_usd != usd:
            usd_str = "峰值 $%s / 错峰 $%s" % (usd, off_peak_usd)
        else:
            usd_str = "$%s" % usd
        if cache_saved:
            usd_str += "（缓存省 $%s）" % cache_saved
    else:
        usd_str = "成本不可估(部分模型无挂牌价)"
    cr_str = (" | 缓存命中 %s(%s%%)" % (format(cr_tok, ","), cr_pct)
              if cr_pct is not None and cr_tok > 0 else "")
    by_m = cost.get("by_model") or {}
    m_list = " | ".join(
        "%s: %d次/%s tok" % (m, v.get("calls", 0), format(v.get("tokens", 0), ","))
        for m, v in by_m.items()) or "无明细"

    curve = stats_data.get("cost_curve_summary") or stats.cost_curve_summary()
    curve_one = " / ".join(curve.splitlines()[-2:]) if curve else "无"

    pb = stats_data.get("passive_baseline_summary") or stats.passive_baseline_summary()
    pb_one = " / ".join(pb.splitlines()[:2]) if pb else "无"

    # D-103 接进汇报链路（§9 #5b）：此前 digest 交付了却**没人调** = 死代码。
    # ⚠️ 取自 stats_data（= collect() 同一份快照），零参回退只在该键缺失时发生。
    # ⚠️ **这一段必须 fail-safe**：降级简报存在的全部意义就是「LLM 不可用时照样出得来」，
    # 而 `stats.llm_health_summary()` 自己会 `import llm` —— 计数器整块不可读时它抛异常，
    # 简报就会**跟着一起炸**，把唯一还能出稿的路径带走。宁可念「不可读」，不整页挂掉。
    try:
        lh = stats_data.get("llm_health_summary") or stats.llm_health_summary()
    except Exception as _e:  # noqa: BLE001 —— 静默降级同罪，故把原因念出来
        lh = "LLM 失败率不可读（%s: %s）——空读数不是「没失败」，是**没测到**" % (
            type(_e).__name__, _e)
    lh_one = " / ".join(lh.splitlines()[:2]) if lh else "无"

    # D-118：同一份论据——**LLM 挂了的时候恰恰最需要留痕**（改了禁区的当天，
    # 大概率就是模型不可用的那天）。降级单省掉它 = 治理面只在正常时段可见。
    gov = _governance_section(stats_data)
    gov_one = " / ".join(
        str(gov.get(k) or "").replace("\n", " ") for k in ("摘要", "口径说明") if gov.get(k)
    ) or "无（治理面未进入本简报）"

    return (
        f"☀️ 【量化投研早报·CEO简报（LLM降级·纯事实）】\n"
        f"📅 {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
        f"📊 【水位】Cycle {cyc} | G{gen} | 库内策略 {pop} | 累计出线 {val} 套\n"
        f"🧪 【24h实测】回测 {w24.get('cycles_tested', 0)} 轮 / 候选 {w24.get('candidates', 0)} 个 | "
        f"control对照分布 {w24.get('by_verdict', {})}\n"
        f"🚫 【终审门真实拒因(24h活跃)】{gate_lines}\n"
        f"🧬 【control邻点对照拒因(非终审)】{ctl_lines}\n"
        f"🔁 【活跃停滞(近24轮)】{act}\n"
        f"🗄️ 【历史累计·已封存(非24h)】{tomb_str}\n"
        f"💰 【算力账·上一个完整周期 {cost.get('window')} 起】{cost.get('calls', 0)} 次调用 | "
        f"{cost.get('total_tokens', 0):,} token{cr_str} | 折算 {usd_str}\n"
        f"   {m_list}\n"
        f"💱 【换手-成本剖面(历史累计·非24h)】{curve_one}\n"
        f"🆚 【跑赢被动基准(历史累计·非24h)】{pb_one}\n"
        f"🤖 【LLM腿健康度(进程启动以来·非24h)】{lh_one}\n"
        f"🛡️ 【禁区改动留痕(留痕制·非24h)】{gov_one}\n"
        f"📉 【近30天试次级读数·非24h】{_d124_one(stats_data, 'trials_daily_summary', stats.trials_daily_summary)}\n"
        f"🧾 【近30天产出面·非24h】{_d124_one(stats_data, 'research_output_summary', stats.research_output_summary)}\n"
        f"🎯 【口径声明】以上十三段分属：水位 / 24h实测 / 近24轮 / "
        f"上一个完整周期 / 历史累计·非24h / 进程启动以来 / 留痕制·非24h / 近30天试次级·非24h / 近30天产出面·非24h；"
        f"勿跨类引用，数据缺失处未作任何推测。"
    )



def send_daily_report(report_text, state=None):
    """发送日报至 Telegram 消息通道并落盘标记。"""
    today_str = datetime.date.today().isoformat()
    ok = notify.send(report_text)
    if ok:
        log.info("早 8 点 CEO 日报发送成功")
        if state is not None:
            state["last_daily_report_date"] = today_str
            st.save(state)
        else:
            try:
                s = st.load()
                s["last_daily_report_date"] = today_str
                st.save(s)
            except Exception:
                pass
    else:
        log.error("早 8 点 CEO 日报发送失败")
    return ok


def check_and_run_daily_report(state=None, force=False):
    """定时检查：每日早 8 点自动触发；或 force=True 强制触发。"""
    if state is None:
        state = st.load()

    today_str = datetime.date.today().isoformat()
    now_hour = datetime.datetime.now().hour

    # 条件：强制触发 OR (时间在 8:00 及之后，且今天尚未发送过日报)
    should_run = force or (now_hour >= 8 and state.get("last_daily_report_date") != today_str)

    if not should_run:
        return False

    log.info("触发早 8 点 CEO 24小时日报生成 (force=%s)...", force)
    stats_data = get_past_24h_stats(state)
    report_text = generate_ceo_report_text(stats_data)
    return send_daily_report(report_text, state)


if __name__ == "__main__":
    force_run = "--force" in sys.argv or "-f" in sys.argv
    res = check_and_run_daily_report(force=force_run)
    print(f"Daily report finished: {res}")


# =============================================================================
# D-124（2026-10-17）：日报 prompt 的 J/K 两栏 + 降级简报的两段
#
# 起因：用户 2026-10-17 问「近 30 天产出有没有正收益」，而这个问题当时
# **结构性不可答**（台账只剩 2.23 天且没有时间列）。答案在数据层已由
# `stats.trials_daily_digest` / `stats.research_output_digest` 给出，
# 但**没有人看得到**——人工面只有 24h/历史累计那几栏，产出面一个渲染方都没有
# （D-115「装了但没上膛」的同一形态）。本节是它的接线端。
#
# ⚠️ **本节全部追加在文件末尾，正文只在 4 处做单行内容替换**
# （`:167` 注入 J/K 进 prompt、`:178` 数据纪律第 5 条、`:258` 段数自述、
#  `:339` 起补两段并更新口径声明）：本文件有 9 条锚点按**行号**定位
# （123/141/154/213/251/260/281/335/338），在正文中间插一行会让它们漂移
# ⇒ `scripts/check_claims.py` 当场报违规（D-119）。这也是**上面那段 prompt
# 里"5."与其它条目挤在同一物理行**的原因——不是排版疏忽，是锚点约束。
# =============================================================================


def _d124_payload(stats_data):
    """日报 prompt 的 J/K 两栏（D-124）。**只委托** `stats` 的 digest/summary/explain。

    铁律 10：此处**不自建任何判据**，只把 `stats.collect()` 已分栏的值搬进 prompt；
    缺键则留空字符串（由 prompt 侧「读不到就说读不到」的纪律兜住）。
    """
    sd = stats_data or {}
    td = sd.get("trials_daily") or {}
    ro = sd.get("research_output") or {}
    return {
        "J_近30天试次级读数_非24h": {
            "摘要": sd.get("trials_daily_summary") or "",
            "口径说明": sd.get("trials_daily_note") or "",
            "按周期": td.get("by_tf", []),
            "按族": td.get("by_template", []),
        },
        "K_近30天产出面_非24h": {
            "摘要": sd.get("research_output_summary") or "",
            "口径说明": sd.get("research_output_note") or "",
            "终审动作": ro.get("gate_actions", {}),
            "交付物": ro.get("deliverables", {}),
            "种群样本外": ro.get("population_oos", {}),
        },
    }


def _d124_one(stats_data, key, fn):
    """降级简报取一行摘要。**必须 fail-safe**：

    本段存在的意义就是「LLM 挂了照样出得来」，而零参回退自己抛异常会把唯一还能
    出稿的路径带走（D-107 就是从代码里读出这个真实缺陷、而不是等它发生）。
    失败时**念出原因**而不是留空——空读数会被读成「没有产出」。
    """
    txt = (stats_data or {}).get(key)
    if not txt:
        try:
            txt = fn() or ""
        except Exception as _e:  # noqa: BLE001 —— 静默降级同罪，故把原因念出来
            return "%s不可读（%s: %s）——空读数不是「没有产出」" % (
                key, type(_e).__name__, _e)
    return " / ".join(txt.splitlines()[:2]) if txt else "无"
