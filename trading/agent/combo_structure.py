"""组合结构合规扫描（2026-09-12 第 7 轮新增模块）。

## 为什么需要它（第一性原理 + 实测证据）

D-003 明文：**「单因子仅具备弱预测性，严禁作为独立策略使用」**，系统必须以
`factor_combo` 多因子状态门控组合为核心。而 `determine` 一个组合是否真的"多因子"，
从来没有任何机械检验 —— 系统只看 `len(factors) >= 2`。

**实测（BTCUSDT 15m，100k bar，26 个去重后的真实组合）：**

| 结构失效类型 | 判据 | 出现率 |
|---|---|---|
| **E1 零激活配重** | 组合中某因子**激活 0 次**（从不触发） | **46.2%** |
| **E2 无共激活** | 任意两因子**从未在同一 bar 同时非零** | **46.2%** |
| **E3 共激活全反向** | 两因子同触发时**方向恒相反**（加权和相互抵消） | **23.1%** |
| **E4 完全冗余** | 两因子同触发时**方向恒相同**（无信息增益） | **23.1%** |
| **至少一项** | — | **92.3%（24/26）** |

实例：`pinbar_rejection_v4` + `taker_pin_reclaim_v1` **两个因子各激活 0 次**
（组合完全无信号）；`cvd_divergence_reversal_v1`（75 次激活）配
`taker_sweep_vol_expansion_v1`（1324 次）**共激活仅 2 根 bar 且一致率 0.0**。

## 后果（为什么这是"金融级可信度"问题）

1. **对 D-003 禁令的形式规避**：E1 类组合名义上 2~3 因子、实质是单因子策略
   （一个因子从不触发，另一个承担全部交易），却因 `len(factors) >= 2` 通过了
   "伪 combo" 检查。
2. **"多因子共振"多数不存在**：92.3% 的组合要么从不共激活、要么同触发时
   反向抵消或完全冗余。把这种组合当"共振策略"评估与晋升，是结构性的自欺。
3. **过拟合的温床**：反向/冗余配重相当于在打分里掺入噪声或常数，
   使适应度排名失去意义。

## 为什么要沉淀成**知识**而不是只写 lessons

旧的组合归因只进 `evolution/lessons.json`（`KEEP_LESSONS = 60` 滚动窗口）
⇒ **会随时间被新条目挤掉、蒸发**。董事会在第 6 轮明确了这一缺口。
本模块把结构发现**up-sert 成持久知识条目**（`knowledge/entries/`），
由 `nodes/knowledge.py` 每轮渲染进 `library.md`，从而进入后续策略生成的 prompt。

## 设计纪律

- **纯机械**：只算因子序列的激活/共激活统计，**不调用 LLM、不做判断性推理**；
- **按身份 upsert**：key = sha1(tag + 因子名有序元组 + tf)，同一发现只累积证据
  （`n_observations`、首末 cycle），**不重复新建**，避免污染 395 条知识库；
- **schema 合规**：`params` 用 `[]`（不用异形数据；c451 事故教训），
  实测数值放 `evidence` 扩展键（已有 `factor_meta`/`regime` 先例）；
- **失败不阻塞**：调用方（knowledge 节点）必须 try/except；
- **零依赖**：纯 Python 标准库（D-006）。
"""
import hashlib
import json
import os
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import config  # noqa: E402
import factor_combo  # noqa: E402  —— MULTIFACTOR_TEMPLATES 单一定义处（D-091）

# 多因子假设族集合的别名（全仓统一从此处取，禁止各处各写一份字面量）。
MULTIFACTOR_TEMPLATES = factor_combo.MULTIFACTOR_TEMPLATES

KNOWLEDGE_FAMILY = "组合结构失效"
SOURCE_TAG = "combo_structure_scan"
_STRUCT_PREFIX = "struct-"
# 2026-09-18 路线丙：行窗口收敛到 config.TF_WINDOW_ROWS（单一真源）。
# 原 CAP_ROWS = 100_000 已移除——本模块不再自行截断，一律经 config.window_rows(tf)。

TAG_LABEL = {
    "E1_零激活配重": "组合内某因子从不触发（名义多因子、实质单因子）",
    "E2_无共激活": "两因子从未在同一 bar 同时触发（不存在共振）",
    "E3_共激活全反向": "两因子同触发时方向恒相反（加权和相互抵消）",
    "E4_完全冗余": "两因子同触发时方向恒相同（无信息增益）",
}


