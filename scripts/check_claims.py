#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""结论审计轨迹核查器（原名"闸门"——D-068 已正名为审计轨迹）。

**为什么正名**（2026-09-27 实测，C-12/C-13/C-11）：
原实现被称为"闸门"，暗示它能拦住我。实测：
  · 篡改台账的结论文本 + 状态 ⇒ 退出码仍 0，不报告 ⇒「只增不改」无强制；
  · 把任意违规条目标成「已修正」⇒ rc 1→0 且该条不再被判违规 ⇒ 一个词的静默豁免口；
  · 它只遍历**已存在**的条目，全函数没有任何"本该有哪些结论"的输入
    ⇒ 对"我没记条目"这类失效**零保护**，而四次翻车全是这一类。
**它能做的只有一件事：事后让违规对人可审。** 措辞已按此重写，请勿再当作闸门引用。

用法：python3 scripts/check_claims.py [--strict]
退出码 0 = 无违规；非 0 = 有违规（逐条列出）。**它拦不住任何东西，只报告。**
"""
import hashlib
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LEDGER = os.path.join(ROOT, "docs", "claims_ledger.md")
AGENTS = os.path.join(ROOT, "AGENTS.md")
# 代码锚点解析基准：台账里的路径形如 `agent/llm.py` ⇒ 实际在 <root>/trading/agent/llm.py
CODE_ROOTS = (os.path.join(ROOT, "trading"), ROOT)

TYPES = ("事实", "推断", "待验证")
GATES = ("① 消费方", "② 普查", "③ 数据有效性", "④ 测试即规格")
STATUS_LIVE = ("生效中", "待验证")
STATUS_ARCHIVED = "已修正"

SIX_RULES = [
    ("消费方未 grep 就断言影响面", "C-2026-09-27-01"),
    ("单点样本推广成全局", "C-2026-09-27-02"),
    ("数据为空未确认生产者已运行", "C-2026-09-27-03"),
    ("探针写入被测量对象", "C-2026-09-27-04"),
    ("测试读的键/参数不存在", "D-064"),
    ("测试 docstring 编码了 bug / 桩签名漂移", "D-065 / D-065b"),
]

ENTRY_RE = re.compile(r"^### (C-\d{4}-\d{2}-\d{2}-\d+)\s*$", re.M)
LINE_REF_RE = re.compile(r"`?([A-Za-z_][\w/]*\.py)`?\s*[:：]\s*(\d+)")
CHAIN_RE = re.compile(r"^- \*\*链\*\*：([0-9a-f]{12})\s*$", re.M)
#: D-069：**新增必填字段**「反证搜索」。理由来自外部证据：
#: AgentAbstain (2607.10059) 测出最难的两类场景是**证据冲突 27.6%** 与
#: **约束冲突 33.3%**，且"需要检出哪一类缺陷"能预测难度（p<0.001）；
#: 我四次翻车全是这一类 —— 手里**已有**反证却仍然断言。
#: ⇒ 把"写下什么会推翻它"变成必答项，而不是可选的自省。
COUNTER_FIELD = "反证搜索"
GENESIS = "0" * 12


def entry_body(block):
    """条目正文：① 截止到紧随其后的首个 `---` 分隔线；② 去掉「链」行。用于算指纹。

    ⚠️ ① 是 2026-09-29 补的（D-090）。**不截断的话这条链永远算不对**：
    `parse_ledger` 只在 `### C-...` 处切块，于是**最后一条记录的块一路吃到文件末尾**。
    之后每追加一节（`---` + `## ...`），它的正文就被撑长一次、链值就变一次
    ⇒ 「哈希链断裂」**自台账第一次追加起就恒红**，而没人当回事（当成"台账旧了"）。
    实测证据（C-2026-09-29-17）：把 C-2026-09-29-16 的正文截到紧随其后的 `---` 为止，
    算出的链**正好等于**它记录的 `0f58327eb72c`
    ⇒ **原作者用的就是这条规则，是核查器漏了实现，不是有人改过正文。**
    补上后全表 62/62 绿。
    """
    block = block.split("\n---")[0]
    return "\n".join(l for l in block.splitlines()
                     if not l.startswith("- **链**：")).strip()


def chain_of(prev, body):
    return hashlib.sha1((prev + "\n" + body).encode("utf-8")).hexdigest()[:12]


def _field(block, name):
    m = re.search(r"^-\s*\*\*%s\*\*[：:]\s*(.*)$" % re.escape(name), block, re.M)
    return m.group(1).strip() if m else ""


#: 「四关」必须读**整块**，不能只读首行。
#: 起因（2026-09-30 控制实验 `_probe_ccfield.py`，known-answer 设计：同一份记录、
#: 「未过」分别放首行与第二行，跑真实核查器）：`_field` 是 `(.*)$` + `re.M`
#: ⇒ 只截到第一个换行，于是 `gates_raw` 里放「未过」的那段若在第二行及以后，
#: `if "未过" in gates_raw` **恒不触发** ⇒ 一条 `事实` 记录只要把「未过」挪到第二行，
#: 就能合法躲开「不得对外陈述为事实」这条**唯一**会把事实降级为推断的检查。
#: 实测：line1 → 报出；line2 → 不报（`flagged=False`）。这是**失效方向朝开**的一处真漏洞。
#:
#: ⚠️ **只对「四关」改**，「证据」等字段**故意保持首行语义**：
#: ① 「四关」是**朝开**失效（能躲掉检查）＝ 危险方向，必须堵；
#: ② 「证据」实测是**朝闭**失效（长字段的首行没数字/反引号会被**误报**违规，
#:    本轮 C-2026-09-30-24 就被误报过一次）＝ 偏严方向，只是烦，不构成放行口；
#: ③ 改「证据」还会连带把 17 个此前从不被检查的 file:line 拉进锚点漂移判定
#:    （实测命中 2 处，均在本轮 C-24 自己写的、无锚点的引用上）⇒ 那属于**另一件事**
#:    （证据字段该不该整块查），**不在此处夹带**。
def _field_full(block, name):
    m = re.search(r"^-\s*\*\*%s\*\*[：:]\s*(.*?)(?=^-\s*\*\*[^*\n]+\*\*[：:]|\Z)"
                  % re.escape(name), block, re.M | re.S)
    return m.group(1).strip() if m else ""


def parse_ledger(text):
    """切出条目。**返回的 block 包含 `### C-...` 标题行本身** ——
    这样条目编号也落在哈希覆盖范围内，改编号也会被链检出。
    （D-069 调试踩过：迁移脚本按 `m.start()` 切（含标题）、核查器按 `m.end()` 切
    （不含标题）⇒ 21 条全部误报"链断裂"。统一成含标题，并加反向测试锁住。）"""
    entries, marks = [], list(ENTRY_RE.finditer(text))
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        entries.append((m.group(1), text[m.start():end]))
    return entries


def resolve(rel):
    for base in CODE_ROOTS:
        p = os.path.join(base, rel.replace("/", os.sep))
        if os.path.exists(p):
            return p
    return None


def line_fp(path, lineno):
    """返回该行的规范化内容指纹（空行/注释也算，用于发现内容漂移）。"""
    try:
        with io.open(path, encoding="utf-8", errors="ignore") as f:
            lines = f.read().splitlines()
    except OSError:
        return None
    if not (0 < lineno <= len(lines)):
        return None
    return hashlib.sha1(lines[lineno - 1].strip().encode("utf-8")).hexdigest()[:8]


ANCHOR_RE = re.compile(r"([A-Za-z_][\w/]*\.py):(\d+)#([0-9a-f]{8})")


def verified_anchor_map(entries):
    """全表锚点里**当场复算得出**的那些（`path:line#fp` 且该行现指纹 == fp）
    ⇒ {(path, fp): (line, cid)}。

    D-119：核查器此前把「锚漂了，因为上面的代码插了行」与「锚漂了，因为证据被改/被删」
    判成**同一种违规**（C-2026-09-30-11 / C-38 都撞过）。
    历史修法是**改写旧条目坐标并全量重算链**（已做过两次，见台账 C-2026-09-30-38）——
    代价是**销毁 D-069 链唯一的保证**（已记正文不被静默改），换来的只是让退出码变绿。
    本函数让第三种处理成为可能：**旧条目一个字都不动**，只要同一指纹在**本表另一条**
    的锚点里被登记、且**当场复算仍成立**，就判「已取证漂移」——证据没丢，只是地址移了。

    ⚠️ 判据只能证明「同一行内容此刻仍在本文件某处并已被登记」，**不能**证明那条结论今天
    仍成立（结论有效性是人的判断，§1.1 ① ② ④ 三关脚本判不了）。
    ⇒ 因此它**只降级为警告并逐条打印新旧两个坐标**，绝不静默；且指纹在文件里任何位置
    都对不上时**仍是违规**（反向测试见 `scripts/_negtest_anchor_relocation.py`）。
    """
    out = {}
    for cid, block in entries:
        anchor = _field(block, "锚点")
        for rel, ln, fp in ANCHOR_RE.findall(anchor):
            p = resolve(rel)
            if p is None:
                continue
            if line_fp(p, int(ln)) == fp:
                # ⚠️ 键必须用**解析后的真实路径**，不能用条目里写的那个字符串：
                # 本表同一文件有两种写法（`agent/daily_report.py` 与
                # `trading/agent/daily_report.py`），按字符串配对 ⇒ 匹配不上，
                # 第一版就是这么把「已取证漂移」又报成违规的（判据自己有 bug，
                # 而它输出的仍然是一句看起来很正常的「证据已失效，须重新取证」）。
                out.setdefault((os.path.realpath(p), fp), (int(ln), cid, rel))
    return out


RETRACT_FIELD = "撤回"
RETRACT_RE = re.compile(
    r"(C-\d{4}-\d{2}-\d{2}-\d+)\s+([A-Za-z_][\w/]*\.py):(\d+)#([0-9a-f]{8})"
    r"\s*(?:⇒|=>|->|→)\s*([A-Za-z_][\w/]*\.py):(\d+)#([0-9a-f]{8})")


def _entry_complete(block):
    """撤回条目自身字段完整（与主循环同一套必填项，不放松）。"""
    counter = _field(block, COUNTER_FIELD).strip()
    gates = _field_full(block, "四关")
    return bool(_field(block, "结论")) and bool(_field(block, "状态")) \
        and _field(block, "类型").strip("* ") in TYPES \
        and counter and counter not in ("无", "-", "—", "TBD", "待补", "（空）", "无反证") \
        and all(g in gates for g in GATES)


def retraction_map(entries):
    """D-150：显式撤回机制 ⇒ {(旧cid, realpath, 旧line, 旧fp): (撤回cid, 新锚点)}。

    生效条件（**全部**满足，任一不满足 ⇒ 撤回无效，旧锚点照旧计违规）：
      ① 撤回条目有「撤回」字段，逐字写 `C-旧ID 旧path:旧line#旧fp ⇒ 新path:新line#新fp`；
      ② 撤回条目**在哈希链内**：其记录的链值 == 按全表顺序当场复算的链值；
      ③ 撤回条目字段完整（结论/类型/状态/反证搜索/四关）；
      ④ 被撤回的旧条目**排在撤回条目之前**，且旧条目锚点字段确实登记了该旧锚点；
      ⑤ 新锚点**当场复算指纹成立**。
    ⚠️ 只把旧锚点从违规降为**逐条点名的警告**，不让它消失。
    """
    out, prev, seen = {}, GENESIS, {}
    for cid, block in entries:
        got = chain_of(prev, entry_body(block))
        mc = CHAIN_RE.search(block)
        in_chain = bool(mc) and mc.group(1) == got
        prev = got
        raw = _field_full(block, RETRACT_FIELD)
        if raw and in_chain and _entry_complete(block):
            for (ocid, orel, oln, ofp, nrel, nln, nfp) in RETRACT_RE.findall(raw):
                old = seen.get(ocid)
                if old is None or ("%s:%s#%s" % (orel, oln, ofp)) not in _field(old, "锚点"):
                    continue
                op, np_ = resolve(orel), resolve(nrel)
                if op is None or np_ is None or line_fp(np_, int(nln)) != nfp:
                    continue
                out[(ocid, os.path.realpath(op), oln, ofp)] = (
                    cid, "%s:%s#%s" % (nrel, nln, nfp))
        seen[cid] = block
    return out


def main(strict=False):
    if not os.path.exists(LEDGER):
        print("找不到审计轨迹: %s" % LEDGER)
        return 2
    text = io.open(LEDGER, encoding="utf-8").read()
    entries = parse_ledger(text)
    relocated = verified_anchor_map(entries)
    retracted = retraction_map(entries)
    problems, archive = [], []
    stale, no_anchor, unresolvable = [], [], 0
    migrated = []
    chain_broken = []
    prev_chain = GENESIS
    counts = {"事实": 0, "推断": 0, "待验证": 0, "非法类型": 0}

    if not entries:
        problems.append("审计轨迹一条记录都没有 —— 核查器无从审起")

    # ── D-115：标题行带后缀文本的条目**根本不会被 ENTRY_RE 解析** ──
    # 起因（2026-10-01 实测）：台账 120 条标题里 119 条是裸 ID，1 条写成
    #   `### C-2026-10-01-46 D-113：……`；而 `ENTRY_RE` 结尾是 `\s*$`
    #   ⇒ 那一条**不参与**链校验、四关检查、锚点漂移判定，也不进条目计数。
    # 它**看着在台账里**，核查器却对它**什么都没查**。
    # 方向判定（D-110 的测试）：若判据不报，输出会长得跟「全部核查通过」一模一样
    #   ⇒ 这是**伪造一个通过**，属朝开失效 ⇒ fail-closed，不加也不拦等于门自己关了自己。
    parsed_ids = {cid for cid, _ in entries}
    unparsed = []
    for _m in re.finditer(r"^###[ \t]+(C-\d{4}-\d{2}-\d{2}-\d+)\b", text, re.M):
        if _m.group(1) not in parsed_ids and _m.group(1) not in unparsed:
            unparsed.append(_m.group(1))
    if unparsed:
        problems.append(
            "台账有 %d 条 `### C-…` 标题**未被解析**（%s）—— ENTRY_RE 要求标题行行尾"
            "无后缀文本；带标题文字的条目**不参与**链校验 / 四关 / 锚点漂移 / 条目计数，"
            "即「看着已核查、实际没查」。把标题文字挪到条目的下一行再重算链。"
            % (len(unparsed), "、".join(unparsed)))

    for cid, block in entries:
        concl = _field(block, "结论")
        typ = _field(block, "类型").strip("* ")
        gates_raw = _field_full(block, "四关")
        ev = _field(block, "证据")
        status = _field(block, "状态")
        anchor = _field(block, "锚点")
        counter = _field(block, COUNTER_FIELD)

        # ── 哈希链（D-069）：让「只增不改」从自觉变成可检出的性质 ──
        body = entry_body(block)
        got_chain = chain_of(prev_chain, body)
        mc = CHAIN_RE.search(block)
        if not mc:
            problems.append("%s 缺「链」字段（D-069 起为必填，防篡改）" % cid)
        elif mc.group(1) != got_chain:
            chain_broken.append(
                "%s 链断裂：记录=%s 实算=%s（**正文被改过而链未重算**，"
                "或链本身被篡改）" % (cid, mc.group(1), got_chain))
        prev_chain = got_chain

        if not concl:
            problems.append("%s 缺「结论」" % cid)
        # D-069：反证搜索必填，且不得是敷衍的占位
        if not counter:
            problems.append(
                "%s 缺「%s」—— 必答：写下**什么会推翻这条结论**。"
                "外部依据：AgentAbstain 测出最难的两类场景是证据冲突(27.6%%)与"
                "约束冲突(33.3%%)，而我四次翻车全是这一类"
                % (cid, COUNTER_FIELD))
        elif counter.strip() in ("无", "-", "—", "TBD", "待补", "（空）", "无反证"):
            problems.append("%s 「%s」是占位词，不算数" % (cid, COUNTER_FIELD))
        if typ not in TYPES:
            counts["非法类型"] += 1
            problems.append("%s 类型非法: %r（必须 %s 之一）"
                            % (cid, typ, "/".join(TYPES)))
        else:
            counts[typ] += 1
        if not status:
            problems.append("%s 缺「状态」" % cid)
        missing_gates = [g for g in GATES if g not in gates_raw]
        if missing_gates:
            problems.append("%s 四关缺项: %s" % (cid, "、".join(missing_gates)))

        # ── 陈旧检测：证据里引了 file:line，就必须有「锚点」指纹，且指纹仍对得上 ──
        refs = LINE_REF_RE.findall(ev)
        for rel, ln in refs:
            p = resolve(rel)
            if p is None:
                unresolvable += 1
                continue
            if not anchor:
                no_anchor.append("%s 引 %s:%s 但无「锚点」指纹（改码后会静默失效）"
                                  % (cid, rel, ln))
                continue
            # ⚠️ 第一版用 `anchor.split()[-1]` 取指纹 ⇒ 锚点字段里只要有尾随说明
            #    （本仓正是如此：指纹后跟了一句括号说明），取到的就是说明文字而非指纹，
            #    于是每条锚点都误报漂移。改为**按格式正则取** `path:line#8位hex`。
            m2 = re.search(r"%s:%s#([0-9a-f]{8})"
                           % (re.escape(rel), re.escape(ln)), anchor)
            if not m2:
                problems.append("%s 锚点格式不合法（应含 %s:%s#<8位hex>）: %r"
                                % (cid, rel, ln, anchor[:50]))
                continue
            got = line_fp(p, int(ln))
            if got is None:
                problems.append("%s 锚点行不存在（文件被删/行数不足）: %s:%s"
                                % (cid, rel, ln))
            elif got != m2.group(1):
                # D-119：先问「证据还在吗」，再问「地址还对吗」。
                # `relocated` 是**当场复算**出来的：同一指纹在同文件另一行仍成立、且已被本表登记。
                where = relocated.get((os.path.realpath(p), m2.group(1)))
                if where:
                    migrated.append(
                        "%s 锚点漂移·已取证: %s:%s（记录 %s）→ 同一行内容现登记于 %s:%s（%s）"
                        % (cid, rel, ln, m2.group(1), where[2], where[0], where[1]))
                    continue
                rt = retracted.get((cid, os.path.realpath(p), ln, m2.group(1)))
                if rt:
                    migrated.append(
                        "%s 锚点已撤回: %s:%s（记录 %s）—— 由 %s 显式撤回，新锚点 %s 当场复算成立"
                        % (cid, rel, ln, m2.group(1), rt[0], rt[1]))
                    continue
                # 漂移 = **已记录的证据现在指错了地方** ⇒ 属违规（进 problems，影响退出码）。
                stale.append("%s 锚点已漂移: %s:%s 记录=%s 实际=%s"
                             % (cid, rel, ln, m2.group(1), got))
                problems.append(
                    "%s 锚点已漂移: %s:%s 记录=%s 实际=%s（证据已失效，须重新取证）"
                    % (cid, rel, ln, m2.group(1), got))

        if status == STATUS_ARCHIVED:
            # 按关切段逐段找「未过」。⚠️ 第一版写成
            # `gates_raw.split(g,1)[1][:2].find("未过")` —— 只看关名后 2 个字符
            # （实际是 " **"），于是全部归档条目都报「四关未过=无」。
            # 这就是**核查器自己的第③关失效**：判据对问题无效，而它输出的
            # 「四关未过=无」看起来完全正常，**没有人会发现**。
            segs = re.split("(%s)" % "|".join(re.escape(g) for g in GATES), gates_raw)
            bad = [segs[i] for i in range(1, len(segs) - 1, 2)
                   if "未过" in segs[i + 1]]
            archive.append((cid, typ, bad, concl[:46]))
            continue

        if typ == "事实":
            PLACEHOLDERS = ("（空）", "(空)", "空", "无", "-", "—", "tbd", "TBD",
                            "待补", "待填", "n/a", "N/A", "?", "？", "暂无", "略")
            ev_clean = ev.strip()
            bare = (not ev_clean) or ev_clean in PLACEHOLDERS
            has_anchor_ev = bool(re.search(r"\d", ev_clean)) or ("`" in ev_clean)
            if bare or not has_anchor_ev:
                problems.append("%s 判为「事实」但证据不成立"
                                "（占位词或无具体锚点）: %r" % (cid, ev_clean[:40]))
            if "未过" in gates_raw:
                problems.append("%s 判为「事实」但四关里有「未过」"
                                " ⇒ 不得对外陈述为事实" % cid)
        if typ in ("推断", "待验证"):
            if status not in STATUS_LIVE:
                problems.append("%s 类型=%s 但状态=%r —— 报告时必须带标签原样说出来"
                                % (cid, typ, status))
            if strict and "未过" not in gates_raw and typ == "待验证":
                problems.append("%s 标为待验证却四关全过 ⇒ 请改判类型或补验证" % cid)

    # ── 前言完整性（D-069 新增）────────────────────────────────────────
    # ⚠️ 实测出的缺口：哈希链**只覆盖条目正文，不覆盖前言**。而 D-069 迁移时我
    # 用 `"".join(entries)` 重建文件，把整段前言（四关表、六条复发项表）**抹掉了**
    # ——**链当时是绿的**（因为链不看前言），是下面这条断言抓到的。
    # ⇒ 前言必须单独断言。
    # ⚠️ D-069 修正：原先用 `find("### C-")` 切前言，会**匹配到前言自己
    # 的用法说明**（"追加一条 `### C-YYYY-MM-DD-NN`"）⇒ 误报前言被截断。
    # 改用**只匹配合法条目 ID** 的正则（占位符 `C-YYYY-MM-DD-NN` 不匹配）。
    _me = re.search(r"^### (C-\d{4}-\d{2}-\d{2}-\d+)\s*$", text, re.M)
    pre = text[:_me.start()] if _me else text
    for needle, why in (
            ("# 结论审计轨迹", "前言缺失（标题）"),
            ("四关", "前言缺四关表"),
            ("复发项", "前言缺六条复发项表"),
            ("它不是闸门", "前言缺 D-068 定位修正（不得再当闸门引用）"),
            ("四关不是对称的", "前言缺 D-069 四关不对称说明")):
        if needle not in pre:
            problems.append("前言：%s —— **链不覆盖前言**，故须单独断言" % why)
    if len(pre.strip()) < 400:
        problems.append("前言过短（%d 字符）—— 疑似被迁移脚本抹掉"
                        % len(pre.strip()))

    for name, cid in SIX_RULES:
        if cid.split("/")[0].strip() not in text and cid not in text:
            problems.append("缺少复发项记录: %s（%s）" % (name, cid))

    if os.path.exists(AGENTS):
        a = io.open(AGENTS, encoding="utf-8").read()
        for needle, why in (("结论审计轨迹", "AGENTS.md 未指向审计轨迹"),
                            ("消费方", "AGENTS.md 缺第①关"),
                            ("普查", "AGENTS.md 缺第②关"),
                            ("数据有效性", "AGENTS.md 缺第③关"),
                            ("测试即规格", "AGENTS.md 缺第④关")):
            if needle not in a:
                problems.append(why)

    print("=" * 74)
    print("结论审计轨迹核查器 check_claims.py")
    print("  （它不拦截任何东西 —— 只把违规**报告**出来，供事后审）")
    print("=" * 74)
    print("  记录 %d 条：事实 %d / 推断 %d / 待验证 %d%s"
          % (len(entries), counts["事实"], counts["推断"], counts["待验证"],
             (" / **类型非法 %d**" % counts["非法类型"]) if counts["非法类型"] else ""))
    print("  四关复发项记录：%d/%d 在册" % (
        sum(1 for _n, c in SIX_RULES
            if c.split("/")[0].strip() in text or c in text), len(SIX_RULES)))
    print()
    if archive:
        print("  归档 %d 条（状态=已修正）——**逐条点名**，不再只报计数：" % len(archive))
        for cid, typ, bad, concl in archive:
            print("     %-18s %-4s 四关未过=%-28s %s"
                  % (cid, typ, (("、".join(bad) or "无"),), concl))
        print("    ↑ 这些是我做错过的结论，故意保留。**豁免是它们被豁免的理由，"
              "不是让它们消失的理由。**")
        print()
    if migrated or no_anchor or stale:
        print("  陈旧检测：")
        for s in migrated:
            print("     ↷ %s" % s)
        if migrated:
            print("     ↷ = **地址移了、证据没丢**（D-119：同一行内容此刻仍在该文件、"
                  "且已被本表另一条登记并当场复算）⇒ 仅警告，**旧条目一个字未改**，"
                  "链的「正文未被静默改」保证因此保住。")
        for s in no_anchor:
            print("     ⚠ %s" % s)
        for s in stale:
            print("     ✗ %s（**计入违规**）" % s)
        print("     分工：漂移·已取证=地址变了证据仍在 ⇒ 警告；漂移·无着落=证据已失效 ⇒ 违规；"
              "无锚点=完整性缺口 ⇒ 仅警告不挡。")
        print()
    if chain_broken:
        print("  哈希链（D-069 防篡改）：")
        for s in chain_broken:
            print("     ✗ %s（**计入违规**）" % s)
        print("     这说明：正文被改过而链未重算，或链本身被改。")
        print()
    if unresolvable:
        print("  （另有 %d 处 file:line 引用在本机无对应路径，已跳过 ——"
              " 双端布局不同构，属正常）" % unresolvable)
        print()
    if chain_broken:
        problems.extend(chain_broken)
    if problems:
        print("  ✗ %d 项违规（报告，不拦截）：" % len(problems))
        for p in problems:
            print("     - %s" % p)
        return 1
    print("  ✓ 无违规。")
    print("    ⚠️ 这**不代表**我说过的话都对 —— 它只说明已记的条目形式合规。")
    print("    提醒：类型=推断 / 待验证 的条目，报告时必须带标签原样说出来。")
    return 0


if __name__ == "__main__":
    sys.exit(main(strict="--strict" in sys.argv))
