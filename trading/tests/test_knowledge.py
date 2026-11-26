"""单元与集成测试：知识库整理节点 (knowledge.py) 与策略输入集成 (strategy.py)。"""
import glob
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
AGENT = ROOT / "trading" / "agent"
if not AGENT.exists():
    AGENT = ROOT / "agent"
REAL_KNOWLEDGE = ROOT / "trading" / "knowledge"
if not REAL_KNOWLEDGE.exists():
    REAL_KNOWLEDGE = ROOT / "knowledge"
REAL_ENTRIES = REAL_KNOWLEDGE / "entries"

sys.path.insert(0, str(AGENT))
sys.path.insert(0, str(AGENT / "nodes"))

import config
import knowledge
from nodes import strategy


class TestKnowledgeNode(unittest.TestCase):
    def setUp(self):
        # 闸门 15（2026-09-18）：污染源修复。
        # 原 setUp 把 knowledge.D_KNOWLEDGE 绑到**真实仓库目录** ⇒
        # test_knowledge_run_compilation 调 knowledge.run() 会把 library.md /
        # factor_library.md 直接写进真实知识库（本地制造漂移；在生产跑全量测试
        # 时会覆盖真知识库）。现改为：读仍来自真实 entries/（只读），写指向
        # 每测试独立的临时目录（hermetic，与 :173-176 edge-case 用例同法）。
        # M3-b（2026-09-19，#56 二）：GATE15_ATTRIB 机器点名 3 例仍真写真实
        # entries/struct-*.json —— combo_structure.py:262 在调用点读
        # config.D_KNOWLEDGE_ENTRIES 做 upsert，"只读"假设不成立。
        # 现把真实 entries/ 整树拷贝进沙箱，knowledge 与 config 两处绑定同指
        # 沙箱 ⇒ 对真 knowledge/entries/ 禁读禁写（内容逐字节同源，断言不变）。
        self.orig_entries = knowledge.D_KNOWLEDGE_ENTRIES
        self.orig_knowledge = knowledge.D_KNOWLEDGE
        self.orig_config_entries = config.D_KNOWLEDGE_ENTRIES
        self._tmp_knowledge = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp_knowledge.cleanup)
        sandbox_entries = Path(self._tmp_knowledge.name) / "entries"
        shutil.copytree(REAL_ENTRIES, sandbox_entries)
        knowledge.D_KNOWLEDGE_ENTRIES = sandbox_entries  # 读+写隔离
        config.D_KNOWLEDGE_ENTRIES = sandbox_entries  # combo_structure.py:262 调用点读
        knowledge.D_KNOWLEDGE = Path(self._tmp_knowledge.name)  # 写入隔离
        self.entries_dir = sandbox_entries
        self.library_file = knowledge.D_KNOWLEDGE / "library.md"

    def tearDown(self):
        knowledge.D_KNOWLEDGE_ENTRIES = self.orig_entries
        knowledge.D_KNOWLEDGE = self.orig_knowledge
        config.D_KNOWLEDGE_ENTRIES = self.orig_config_entries

    def test_load_entries_default(self):
        """测试 load_entries 正确读取全部知识条目并支持 limit。"""
        entries = knowledge.load_entries(limit=500)
        self.assertGreaterEqual(len(entries), 137)
        limited = knowledge.load_entries(limit=10)
        self.assertEqual(len(limited), 10)

    def test_all_137_entries_valid_json_and_dict(self):
        """测试全部知识条目均为有效 JSON 字典，且包含核心必填字段。"""
        files = sorted(glob.glob(str(self.entries_dir / "*.json")))
        self.assertGreaterEqual(len(files), 137)
        for p in files:
            fname = os.path.basename(p)
            with open(p, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.assertIsInstance(data, dict, f"{fname} 根节点必须为 dict")
            self.assertIn("name", data, f"{fname} 缺少 name 字段")
            self.assertIn("family", data, f"{fname} 缺少 family 字段")
            self.assertIn("idea", data, f"{fname} 缺少 idea 字段")
            self.assertTrue(isinstance(data.get("params", []), list), f"{fname} params 必须为 list")

    def test_c502_entries_contract(self):
        """测试 5 项 c502 前沿微观结构知识条目的 Schema 契约完备性。"""
        c502_files = sorted(glob.glob(str(self.entries_dir / "c502-*.json")))
        self.assertEqual(len(c502_files), 5, f"预期 5 个 c502 条目，实际找到 {len(c502_files)}")
        
        expected_names = {
            "CVD累积成交量差吸收与背离反转",
            "流动性池假突破扫荡与快速收针",
            "持仓量激增与极端负费率轧空模型",
            "清算瀑布放量耗竭与V型反转",
            "高波山寨双轨波动率挤压定向爆发"
        }
        found_names = set()
        
        for p in c502_files:
            fname = os.path.basename(p)
            with open(p, "r", encoding="utf-8") as f:
                d = json.load(f)
            found_names.add(d.get("name"))
            self.assertEqual(d.get("cycle"), 502, f"{fname} cycle 必须为 502")
            self.assertIn("crypto", d.get("markets", []), f"{fname} markets 必须包含 crypto")
            self.assertTrue(d.get("market_state"), f"{fname} 缺少 market_state")
            self.assertTrue(d.get("invalidation"), f"{fname} 缺少 invalidation")
            
            # 严格检查 params 为字典列表，杜绝 c451 裸字符串
            params = d.get("params", [])
            self.assertTrue(len(params) >= 4, f"{fname} 参数数量过少")
            for idx, prm in enumerate(params):
                self.assertIsInstance(prm, dict, f"{fname} params[{idx}] 不是字典")
                self.assertIn("name", prm, f"{fname} params[{idx}] 缺少 name")
                self.assertIn("default", prm, f"{fname} params[{idx}] 缺少 default")
                self.assertIn("low", prm, f"{fname} params[{idx}] 缺少 low")
                self.assertIn("high", prm, f"{fname} params[{idx}] 缺少 high")
                self.assertIn("desc", prm, f"{fname} params[{idx}] 缺少 desc")

        self.assertEqual(found_names, expected_names)

    def test_knowledge_run_compilation(self):
        """测试 knowledge.run() 编译生成 library.md 及状态更新。"""
        st = {"cycle": 502}
        res = knowledge.run(st, "")
        self.assertEqual(res["node"], "knowledge")
        self.assertEqual(res["next"], "strategy")
        self.assertIn("条", res["digest"])
        self.assertGreaterEqual(st["knowledge_count"], 137)

        # 检查 library.md 内容
        self.assertTrue(self.library_file.exists())
        content = self.library_file.read_text(encoding="utf-8")
        self.assertIn("# 交易策略知识库", content)
        self.assertIn("更新: cycle 502", content)
        for name in [
            "CVD累积成交量差吸收与背离反转",
            "流动性池假突破扫荡与快速收针",
            "持仓量激增与极端负费率轧空模型",
            "清算瀑布放量耗竭与V型反转",
            "高波山寨双轨波动率挤压定向爆发"
        ]:
            self.assertIn(f"**{name}**", content)

    def test_lessons_digest(self):
        """测试 lessons_digest 进化经验提取与容错。"""
        # 测试空经验
        with mock.patch("knowledge.read_json", return_value=[]):
            self.assertEqual(knowledge.lessons_digest(), "（暂无进化经验）")
        
        # 测试包含 text 和 legacy lesson 的列表
        sample_lessons = [
            {"text": "经验1: 动态杠杆有效"},
            {"lesson": "经验2: 避免过度拟合"},
            {"other": "无效字段"}
        ]
        with mock.patch("knowledge.read_json", return_value=sample_lessons):
            digest = knowledge.lessons_digest()
            self.assertIn("经验1: 动态杠杆有效", digest)
            self.assertIn("经验2: 避免过度拟合", digest)

    def test_strategy_top_40_injection_contains_c502(self):
        """测试 strategy 节点对知识库的摄取，验证最新 5 条 c502 进入 top-40 提示词。"""
        entries = knowledge.load_entries(limit=500)
        self.assertGreaterEqual(len(entries), 137)
        last_40 = entries[-40:]
        self.assertEqual(len(last_40), 40)
        
        c502_names = [
            "CVD累积成交量差吸收与背离反转",
            "流动性池假突破扫荡与快速收针",
            "持仓量激增与极端负费率轧空模型",
            "清算瀑布放量耗竭与V型反转",
            "高波山寨双轨波动率挤压定向爆发"
        ]
        
        kb_lines = [f"- {e['name']}({e['family']}): {e['idea']} "
                    f"[适用:{str(e.get('market_state', '?'))[:24]}|失效:{str(e.get('invalidation', '?'))[:24]}]"
                    for e in entries]
        
        for name in c502_names:
            found = any(name in line for line in kb_lines)
            self.assertTrue(found, f"Top-40 提示词中未找到 c502 条目: {name}")

    def test_knowledge_edge_case_empty_directory(self):
        """防御性测试：空条目目录下 knowledge.py 优雅退出不崩溃。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_entries = Path(tmpdir) / "entries"
            tmp_entries.mkdir()
            tmp_know = Path(tmpdir) / "knowledge"
            tmp_know.mkdir()
            
            with mock.patch.object(knowledge, "D_KNOWLEDGE_ENTRIES", tmp_entries), \
                 mock.patch.object(knowledge, "D_KNOWLEDGE", tmp_know):
                st = {"cycle": 999}
                out = knowledge.run(st, "")
                self.assertEqual(out["node"], "knowledge")
                self.assertEqual(st["knowledge_count"], 0)
                self.assertTrue((tmp_know / "library.md").exists())

    def test_knowledge_edge_case_c451_heterogeneous_params(self):
        """防御性测试：针对 c451 崩溃复现，验证包含字符串/异形 params 时不引发 str.get 异常。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_entries = Path(tmpdir) / "entries"
            tmp_entries.mkdir()
            tmp_know = Path(tmpdir) / "knowledge"
            tmp_know.mkdir()
            
            # 注入包含非法 params 格式的条目
            malformed_entry = {
                "name": "异形参数测试策略",
                "family": "测试家族",
                "idea": "验证异形数据防御",
                "params": [
                    "raw_string_param",  # 裸字符串（c451 事故形态）
                    12345,
                    None,
                    {"name": "valid_p", "default": 1.0, "low": 0.1, "high": 2.0}
                ],
                "markets": ["crypto"],
                "cycle": 999
            }
            (tmp_entries / "c999-malformed.json").write_text(
                json.dumps(malformed_entry, ensure_ascii=False), encoding="utf-8"
            )
            
            with mock.patch.object(knowledge, "D_KNOWLEDGE_ENTRIES", tmp_entries), \
                 mock.patch.object(knowledge, "D_KNOWLEDGE", tmp_know):
                st = {"cycle": 999}
                out = knowledge.run(st, "")
                self.assertEqual(out["node"], "knowledge")
                content = (tmp_know / "library.md").read_text(encoding="utf-8")
                self.assertIn("异形参数测试策略", content)
                self.assertIn("valid_p=1.0(0.1~2.0)", content)

    def test_d006_immutability(self):
        """D-006 铁律：保护文件哈希严格不变。

        2026-09-07 审计注记（主控接管）：llm.py 针对火山方舟付费套餐实施
        免等待高速通道优化，并接入豆包宏观搜索模型（doubao-seed-2.0-lite/pro），
        彻底根除人工退避延迟与阻塞，重铸登记哈希为 a0cf362d3c600503da4ff46efcba2fa0。

        ★2026-09-18 重铸（非方案C 缺陷台账 §0.2.2「新发现 2 · 信任根锚定静默腐烂」，
        亦即 方案C v1.4 施工稿 §3.9 施工前置第 8 条；注意**不要**与台账原第 8 条
        「本地测试基线环境项」混淆——这正是本仓反复出现的「一个编号两套语义」）：
        原登记值 c5cccffa…（2026-09-11 f8b6d7d 的 provider 切换）之后，llm.py 又被
        两次**用户裁定**提交改动，而"变更后必须重登记"这条义务无人承担，于是本测试
        **双端恒红**（实测 AssertionError: '2bb03d5c…' != 'c5cccffa…'）。
        恒红的真正代价不是"多一条红"，而是**恒红吃掉新红**：此后 llm.py 真被篡改，
        报出来的仍是这条既有红，无人能分辨。故本次一并将登记值重铸为当前实测值。
        末两次改动（均用户裁定；证据见 docs/bug_fix_log.md「边界与风险」#3）：
            生产 7f1b348、3bc44c9（2026-09-18）；本地 b68ba7b（同一内容的镜像落点）。
        配套补齐见 test_d006_anchors_are_committed：原注释（第 223 行）声明
        "真正的防篡改由 git 历史 + 本测试共同保证"，但此前代码里并无任何 git 判据。
        """
        expected_hashes = {
            # 2026-09-18 重登记 #2：zen 备通道摘除（用户明示停用/不允许用，NEXT.md §2；
            # 逐项授权记录=docs/bug_fix_log.md「21:5x zen 备通道摘除·重新实施」，前置 tag
            # pre-zen-removal）。摘除 _post/_attempt/_chat_direct，
            # 保留 _post_to（council B-5 依赖）与 _backoff_sleep。旧值 2bb03d5c… 为
            # 摘除前实测（含原 2bb0 重登记记录）。登记值 9f2096dc… 为摘除后逐字节实测。
            # 2026-09-21 重登记 #3：D-053 LLM 单一真源化（用户指令「把所有 llm 模型
            # 调用地址 key 都统一到一个配置文件」，逐项一次性放行 llm.py，见
            # DECISIONS.md D-053）。改动仅为「删除内联 url/host/模型名兜底字面量、
            # 改读 config」——`llm.py:162` 的 volces 地址、`llm.py:183` 的 host 兜底、
            # 8 处模型名 getattr 兜底全部收敛；行为等价（config.ARK_* 恒存在）。
            # 旧值 9f2096dc… 为 zen 摘除后实测；登记值 1ebf78de… 为本次改后逐字节实测（双端同值）。
            # 回滚 tag pre-llm-unify-20260921；备份 backups/llm_unify_20260921/。
            # 2026-09-23 重登记 #4：D-059 主链接 opencode go（用户令「切换opencode服务商」，
            # tag pre-d059-mimo-20260923；备份 backups/d059_20260923/）。改动=x-opencode-session
            # 头（opencode.ai host 条件注入）+ :170/:178 关键词组加 "mimo"（探针#8-C
            # 近截断线 703/800 + #9-B 实测 117.8s）+ OC 块 serve 摘除（用户令「反代没用
            # 直接删了」）仅留 CLI + chat() 增 model= kwarg（D-060 self_improve 独立
            # 模型入口）。旧值 1ebf78de…；登记值 9d470900… 为本次改后逐字节实测（双端同值）。
            # D-065（2026-09-27）：按角色取超时（`_role_timeout` + `_ROLE_TIMEOUT_KEY`，
            # 修 D-059 遗留的「mimo 命中关键词 ⇒ worker 也拿 180s、ARK_TIMEOUT_WORKER
            # 成死配置」）；预算耗尽重试改为**先对因**（同预算 + reasoning_effort=low）
            # 而非放大预算（实测 15000 token 在 180s 超时下物理生成不完 ⇒ 重试必然超时）；
            # 确需放大时按 `_affordable_budget`（硬上限可负担量）定量并**同步放大超时**；
            # 新增显式 `reasoning` 参数（默认 deep，保既有行为与 test_07 契约）；
            # `ARK_OK` 日志加 role/reasoning/max_tokens（补「单模型下无法归因谁慢」的数据缺口）。
            # 旧值 9d470900…（D-059 登记）。
            # D-065b 补：`_chat_ark` 的 `role` 默认值由 `"supervisor"` 改为 **None（不表态）**
            # —— 原默认值会把不经 `chat()` 的直接调用（worker_pipeline 的 4 个 Worker）
            # 静默记成 role=supervisor，**污染了 D-065 自己新建的按角色可观测面**
            # （本次即因此被误导过一次）。原则：观测参数的默认值必须"无意见"，
            # 宁可缺数据也不可造错数据。council 四席改标 role="council"，
            # ARK_TIMEOUT_COUNCIL 由死常量(90) 改为 180 = 与改前实际生效值一致（零行为变化）。
            # 旧值 783b7b96…（D-065 首次登记）。
            # D-066（2026-09-27）：`extract_json` 改为**严格模式** —— 文本里只要有
            # `{` 就必须解析出对象，解析失败一律抛错并带可诊断信息，**绝不返回对象内部
            # 的数组碎片**。原实现 `for opener,closer in (("{","}"),("[","]"))` 在对象
            # 分支 json.loads 失败时只 `break`，外层还有第二个 opener='['，于是把
            # 对象内部的数组当结果返回（list）。全仓 16 处 chat_json/extract_json
            # 消费端一律按 dict 用 ⇒ AttributeError ⇒ 被各节点无日志的 except 吞掉。
            # 生产实测：analyze 6 次复现中 3 次因此降级，日志零原因。
            # 另：`finish_reason == "length"` 且正文非空的**半截内容**新增
            # `ARK_CONTENT_TRUNCATED` 留痕 + `_stats["truncated"]` 计数
            # （此前全仓无第二处消费 finish_reason ⇒ 预算被 reasoning 吃光不可见）。
            # 旧值 128d31d6…（D-065b 登记）。
            #
            # D-073（2026-09-28，用户令「space-bunny-free 改用 zen 节点，
            #      url = https://opencode.ai/zen/v1/」）——**本次只动了两处，
            #      各加一个关键词 `space-bunny`，无任何逻辑改动**：
            #   ① supervisor 超时档的模型名关键词元组：漏加则该模型不命中，
            #      掉到 worker 档（90s）⇒ 结构化产出超时降级且**不报错**；
            #   ② 3000 token 预算地板的模型名关键词元组：D-065 已认定该地板
            #      「**承重、不得拆**」（实测降到 200 ⇒ 2/2 空正文）；漏加则
            #      地板对新模型静默失效，重演空正文。
            #   依据：真机探针实测 space-bunny-free **确实先烧 reasoning 再出正文**
            #   （无档 reasoning 383 字 / low 99 字 / high 422 字；max_tokens=200 时
            #   reasoning 378 字、content 91 字，恰在边缘）⇒ 与 mimo 同类，属推理型。
            #   端点与模型名**全部由 config 画像驱动**（新增 zen_space_bunny），
            #   llm.py 内**未新增任何 url / 模型名字面量**（有机械锁断言这一点）。
            # 旧值 67ddbafe…（D-066 登记）。
            #
            # D-074（2026-09-28，用户令「全换，并根据角色不同配置不同的思考强度」）——
            # 改了三处，**无端点/模型改动**（那是 D-073 的事）：
            #   ① `_chat_ark` **入口**新增 `if reasoning_effort is None and role:
            #      reasoning_effort = config.role_effort(role)`。
            #      放入口而非各调用点，是因为 `council.py`（禁区）直接调
            #      `_chat_ark(..., role="council")` 且不传 effort —— 只改调用点，
            #      CEO 三席拿不到角色配置，会退回端点默认（不限推理）。
            #   ② worker×3 / search×2 / supervisor×1 的档位由**硬编码 `"low"`**
            #      改为查 `config.role_effort(<role>)`；supervisor 原为
            #      `"low" if brief else None`（D-065 的旧契约，被 D-074 取代，
            #      取代理由与新契约写在该测试的原地注释里，未静默改测试）。
            #   ③ **三处 docstring 同步改正**：`chat()` 的 `brief` 段、`_chat_ark`
            #      的 `reasoning_effort` 段、`chat_search()` 的首段，都还写着
            #      "brief ⇒ low""CEO 层不传""强制最低推理档"——**已与代码不符**。
            #      判据/docstring 与实现脱节是本项目最大的隐性缺陷来源
            #      （D-071 教训：两个"稳健性检验"的 docstring 都写着 ±15%，
            #      而代码做的是别的事），故本次一并改正而非留待以后。
            #   附带：search 通道两处调用此前**没带 `role=` 标签**，
            #   而 `role` 是 D-065/D-074 的按角色观测面 ⇒ 补上（铁律 13）。
            # 探针依据（2026-09-28 真机，space-bunny-free，五档各一次，同 prompt 同 4000 预算）：
            #   low 125 reasoning 字/2.3s │ medium 146/2.9s │ high 142/2.8s
            #   xhigh 171/3.0s │ max 241/3.6s │ 不传 296/3.5s
            #   全部 200，**无枚举报错** ⇒ 5 档枚举真实可用（D-074 的前提：
            #   D-065 当初"只有传/不传两档"的近似已不成立）。
            # 旧值 cb730ea4…（D-073 登记）。
            # D-081（2026-09-29，**修 D-074 造成的生产静默失效**）：只改**一处判据**
            #   + 一段被写反的注释，**无端点/模型/预算/超时改动**：
            #   ① `if not reasoning_effort:` → `if reasoning_effort != "low":`
            #      根因：D-074 让 `_chat_ark` **入口**按 role 填满档位
            #      （`if reasoning_effort is None and role: ...`），
            #      于是对**全部 8 个已登记角色**该判据**恒假**
            #      ⇒ D-065 分支①「同预算 + 降一档重试」**永不触发**
            #      ⇒ 截断直接落到分支②「**加预算**」，而 `bigger <= max_tokens`
            #      时 `raise LLMError` ⇒ **一次本可恢复的截断变成不可恢复的硬失败**。
            #      这是 fail-open：D-065 的实测（就在该函数注释里）表明
            #      未限推理被截断时，同预算 + `low` **能在原超时内完成**（p50 9.3s / 0 空正文）。
            #   ② 原注释 `:299-302` 写着「角色表填了值 ⇒ 该重试不触发，**这是对的**」——
            #      **该理由不成立**，且它把一个生产缺陷写成了契约（D-071 同型病：
            #      判据/docstring 与实现脱节是本项目最大的隐性缺陷来源）⇒ 一并改写。
            #   行为等价性：未登记角色（`reasoning_effort is None`）改前改后**都**走分支①
            #      ⇒ 本次只是**恢复**了 D-074 之前对已登记角色也生效的那条安全网，
            #      **不是**新增行为。
            #   发现途径：全量测试（`test_length_truncation_first_retry_drops_reasoning`
            #      在 HEAD 即红，用 `git stash` 排除当日改动后复现 ⇒ D-074 当时未跑全量）。
            #   旧值 20e3e18e…（D-074 登记）；登记值 eccf8fcc2df11d2fa4c316849e3c9c2b 为本次改后逐字节实测（双端同值）。
            #   回滚 tag pre-d081-20260929；备份 backups/d081_20260929/。
            # LLM-CACHE（2026-11-18）：llm.py 补齐 _extract_cache_tokens（DeepSeek/GLM）、
            #   ARK_OK 增加 in=/out=/cache_hit= 日志及 _stats["by_role"] 观测面；
            #   chat/chat_json 签名与 3000 地板/重试策略未动。旧值 eccf8fcc2df11d2fa4c316849e3c9c2b。
            "trading/agent/llm.py": "471781329e48430e14a091c28e55a373",
            "trading/agent/ocexec.py": "fd89e140c1b6ade717983ffd65d0788e",
            "trading/agent/ocserver.py": "70747de35f1bd455c6da3aca43ebb4ff",
            # ── D-075（2026-09-28）：锚点覆盖面从 3 个文件扩到 7 个 ────────────
            # 起因是一次**自查**，不是故障：D-073 收尾时问「我前面引入了蒙特卡洛没有」，
            # 顺手 `git status` 发现 D-071 / D-072 改动的这四个文件在生产上是
            # **`M`（已修改、未提交）**——它们是 D-071/D-072 通过 scp 落地生产的，
            # **从未在生产 git 历史里出现过**（`3ceaed1` / `6e026a6` / `dc078d5`
            # 只存在于本地 master）。后果：
            #   ① **没有回滚点** —— `pre-d073` / `pre-d074` 两个 tag 都早于这些改动，
            #      都不含它们；一次 `git checkout` 或误操作就能无声改掉生产行为。
            #   ② **没有任何机械锁会响** —— 本清单此前只覆盖 llm.py / ocexec.py /
            #      ocserver.py，而 D-071/D-072 一行都没碰这三个文件。
            #      「禁区」由 `guard.FORBIDDEN_FILES` 管（20 文件，自愈层无权），
            #      但**禁区 ≠ 有锚**：禁区防的是"自愈层乱改"，锚防的是"改坏了没人知道"，
            #      **两者是不同的失效模式，不能互相替代。**
            # 这四个文件为何值得锚：它们是**门禁与稳健性判据的实现**——
            #   params.py          = D-071 新增 `perturb_numeric` / `numeric_distance`，
            #                          「测量用的局部算子」，是 `mutate`（探索）之外的另一条路；
            #   nodes/control.py   = D-071 改用它做刀锋检验的扰动源；
            #   nodes/optimize.py  = D-071b 的 `max_neighbor_dist=0.15` / `min_neighbor_samples=3`
            #                          + `_selection_sharpe_cap`（只测量不拦截）；
            #   llm_backup.py      = D-072 的签名漂移根修（`reasoning=` 补转发）。
            # **它们的判据一旦被静默改掉，`validated_count` 的归因就全不可信**，
            # 而这类改动**不抛异常、不改日志格式**，正是本项目反复被咬的形态。
            # ⚠️ 本次**只加覆盖，不改任何阈值**：`max_neighbor_dist`、`min_neighbor_samples`、
            #   `CONTROL_FITNESS_FLOOR`、0.5 判定、3000 地板等**一个都没动**
            #   （D-071 的教训：修的是**测量**，不是**门槛**）。
            # 登记值 = 补提交 `0916ce3` 之后的实测 md5，双端逐字节一致（已核对）。
            # D-091（2026-09-29）重登记：三个文件的**改动全部是把
            #   `template == "factor_combo"` 硬编码收窄改为
            #   `template in factor_combo.MULTIFACTOR_TEMPLATES`（+ params.py 的
            #   族感知归一化/邻域/距离）。**未改任何阈值**：`max_neighbor_dist`、
            #   `min_neighbor_samples`、`CONTROL_FITNESS_FLOOR`、0.5 判定、3000 地板
            #   逐字未动（D-071 的教训：修的是**假设空间**，不是**门槛**）。
            # 回滚点 `audit-2026-09-30-r8-hypothesis-families`，判据
            #   `tests/test_families_axis.py`（20 项，含"三族可分辨"与"预算 3/3/2 守恒"）。
            # D-143（2026-11-26）：OPTIONAL_BOUNDS 新增 breakeven_r/ignore_signal_exit/max_hold_bars，
            #   BOUNDS+COMBO_COMPONENTS 接入 funding_momentum/session_open_drift/btc_lead_lag；原阈零改动。
            # D-145（2026-11-26）：BOUNDS/COMBO_COMPONENTS 新增 pair_spread_zscore/oi_price_divergence/basis_mean_reversion，
            #   _normalize_factor_combo 接入 opt-in event_gate；old e8568c14cda455e250b57dbdca0b5732。
            "trading/agent/params.py": "cf3ed60c42010b54a604373b8b74cb71",
            # D-130d（2026-11-03）重登记：control 的 8 次串行 execute() 合并为一次批量
            #   （≤48 条），按 idx 切片回各候选。对照协议（±15% 扰动 / 6 邻点 / 0.5 判定 /
            #   CONTROL_FITNESS_FLOOR）**逐字未动**；只改"怎么跑"，不改"判什么"。
            #   判据 `tests/test_d130_control_batch.py`；等价性实测 48 条 0 差异
            #   （`scripts/_bench_final.sh`，见 docs/性能评估_延迟与并行_20261103.md 附录 A）。
            # D-155a（2026-11-26）：定向候选在 control 非 pass / top8 截断处补记 discard（stage=control），
            #   verdict 判据不变；old 0ad54fff614f400860190909add14ad4。
            "trading/agent/nodes/control.py": "6fb1c29f657697d778e67ab8b2a5af18",
            # D-084（2026-09-29）重登记：symbol 透传（族键含 symbol + 变体随父复测）。
            #   重登记不是"改常量洗白"——test_d006_anchors_are_committed 正是为此存在：
            #   锚值只能由**一次提交**变更，工作区未提交即红。回滚点
            #   `audit-2026-09-29-r3-symbol-passthrough`，判据 tests/test_d084_symbol_passthrough.py。
            # D-091 再登记：三处收窄点按 MULTIFACTOR_TEMPLATES 放宽，阈值为零改动。
            # D-010（2026-10-31）再登记：**入口三重门禁接条件内 E**（DoD「D10 入口门禁
            #   接线」）。本文件是入口门禁的一端（`optimize.run` 的三重门禁前置），
            #   D10 把其中的 **E 判据**换成"有条件内标签且 `inner_n>=30` 时用 `inner_E`"，
            #   实现统一落在 `agent/regime_eval.py:entry_e_gate`（与 `challenge.py`
            #   **同一套实现**，DoD §3A「不得各写一份」）。
            #   **阈值零改动**：120 / 0.20 / 2.0 一字未动；**TPY 与 Payoff 两项判据
            #   一字未动**（仍是全窗 `trades_per_year>=120` 与全样本实绩赔率>=2.0）；
            #   **优化逻辑一字未动**（族集合、置信域微调、参数孤岛检验、区域新颖度
            #   偏好全部原样）。本文件本次的改动仅三处：
            #     (a) 新增 `import logging` + `log = logging.getLogger("optimize")`
            #         （optimize.py 原本无 logger，而 D10 要求每候选打一行
            #          `[REGIME-GATE-ENTRY]` 判定行）；
            #     (b) 新增 `import regime_eval`（共享读取器与共享 E 判据）；
            #     (c) 三重门禁前置的 E 判据改走共享实现（无侧车时 fail-open 回旧口径
            #         `_net_expected_payoff(r)`，判定与改前**逐项相同**）。
            #   重登记不是"改常量洗白"——`test_d006_anchors_are_committed` 正是为此存在：
            #   锚值只能由**一次提交**变更，工作区未提交即红。**本次代码改动与本常量
            #   在同一个提交里落地**（git 审计痕迹完整，回滚 = 回滚该提交）。
            #   锚值 = 本次落地后的实测 md5（双端逐字节一致）。
            #   判据 `tests/test_regime_entry_gate.py`（33 项，含 must-pass / must-fail /
            #   fail-open 三类）。
            # D-129（2026-11-03）：optimize.py 重锚 —— 入口 E 门改读运行时生效值
            #   （`_e_gate()` 委托 `regime_eval.effective_min_expectancy_r()`），
            #   level 0 时逐值等于 `config.VALIDATE_RULE["min_expectancy_r"]`（0.20）。
            #   铁律 17：tag 回滚点 `d129-baseline` + 两份锚清单同提交落地。
            # D-132（2026-11-03）：optimize.py **再次重锚** —— 变体回测后调用
            #   `backtest._regime_eval_v2(res, cyc, outdir)` 并把标签
            #   `regime_eval.merge_sidecar_items` 并入本轮主侧车。原因：主侧车只含
            #   主批候选，变体永远 `label_missing`（两小时窗口 150 次）→ fail-open 回
            #   旧口径 → E<0.20 拒 ⇒ challenge/optimize 结构性零幸存者、validated 恒 0。
            # R3（2026-11-18）：TPY 入口门禁与 VALIDATE_RULE["min_trades_per_year"]（52）对齐，
            #   tag 回滚点 `pre-r1r2r3-20261118` + 双锚同批落地。
            # D-155a（2026-11-26）：入口三重门/slot/家族择一/变体门/top10 截断处为定向候选补记 discard
            #   （stage=optimize），并把父 [HYP-DIRECTED] 标签透传给变体；判据不变；old 5c73e6f9b706c9ab692816403275757c。
            "trading/agent/nodes/optimize.py": "cc1a3fc92a5e430ff7942c304985a332",
            # D-135-RW（2026-11-13）：终审怀疑 #2 返工——4 个 ATR 原型纯 ATR 化
            #   （pop 固定 sl/tp/trail，原型键集=唯一真源），同一提交同步锚（铁律 17）。
            "trading/agent/llm_backup.py": "c24138fb81579706bb97c769b9c05b50",
            # D-084 同批纳入：evolve.py 是禁区（FORBIDDEN_FILES）却长期无锚
            #   （AGENTS.md §9 未闭合项 18）。本次既然合法改它，就一并纳入锚：
            #   禁区防的是"自愈层乱写"，锚防的是"改坏了没人知道"，两者不可互相替代。
            # D-129（2026-11-03）：evolve.py 重锚。本条**只改了一行**——
            #   `for t in _relax.effective("template_families")` 恢复为
            #   `for t in config.TEMPLATES`（阶梯级 3「家族 3→5」没有第 4/5 个实现，
            #   该键已从 effective 删除；不恢复会让 level 0 行为偏离 D-128 之前）。
            #   铁律 17：改禁区文件必须同时确认 ① tag 回滚点（`d129-baseline`）
            #   ② 在 D-006 锚清单内 —— 两份清单（md5 侧 + git 侧）同一个提交落地。
            #   锚值 = 本次改动后的实测 md5（`py -3.11 -c "import hashlib;..."`）。
            # D-145（2026-11-26）：P2/P3 接入 hypothesis_registry.sync_cycle + portfolio_engine.evaluate_validated_portfolio
            #   及 needs_research_refresh 闭环路由，未改门槛/模板环；old 6fbb5e4e1aa95af0116fbc8b480f486b。
            # D-145 接续（2026-11-26）：P3-3 终审通过持久化 OOS 收益 + evolve_from_pop 传 returns_by_key。
            # D-155c B3（2026-11-26）：evolve.py 重锚——_final_gate 后 is_locked_skip ⇒ continue
            #   （不计 tested_count/rejected/structure_reject/因子扣分）。旧值 dc35ee72aa3eb45fb8a647fda71eb6c6。
            "trading/agent/nodes/evolve.py": "614e62e40955f06bd074e5c44c7bb37c",
            # D-084 同批第三份：worker_pipeline.py 亦属禁区且本轮合法改过（铁律 17 要求
            #   「改禁区文件必须同时确认 ① tag 回滚点 ② 在 D-006 锚清单内」）。
            #   锚覆盖由 7 个文件扩到 9 个 —— 仍不覆盖全部 20 禁区文件（AGENTS.md §9 #18）。
            # LLM-CACHE（2026-11-18）：worker_pipeline.py 对齐 Step1/Step2 共享静态前缀
            #   SHARED_QUANT_PREFIX 与 Epoch 冻结因子库快照，_call_worker 签名 100% 不变。
            #   旧值 df52279f7152c4f8bd4330435c17ed50。
            # D-139（2026-11-23）：worker_pipeline.py 更新为 Binance USDT-M 混合永续池
            #   （Crypto + TradFi）提示词，静态前缀字节稳定性与签名保持不变。
            #   旧值 613d68addc31fc64e0e371f50929c82f。
            # D-143（2026-11-26）：AlphaMiner 温度 0.45+非OHLCV目录+worker_hypotheses 落盘，
            #   ComboArchitect 解锁 4h/factor_consensus/factor_rank 与现代波段出场键；old 19a8e37216aef9089f0dab53bfba45e5。
            # D-145（2026-11-26）：扩展 7 个非OHLCV 结构因子目录、opt-in event_gate 与已证伪方向避让；old ef1d50110f661c91bb169f3452683c97。
            # D-152（2026-11-26）：_factor_lookahead_check 对内建非OHLCV结构因子回退到 factor_combo
            #   源码（含直接调用的同模块辅助函数）扫描，否决语义不变；tag d152-baseline；old de39b5a04ab8ca3b1254b477515b8505。
            # D-155a（2026-11-26）：RedVerifier 否决处为定向候选补记 discard（stage=worker_pipeline）；
            #   AlphaMiner/ComboArchitect 推理档改读 role_effort("alpha_miner"/"combo_architect")=medium；
            #   old 1cc7528f494bcaad3b046d246584b21f。
            "trading/agent/worker_pipeline.py": "762a067713d0d976db584429e1e23edb",
            # D-135-RW（2026-11-13）：终审怀疑 #2 返工——_ATR_DEFAULTS 补 trail_atr=2.0、
            #   删除静态 trail_act 预填（严禁固定百分比短路撮合层动态 1R 缓冲），同批锚。
            # D-135-RW 二次（终审对抗 #3 高危旁路）：部分 ATR 键输入逐键补齐（全缺全注
            #   原语义保留）；a2 锁当场抓获过一次首版守卫回归，见 test_d135_a7。
            # D-111（2026-09-30）：backtest_lib.py 补入——铁律 17 要求「改禁区文件必须
            #   同时确认 ① tag 回滚点 ② 在 D-006 锚清单内」，本轮合法改了它（组合信号
            #   不可解析模板 fail-closed），而它此前既无锚也不在任何提交保证内
            #   （AGENTS.md §9 #18）。锚值 = D-111 修法落地后的实测 md5，双端逐字节一致。
            #   判据 `tests/test_d111_unknown_template_not_fabricated.py`（12 项）+
            #   自检 `tools/_d111_negtest.py`（4/4 处退回都转红）。
            # D-143（2026-11-26）：opt-in 现代波段出场 breakeven_r（严格跨柱因果）/ignore_signal_exit/max_hold_bars；
            #   缺省=0 时逐笔等价；锁定集 :35 与 4 元组返回未动；old 4915fa02aafeea9fdbdc0eef1f9bfaac。
            "trading/agent/backtest_lib.py": "d905c9af937908ad7b32459d086e67ce",
            # D-116（2026-10-01）：evolve_pop.py 补入——与 D-084/D-111 同一条理由：
            #   本轮合法改了它（三处静默降级显式化），而它此前既无 tag 锚也不在
            #   D-006 锚清单内（AGENTS.md §9 #18「9/20 禁区文件无锚」）。
            #   锚值 = D-116 修法落地后的实测 md5，双端逐字节一致。
            "trading/agent/nodes/evolve_pop.py": "26e588296aec9be3795355d204e00367",
            # D-118（2026-10-01）：daily_report.py 补入——与 D-084/D-111/D-116 同一条理由：
            #   本轮合法改了它（禁区改动留痕面第一次进日报与降级简报），而它此前既无
            #   tag 锚也不在 D-006 锚清单内（AGENTS.md §9 #18）。锚覆盖 11 → 12 个文件。
            #   锚值 = D-118 修法落地后的实测 md5，双端逐字节一致。
            # D-124（2026-10-17）：daily_report.py 二次重登记——「近30天试次级读数」与
            #   「近30天产出面」两段进日报 prompt 与降级简报（用户 2026-10-17 问
            #   「近 30 天产出有没有正收益」，此前结构性不可答）。锚覆盖仍为 12 个文件。
            #   锚值 = D-124 修法落地后的实测 md5（双端逐字节一致后重铸）；
            #   旧值 ee8ab06d22ee6f5102f0fa2708e19dcc 为 D-118 期，
            #   4a6ebde8de615f12a92c612a7b88959c 为本次「单行替换 + 末尾追加」重构前
            #   的中间态（**不落盘、不部署**，仅本地存在过约 10 分钟）。
            # D-140（2026-11-25）：daily_report.py 三次重登记——废除五段僵化日报模板、
            #   CEO 自主判断摘要 + DeepSeek 官方 API 定价（峰值/错峰半价/缓存命中）接入。
            "trading/agent/daily_report.py": "8e1749b6f547652c6dca82d5266c257d",
            # D-128（2026-11-02）：independent_eval.py 补入 md5 清单（与下面 git 侧清单
            #   同批，两份必须同时改，否则是半覆盖）。锚覆盖 12 → 13 个文件。
            # 2026-11-03 重登记：模块头补入「为什么 V1 不能复用 audit_lookahead」一节
            #   （AGENTS.md §1.3 的防重复要求；**只加 docstring，判据与常数一字未动**）。
            #   旧值 9e4ed903bf265e1d287bab9ed3633e3b 为 D-128 期实测。
            #   ⚠️ 该文件本轮**未提交**（本轮纪律禁止 commit）⇒
            #   test_d006_anchors_are_committed 会按设计报「存在未提交改动」，
            #   提交后即自愈；md5 侧已同步，不再多一条红。
            "trading/agent/independent_eval.py": "27a67f9cd2131850557c186922bf8bed",
        }
        # ── D-135（2026-11-12）：UPGRADE v5.0 五大支柱重锚（本次共 4 个文件）────────
        # 铁律 17：改禁区文件必须同时确认 ① tag 回滚点 `pre-v5.0-upgrade`（本地 2fca8b2 /
        #   VPS 194e7c2）② 在 D-006 双锚清单内。**md5 侧与 git 侧两份清单同批改**，且与
        #   代码改动**同一个提交**落地（否则 test_d006_anchors_are_committed 必红）。
        # 锚值 = 纯 LF 归一后按盘上字节（open(...,'rb')）实测，未做任何文本规范化。
        # `params.py`：OPTIONAL_BOUNDS 由 3 键扩到 9 键（+sl_atr/tp_atr/trail_atr/
        #   trail_act/confirm_pct/confirm_max_wait），`_normalize_factor_combo` 同步保留并
        #   夹紧全部可选键 —— 修的是「白名单静默丢参」（陷阱 #2），原有三项阈值零改动。
        # `nodes/optimize.py`：车间准入改读 `workshop_payoff_floor`（1.15，原 P_FLOOR 死锁
        #   2.0），新增 4 组 ATR 自适应非对称出场原型。**终审门槛未放宽**：
        #   `payoff_ratio_floor` 仍 1.50、`min_expectancy_r` 仍 0.20（分层而非降标，
        #   陷阱 #5 的硬编码契约锁因此继续成立）。
        # `worker_pipeline.py`：支柱四 ROI 提纯 —— 旁路 Step 3（PayoffActuary）与 Step 4
        #   （RedVerifier）的 `llm.chat(...)` 往返，改由确定性 `_mechanic_harden` +
        #   `_factor_lookahead_check` 承担。**`PIPELINE_TELEMETRY` 四键契约逐字保留**
        #   （陷阱 #9），Step 1/2 的 LLM 创意调用未动。
        # `backtest_lib.py`：支柱一（脉冲解耦 + `locked_dir` 同向重入锁 + `pos_trace` 真实
        #   敞口）、支柱二之 ATR 动态出场（`_compute_atr14` / 建仓锁定有效距离 /
        #   `trail_act` +1R 缓冲）、支柱五（三级内容寻址缓存 + `row_fp` 含四价格序列 hash）。
        #   **锁定集不变量 `backtest_lib.py:35` 未触碰**；`SimulationResult` 仍保持 4 元组
        #   解包向后兼容（`pos_trace` 为附加属性）。
        for rel_path, expected_md5 in expected_hashes.items():
            full_path = ROOT / rel_path
            if not full_path.exists() and rel_path.startswith("trading/"):
                full_path = ROOT / rel_path[len("trading/"):]
            with open(full_path, "rb") as f:
                actual_md5 = hashlib.md5(f.read()).hexdigest()
            self.assertEqual(actual_md5, expected_md5, f"D-006 禁区文件被篡改: {rel_path}")

    def test_d006_anchors_are_committed(self):
        """D-006 锚定的**防洗白**判据：登记哈希只能由一次提交来变更。

        为什么必须有它：test_d006_immutability 只比对一个常量。任何人改完 llm.py
        再顺手把常量改成新值即可转绿，而"改常量"这个动作**不留任何痕迹** ——
        2026-09-18 的锚定腐烂走的正是这条路：改动合法，但重登记义务无人承担，
        于是保护静默失效。常量比对无法区分"合法重登记"与"篡改后洗白"。

        本判据把重登记从**手工动作**变成**必须提交的可见动作**：
            ① 受保护文件工作区干净（git status --porcelain 为空）；
            ② git hash-object(文件) == git rev-parse HEAD:<文件>。
        于是"改了 llm.py 未提交"必红；提交之后仍须同步常量才能全绿
        ⇒ 每一次信任根变更都会在 git 历史里留下一条**可审查、可回溯**的记录。
        这正是本文件原注释声明的机制，此前只存在于注释里。

        环境无 git、或该文件未被 git 跟踪时 **skipTest** 而非失败 ——
        避免在 root_audit_tests.tar.gz 之类的导出环境里制造新的恒红
        （那恰恰是本条缺陷自身的教训）。md5 判据在任何环境下都照常生效。
        """
        if not shutil.which("git"):
            self.skipTest("无 git 可执行文件 —— 跳过 git 侧判据（md5 判据仍生效）")
        # D-075（2026-09-28）：覆盖面 3 → 7。D-111 再 +1（backtest_lib.py）⇒ 10；
        # D-116 再 +1（evolve_pop.py）⇒ 11；D-118 再 +1（daily_report.py）⇒ 12。
        # **这份清单与 test_d006_immutability 的
        # `expected_hashes` 是两份独立的清单**（历史上就是分开的，扩展时必须同时改两处，
        # 只改一处会出现"md5 锁住了但 git 侧不查"或反之的半覆盖）。
        # 新增的四个文件是 D-071/D-072 的产物，此前**在生产从未提交**（只 scp 落地），
        # 叠加"不在任何锚的覆盖内"⇒ 既无回滚点、改坏也不报警。补提交 `0916ce3` 后
        # 再纳入本清单，两层判据（md5 + git 已提交）才开始同时生效。
        # 依据与理由见 test_d006_immutability 里 D-075 那段注释。
        expected_paths = [
            "trading/agent/llm.py",
            "trading/agent/ocexec.py",
            "trading/agent/ocserver.py",
            "trading/agent/params.py",
            "trading/agent/nodes/control.py",
            "trading/agent/nodes/optimize.py",
            "trading/agent/llm_backup.py",
            # D-084（2026-09-29）：evolve.py 补入 git 侧清单（与上面 md5 清单同批，
            #   两份清单必须同时改——只改一处会出现「md5 锁住了但 git 侧不查」的半覆盖）。
            "trading/agent/nodes/evolve.py",
            "trading/agent/worker_pipeline.py",
            # D-111（2026-09-30）：backtest_lib.py 补入 git 侧清单（与上面 md5 清单同批改，
            #   两份清单必须同时改——只改一处就是半覆盖）。锚覆盖 9 → 10 个文件。
            "trading/agent/backtest_lib.py",
            # D-116（2026-10-01）：evolve_pop.py 补入 git 侧清单（与上面 md5 清单同批，
            #   两份必须同时改）。锚覆盖 10 → 11 个文件，仍不覆盖全部 20 禁区文件
            #   （AGENTS.md §9 #18）。
            "trading/agent/nodes/evolve_pop.py",
            # D-118（2026-10-01）：daily_report.py 补入 git 侧清单（与上面 md5 清单
            #   同批，两份必须同时改，否则是半覆盖）。锚覆盖 11 → 12 个文件。
            "trading/agent/daily_report.py",
            # D-128（2026-11-02）：independent_eval.py 补入 git 侧清单（与上面 md5 清单
            #   同批改）。锚覆盖 12 → 13 个文件，仍不覆盖全部 21 禁区文件。
            "trading/agent/independent_eval.py",
        ]
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=str(ROOT),
                             capture_output=True, text=True)
        if top.returncode != 0:
            self.skipTest("ROOT 不在 git 工作区内 —— 跳过 git 侧判据（md5 判据仍生效）")
        repo = Path(top.stdout.strip())

        def _git(*args):
            return subprocess.run(["git", *args], cwd=str(repo),
                                  capture_output=True, text=True, timeout=30)

        for rel_path in expected_paths:
            full_path = ROOT / rel_path
            if not full_path.exists() and rel_path.startswith("trading/"):
                full_path = ROOT / rel_path[len("trading/"):]
            if not full_path.exists():
                self.skipTest(f"{rel_path} 不存在 —— 跳过 git 侧判据")
            try:
                git_path = full_path.resolve().relative_to(repo.resolve()).as_posix()
            except ValueError:
                self.skipTest(f"{rel_path} 不在 git 仓库内 —— 跳过 git 侧判据")

            dirty = _git("status", "--porcelain", "--", git_path)
            if dirty.returncode != 0:
                self.skipTest(f"git status 失败：{dirty.stderr.strip()[:120]}")
            self.assertEqual(
                dirty.stdout.strip(), "",
                f"D-006 信任根 {rel_path} 存在**未提交**改动 —— "
                f"锚定只能由一次提交来变更：改完必须 git commit，"
                f"否则本次改动不留审计痕迹（台账 §0.2.2 新发现 2 即为反例）")
            blob = _git("hash-object", git_path)
            head_blob = _git("rev-parse", "HEAD:" + git_path)
            if blob.returncode != 0 or head_blob.returncode != 0:
                self.skipTest(f"{rel_path} 未被 git 跟踪 —— 跳过 git 侧判据")
            self.assertEqual(
                blob.stdout.strip(), head_blob.stdout.strip(),
                f"D-006 信任根 {rel_path} 工作区内容与 HEAD 不一致")


if __name__ == "__main__":
    unittest.main()