# ---------------------------------------------------------------- 统计核心
def analyze(factors, rows):
    """返回 {act:[...], pairs:[{i,j,co,agree}], tags:[...]}；无法计算时返回 None。

    只做一件事：把"这个组合在结构上是否真的多因子"变成可复核的数字。
    判据均为**定义式**（0 次激活、0 次共激活、一致率恰为 0.0 / 1.0），不是可调旋钮。

    ⚠️ 必须传真实 `rows`：D-015 规定 7 参（CVD/taker 流量）因子在 rows 缺失时
    必须诚实失败而非以 closes 顶替 —— 传 None 会让 84% 的因子直接抛错。
    """
    import factor_combo as fc

    closes = [float(x["close"]) for x in rows]
    highs = [float(x["high"]) for x in rows]
    lows = [float(x["low"]) for x in rows]
    vols = [float(x["volume"]) for x in rows]

    series = []
    for f in factors:
        try:
            s = fc.compute_factor_series(f, rows, closes, highs, lows, vols)
        except Exception:
            return None
        if len(s) != len(closes):
            return None
        series.append(s)
    if not series:
        return None

    n = len(closes)
    act = [sum(1 for x in s if x != 0) for s in series]
    pairs = []
    for i in range(len(series)):
        for j in range(i + 1, len(series)):
            a, b = series[i], series[j]
            co = same = 0
            for t in range(n):
                av, bv = a[t], b[t]
                if av != 0 and bv != 0:
                    co += 1
                    if av == bv:
                        same += 1
            pairs.append({"i": factors[i].get("name"), "j": factors[j].get("name"),
                          "ii": i, "jj": j,
                          "co": co, "agree": (round(same / co, 4) if co else None)})

    tags = []
    dead = [factors[k].get("name") for k, a in enumerate(act) if a == 0]
    if dead:
        tags.append("E1_零激活配重")
    if pairs and all(p["co"] == 0 for p in pairs):
        tags.append("E2_无共激活")
    if any(p["co"] > 0 and p["agree"] == 0.0 for p in pairs):
        tags.append("E3_共激活全反向")
    if any(p["co"] > 0 and p["agree"] == 1.0 for p in pairs):
        tags.append("E4_完全冗余")
    return {"act": act, "pairs": pairs, "tags": tags, "dead": dead}


def scan_specs(specs, rows_by_tf):
    """对一批 spec 做结构扫描，返回 findings 列表。rows_by_tf: {tf: rows}。"""
    findings = []
    for spec in specs or []:
        tf = (spec or {}).get("tf") or "15m"
        rows = rows_by_tf.get(tf)
        factors = ((spec or {}).get("params") or {}).get("factors") or []
        if not rows or len(factors) < 2:
            continue
        r = analyze(factors, rows)
        if not r or not r["tags"]:
            continue
        findings.append({"tf": tf, "factors": factors, "result": r})
    return findings


def _load_rows(tf, cache):
    """组合结构扫描用的行窗口：与回测/终审**同口径**（config.window_rows 单一真源）。
    窗口在数据边界施加，此处不再自行截断——口径分散会让不同阶段的样本长度不一致。"""
    if tf in cache:
        return cache[tf]
    try:
        import data
        rows, _note = data.get_bars("BTCUSDT", tf, window=config.window_rows(tf))
    except Exception:
        rows = []
    cache[tf] = rows
    return rows


def scan_population():
    """扫描当前种群的组合结构。返回 findings（只含确有结构问题的组合）。"""
    try:
        pop = json.loads((config.D_EVOLUTION / "population.json").read_text(encoding="utf-8"))
    except Exception:
        return []
    specs = [c.get("spec") for c in pop if isinstance(c, dict) and c.get("spec")]
    cache = {}
    tfs = { (s or {}).get("tf") or "15m" for s in specs }
    rows_by_tf = {tf: _load_rows(tf, cache) for tf in tfs}
    return scan_specs(specs, rows_by_tf)


# ---------------------------------------------------------------- 知识落盘
def _entry_id(tag, names, tf):
    key = "%s|%s|%s" % (tag, "|".join(sorted(names)), tf)
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:12]


