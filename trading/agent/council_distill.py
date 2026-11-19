"""闭门会议讨论备忘录定时压缩与经验蒸馏引擎。

核心机制（防止备忘录无限膨胀，去粗取精沉淀为系统永久战法）：
1. 原始备忘录滑动窗口：evolution/council_memos_raw.json 严格保留最新 20 场闭门会议原始辩论记录（防磁盘/内存膨胀）；
2. 周期性多模型经验蒸馏：每累积 3 次闭门会议（或每日投研早报生成前、knowledge节点整理时），
   由 CEO 模型对原始辩论与否决教训进行深度提炼，沉淀为高密度、精炼的永久经验：
   - taboo_patterns（禁忌胡同库）：已被证明无效、严禁反复尝试的模式（如单因子同质化微调）；
   - breakthrough_heuristics（破局战法库）：三模型共识达成的破局打法与组合逻辑；
   - active_target_factors（重点进攻因子族）：确认具备正交收益的因子方向；
3. 冲突消解与上限固化：蒸馏过程自动解决前期与后期结论矛盾，规则数量固化在 Top 15，确保下游 Prompt 载入开销恒定；
4. 经验反哺：直接供 strategy 策略生成、evolve 终审、knowledge 知识库永久归档引用。
"""
import datetime
import json
import logging
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

AGENT_DIR = Path(__file__).resolve().parent
if str(AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(AGENT_DIR))

import config
from state import read_json, write_json_atomic

log = logging.getLogger("council_distill")

RAW_MEMOS_FILE = getattr(config, "D_EVOLUTION", AGENT_DIR.parent / "evolution") / "council_memos_raw.json"
DISTILLED_FILE = getattr(config, "D_EVOLUTION", AGENT_DIR.parent / "evolution") / "council_distilled.json"
MAX_RAW_MEMOS = 20  # 原始备忘录滑动窗口上限
DISTILL_TRIGGER_THRESHOLD = 3  # 每新增 3 场闭门会议自动触发一次蒸馏


def _default_distilled() -> Dict[str, Any]:
    return {
        "version": "1.0",
        "updated_at_cycle": 0,
        "updated_at_time": "",
        "distillation_count": 0,
        "taboo_patterns": [
            "严禁对单因子/伪多因子仅做CVD微调，必然命中锁定集近邻防透支锁并引发过拟合",
            f"严禁日历日年化成交低于{int(float(config.VALIDATE_RULE.get('min_trades_per_year', 52)))}单的低频死尸策略通过终审",
            "微小止盈刷高胜率（收益严重负偏态）策略一票否决"
        ],
        "breakthrough_heuristics": [
            "多空非对称入场必须叠加跨周期持仓量(OI)与清算密集区状态门控",
            "多因子必须采用状态门控(regime gate)+量价共识机制，严禁纯参数堆砌",
            "结构停滞时必须强制跨入正交大类因子（如订单簿失衡、主动大单脉冲）"
        ],
        "active_target_factors": [
            "alpha101_006_v1",
            "alpha101_012_v1",
            "cvd_absorption_reversal_v1",
            "liquidation_spike_rejection_v1",
            "vol_expansion_momentum_v1"
        ]
    }


def load_distilled() -> Dict[str, Any]:
    """读取已蒸馏沉淀的永久战法与禁忌库。"""
    if not DISTILLED_FILE.exists():
        d = _default_distilled()
        write_json_atomic(DISTILLED_FILE, d)
        return d
    try:
        data = read_json(DISTILLED_FILE, _default_distilled())
        if isinstance(data, dict):
            data.setdefault("taboo_patterns", [])
            data.setdefault("breakthrough_heuristics", [])
            data.setdefault("active_target_factors", [])
            return data
    except Exception:
        pass
    return _default_distilled()


def record_council_meeting(memo_entry: Dict[str, Any], cycle: int = 0) -> bool:
    """持久化单次闭门会议记录，维护滑动窗口，并在达到阈值时自动触发经验蒸馏。"""
    try:
        raw_list = read_json(RAW_MEMOS_FILE, [])
        if not isinstance(raw_list, list):
            raw_list = []

        entry = {
            "cycle": cycle,
            "recorded_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "topic": memo_entry.get("topic", "闭门会议"),
            "debate_focus": memo_entry.get("debate_focus", ""),
            "challenger_memo": memo_entry.get("challenger_memo", {}),
            "compliance_memo": memo_entry.get("compliance_memo", {}),
            "final_ruling": memo_entry.get("final_ruling", {}),
            "verdict": memo_entry.get("verdict", "ACCEPT"),
            "summary": memo_entry.get("summary", ""),
            "distilled": False
        }
        raw_list.append(entry)

        # 滑动窗口硬截断（防无限膨胀）
        if len(raw_list) > MAX_RAW_MEMOS:
            raw_list = raw_list[-MAX_RAW_MEMOS:]

        write_json_atomic(RAW_MEMOS_FILE, raw_list)
        log.info("闭门会议记录已落盘 (当前保留 %d 条原始备忘录)", len(raw_list))

        # 检查是否满足自动蒸馏阈值
        undistilled = [m for m in raw_list if not m.get("distilled")]
        if len(undistilled) >= DISTILL_TRIGGER_THRESHOLD:
            log.info("未蒸馏闭门会议达 %d 场，自动触发经验压缩蒸馏...", len(undistilled))
            distill_memos(cycle=cycle)
        return True
    except Exception as e:
        log.warning("保存闭门会议记录失败: %s", e)
        return False


