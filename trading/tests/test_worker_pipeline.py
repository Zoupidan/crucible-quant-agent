"""4-Worker 敏捷量化流水线单元测试套件。

覆盖：
1. 机械硬修正 (Mechanic Harden)：D-001/D-003/D-026/D-028 规范自动修复；
2. 四阶段端到端流水线：特征挖掘 -> 组合架构 -> 赔率精算 -> 前置证伪；
3. 异常自愈与降级：LLM 异常或超时不影响主系统产出。
"""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

p1 = Path(__file__).resolve().parent.parent / "trading" / "agent"
p2 = Path(__file__).resolve().parent.parent / "agent"
AGENT_DIR = p1 if p1.exists() else p2
if str(AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(AGENT_DIR))
sys.path.insert(0, str(AGENT_DIR / "nodes"))

import config
import worker_pipeline

# ==================== 写入沙箱（#51 批准；范式 tests/test_owner_channel.py:36-146） ====================
# 目标：本模块测试的全部写路径落临时 TRADING_HOME，真实工作区零写入。
#   · by-value 绑定（challenge.py:15 `from config import D_EVOLUTION` → :351 funnel_ledger）
#     ⇒ _point_config_to 遍历 sys.modules 回填；
#   · import 期派生常量（council_distill.py:31-32 / ceo_controls.py:52，引擎侧零改动=硬要求3）
#     ⇒ setUp 显式重绑；tearDown 按 #51 硬要求1 回填 sys.modules 并断言等于真值，
#     窗口内新导入的派生常量模块 evict；
#   · 网络间谍：data._fetch_json（data.py:128，:137 唯一 HTTP open）替换为零网络间谍
#     （#51 硬要求2：任何网络访问 = 响亮失败，本模块离线可过）。
# 模块级零副作用（owner_channel 2026-09-12 教训）：只做快照，不改任何状态。
import os as _os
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
# 数据面离线（#51 硬要求2 的"patch 网络入口"窄缝）：D_DATA 指空目录后，
# strategy.py:1051 _rows → data.get_bars（data.py:663 缓存 miss）会打 Binance。
# 沙箱内 get_bars 一律返回空 rows（口径铁律：get_bars 是数据唯一入口，patch 它
# 即封死全部数据面网络）；空 rows ⇒ 结构过滤走 strategy.py:1093-1095
# "无法核验 ⇒ 不剔除"显式分支，语义无损、断言零放宽。
_SANDBOX_BARS = []
_SANDBOX_BARS_PATCHER = None
_SANDBOX_BARS_BYTEST = {}  # #53 五-1：get_bars 离线桩按用例计数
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
    _SANDBOX_ENV_SNAPSHOT.update({k: _os.environ.get(k) for k in ("TRADING_HOME", "SIGNALS_DIR")})
    _SANDBOX_TMP = _tempfile.mkdtemp(prefix="sandbox_home_")
    _os.environ["TRADING_HOME"] = _SANDBOX_TMP
    _sandbox_point_to(_SANDBOX_TMP)
    # import 期派生常量：窗口前已导入者重绑到沙箱（未导入者窗口内导入时自然落沙箱）
    _evo = _Path(config.D_EVOLUTION)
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
    # 数据面离线间谍：get_bars 空返回（只记调用对，供证据计数）
    import data as _data2

    def _no_bars(symbol, tf, *a, **kw):
        _SANDBOX_BARS.append("%s|%s" % (symbol, tf))
        return [], "sandbox_offline_no_data"

    _SANDBOX_BARS_PATCHER = _mock.patch.object(_data2, "get_bars", _no_bars)
    _SANDBOX_BARS_PATCHER.start()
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
    global _SANDBOX_NET_PATCHER, _SANDBOX_LLM_PATCHER, _SANDBOX_BARS_PATCHER
    # 0b2) 停 socket 层间谍并断言零真实连接（#53 二①：计数是强制点）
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
    # 0b) 停数据面离线间谍
    if _SANDBOX_BARS_PATCHER is not None:
        _SANDBOX_BARS_PATCHER.stop()
        _SANDBOX_BARS_PATCHER = None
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
            _os.environ.pop(k, None)
        else:
            _os.environ[k] = v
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