def _texts(tag, names, tf, result):
    """生成 name / idea / invalidation。全部为机械描述，不含推测。"""
    ns = [str(x) for x in names]
    act_map = dict(zip(ns, result["act"]))
    if tag == "E1_零激活配重":
        dead = result["dead"]
        alive = [(x, act_map.get(x)) for x in ns if x not in dead]
        name = "结构失效[零激活配重]：%s 从不触发（%s）" % ("、".join(dead), tf)
        idea = ("组合声明 %d 个因子，但 %s 在样本内**激活 0 次**（从不产生信号），"
                "全部交易实际由 %s 承担 ⇒ 名义多因子、实质单因子。"
                "该组合以 `len(factors)>=2` 通过 D-003 的伪 combo 检查，属**形式合规、"
                "实质违反单因子禁令**。此类组合不得作为'多因子共振策略'评估或晋升。"
                % (len(ns), "、".join(dead),
                   "、".join("%s(%d 次)" % (x, a) for x, a in alive) or "其余因子"))
        inval = "该因子在更长样本或不同周期上开始产生非零信号后，本结论需重测"
    elif tag == "E2_无共激活":
        pr = [p for p in result["pairs"] if p["co"] == 0]
        name = "结构失效[无共激活]：%s 从未同时触发（%s）" % (
            "、" .join("%s×%s" % (p["i"], p["j"]) for p in pr[:2]), tf)
        idea = ("组合内因子两两**从未在同一 bar 同时非零** ⇒ 不存在'多因子状态门控协同'，"
                "各因子只是在不同时间各自择时。激活次数：%s。"
                "此时 'weighted_score 加权合成' 退化为对稀疏脉冲的简单叠加，"
                "不构成共振证据。" % "、".join("%s=%d" % (x, act_map.get(x, 0)) for x in ns))
        inval = "样本扩展后出现非零共激活 bar 时需重测"
    elif tag == "E3_共激活全反向":
        pr = [p for p in result["pairs"] if p["co"] > 0 and p["agree"] == 0.0]
        name = "结构失效[共激活全反向]：%s 同触发时方向恒相反（%s）" % (
            "、" .join("%s×%s" % (p["i"], p["j"]) for p in pr[:2]), tf)
        idea = ("因子对在同触发的 %d 根 bar 上**方向 100%% 相反**（一致率 0.0000）"
                "⇒ 加权和在配对上相互抵消，净信号趋零。"
                "这类配对在打分里等价于噪声注入，会使适应度排名失真（过拟合温床）。"
                % (pr[0]["co"] if pr else 0))
        inval = "一致率显著偏离 0 时需重测"
    else:  # E4_完全冗余
        pr = [p for p in result["pairs"] if p["co"] > 0 and p["agree"] == 1.0]
        name = "结构失效[完全冗余]：%s 同触发时方向恒相同（%s）" % (
            "、" .join("%s×%s" % (p["i"], p["j"]) for p in pr[:2]), tf)
        idea = ("因子对在同触发的 %d 根 bar 上**方向 100%% 相同**（一致率 1.0000）"
                "⇒ 两者承载同一信息，组合不获得信息增益（仅重复计量）。"
                "同时会造成权重归一化后实际暴露被放大。" % (pr[0]["co"] if pr else 0))
        inval = "一致率显著下降时需重测"
    return name, idea, inval


def to_entry(finding, cycle):
    tag = finding["result"]["tags"][0]
    names = [f.get("name") for f in finding["factors"]]
    name, idea, inval = _texts(tag, names, finding["tf"], finding["result"])
    return {
        "name": name,
        "family": KNOWLEDGE_FAMILY,
        "idea": idea,
        "params": [],                      # c451 教训：绝不放异形数据
        "markets": ["BTCUSDT"],
        "market_state": "全状态（结构性问题，与行情无关）",
        "invalidation": inval,
        "topic": "组合结构合规审计",
        "cycle": int(cycle or 0),
        "source": SOURCE_TAG,
        "at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "evidence": {                      # 扩展键（schema 容忍未知字段，已有先例）
            "tag": tag,
            "tag_meaning": TAG_LABEL.get(tag, tag),
            "tf": finding["tf"],
            "factors": names,
            "activations": dict(zip(names, finding["result"]["act"])),
            "pairs": finding["result"]["pairs"],
            "all_tags": finding["result"]["tags"],
        },
    }