def distill_memos(cycle: int = 0, force: bool = False) -> Dict[str, Any]:
    """对原始闭门会议备忘录进行大模型智能压缩蒸馏，去粗取精消解冲突，提炼核心永久经验。"""
    raw_list = read_json(RAW_MEMOS_FILE, [])
    if not isinstance(raw_list, list) or not raw_list:
        return load_distilled()

    undistilled = [m for m in raw_list if not m.get("distilled")]
    if not undistilled and not force:
        return load_distilled()

    current_distilled = load_distilled()

    # 构造蒸馏分析提示词
    recent_memos_summary = []
    for m in raw_list[-8:]:
        recent_memos_summary.append({
            "cycle": m.get("cycle"),
            "topic": m.get("topic"),
            "focus": m.get("debate_focus"),
            "challenger_advice": m.get("challenger_memo", {}).get("breakout_tactics") or m.get("challenger_memo", {}).get("recommended_families"),
            "compliance_flags": m.get("compliance_memo", {}).get("risk_flags") or m.get("compliance_memo", {}).get("redlines"),
            "ruling": m.get("final_ruling", {})
        })

    prompt = (
        "你是量化投资委员会主席（Lead CEO）。以下是近期系统多次闭门会议讨论积累的原始辩论备忘录，"
        "以及现有的已蒸馏经验库。\n"
        "请将这些零散的会议记录进行【经验压缩与知识蒸馏】，去除偶发噪音、消解前后矛盾，"
        "提炼成全系统策略开发与终审必须长期遵循的【核心投资战法与禁忌库】。\n\n"
        f"【当前已有核心经验库】：\n{json.dumps(current_distilled, ensure_ascii=False, indent=2)}\n\n"
        f"【近期闭门会议讨论备忘录】：\n{json.dumps(recent_memos_summary, ensure_ascii=False, indent=2)}\n\n"
        "【蒸馏任务要求】：\n"
        "1. 全部用通俗易懂、尖锐明确的大白话，直指量化交易因果逻辑；\n"
        "2. taboo_patterns (禁忌胡同库)：提炼已被证明无效、严禁下一阶段重复踩坑的模式（合并同类项，严格保留 Top 8-15 条）；\n"
        "3. breakthrough_heuristics (破局战法库)：三方模型共识确认有效的实战打法与因子协同机制（严格保留 Top 8-15 条）；\n"
        "4. active_target_factors (重点进攻因子族)：根据最新讨论与正交性评估，列出当前最值得推进的高优先级因子；\n"
        "5. 严格输出唯一标准 JSON，格式如下：\n"
        "{\n"
        '  "taboo_patterns": ["大白话禁忌1", "大白话禁忌2", ...],\n'
        '  "breakthrough_heuristics": ["大白话有效战法1", "大白话有效战法2", ...],\n'
        '  "active_target_factors": ["factor_a", "factor_b", ...]\n'
        "}"
    )

    try:
        import llm
        raw_out = llm.chat(
            [{"role": "user", "content": prompt}],
            max_tokens=1500,
            tier="supervisor"
        )
        parsed = llm.extract_json(raw_out)
        if isinstance(parsed, dict) and "taboo_patterns" in parsed and "breakthrough_heuristics" in parsed:
            new_distilled = {
                "version": "1.0",
                "updated_at_cycle": cycle or current_distilled.get("updated_at_cycle", 0),
                "updated_at_time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "distillation_count": current_distilled.get("distillation_count", 0) + 1,
                "taboo_patterns": [str(x) for x in parsed["taboo_patterns"][:15]],
                "breakthrough_heuristics": [str(x) for x in parsed["breakthrough_heuristics"][:15]],
                "active_target_factors": [str(x) for x in parsed.get("active_target_factors", [])[:15]]
            }
            write_json_atomic(DISTILLED_FILE, new_distilled)

            # 标记原始记录为已蒸馏
            for m in raw_list:
                m["distilled"] = True
            write_json_atomic(RAW_MEMOS_FILE, raw_list)
            log.info("闭门会议经验蒸馏完成 (第 %d 次蒸馏)，沉淀禁忌 %d 条，有效战法 %d 条",
                     new_distilled["distillation_count"],
                     len(new_distilled["taboo_patterns"]),
                     len(new_distilled["breakthrough_heuristics"]))
            return new_distilled
    except Exception as e:
        log.warning("经验蒸馏大模型调用失败，保持现有经验库: %s", e)

    return current_distilled


def format_rules_for_strategy_prompt() -> str:
    """将蒸馏出的经验与禁忌格式化为 strategy.py 提案生成 Prompt 的注入块。"""
    d = load_distilled()
    taboos = d.get("taboo_patterns", [])
    heuristics = d.get("breakthrough_heuristics", [])
    targets = d.get("active_target_factors", [])

    lines = ["【闭门投资委员会·核心战法与禁忌红线（已蒸馏经验）】："]
    if taboos:
        lines.append("🚫 【绝对禁忌（触碰必被拒，严禁生成）】：")
        for t in taboos[:8]:
            lines.append(f"  - {t}")
    if heuristics:
        lines.append("⚡ 【推荐破局战法（高优先级采纳）】：")
        for h in heuristics[:8]:
            lines.append(f"  - {h}")
    if targets:
        lines.append(f"🎯 【钦定进攻因子】：{', '.join(targets[:10])}")
    return "\n".join(lines)


if __name__ == "__main__":
    d = load_distilled()
    print("Distilled Knowledge Summary:")
    print(f"Taboos ({len(d.get('taboo_patterns', []))}): {d.get('taboo_patterns')[:2]}")
    print(f"Heuristics ({len(d.get('breakthrough_heuristics', []))}): {d.get('breakthrough_heuristics')[:2]}")