class TestWorkerPipeline(unittest.TestCase):

    def setUp(self):
        # #53 五-1：get_bars 离线桩按用例计数基线
        self._bars0 = len(_SANDBOX_BARS)

    def tearDown(self):
        n = len(_SANDBOX_BARS) - self._bars0
        _SANDBOX_BARS_BYTEST[self.id()] = n
        print("BARS_BYTEST[%s] = %d" % (self.id(), n))

    def test_mechanic_harden_d003_multifactors(self):
        """测试：单因子伪combo会被机械加固为>=2个正交因子，且权重归一化。"""
        bad_prop = {
            "template": "factor_combo",
            "symbol": "BTCUSDT",
            "tf": "15m",
            "params": {
                "factors": [{"name": "single_factor_v1", "weight": 1.0}],
                "sl": 0.02,
                "tp": 0.05,
                "trail": 0.02,
            },
        }
        hardened = worker_pipeline._mechanic_harden(bad_prop)
        self.assertIsNotNone(hardened)
        factors = hardened["params"]["factors"]
        self.assertGreaterEqual(len(factors), 2)
        tot_w = sum(f["weight"] for f in factors)
        self.assertAlmostEqual(tot_w, 1.0, places=3)

    def test_mechanic_harden_d026_d028_payout_and_trail(self):
        """D-136（N2）：wp 种子纯 ATR 化 —— 固定三键不再输出；D-026/D-028 的不变量
        改由 ATR 倍数表达（非对称赔率 tp_atr/sl_atr=3:1 ≥2.2、trail_atr=2.0 >1.0）。

        旧断言 `p["tp"] >= p["sl"]*2.2` / `p["trail"] >= max(0.012, p["sl"])` 读的是
        固定键；N2 之后固定键在 ATR 启用时**根本不写出**（backtest_lib:1406-1408 里
        ATR>0 无条件覆盖固定键 ⇒ 并存 = 两套坐标系并存）⇒ 改测试，不改实现方向。
        """
        bad_prop = {
            "template": "factor_combo",
            "symbol": "ETHUSDT",  # 违规标的
            "tf": "15m",
            "params": {
                "factors": [
                    {"name": "f1", "weight": 0.5},
                    {"name": "f2", "weight": 0.5},
                ],
                "sl": 0.020,
                "tp": 0.025,  # 赔率仅 1.25:1，违规
                "trail": 0.005,  # 微小追踪，违规
            },
        }
        hardened = worker_pipeline._mechanic_harden(bad_prop)
        self.assertIsNotNone(hardened)
        # 强制单标的 BTCUSDT
        self.assertEqual(hardened["symbol"], "BTCUSDT")
        p = hardened["params"]
        # D-136（N2）：wp 种子已纯 ATR 化 —— 固定 sl/tp/trail 不再是输出契约。
        # D-026/D-028 的不变量改由 ATR 倍数表达：非对称赔率 tp_atr/sl_atr = 3:1（≥2.2），
        # 追踪倍数 trail_atr=2.0（>1.0）；动态 1R 缓冲由 backtest_lib 现算（无 trail_act 预填）。
        for _fk in ("sl", "tp", "trail"):
            self.assertNotIn(_fk, p, "ATR 坐标系下残留固定 %s（两套坐标系并存）" % _fk)
        self.assertEqual(p["sl_atr"], 1.5)
        self.assertEqual(p["tp_atr"], 4.5)
        self.assertGreaterEqual(p["tp_atr"], p["sl_atr"] * 2.2)
        self.assertEqual(p["trail_atr"], 2.0)
        self.assertGreater(p["trail_atr"], 1.0)
        self.assertNotIn("trail_act", p, "静态预填 trail_act 复辟（架空动态 1R 缓冲）")

    @patch("worker_pipeline._call_worker")
    def test_end_to_end_mocked_pipeline(self, mock_call):
        """测试：4-Worker 模拟流水线串联输出符合规范的 factor_combo。"""
        def fake_worker(prompt, model, timeout, step_name):
            if step_name == "AlphaMiner":
                return {
                    "factors": [
                        {"name": "test_cvd_v1", "family": "orderflow", "idea": "cvd absorption"},
                        {"name": "test_vol_v1", "family": "volatility", "idea": "squeeze expansion"},
                    ]
                }
            elif step_name == "ComboArchitect":
                return {
                    "combos": [
                        {
                            "symbol": "BTCUSDT",
                            "tf": "15m",
                            "state_gate": "vol_squeeze",
                            "score_threshold": 0.65,
                            "factors": [
                                {"name": "test_cvd_v1", "weight": 0.6, "direction": 1},
                                {"name": "test_vol_v1", "weight": 0.4, "direction": 1},
                            ],
                            "rationale": "mock combo",
                        }
                    ]
                }
            elif step_name == "PayoffActuary":
                return {
                    "priced_combos": [
                        {
                            "symbol": "BTCUSDT",
                            "tf": "15m",
                            "state_gate": "vol_squeeze",
                            "score_threshold": 0.65,
                            "factors": [
                                {"name": "test_cvd_v1", "weight": 0.6, "direction": 1},
                                {"name": "test_vol_v1", "weight": 0.4, "direction": 1},
                            ],
                            "sl": 0.018,
                            "tp": 0.054,
                            "trail": 0.018,
                            "rationale": "priced combo",
                        }
                    ]
                }
            elif step_name == "RedVerifier":
                return {
                    "verified_proposals": [
                        {
                            "template": "factor_combo",
                            "symbol": "BTCUSDT",
                            "tf": "15m",
                            "params": {
                                "factors": [
                                    {"name": "test_cvd_v1", "weight": 0.6, "direction": 1},
                                    {"name": "test_vol_v1", "weight": 0.4, "direction": 1},
                                ],
                                "method": "weighted_score",
                                "score_threshold": 0.65,
                                "state_gate": "vol_squeeze",
                                "sl": 0.018,
                                "tp": 0.054,
                                "trail": 0.018,
                            },
                            "rationale": "verified by red team",
                        }
                    ]
                }
            return None

        mock_call.side_effect = fake_worker

        state = {"cycle": 1055}
        props = worker_pipeline.run_worker_pipeline(state)
        self.assertIsInstance(props, list)
        self.assertGreater(len(props), 0)
        p0 = props[0]
        self.assertEqual(p0["template"], "factor_combo")
        self.assertEqual(p0["symbol"], "BTCUSDT")
        # D-136（N2）：wp 种子纯 ATR 化 —— 上游给的固定 sl/tp/trail 不再是输出契约。
        # 缺省 ATR 三键注入后，固定键按设计**不写出**（backtest_lib:1406-1408 里
        # ATR>0 无条件覆盖固定键 ⇒ 并存即事故 3 的「两套坐标系并存」）。
        for _fk in ("sl", "tp", "trail"):
            self.assertNotIn(_fk, p0["params"],
                             "ATR 坐标系下残留固定 %s（两套坐标系并存）" % _fk)
        for _ak, _av in worker_pipeline._ATR_DEFAULTS.items():
            self.assertEqual(p0["params"][_ak], _av)

    @patch("worker_pipeline._call_worker")
    def test_graceful_fallback_when_llm_fails(self, mock_call):
        """测试：当 LLM 全挂或返回 None 时，流水线依然能够自愈并输出合规兜底策略。"""
        mock_call.return_value = None

        state = {"cycle": 1056}
        props = worker_pipeline.run_worker_pipeline(state)
        self.assertIsInstance(props, list)
        self.assertGreater(len(props), 0)
        for p in props:
            self.assertEqual(p["template"], "factor_combo")
            self.assertEqual(p["symbol"], "BTCUSDT")
            self.assertGreaterEqual(len(p["params"]["factors"]), 2)
            # D-136（N2）：兜底路径同样纯 ATR 化 —— 不变量改由 ATR 倍数表达。
            for _fk in ("sl", "tp", "trail"):
                self.assertNotIn(_fk, p["params"],
                                 "ATR 坐标系下残留固定 %s（两套坐标系并存）" % _fk)
            self.assertGreaterEqual(p["params"]["tp_atr"],
                                    p["params"]["sl_atr"] * 2.2)
            self.assertGreater(p["params"]["trail_atr"], 1.0)


    @patch("worker_pipeline.run_worker_pipeline")
    def test_strategy_run_invokes_worker_pipeline(self, mock_pipeline):
        """测试：strategy.run 成功调用 4-Worker 流水线，并正确规范化为 specs。"""
        import strategy
        # A′（#52 二）：≥6 条互异合法提案 ⇒ strategy.py:1620 `len(specs) < 6` 网格兜底
        # 不触发 ⇒ source 令牌 "4_worker_pipeline" 保住，断言零改动。
        # 因子只取 backtest_lib.SIGNALS 静态集（:370-376），两端注册表无关且避开
        # 生产熔断集（evolution/template_rejection.json 实测 banned=["rsi_reversion"]）；
        # tf 全部在 config.CRYPTO_TFS 内；spec_key（template,symbol,tf,factors,th,sl,tp,trail）
        # 互不重复 ⇒ 语义去重不吞并。本用例 mock 掉 run_worker_pipeline，
        # 沙箱下与真实 struct 注册表彻底脱钩（跑在全量里也稳）。
        def _prop(tf, f1, w1, f2, w2, th, sl, tp, trail, n):
            return {
                "template": "factor_combo",
                "symbol": "BTCUSDT",
                "tf": tf,
                "params": {
                    "factors": [
                        {"name": f1, "weight": w1, "direction": 1},
                        {"name": f2, "weight": w2, "direction": 1},
                    ],
                    "method": "weighted_score",
                    "score_threshold": th,
                    "state_gate": "vol_expand",
                    "sl": sl,
                    "tp": tp,
                    "trail": trail,
                },
                "rationale": "integration test proposal %d" % n,
            }

        mock_pipeline.return_value = [
            _prop("5m", "momentum", 0.6, "bollinger_breakout", 0.4, 0.60, 0.018, 0.054, 0.018, 1),
            _prop("15m", "momentum", 0.5, "ema_cross", 0.5, 0.65, 0.018, 0.054, 0.018, 2),
            _prop("1h", "ema_cross", 0.5, "bollinger_breakout", 0.5, 0.62, 0.020, 0.060, 0.020, 3),
            _prop("4h", "momentum", 0.55, "ema_cross", 0.45, 0.60, 0.018, 0.054, 0.018, 4),
            _prop("15m", "bollinger_breakout", 0.55, "momentum", 0.45, 0.68, 0.022, 0.066, 0.022, 5),
            _prop("5m", "ema_cross", 0.6, "bollinger_breakout", 0.4, 0.70, 0.018, 0.050, 0.016, 6),
        ]

        state = {"cycle": 1057, "tested_count": 50}
        # hermetic（2026-09-18）：specs 落盘走 config.D_STRATEGIES（strategy.py:1604）。
        # C 类运行态清理后本地无 strategies/ 目录 ⇒ FileNotFoundError 恒红；
        # 改自造 temp 目录承接落盘，自清理，语义不变（禁 skipIf —— 验收方 #17 裁定）。
        import tempfile
        _td = tempfile.TemporaryDirectory(prefix="strat_specs_")
        self.addCleanup(_td.cleanup)
        with patch.object(config, "WORKER_PIPELINE_ENABLED", True), \
             patch.object(config, "D_STRATEGIES", Path(_td.name)):
            node_out = strategy.run(state, "")
            self.assertIsInstance(node_out, dict)
            self.assertEqual(node_out.get("node"), "strategy")
            self.assertEqual(node_out.get("next"), "backtest")
            self.assertIn("4_worker_pipeline", node_out.get("digest", ""))
            mock_pipeline.assert_called_once()
            # #52 二 证据要求：沙箱下 digest 原文（应为 生成N个策略(4_worker_pipeline,…) 且 N≥6）
            print("DIGEST:", node_out.get("digest", ""))

    def test_mechanic_harden_converts_vol_squeeze_to_vol_expand(self):
        """测试：实证发现 vol_squeeze 导致严重爆仓，机械加固层必须自动转换为 vol_expand。"""
        raw = {
            "template": "factor_combo",
            "symbol": "BTCUSDT",
            "tf": "15m",
            "params": {
                "factors": [{"name": "f1", "weight": 0.5}, {"name": "f2", "weight": 0.5}],
                "state_gate": "vol_squeeze",
                "sl": 0.018,
                "tp": 0.054,
                "trail": 0.018,
            },
        }
        hardened = worker_pipeline._mechanic_harden(raw)
        self.assertIsNotNone(hardened)
        self.assertEqual(hardened["params"]["state_gate"], "vol_expand")


if __name__ == "__main__":
    unittest.main()