def upsert_knowledge(findings, cycle, entries_dir=None):
    """把结构发现 upsert 成持久知识条目。返回写入/更新的文件名列表。

    按身份 upsert：同一 (tag, 因子名集合, tf) 只保留一条，累积
    `evidence.n_observations` 与首/末 cycle，避免每轮新建污染知识库。
    """
    d = entries_dir or config.D_KNOWLEDGE_ENTRIES
    try:
        d.mkdir(parents=True, exist_ok=True)
    except Exception:
        return []
    written = []
    for fd in findings or []:
        entry = to_entry(fd, cycle)
        ident = _entry_id(fd["result"]["tags"][0],
                          [f.get("name") for f in fd["factors"]], fd["tf"])
        path = d / ("%s%s.json" % (_STRUCT_PREFIX, ident))
        prev = None
        if path.exists():
            try:
                prev = json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                prev = None
        if isinstance(prev, dict) and isinstance(prev.get("evidence"), dict):
            pe = prev["evidence"]
            entry["evidence"]["n_observations"] = int(pe.get("n_observations") or 1) + 1
            entry["evidence"]["first_seen_cycle"] = pe.get("first_seen_cycle", prev.get("cycle"))
        else:
            entry["evidence"]["n_observations"] = 1
            entry["evidence"]["first_seen_cycle"] = int(cycle or 0)
        entry["evidence"]["last_seen_cycle"] = int(cycle or 0)
        try:
            tmp = str(path) + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(entry, f, ensure_ascii=False, indent=1)
            os.replace(tmp, path)
            written.append(path.name)
        except OSError:
            continue
    return written


# ------------------------------------------------- 结构可信度乘子（D-045 董事会批复）
# 从第一性原理把董事会的三条指令统一成一个连续函数：
#   (a)「单因子出线没问题，但**现实概率**非常低，不能一刀砍死」
#        ⇒ 不做二元否决；给单因子一个**低先验乘子**（它仍可出线，只是要先证明自己
#          显著优于组合）。
#   (b)「不能为了出线而组合」（第 7 轮实测：46.2% 的组合存在零激活配重）
#        ⇒ 对"名义多因子、实质单因子"给**同一个低先验**——
#          **关键不变量：假组合的乘子 ≤ 单因子先验**，否则"加个死因子"就有套利空间。
#   (c)「别掉进投降陷阱」
#        ⇒ 本机制**不放宽任何质量门禁**（TPY/E/赔率/R²/DSR 一律不动）；
#          它只改变**排序先验**，让"真结构"与"假结构"在竞争中公平区分。
#
# 有效贡献 k_eff 的定义（每项都可复核，无需 LLM）：
#   contrib_i = 0                     若该因子激活 0 次（从不产生信号）
#             = redundancy_weight     若与某同伴共激活且方向恒相同（无信息增益，仅重复计量）
#             = conflict_weight       若与某同伴共激活且方向恒相反（相互抵消）
#             = 1                     其余（确在贡献）
# 先验曲线：
#   k_eff <= 1 : credibility = single_factor_prior × k_eff   （0 因子 → zero_keff_floor）
#   k_eff >  1 : 线性升到 1.0，在 k_eff >= full_credit_keff 处给满额
def _cred_cfg():
    d = {"single_factor_prior": 0.35, "full_credit_keff": 2.0,
         "redundancy_weight": 0.5, "conflict_weight": 0.25,
         "zero_keff_floor": 0.05}
    try:
        d.update(getattr(config, "STRUCTURAL_CREDIBILITY", {}) or {})
    except Exception:
        pass
    return d


def credibility_of_keff(k_eff):
    """把有效贡献因子数映射成 [0,1] 的结构可信度乘子（纯函数，便于单测）。"""
    c = _cred_cfg()
    floor = float(c["zero_keff_floor"])
    prior = float(c["single_factor_prior"])
    full = max(1.0001, float(c["full_credit_keff"]))
    if k_eff <= 0:
        return floor
    if k_eff <= 1.0:
        return round(prior * k_eff, 4)
    return round(prior + (1.0 - prior) * min(1.0, (k_eff - 1.0) / (full - 1.0)), 4)


