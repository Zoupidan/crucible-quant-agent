"""Unit tests for Multi-Model CEO Council (三CEO闭门会议机制与破局裁决).

验证内容:
1. 闭门会议触发判定 (结构停滞代数 >= 5 时自主触发)
2. 三模型 (Lead CEO / 破局挑战官 / 风控合规官) 闭门对抗辩论与裁决
3. 闭门裁决强制指令落盘 (ceo_orders.json)
4. 异常与模型降级兜底容灾
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

p1 = Path(__file__).resolve().parent.parent / "trading" / "agent"
p2 = Path(__file__).resolve().parent.parent / "agent"
AGENT_DIR = p1 if p1.exists() else p2
if str(AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(AGENT_DIR))
sys.path.insert(0, str(AGENT_DIR / "nodes"))

import config
import council
import llm
from nodes import evolve

# ==================== 写入沙箱（#51 批准；范式 tests/test_owner_channel.py:36-146） ====================
# 目标：本模块测试的全部写路径落临时 TRADING_HOME，真实工作区零写入。
#   根因（#49 四实锤）：旧 setUp 的 mock.patch.object(config,'D_EVOLUTION') 只改 config
#   属性，够不到 evolve.py:26 的 by-value 绑定（lessons.json evolve.py:398）与
#   council_distill.py:31-32 的 import 期派生常量（council_memos_raw，经 council.py:246-250）
#   ⇒ 双穿透写真实区。本沙箱两者全覆盖。
#   · by-value 绑定 ⇒ _point_config_to 遍历 sys.modules 回填；
#   · import 期派生常量（引擎侧零改动=硬要求3）⇒ setUp 显式重绑；
#     tearDown 按 #51 硬要求1 回填 sys.modules 并断言等于真值，窗口内新导入者 evict；
#   · 网络间谍：data._fetch_json（data.py:128，:137 唯一 HTTP open）替换为零网络间谍
#     （#51 硬要求2：任何网络访问 = 响亮失败，本模块离线可过）。
# 模块级零副作用（owner_channel 2026-09-12 教训）：只做快照，不改任何状态。
import shutil as _shutil
import tempfile as _tempfile
from pathlib import Path as _Path
from unittest import mock as _mock

_SANDBOX_KEYS = ("BASE", "D_KNOWLEDGE", "D_KNOWLEDGE_ENTRIES", "D_STRATEGIES",
                 "D_BACKTESTS", "D_EVOLUTION", "D_DATA", "D_STATE", "D_LOGS",
                 "D_OCWORK", "D_SIGNALS_CUSTOM", "D_DELIVER", "ALL_DIRS")
_SANDBOX_CFG_SNAPSHOT = {k: getattr(config, k) for k in _SANDBOX_KEYS if hasattr(config, k)}
_SANDBOX_DERIVED = {"council_distill": ("RAW_MEMOS_FILE", "DISTILLED_FILE"),
                    "ceo_controls": ("ORDERS_FILE",),
                    "template_breaker": ("REJECTION_FILE",)}
_SANDBOX_MODS_BEFORE = None
_SANDBOX_DERIVED_SNAPSHOT = {}
_SANDBOX_ENV_SNAPSHOT = {}
_SANDBOX_TMP = None
_SANDBOX_NET = []
_SANDBOX_NET_PATCHER = None
# LLM 通道间谍（#52 硬要求4）：patch llm._post_to（llm.py:85，全部 LLM 出站
# ——chat/chat_json/chat_council——的唯一 HTTP 汇聚点）。llm.py 是禁区信任根，
# 仅测试侧运行时 patch，零字节改动。任何真实 LLM 请求 = 响亮失败。
_SANDBOX_LLM = []
_SANDBOX_LLM_PATCHER = None
# socket 层离线间谍（#53 二①）：llm._post_to / data._fetch_json 都不是唯一出口
# （llm._chat_ark http.client 直连 llm.py:122-130 绕开 _post_to；data._relay_fetch:62
# 直接 urlopen）。封在 socket 层：urllib→http.client→socket.create_connection 主缝
# ＋ socket.socket.connect 兜底。抛 RuntimeError（非 OSError——data.py:49 与 llm
# 降级链会吞 OSError）＋计数；tearDownModule 断言计数=0（计数是强制点）。
# llm.py / data.py 零字节。
_SANDBOX_SOCK = []
_SANDBOX_SOCK_PATCHERS = []


def _sandbox_point_to(base):
    base = _Path(base)
    mapping = {
        "BASE": base,
        "D_KNOWLEDGE": base / "knowledge",
        "D_KNOWLEDGE_ENTRIES": base / "knowledge" / "entries",
        "D_STRATEGIES": base / "strategies",
        "D_BACKTESTS": base / "backtests",
        "D_EVOLUTION": base / "evolution",
        "D_DATA": base / "data",
        "D_STATE": base / "state",
        "D_LOGS": base / "logs",
        "D_OCWORK": base / "ocwork",
        "D_SIGNALS_CUSTOM": base / "agent" / "signals_custom",
        "D_DELIVER": base / "策略产出",
    }
    for k, v in mapping.items():
        if hasattr(config, k):
            setattr(config, k, v)
    if hasattr(config, "ALL_DIRS"):
        config.ALL_DIRS = [getattr(config, k) for k in (
            "D_KNOWLEDGE", "D_KNOWLEDGE_ENTRIES", "D_STRATEGIES", "D_BACKTESTS",
            "D_EVOLUTION", "D_DATA", "D_STATE", "D_LOGS", "D_OCWORK",
            "D_DELIVER", "D_SIGNALS_CUSTOM") if hasattr(config, k)]
    for mod in list(sys.modules.values()):
        if mod is None or getattr(mod, "__name__", "") == "config":
            continue
        for k, v in mapping.items():
            try:
                cur = mod.__dict__.get(k)
                if cur is not None and (hasattr(cur, "parts") or isinstance(cur, (str, list))):
                    mod.__dict__[k] = v
            except Exception:  # noqa: BLE001
                pass
    try:
        config.ensure_dirs()
    except Exception:  # noqa: BLE001
        pass


def setUpModule():
    global _SANDBOX_MODS_BEFORE, _SANDBOX_TMP, _SANDBOX_NET_PATCHER
    _SANDBOX_MODS_BEFORE = frozenset(sys.modules)
    _SANDBOX_DERIVED_SNAPSHOT.clear()
    for _mname, _attrs in _SANDBOX_DERIVED.items():
        _m = sys.modules.get(_mname)
        if _m is not None:
            _SANDBOX_DERIVED_SNAPSHOT[_mname] = {a: getattr(_m, a) for a in _attrs if hasattr(_m, a)}
    _SANDBOX_ENV_SNAPSHOT.clear()
    _SANDBOX_ENV_SNAPSHOT.update({k: os.environ.get(k) for k in ("TRADING_HOME", "SIGNALS_DIR")})
    _SANDBOX_TMP = _tempfile.mkdtemp(prefix="sandbox_home_")
    os.environ["TRADING_HOME"] = _SANDBOX_TMP
    _sandbox_point_to(_SANDBOX_TMP)
    # import 期派生常量：窗口前已导入者重绑到沙箱（未导入者窗口内导入时自然落沙箱）
    _evo = _Path(config.D_EVOLUTION)
    # P-08 族「双模块身份」（#62 三·C）：同名模块可能存在多个独立对象
    # （如 `notify` 与 `nodes.notify`、平铺 vs 包路径），此处按 _SANDBOX_DERIVED
    # 登记名逐个重绑；新增派生常量时必须同时登记其**全部**模块身份，
    # 只绑一个对象 ⇒ 另一身份仍是活口（教训见 bug_fix_log P-07/P-08）。
    for _mname, _attrs in _SANDBOX_DERIVED.items():
        _m = sys.modules.get(_mname)
        if _m is None:
            continue
        if "RAW_MEMOS_FILE" in _attrs and hasattr(_m, "RAW_MEMOS_FILE"):
            _m.RAW_MEMOS_FILE = _evo / "council_memos_raw.json"
        if "DISTILLED_FILE" in _attrs and hasattr(_m, "DISTILLED_FILE"):
            _m.DISTILLED_FILE = _evo / "council_distilled.json"
        if "ORDERS_FILE" in _attrs and hasattr(_m, "ORDERS_FILE"):
            _m.ORDERS_FILE = _evo / "ceo_orders.json"
        if "REJECTION_FILE" in _attrs and hasattr(_m, "REJECTION_FILE"):
            _m.REJECTION_FILE = _evo / "template_rejection.json"
    # template_breaker 重绑自证（#53 三）：沙箱内造 banned=["momentum"]（静态因子）
    # ⇒ 读取必须可观测不同；删文件回 clean 态（首装合法态，熔断集空）。
    # 证读取确随 REJECTION_FILE 重绑走，不读生产 evolution/template_rejection.json。
    import template_breaker as _tb
    _evo.mkdir(parents=True, exist_ok=True)
    (_evo / "template_rejection.json").write_text(
        '{"banned": ["momentum"], "rejections": {}}', encoding="utf-8")
    if _tb.banned_templates() != {"momentum"}:
        raise RuntimeError("template_breaker 重绑自证失败：读取未随 REJECTION_FILE 重绑走")
    (_evo / "template_rejection.json").unlink()
    if _tb.banned_templates() != set():
        raise RuntimeError("template_breaker clean 态自证失败：删文件后熔断集应为空")
    # 网络间谍（唯一 HTTP 汇聚点 data._fetch_json）
    import data as _data

    def _no_net(url, timeout=30):
        _SANDBOX_NET.append(str(url))
        raise AssertionError("沙箱内禁止网络访问（data._fetch_json 间谍）: %s" % url)

    _SANDBOX_NET_PATCHER = _mock.patch.object(_data, "_fetch_json", _no_net)
    _SANDBOX_NET_PATCHER.start()
    # LLM 间谍（#52 硬要求4）：唯一 HTTP 汇聚点 llm._post_to（llm.py:85）。
    # 只记 url/model，绝不记录 bearer（密钥不入日志）。付费通道（配额 09-21 14:06 CST
    # 才恢复）——本模块任何路径走到这里都算沙箱破防，当场响亮失败。
    import llm as _llm

    def _no_llm(url, bearer, model, *a, **kw):
        _SANDBOX_LLM.append("%s|%s" % (url, model))
        raise AssertionError("沙箱内禁止 LLM 通道访问（llm._post_to 间谍）: %s|%s"
                             % (url, model))

    _SANDBOX_LLM_PATCHER = _mock.patch.object(_llm, "_post_to", _no_llm)
    _SANDBOX_LLM_PATCHER.start()
    # socket 层离线间谍（#53 二①）：主缝 create_connection ＋ 兜底 socket.connect
    import socket as _socket

    def _sock_entry(address):
        if isinstance(address, tuple) and len(address) >= 2:
            return "%s:%s" % (address[0], address[1])
        return str(address)

    def _no_create_conn(address, *a, **kw):
        entry = _sock_entry(address)
        _SANDBOX_SOCK.append(entry)
        raise RuntimeError("沙箱内禁止真实网络连接（socket.create_connection 间谍）: %s" % entry)

    def _no_sock_connect(sock_self, address, *a, **kw):
        entry = _sock_entry(address)
        _SANDBOX_SOCK.append(entry)
        raise RuntimeError("沙箱内禁止真实网络连接（socket.socket.connect 间谍）: %s" % entry)

    _p1 = _mock.patch.object(_socket, "create_connection", _no_create_conn)
    _p2 = _mock.patch.object(_socket.socket, "connect", _no_sock_connect)
    _p1.start()
    _p2.start()
    _SANDBOX_SOCK_PATCHERS.extend([_p1, _p2])
    # 检测器自证（#53 二②）："没响过一枪的枪不算枪"
    # 枪1 create_connection；枪2 socket.connect（真 socket 对象，connect 被拦，零 syscall）
    try:
        _socket.create_connection(("127.0.0.1", 9), timeout=0.1)
        raise AssertionError("socket 间谍自证失败：create_connection 未拦截")
    except RuntimeError as _e:
        print("SOCKET_SPY_PROBE_1:", _e)
    _sk = _socket.socket(_socket.AF_INET, _socket.SOCK_STREAM)
    try:
        _sk.close()
        _socket.socket.connect(_sk, ("127.0.0.1", 9))
        raise AssertionError("socket 间谍自证失败：socket.connect 未拦截")
    except RuntimeError as _e:
        print("SOCKET_SPY_PROBE_2:", _e)
    if len(_SANDBOX_SOCK) != 2:
        raise RuntimeError("socket 间谍自证失败：计数应=2，实=%d %r"
                           % (len(_SANDBOX_SOCK), _SANDBOX_SOCK))
    _SANDBOX_SOCK.clear()  # 归零进入 clean 态；tearDownModule 断言计数=0


def tearDownModule():
    global _SANDBOX_NET_PATCHER, _SANDBOX_LLM_PATCHER
    # 0c) 停 socket 层间谍并断言零真实连接（#53 二①：计数是强制点）
    for _p in _SANDBOX_SOCK_PATCHERS:
        _p.stop()
    _SANDBOX_SOCK_PATCHERS.clear()
    if _SANDBOX_SOCK:
        raise RuntimeError("沙箱自证失败：窗口内发生 %d 次真实 socket 连接: %r"
                           % (len(_SANDBOX_SOCK), _SANDBOX_SOCK[:3]))
    # 0) 停 LLM 间谍并断言零 LLM 调用（#52 硬要求4 证据）
    if _SANDBOX_LLM_PATCHER is not None:
        _SANDBOX_LLM_PATCHER.stop()
        _SANDBOX_LLM_PATCHER = None
    if _SANDBOX_LLM:
        raise RuntimeError("沙箱自证失败：窗口内发生 %d 次 LLM 通道访问: %r"
                           % (len(_SANDBOX_LLM), _SANDBOX_LLM[:3]))
    # 1) 停间谍并断言零网络调用（#51 硬要求2 证据）
    if _SANDBOX_NET_PATCHER is not None:
        _SANDBOX_NET_PATCHER.stop()
        _SANDBOX_NET_PATCHER = None
    if _SANDBOX_NET:
        raise RuntimeError("沙箱自证失败：窗口内发生 %d 次网络访问: %r"
                           % (len(_SANDBOX_NET), _SANDBOX_NET[:3]))
    # 2) 还原 env
    for k, v in _SANDBOX_ENV_SNAPSHOT.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v
    # 3) evict 窗口内新导入的派生常量模块（常量指向即将删除的临时目录）
    for _mname in _SANDBOX_DERIVED:
        if _mname in sys.modules and _mname not in (_SANDBOX_MODS_BEFORE or frozenset()):
            del sys.modules[_mname]
    # 4) 还原 config 派生属性
    for k, v in _SANDBOX_CFG_SNAPSHOT.items():
        setattr(config, k, v)
    # 5) 遍历 sys.modules 回填 by-value 绑定为真值并断言相等（#51 硬要求1）
    _bad = []
    for mod in list(sys.modules.values()):
        if mod is None or getattr(mod, "__name__", "") == "config":
            continue
        for k, v in _SANDBOX_CFG_SNAPSHOT.items():
            try:
                cur = mod.__dict__.get(k)
                if cur is None or not (hasattr(cur, "parts") or isinstance(cur, (str, list))):
                    continue
                mod.__dict__[k] = v
                if mod.__dict__[k] != v:
                    _bad.append((getattr(mod, "__name__", "?"), k))
            except Exception:  # noqa: BLE001
                continue
    # 6) 还原派生常量快照（窗口前已导入的模块）
    for _mname, _attrs in _SANDBOX_DERIVED_SNAPSHOT.items():
        _m = sys.modules.get(_mname)
        if _m is not None:
            for a, v in _attrs.items():
                setattr(_m, a, v)
    # 7) 响亮失败
    if _bad:
        raise RuntimeError("沙箱还原断言失败（by-value 绑定未指回真值）: %r" % _bad[:5])
    # 8) 清理临时区
    if _SANDBOX_TMP:
        _shutil.rmtree(_SANDBOX_TMP, ignore_errors=True)
# ==================== 写入沙箱结束 ====================


class TestCEOCouncil(unittest.TestCase):

    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.d_evolution = Path(self.tmp_dir.name) / "evolution"
        self.d_evolution.mkdir(parents=True, exist_ok=True)
        self.patcher_evo = mock.patch.object(config, "D_EVOLUTION", self.d_evolution)
        import ceo_controls
        self.patcher_ord = mock.patch.object(ceo_controls, "ORDERS_FILE", self.d_evolution / "ceo_orders.json")
        self.patcher_evo.start()
        self.patcher_ord.start()

    def tearDown(self):
        self.patcher_ord.stop()
        self.patcher_evo.stop()
        self.tmp_dir.cleanup()

    def test_01_council_autonomous_trigger_threshold(self):
        """闭门会议门禁：只认**近窗口活跃**停滞，死历史不得触发（D-064）。

        原实现 `stag_count = max(全台账 count)`。生产实测（2026-09-27，cycle 2809）：
        `count>=5` 的族群 **33 个，全部已墓碑，近24轮活跃 0 个** ⇒ 旧门禁
        被一行死数据永久满足，闭门会议门禁形同虚设；且 428 条、跨度 2000 轮的
        台账被整包塞进 council 的 LLM 上下文。

        新语义（D-064）：
          · 台账条目用**真实 schema**（`{count, last_cyc, last_why}`）
          · 近窗口活跃且 count>=5 ⇒ 触发
          · 已墓碑 / 超窗口 / 无 last_cyc ⇒ **不得**触发
        """
        spec = {"template": "factor_combo", "params": {"factors": [{"name": "f1"}]}}

        # (a) 近窗口活跃但 count=2 (<5) ⇒ 不触发
        state_low = {"structure_reject": {
            "family_a": {"count": 2, "last_cyc": 100,
                         "last_why": "夏普未达标"}}, "cycle": 101}
        with mock.patch.object(llm, "chat", return_value="ACCEPT\n通过审核") as m_chat, \
             mock.patch.object(council, "chat_council") as m_council:
            ok, reason = evolve._supervisor_review(spec, {"trades": 200,
                 "profit_factor": 2.1, "win_rate": 0.55, "sharpe": 1.8},
                 state=state_low)
            self.assertTrue(ok)
            self.assertEqual(m_council.call_count, 0)

        # (b) 近窗口活跃且 count=5 (>=5) ⇒ 触发
        state_high = {"structure_reject": {
            "family_a": {"count": 5, "last_cyc": 100,
                         "last_why": "锁定集近邻区域已测过"}}, "cycle": 101}
        fake_council_res = {
            "council_convened": True,
            "verdict": "ACCEPT",
            "summary": "三方闭门评议：同意放行",
            "final_ruling": {
                "verdict": "ACCEPT",
                "ceo_orders": ["严禁继续微调family_a参数", "强制引入family_b正交因子"]
            }
        }
        with mock.patch.object(council, "chat_council", return_value=fake_council_res) as m_council:
            ok, reason = evolve._supervisor_review(spec, {"trades": 200,
                 "profit_factor": 2.1, "win_rate": 0.55, "sharpe": 1.8},
                 state=state_high)
            self.assertTrue(ok)
            self.assertEqual(m_council.call_count, 1)
            self.assertIn("三CEO闭门会议:ACCEPT", reason)

        # (c) 回归锁：count=108 但**已墓碑** ⇒ 绝不触发（旧 bug 的直接反例）
        state_tomb = {"structure_reject": {
            "zombie": {"count": 108, "last_cyc": 3, "archived": True,
                       "archived_at_cyc": 90, "last_why": "老账"}},
            "cycle": 101}
        with mock.patch.object(llm, "chat", return_value="ACCEPT\n通过审核"), \
             mock.patch.object(council, "chat_council") as m_council2:
            evolve._supervisor_review(spec, {"trades": 200, "profit_factor": 2.1,
                                 "win_rate": 0.55, "sharpe": 1.8}, state=state_tomb)
            self.assertEqual(m_council2.call_count, 0,
                             "已墓碑族群不得触发闭门会议（D-064 修的就是这个）")

        # (d) 回归锁：count=50 但 last_cyc 在 100 轮前（超窗口）⇒ 绝不触发
        state_stale = {"structure_reject": {
            "ancient": {"count": 50, "last_cyc": 1, "last_why": "远古账"}},
            "cycle": 101}
        with mock.patch.object(llm, "chat", return_value="ACCEPT\n通过审核"), \
             mock.patch.object(council, "chat_council") as m_council3:
            evolve._supervisor_review(spec, {"trades": 200, "profit_factor": 2.1,
                                 "win_rate": 0.55, "sharpe": 1.8}, state=state_stale)
            self.assertEqual(m_council3.call_count, 0,
                             "超窗口族群不得触发闭门会议")

        # (e) 回归锁：legacy int 值条目不得让守卫崩溃，也不得触发门禁
        state_legacy = {"structure_reject": {"old_int_family": 77}, "cycle": 101}
        with mock.patch.object(llm, "chat", return_value="ACCEPT\n通过审核"), \
             mock.patch.object(council, "chat_council") as m_council4:
            ok4, _r4 = evolve._supervisor_review(
                spec, {"trades": 200, "profit_factor": 2.1,
                       "win_rate": 0.55, "sharpe": 1.8}, state=state_legacy)
            self.assertTrue(ok4, "legacy int 台账值不得导致执行器异常")
            self.assertEqual(m_council4.call_count, 0,
                             "legacy int 值（无 last_cyc，不可证活跃）不得触发门禁")

    def test_02_council_three_model_debate_flow(self):
        """测试三模型对抗全流程：挑战官、合规官、主席闭门裁决。"""
        call_seq = []

        def mock_chat_ark(messages, max_tokens=1000, temperature=0.3, model=None, timeout=None,
                          role=None, **kw):
            # D-065：`_chat_ark` 新增 `role` 参数（council 四席显式标 role="council"）。
            # 桩函数必须跟上真实签名，否则 council 调用直接 TypeError → 静默降级
            # （本测试曾因此假失败：council_convened=False 而非显式报错）。
            # 记录 role 以便断言"角色标注真的传到了调用面"。
            call_seq.append((model, role))
            if len(call_seq) == 1:
                return json.dumps({"need_council": True, "verdict": "REJECT", "debate_prompt": "反复在同构参数打转"})
            elif len(call_seq) == 2:
                return json.dumps({"breakout_tactics": "放弃当前因子，转向跨品种OI因子", "recommended_families": ["oi_pulse_v1"]})
            elif len(call_seq) == 3:
                return json.dumps({"risk_flags": ["回撤接近警戒线"], "redlines": ["年化交易需>=120单"]})
            elif len(call_seq) == 4:
                return json.dumps({
                    "verdict": "PIVOT",
                    "consensus_summary": "全面调兵转入新因子家族",
                    "ceo_orders": ["立即冻结CVD微调", "全量探索OI脉冲因子"]
                })
            return "{}"

        def mock_post_to(url, bearer, model, messages, max_tokens, temperature):
            # B-5 后挑战官走跨供应商 _post_to 直调；必须 mock 掉，
            # 否则测试会真实外呼 DeepSeek 且打乱 call_seq 序号
            return (mock_chat_ark(messages, max_tokens=max_tokens,
                                  temperature=temperature, model=model), 200)

        with mock.patch.object(llm, "_chat_ark", side_effect=mock_chat_ark), \
             mock.patch.object(llm, "_post_to", side_effect=mock_post_to):
            res = council.chat_council(
                topic="测试停滞破局",
                context_data={"stagnation_count": 6},
                force_council=True
            )
            self.assertTrue(res["council_convened"])
            # D-065：三席经 _chat_ark 的调用必须都声明 role="council"
            #（否则 ARK_TIMEOUT_COUNCIL 仍是死常量、按角色可观测面被污染）。
            roles = [r for (_m, r) in call_seq]
            self.assertTrue(roles, "未记录到任何 _chat_ark 调用")
            self.assertTrue(
                all(r == "council" for r in roles),
                "council 各席必须声明 role=council，实际=%s" % roles)
            self.assertEqual(res["lead_model"], config.ARK_MODEL_SUPERVISOR)
            # D-058（2026-09-23 晚双模型分工）：跨供应商副席维持停用（LLM_COUNCIL_SECONDARY={}），
            # 主席 = 主链 mimo，挑战官/合规官 = deepseek-v4.1（模型级异源恢复 B-5），
            # 三席各自独立调用窗口（不同对话上下文）
            self.assertEqual(res["challenger_model"], config.ARK_MODEL_CHALLENGER)
            self.assertEqual(res["compliance_model"], config.ARK_MODEL_COMPLIANCE)
            self.assertNotIn("跨供应商", str(res["challenger_model"]))
            self.assertNotIn("跨供应商", str(res["compliance_model"]))
            # D-059（2026-09-23 深夜用户令「全部用mimo-v2.6-flash」）：异源锁废止——
            # 对抗语义由三席独立调用窗口承担（D-057 语义）；commandcode（两席同 DS41）
            # 与 opencode_go（三席同 mimo）下合规席=挑战席同模型；其他画像不在此强断言。
            if config.ACTIVE_PROVIDER in ("opencode_go", "commandcode"):
                self.assertEqual(res["compliance_model"], res["challenger_model"],
                                 "D-059：合规席与挑战席同模型（异源锁废止，独立窗口维持）")
            self.assertEqual(res["verdict"], "PIVOT")
            self.assertIn("全面调兵", res["summary"])

    def test_03_council_orders_persistence(self):
        """测试闭门会议下达的强制命令正确写入 ceo_orders.json。

        D-064 修正：本测试原先用 `{"cvd_revert": 8}`（legacy int、无 last_cyc）
        触发 council。旧门禁 `max(全台账 count)` 会把它当停滞 ⇒ council 短路 ⇒
        测试从不触网、恒绿。改为诚实门禁后该条目**不再**触发 council，于是流程
        落到真实 LLM 单模型评审（撞沙箱网络间谍，`ok` 为 None）。
        ⇒ 该测试的本意是"命令落盘"，故改用**近窗口活跃**条目触发 council，
        并额外 mock llm 双保险，使意图与实现解耦。
        """
        spec = {"template": "factor_combo"}
        metrics = {"trades": 300, "profit_factor": 2.5}
        state = {"structure_reject": {
            "cvd_revert": {"count": 8, "last_cyc": 199, "last_why": "锁定集近邻已测过"}},
            "cycle": 200}

        fake_res = {
            "council_convened": True,
            "verdict": "ACCEPT",
            "summary": "采纳破局方案",
            "final_ruling": {
                "verdict": "ACCEPT",
                "ceo_orders": ["强制注入alpha101_006_v1", "下限频次设为150单"]
            }
        }

        with mock.patch.object(council, "chat_council", return_value=fake_res), \
             mock.patch.object(llm, "chat", return_value="ACCEPT\n通过") as m_chat:
            ok, reason = evolve._supervisor_review(spec, metrics, state=state)
            self.assertTrue(ok)
            self.assertEqual(m_chat.call_count, 0,
                             "council 已convened 时不应再走单模型评审")
            orders_file = self.d_evolution / "ceo_orders.json"
            self.assertTrue(orders_file.exists())
            orders = json.loads(orders_file.read_text(encoding="utf-8"))
            tasks = [o.get("task") for o in orders]
            self.assertIn("强制注入alpha101_006_v1", tasks)



if __name__ == "__main__":
    unittest.main()
