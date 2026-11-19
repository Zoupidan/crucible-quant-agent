"""董事会/用户输入通道测试（user_tasks.json → strategy 节点最高优先级注入）。

D-012 补全：user_tasks 除菜单参数任务外，支持 {"new_signal":{...}} 结构任务——
走同一沙箱三道门（受限编译/因果双算/性能预算），注册后候选置顶。
全程隔离 TRADING_HOME（临时目录），mock LLM，不触任何真实运行区（G2 纪律）。
"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "trading", "agent") if os.path.exists(os.path.join(ROOT, "trading", "agent")) else os.path.join(ROOT, "agent")
for p in (AGENT, os.path.join(AGENT, "nodes")):
    if p not in sys.path:
        sys.path.insert(0, p)

import config        # noqa: E402  干净环境导入，BASE 指向仓库真值
import factor_combo  # noqa: E402  D-091：族集合单一真源
import nodes.strategy as strategy  # noqa: E402

# ==============================================================================
# 环境隔离纪律（2026-09-12 重写：消除**全部 import 期副作用**）
# ==============================================================================
# 历史缺陷：本模块原先在 **模块级** 改写 TRADING_HOME / SIGNALS_DIR，靠
# tearDownModule 还原。该写法在 `unittest discover` 下是错的 ——
#   discover() 会 **预先 import 全部 test_*.py**，于是模块级改写在任何测试
#   执行之前就已生效；而 tearDownModule 只在本模块的 suite 跑完时才触发。
# 结果：本模块（字母序靠后）的临时 SIGNALS_DIR 在整个 discover 期间持续生效，
#   导致字母序靠前的 test_config_integrity 读到空注册表 → 正向对照假失败；
#   全量测试实测 5 个失败全是此单一根因。
# 正确做法：把改写收敛进 setUpModule（**仅在执行本模块时**触发），
#   模块级只做无害的 import 与真值快照。
_CONFIG_DERIVED = (
    "BASE", "D_KNOWLEDGE", "D_KNOWLEDGE_ENTRIES", "D_STRATEGIES", "D_BACKTESTS",
    "D_EVOLUTION", "D_DATA", "D_STATE", "D_LOGS", "D_OCWORK", "D_SIGNALS_CUSTOM",
    "D_DELIVER", "ALL_DIRS",
)
# 干净环境下的真值快照（还原用）。config.BASE 在 import 时从 TRADING_HOME 解析
# 并冻结，之后改环境变量不会重算；仅还原环境变量无法回滚派生路径，
# 故必须显式还原这些属性。
_CONFIG_SNAPSHOT = {k: getattr(config, k) for k in _CONFIG_DERIVED if hasattr(config, k)}

_ORIG_HOME = None
_ORIG_SIG = None
_TMP_HOME = None
_TMP_SIG = None


def setUpModule():
    """本模块执行时才开始隔离运行区（零 import 期副作用）。"""
    global _ORIG_HOME, _ORIG_SIG, _TMP_HOME, _TMP_SIG
    _ORIG_HOME = os.environ.get("TRADING_HOME")
    _ORIG_SIG = os.environ.get("SIGNALS_DIR")
    _TMP_HOME = tempfile.mkdtemp(prefix="ownerch_home_")
    _TMP_SIG = tempfile.mkdtemp(prefix="ownerch_sig_")
    # 本模块需要往**空注册表**里注册自创信号，故 SIGNALS_DIR 必须指向临时目录
    os.environ["TRADING_HOME"] = _TMP_HOME
    os.environ["SIGNALS_DIR"] = _TMP_SIG
    # config 派生路径不会因改环境变量而重算，需显式重定向到临时区
    _point_config_to(_TMP_HOME)
    _invalidate_factor_cache()
    # M4-b（#60 六）：连接池沙箱化 —— 模块入口**原位清空**所有 llm 模块身份的池
    # （socket 间谍实测全量上下文中本模块有真外发；池/未桩链路是活口）。
    for _name, _pool in _llm_pools():
        _pool.clear()
    dump_ark_pools("[owner-module-enter]")
    # M4-c（#60 七）：tripwire 装填 —— 本模块存活期内任何非回环 connect
    # 立即 RuntimeError（loud fail，归因到用例），不再静默外发。
    install_tripwire()
    # M3-d 提升版：三道假传输缝覆盖本模块全部用例（原只在 bad_signal 单例）
    _start_fake_transports()


def _point_config_to(base):
    """把 config 的 BASE 派生属性重定向到 base，并**同步刷新已导入模块的
    `from config import ...` by-value 绑定**。

    为什么必须刷新绑定（2026-09-12 实测教训）：
      `agent/nodes/strategy.py:10` 等 35 个模块用 `from config import D_EVOLUTION`
      形式**按值**绑定路径。仅 `setattr(config, ...)` 不会改变这些已绑定的名字，
      pipeline 仍会写真实运行区（或找不到目录）。故必须遍历 sys.modules 回填。
    """
    import sys as _sys
    from pathlib import Path
    base = Path(base)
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
    # 回填所有已导入模块中的 by-value 绑定
    for mod in list(_sys.modules.values()):
        if mod is None or mod is config:
            continue
        if getattr(mod, "__name__", "") == "config":
            continue
        for k, v in mapping.items():
            try:
                if getattr(mod, k, None) is not None and k in getattr(mod, "__dict__", {}):
                    # 仅覆盖"看起来是 config 路径"的绑定，避免误伤同名变量
                    cur = mod.__dict__[k]
                    if hasattr(cur, "parts") or isinstance(cur, (str, list)):
                        mod.__dict__[k] = v
            except Exception:  # noqa: BLE001
                pass
    try:
        config.ensure_dirs()
    except Exception:  # noqa: BLE001
        pass


def _invalidate_factor_cache():
    try:
        import factor_combo
        factor_combo.invalidate_known_cache()
    except Exception:  # noqa: BLE001
        pass


def tearDownModule():
    # D-064（2026-09-27 生产实测）：临时目录清理原本排在**本函数末尾**，而上方有一处
    # **故意抛出**的 AssertionError（M4-b loud-fail）。一旦它抛出，清理永远不执行
    # ⇒ 每跑一次全量测试漏一对沙箱。生产实测已积 **11 个 × 19MB = 209MB**，
    # 而 `/tmp` 是 **tmpfs（占的是内存）**，曾把 1.9G 的 tmpfs 吃到只剩 372M，
    # 导致测试日志写入直接 exit=120 / 0 字节（假"测试失败"）。
    # 修法：清理移入 `finally` —— **"故意大声失败"不得吞掉资源回收**。
    try:
        # M4-b 收口（#60 六）：先停假缝，再**断言**池内无真连接（是断言，不是只清掉
        # —— 不许拿"清空后变绿"当证明），然后清池防跨模块泄漏，最后撤 tripwire。
        _stop_fake_transports()
        _real_left = []
        for _name, _pool in _llm_pools():
            for _key, _conns in _pool.items():
                for _c in _conns:
                    if type(_c).__name__ in ("HTTPSConnection", "HTTPConnection"):
                        _real_left.append((_name, _key, type(_c).__name__))
        if _real_left:
            raise AssertionError(
                f"M4-b：llm 连接池在沙箱退出时仍含真实 http.client 连接（#60 六）："
                f"{_real_left}（module={_name} key={_key}）")
        for _name, _pool in _llm_pools():
            _pool.clear()
        dump_ark_pools("[owner-module-exit]")
        remove_tripwire()
        if _ORIG_HOME is None:
            os.environ.pop("TRADING_HOME", None)
        else:
            os.environ["TRADING_HOME"] = _ORIG_HOME
        if _ORIG_SIG is None:
            os.environ.pop("SIGNALS_DIR", None)
        else:
            os.environ["SIGNALS_DIR"] = _ORIG_SIG
        # 还原 config 派生状态（环境变量还原无法回滚 import 时冻结的路径）。
        for k, v in _CONFIG_SNAPSHOT.items():
            setattr(config, k, v)
        _invalidate_factor_cache()
    finally:
        if _TMP_HOME:
            shutil.rmtree(_TMP_HOME, ignore_errors=True)
        if _TMP_SIG:
            shutil.rmtree(_TMP_SIG, ignore_errors=True)

GOOD_NS = {"new_signal": {
    "name": "owner_gapplay",
    "code": ("def signal(closes, highs, lows, volumes, p):\n"
             "    g=float(p['gap_min']); out=[0]*len(closes)\n"
             "    for i in range(1,len(closes)):\n"
             "        gap=closes[i]/closes[i-1]-1.0\n"
             "        out[i]= 1 if gap>g else (-1 if gap<-g else 0)\n"
             "    return out"),
    "params": [{"name": "gap_min", "default": 0.01, "low": 0.002, "high": 0.05, "is_int": False}],
    "market_state": "跳空突破日", "invalidation": "窄幅连续市",
    "rationale": "用户指定：隔夜跳空延续性验证",
    "symbol": "BTCUSDT", "tf": "1h"}}


# ==============================================================================
# M3-d 模块级假传输三缝（2026-09-19，#60 三/六：缝从 bad_signal 单用例提升到
# 模块级 —— socket 间谍实测全量上下文中**menu 测试同样真外发**（上轮
# 172.67.167.23:443，attrib 轮 104.21.49.202:443，且 HTTPSConn_replaced=False
# 证明当时无缝在位）。menu 测试只桩了 llm.chat，strategy.run 内 worker 链路的
# llm/llm_backup/data 取数全部活口。三缝提升到模块级后两例全覆盖。）
# ==============================================================================
try:
    from _gate15_guard import install_tripwire, remove_tripwire, dump_ark_pools
except ImportError:  # 包式调用时 tests/ 不在 sys.path
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from _gate15_guard import install_tripwire, remove_tripwire, dump_ark_pools

import urllib.request as _urlreq  # noqa: E402
import http.client as _httpclient  # noqa: E402
import time as _time  # noqa: E402
from urllib.parse import urlparse, parse_qs  # noqa: E402

_FAKE_REQS_DATA = []    # 第一道缝：data._fetch_json 收到的 URL
_FAKE_REQS_HTTP = []    # 第二道缝：urllib urlopen 收到的 URL（llm_backup 备通道）
_ARK_CONN_HOSTS = []    # 第三道缝：_chat_ark 直连构造的 (host, port)
_FAKE_PATCHERS = []


def _llm_pools():
    """M4-b：扫出**所有** llm 模块身份的连接池（P-08 教训：同文件可能有两个
    模块对象，须全身份处理，只绑一个名字会漏）。"""
    pools = []
    for name in ("llm", "nodes.llm", "agent.llm"):
        mod = sys.modules.get(name)
        pool = getattr(mod, "_ark_idle_conns", None) if mod is not None else None
        if isinstance(pool, dict):
            pools.append((name, pool))
    return pools


def _fake_fetch_json(url, timeout=30):
    _FAKE_REQS_DATA.append(url)
    if "fapi/v1/klines" in url:
        q = parse_qs(urlparse(url).query)
        start_ms = int(q["startTime"][0])
        step_ms = {"5m": 300000, "15m": 900000, "1h": 3600000,
                   "4h": 14400000}.get(q["interval"][0], 3600000)
        now_ms = int(_time.time() * 1000)
        ts = list(range(start_ms, now_ms, step_ms))[-500:]
        return [[t, "1", "2", "0.5", "1.5", "10", 0, 0, 0, "5"] for t in ts]
    return {}


class _FakeURLOpenResp:
    def __init__(self, payload):
        self._b = json.dumps(payload).encode("utf-8")

    def read(self):
        return self._b

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _fake_urlopen(req, timeout=None):
    url = getattr(req, "full_url", str(req))
    _FAKE_REQS_HTTP.append(url)
    return _FakeURLOpenResp({"choices": [{"message": {"content": "[]"}}]})


class _FakeArkConn(_httpclient.HTTPSConnection):
    """第三道缝：connect() no-op（零真实 socket），getresponse 回放罐头。
    __init__ 必须 *a/**k 全收（2026-09-19 实测：py3.14 某调用点以 5 位置参数
    构造，窄签名会 TypeError 扰动管线行为）。"""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        _ARK_CONN_HOSTS.append((self.host, self.port))

    def connect(self):
        pass  # 不真正建连（M3-d：零真实 socket）

    def request(self, *a, **k):
        pass

    def getresponse(self):
        class _R:
            status = 200
            reason = "OK"

            def read(self):
                return json.dumps(
                    {"choices": [{"message": {"content": "[]"}}]}
                ).encode("utf-8")

        return _R()


def _start_fake_transports():
    _FAKE_PATCHERS[:] = [
        mock.patch("data._fetch_json", side_effect=_fake_fetch_json),
        mock.patch.object(_urlreq, "urlopen", _fake_urlopen),
        mock.patch.object(_httpclient, "HTTPSConnection", _FakeArkConn),
        mock.patch.object(_httpclient, "HTTPConnection", _FakeArkConn),
    ]
    for p in _FAKE_PATCHERS:
        p.start()


def _stop_fake_transports():
    for p in reversed(_FAKE_PATCHERS):
        p.stop()
    _FAKE_PATCHERS[:] = []

MENU_TASK = {"template": "liquidity_grab", "symbol": "BTCUSDT", "tf": "15m",
             "params": {"period": 20, "mult": 1.5}, "rationale": "用户指定参数任务"}


class TestOwnerChannel(unittest.TestCase):
    def setUp(self):
        config.ensure_dirs()

    def test_user_tasks_menu_and_new_signal(self):
        tasks_file = config.D_STRATEGIES / "user_tasks.json"
        with open(tasks_file, "w", encoding="utf-8") as f:
            json.dump([MENU_TASK, GOOD_NS], f, ensure_ascii=False)
        state = {"cycle": 1, "generation": 1, "niche_dormancy": {},
                 "structure_reject": {}}
        with mock.patch("llm.chat", return_value="[]"):
            out = strategy.run(state, "测试上下文")
        with open(config.D_STRATEGIES / "c001.json", encoding="utf-8") as f:
            specs = json.load(f)
        all_specs = [(s["template"], s["symbol"]) for s in specs]
        # D-003 硬边界（Phase2 重构后）：strategy.run() 只允许发射多因子族。
        # D-091 起为三族（factor_combo / factor_rank / factor_consensus），
        # 判据是族集合而非族名——单因子模板仍在 _normalize 入口被拒（返回 None）。
        # 旧断言 (liquidity_grab, BTCUSDT) 随单因子发射通道一起根除——
        # liquidity_grab 早已被 template_breaker 熔断（33 次终审拒绝）。
        self.assertTrue(
            all(s["template"] in factor_combo.MULTIFACTOR_TEMPLATES for s in specs),
            f"非多因子族 spec 出线: {all_specs}")
        # 新信号置顶意图保留：owner_gapplay_* 必须以组合主因子身份出现在头部 spec
        def _factor_names(sp):
            return [f.get("name", "") for f in ((sp.get("params") or {}).get("factors") or [])]
        self.assertTrue(
            any(any(n.startswith("owner_gapplay") for n in _factor_names(s)) for s in specs[:4]),
            f"新信号未置顶为组合主因子: {[_factor_names(s) for s in specs[:4]]}")
        # digest 含新信号计数
        self.assertIn("新信号1个", out["digest"])
        # 沙箱三道门留痕：因果一致率 1.0
        import signal_sandbox
        reg = signal_sandbox.load_registry()
        self.assertEqual(reg["owner_gapplay_v1"]["gate"]["causality_match"], 1.0)
        self.assertEqual(reg["owner_gapplay_v1"]["rationale"], "用户指定：隔夜跳空延续性验证")

    def test_user_tasks_bad_signal_rejected_to_lessons(self):
        bad = {"new_signal": {"name": "owner_leaky",
                              "code": "def signal(closes,highs,lows,volumes,p):\n"
                                      "    avg=sum(closes)/len(closes)\n"
                                      "    return [1 if c>avg else 0 for c in closes]",
                              "params": [{"name": "x", "default": 1, "low": 1, "high": 2}],
                              "symbol": "BTCUSDT", "tf": "1h"}}
        tasks_file = config.D_STRATEGIES / "user_tasks.json"
        with open(tasks_file, "w", encoding="utf-8") as f:
            json.dump([bad], f, ensure_ascii=False)
        state = {"cycle": 2, "generation": 1, "niche_dormancy": {}, "structure_reject": {}}
        # M3-d（2026-09-19，#57 二.3）：socket 间谍实测本例在套件期打真实外网
        # （172.67.167.23:443 / 104.21.49.202:443）。三道假传输缝已提升到
        # **模块级**（#60 六：menu 测试同样活口），此处只需 llm.chat 桩；
        # 请求形状断言读模块级收集列表（_FAKE_REQS_DATA/_FAKE_REQS_HTTP/
        # _ARK_CONN_HOSTS），"用到即验"口径不变。
        with mock.patch("llm.chat", return_value="[]"):
            out = strategy.run(state, "测试上下文")
        self.assertIn("拒1", out["digest"])
        # M3-d 请求形状断言（用到即验）：管线是否取数取决于套件上下文
        # （沙箱空缓存 + 注册表空 ⇒ 本例单跑可零取数），但**任何**被触发的
        # 假传输都必须形状正确 —— 三缝（data/urllib/http.client）全覆盖，
        # 零真实 socket 由缝本身 + tripwire + test_zz 账 C 硬闸兜底。
        if _FAKE_REQS_DATA:
            self.assertTrue(
                all(u.startswith("https://fapi.binance.com/fapi/v1/") for u in _FAKE_REQS_DATA),
                f"取数请求形状异常: {_FAKE_REQS_DATA[:3]}")
        if _FAKE_REQS_HTTP:
            self.assertTrue(
                all(u.startswith("http") for u in _FAKE_REQS_HTTP),
                f"备通道请求形状异常: {_FAKE_REQS_HTTP[:3]}")
        if _ARK_CONN_HOSTS:
            ark_host = urlparse(getattr(config, "ARK_URL", "")).hostname
            self.assertTrue(
                all(h == ark_host for h, _ in _ARK_CONN_HOSTS),
                f"ARK 直连目标形状异常: {_ARK_CONN_HOSTS[:3]}")
        with open(config.D_EVOLUTION / "lessons.json", encoding="utf-8") as f:
            lessons = json.load(f)
        self.assertTrue(any("用户指定" in l.get("text", "") and "因果" in l.get("text", "")
                            for l in lessons))


if __name__ == "__main__":
    unittest.main()