def contributions(result):
    """由 analyze() 的产物算出每个因子的有效贡献与 k_eff。

    取值语义（全部可复核，无启发式）：
      0.0                 该因子激活 0 次 —— 从不产生信号，等于纯配重
      redundancy_weight   与同伴共激活且方向恒相同 —— 无信息增益，仅重复计量
      conflict_weight     与同伴共激活且方向恒相反 —— 相互抵消
      1.0                 其余（确在贡献）

    多个同伴判定冲突时取**最严**（最小值），保证单调性。
    """
    c = _cred_cfg()
    act = result["act"]
    n = len(act)
    contrib = [1.0] * n
    reasons = [""] * n
    for i, a in enumerate(act):
        if a == 0:
            contrib[i] = 0.0
            reasons[i] = "激活 0 次，从不产生信号（纯配重）"
    for p in result["pairs"]:
        if p["co"] <= 0:
            continue
        i, j = p["ii"], p["jj"]
        if p["agree"] == 1.0:
            w, why = float(c["redundancy_weight"]), "与同伴共激活时方向恒相同（冗余，无信息增益）"
        elif p["agree"] == 0.0:
            w, why = float(c["conflict_weight"]), "与同伴共激活时方向恒相反（相互抵消）"
        else:
            continue
        for k in (i, j):
            if contrib[k] > w:
                contrib[k] = w
                reasons[k] = why
    return contrib, round(sum(contrib), 4), reasons


def evaluate(factors, rows):
    """返回 {n, k_eff, credibility, contrib, reasons, tags, act, pairs}；不可算时 None。"""
    r = analyze(factors, rows)
    if not r:
        return None
    contrib, k_eff, reasons = contributions(r)
    return {"n": len(factors), "k_eff": k_eff,
            "credibility": credibility_of_keff(k_eff),
            "contrib": contrib, "reasons": reasons,
            "tags": r["tags"], "act": r["act"], "pairs": r["pairs"]}


def structural_credibility(entry, rows, cache=None):
    """给一条候选（population entry）算结构可信度乘子。

    - 全部多因子假设族（factor_combo / factor_rank / factor_consensus，k>=2）：按 k_eff 给分；
    - 单模板或单因子（k==1 或 template 不属多因子族）：一律 `single_factor_prior`；
    - 无法计算（因子序列缺失/加载失败）：返回 None，由调用方按"不惩罚也不奖励"处理。
    结果可通过 `cache`（dict）按 key 复用，避免同轮重复计算。
    """
    spec = (entry or {}).get("spec") or {}
    params = spec.get("params") or {}
    factors = params.get("factors") or []
    tpl = str(spec.get("template") or "")
    if cache is not None:
        ck = entry.get("key") or repr(sorted(f.get("name") or "" for f in factors))
        if ck in cache:
            return cache[ck]
    if tpl in MULTIFACTOR_TEMPLATES and len(factors) >= 2:
        ev = evaluate(factors, rows) if rows else None
        out = None if ev is None else {"credibility": ev["credibility"],
                                       "k_eff": ev["k_eff"],
                                       "n": ev["n"],
                                       "tags": ev["tags"],
                                       "reasons": ev["reasons"]}
    else:
        # 单模板 / 单因子：低先验，但不是否决
        out = {"credibility": credibility_of_keff(1.0), "k_eff": 1.0,
               "n": max(1, len(factors)), "tags": ["SINGLE_FACTOR_PRIOR"],
               "reasons": ["单因子/单模板：按低先验计（现实概率低，但不否决）"]}
    if cache is not None:
        cache[ck] = out
    return out


def digest(findings, limit=4):
    """给 prompt/日志用的短摘要。"""
    if not findings:
        return ""
    agg = {}
    for fd in findings:
        for t in fd["result"]["tags"]:
            agg[t] = agg.get(t, 0) + 1
    parts = ["%s×%d" % (t, n) for t, n in sorted(agg.items(), key=lambda x: -x[1])]
    return "结构合规扫描：%d 个组合存在结构失效（%s）" % (len(findings), "、".join(parts[:limit]))


def main(argv=None):
    """CLI：python3 -m combo_structure [--write] [--cycle N]"""
    argv = argv if argv is not None else sys.argv[1:]
    write = "--write" in argv
    cyc = 0
    if "--cycle" in argv:
        try:
            cyc = int(argv[argv.index("--cycle") + 1])
        except (IndexError, ValueError):
            cyc = 0
    findings = scan_population()
    print("扫描到结构失效组合：%d" % len(findings))
    for fd in findings:
        print("  tf=%s 因子=%s 激活=%s ⇒ %s"
              % (fd["tf"], [f["name"][:28] for f in fd["factors"]],
                 fd["result"]["act"], fd["result"]["tags"]))
        for p in fd["result"]["pairs"]:
            print("      %s × %s : 共激活=%d 一致率=%s"
                  % (p["i"][:26], p["j"][:26], p["co"], p["agree"]))
    print(digest(findings))
    if write:
        w = upsert_knowledge(findings, cyc)
        print("已 upsert 知识条目 %d 条：%s" % (len(w), w))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
