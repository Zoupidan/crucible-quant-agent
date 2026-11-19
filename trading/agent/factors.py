"""D-005 因子打分引擎：各种因素/现象的分数累加 = 因子。

每个因子：score(0-100) + confidence(0-100) + evidence_count，存档、逐轮再评估、
虚高按比例下调、上限 100%。
纪律（D-005）：证据只准来自样本外——本模块不制造证据，只接收调用方传入的
OOS 证据（apply_evidence 的 delta 必须来自样本外/锁定集观察）；每代 reconcile
对无新证据的因子按比例衰减（虚高按比例下调）。
"""
from config import D_EVOLUTION
from state import read_json, write_json_atomic

FACTOR_FILE = D_EVOLUTION / "factors.json"
MAX_SCORE = 100.0
DECAY_PER_GEN = 0.06     # 无新证据每代按 6% 比例下调（虚高收敛）
DAMP_FIRST = 0.25        # 单条证据影响力下限（防止连续证据把分数推爆表）
HIST_KEEP = 24           # 每个因子保留最近证据历史条数

def load():
    return read_json(FACTOR_FILE, {})

def save(factors):
    write_json_atomic(FACTOR_FILE, factors)

def _new(name, cycle, note):
    return {"name": name, "score": 0.0, "confidence": 0.0, "evidence_count": 0,
            "created_cycle": cycle, "updated_cycle": cycle,
            "history": [{"cycle": cycle, "delta": 0.0, "note": note}]}

def apply_evidence(factors, name, delta, confidence, cycle, note):
    """累积一条 OOS 证据到因子。delta∈[-100,100]；confidence∈[0,100]。
    证据越多单条影响力越小（防虚高）；分数钳位 [0,100]；置信取证据加权平均。"""
    confidence = max(0.0, min(100.0, confidence))
    delta = max(-100.0, min(100.0, delta))
    f = factors.get(name) or _new(name, cycle, note)
    dampen = max(DAMP_FIRST, 1.0 - 0.05 * f["evidence_count"])
    f["score"] = max(0.0, min(MAX_SCORE, f["score"] + delta * (confidence / 100.0) * dampen))
    f["confidence"] = ((f["confidence"] * f["evidence_count"] + confidence)
                       / (f["evidence_count"] + 1))
    f["evidence_count"] += 1
    f["updated_cycle"] = cycle
    f["history"].append({"cycle": cycle, "delta": round(delta, 2),
                         "note": str(note)[:80]})
    f["history"] = f["history"][-HIST_KEEP:]
    f["score"] = round(f["score"], 2)
    f["confidence"] = round(f["confidence"], 1)
    factors[name] = f
    return f

def reconcile(factors, cycle):
    """逐轮再评估：本轮无新证据的因子按比例下调（虚高收敛）；上限 100 已由钳位保证。"""
    for name, f in list(factors.items()):
        if f.get("updated_cycle") == cycle:
            continue
        decay = -f["score"] * DECAY_PER_GEN
        f["score"] = round(max(0.0, min(MAX_SCORE, f["score"] + decay)), 2)
        f["confidence"] = round(f["confidence"] * (1 - DECAY_PER_GEN), 1)
        f["history"].append({"cycle": cycle, "delta": round(decay, 2), "note": "stale_decay"})
        f["history"] = f["history"][-HIST_KEEP:]
    return factors

def summary(factors, top=3):
    """按分数取 top 因子（供 digest/审计使用）。"""
    rows = sorted(factors.values(), key=lambda f: -f["score"])[:top]
    return [f"{f['name']}(分{f['score']}/置信{f['confidence']}/证据{f['evidence_count']})"
            for f in rows]

def family_factor(factors, template, tf):
    """模板×周期家族因子得分（0-100）——优化/验证槽位分配用。"""
    f = factors.get(f"{template}@{tf}")
    return f["score"] if f else 0.0

def bootstrap_evidence(factors, analysis, cycle):
    """【2026-09-12 停用】原实现以「LLM 文本子串命中」硬编码注入分数 —— 那不是证据。

    ## 为什么停用（地基审计 D2，逐行核对 + 线上实测）

    原实现把 3 个家族的**固定 delta** 硬编码在 `_SEED_MAP`：
        taker_exhaustion_climax_v1@15m     delta=22  confidence=80
        taker_exhaustion_climax_v1@5m      delta=20  confidence=78
        cvd_momentum_continuation_v1@15m   delta=10  confidence=65
    触发条件是 `factor_name in " ".join(analysis["state_observations"])` ——
    **只要 LLM 生成的分析文本里出现该名字就注入分数**。这是关键词命中，不是样本外
    观测，与本模块头部"证据只准来自 OOS"的纪律直接冲突；原 docstring 自称
    "注入 delta 来自分析结论（OOS），符合 D-005 证据纪律"，**不成立**。

    **更严重**：`taker_exhaustion_climax_v1` 恰是 c1122 前视事故中被**物理隔离**的因子
    （`evolution/lookahead_quarantine.json::quarantined_factors`，共 6 个，文件已移入
    `agent/signals_custom/_quarantined_lookahead/`、注册表条目已摘除、不可加载）。
    原实现等于每一轮都在给一个已定性的前视因子反复注入 +22 / +20 的正分。

    **且写入的 key 永不被读取**：`family_factor()` 的唯一调用点在
    `nodes/optimize.py:410`，其 template 恒为多因子族之一（该节点前置门已过滤
    `template in factor_combo.MULTIFACTOR_TEMPLATES`，D-091 起为三族），
    故只有 `factor_*@*` 键可达。即原实现
    "伪造证据 + 给前视因子加分 + 全部写进死键"三重错误叠加。

    保留函数签名与返回类型（调用点在 🔒 禁区 `nodes/evolve.py:1647`，不擅自改动其
    调用形态），但**不再注入任何东西**。真证据仍由 `apply_evidence` 的终审门禁路径
    写入（通过 +20 / 拒绝 −12），那才是 OOS 来源。
    """
    return 0