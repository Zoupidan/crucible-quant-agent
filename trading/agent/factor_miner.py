"""D-154 factor_miner：补上「知识 → 可回测因子」一环（设计稿 docs/DESIGN_factor_mining_D154.md）。

两条通道，共用同一套校验与账本：
  ① LLM 通道（mine_llm）：从知识库挑「池中没有」的候选 → LLM 生成单文件因子 →
     AST 静态快拒 → signal_sandbox.register 全套门（静态前视/运行时护栏/双算因果/
     真实数据因果/性能预算）→ 数值合理性 → 入池。每日独立名额 MINER_DAILY_N（默认 3，
     尝试即计费），账本 evolution/miner_day.json，**不读不写 D-060 日闸**。
  ② 开源库批量吸收（absorb_oss）：WorldQuant Alpha101 / Qlib Alpha158 / 加密结构因子，
     按公式确定性生成代码（不经 LLM），同样走全套门；不占 LLM 名额；按名字 + 指纹幂等。

开关（不改禁区 config.py，直接读 env）：
  FACTOR_MINER_MODE = off | shadow | on（默认 shadow）
    off    —— graph 接线点直接返回，本模块不被导入；
    shadow —— 全部校验，但 register 指向 signals_custom/_shadow/（独立 registry），主池不变；
    on     —— 通过即正式入池（gate 记录在 factor_miner_ledger.json，registry 由 register 写）。
  MINER_DAILY_N（3）、FACTOR_MINER_MODEL（缺省 config.ARK_MODEL_MINER）、
  FACTOR_MINER_EFFORT（high）、MINER_RECENT_DAYS（7）。

缺数据的候选（OI/清算/盘口/基差等，aux 未实装）不生成代码，记 evolution/data_gaps.json。
任何异常 fail-closed（不入池）+ log.warning，绝不拖垮主循环。纯标准库。
"""
import ast
import hashlib
import json
import logging
import os
import re
import time

import config

log = logging.getLogger("factor_miner")

MODES = ("off", "shadow", "on")
AUX_WHITELIST = frozenset(("funding", "utc_hour", "btc_ret"))   # 真源：signal_sandbox._synthetic_aux
SAFE_IMPORTS = frozenset(("math",))
SHADOW_SUBDIR = "_shadow"
LEDGER_MAX = 3000
# 卡片里出现即判缺数据（白名单外字段；禁止用代理量偷换）
_GAP_PATTERNS = (
    ("open_interest", r"open[_ ]?interest|\boi\b|持仓量|未平仓"),
    ("liquidation", r"liquidat|清算|爆仓"),
    ("orderbook_depth", r"order ?book|depth|盘口|挂单|买一|卖一|bid[_ ]?ask"),
    ("basis", r"\bbasis\b|基差|现货溢价|spot[_ ]premium"),
    ("long_short_ratio", r"long[_ /]?short|多空比"),
    ("onchain", r"on[- ]?chain|链上|exchange[_ ]?flow"),
    ("options", r"option|期权|implied vol|隐含波动"),
)


# ---------------------------------------------------------------- 配置 / 路径

def mode():
    m = str(os.environ.get("FACTOR_MINER_MODE", "shadow") or "shadow").strip().lower()
    if m not in MODES:
        log.warning("FACTOR_MINER_MODE=%r 非法 ⇒ 按 shadow 处理（fail-closed：不入池）", m)
        return "shadow"
    return m


def oss_mode():
    """D-154c：开源确定性吸收独立开关 FACTOR_MINER_OSS_MODE（默认 on）。

    公式确定、不经 LLM、且走 signal_sandbox.register 全套前视/因果门，故默认正式入池；
    LLM 通道仍由 FACTOR_MINER_MODE（默认 shadow）控制。两者都可设 off 回退。
    """
    m = str(os.environ.get("FACTOR_MINER_OSS_MODE", "on") or "on").strip().lower()
    if m not in MODES:
        log.warning("FACTOR_MINER_OSS_MODE=%r 非法 ⇒ 按 shadow 处理（fail-closed：不入池）", m)
        return "shadow"
    return m


def any_enabled():
    return mode() != "off" or oss_mode() != "off"


def daily_n():
    try:
        return max(0, int(os.environ.get("MINER_DAILY_N", "3")))
    except ValueError:
        return 3


def llm_model():
    return os.environ.get("FACTOR_MINER_MODEL") or getattr(config, "ARK_MODEL_MINER", None) \
        or getattr(config, "ARK_MODEL_WORKER", None)


def llm_effort():
    e = str(os.environ.get("FACTOR_MINER_EFFORT", "high")).strip().lower()
    allowed = getattr(config, "ROLE_REASONING_EFFORT_ALLOWED", ("low", "medium", "high", "xhigh", "max"))
    return e if e in allowed else "high"


EVO_DIR = None        # 测试可覆盖
KNOWLEDGE_DIR = None  # 测试可覆盖


def _evo():
    d = str(EVO_DIR or config.D_EVOLUTION)
    os.makedirs(d, exist_ok=True)
    return d


def _know():
    return str(KNOWLEDGE_DIR or config.D_KNOWLEDGE)


def _p(name):
    return os.path.join(_evo(), name)


def _today():
    return time.strftime("%Y-%m-%d")


def _read(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _write(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


# ---------------------------------------------------------------- 账本

def _day():
    d = _read(_p("miner_day.json"), {})
    if not isinstance(d, dict) or d.get("date") != _today():
        d = {"date": _today(), "calls": 0, "oss_on": None, "llm_ran": False, "lv6_digest": False}
    return d


def _save_day(d):
    _write(_p("miner_day.json"), d)


def quota_left():
    return max(0, daily_n() - int(_day().get("calls") or 0))


def _consume_quota():
    d = _day()
    if int(d.get("calls") or 0) >= daily_n():
        return False
    d["calls"] = int(d.get("calls") or 0) + 1
    _save_day(d)
    return True


def _ledger():
    led = _read(_p("factor_miner_ledger.json"), [])
    return led if isinstance(led, list) else []


def _append_ledger(rec):
    led = _ledger()
    rec = dict(rec)
    rec.setdefault("at", time.strftime("%Y-%m-%dT%H:%M:%S"))
    rec.setdefault("ts", time.time())
    led.append(rec)
    _write(_p("factor_miner_ledger.json"), led[-LEDGER_MAX:])
    return rec


def record_gap(fields, card, source):
    path = _p("data_gaps.json")
    gaps = _read(path, {})
    if not isinstance(gaps, dict):
        gaps = {}
    for f in fields:
        g = gaps.get(f) or {"field": f, "cards": [], "first_seen": _today(), "count": 0}
        if card not in g["cards"]:
            g["cards"] = (g["cards"] + [card])[-50:]
            g["count"] = int(g.get("count") or 0) + 1
        g["last_seen"] = _today()
        g.setdefault("sources", [])
        if source not in g["sources"]:
            g["sources"].append(source)
        gaps[f] = g
    _write(path, gaps)


def recent_factors(days=None):
    """最近 N 天 **on 模式正式入池** 的新因子名（registry key）。

    D-154c：开源吸收（channel=oss）按 FACTOR_MINER_OSS_MODE、LLM 通道按 FACTOR_MINER_MODE
    分别判定；对应通道非 on ⇒ 该通道产物不返回。
    """
    llm_on, oss_on = mode() == "on", oss_mode() == "on"
    if not (llm_on or oss_on):
        return []
    try:
        days = float(days if days is not None else os.environ.get("MINER_RECENT_DAYS", "7"))
    except ValueError:
        days = 7.0
    cut = time.time() - days * 86400
    out = []
    for r in _ledger():
        ch_on = oss_on if r.get("channel") == "oss" else llm_on
        if ch_on and r.get("outcome") == "registered" and r.get("mode") == "on" \
                and float(r.get("ts") or 0) >= cut and r.get("key") and r["key"] not in out:
            out.append(r["key"])
    return out


# ---------------------------------------------------------------- 静态检查

_BANNED_CALLS = frozenset(("open", "exec", "eval", "compile", "__import__", "getattr", "setattr",
                           "delattr", "globals", "locals", "vars", "input", "breakpoint", "help"))
_PATH_RE = re.compile(r"(https?:|ftp:|file:|[/\\]|\.py\b|\.json\b|\.env\b|\.pem\b)", re.I)
_FORBIDDEN_TOKENS = tuple(os.path.basename(str(f)).lower() for f in getattr(config, "FORBIDDEN_FILES", []))


def static_check(code, name=None):
    """register 之前的快拒。返回 (ok, reason)。"""
    if not isinstance(code, str) or not code.strip():
        return False, "空代码"
    if len(code) > 20000:
        return False, "代码过长"
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return False, "语法错误 %s" % e
    has_signal = False
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            if any(a.name.split(".")[0] not in SAFE_IMPORTS for a in node.names):
                return False, "禁止 import %s" % ",".join(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            return False, "禁止 from-import %s" % (node.module or "")
        elif isinstance(node, ast.Name) and node.id in _BANNED_CALLS:
            return False, "禁止使用 %s" % node.id
        elif isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            return False, "禁止 dunder 属性 .%s" % node.attr
        elif isinstance(node, ast.Name) and node.id.startswith("__"):
            return False, "禁止 dunder 名 %s" % node.id
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            v = node.value
            if _PATH_RE.search(v):
                return False, "字符串含路径/URL 模式 %r" % v[:40]
            if any(t and t in v.lower() for t in _FORBIDDEN_TOKENS):
                return False, "字符串引用禁区文件 %r" % v[:40]
        elif isinstance(node, (ast.Global, ast.Nonlocal, ast.Lambda, ast.AsyncFunctionDef,
                               ast.ClassDef, ast.With, ast.Try)) and isinstance(node, (ast.Global, ast.Nonlocal, ast.ClassDef, ast.With)):
            return False, "禁止 %s" % type(node).__name__
        if isinstance(node, ast.FunctionDef) and node.name == "signal":
            has_signal = True
        # aux 键白名单：aux.get("x") / aux["x"]
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                and isinstance(node.func.value, ast.Name) and node.func.value.id == "aux" \
                and node.func.attr == "get" and node.args:
            a0 = node.args[0]
            if not (isinstance(a0, ast.Constant) and a0.value in AUX_WHITELIST):
                return False, "aux 键不在白名单 %r" % getattr(a0, "value", "?")
        if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name) and node.value.id == "aux":
            s = node.slice
            if not (isinstance(s, ast.Constant) and s.value in AUX_WHITELIST):
                return False, "aux 键不在白名单 %r" % getattr(s, "value", "?")
    if not has_signal:
        return False, "缺少 def signal"
    if name is not None:
        import signal_sandbox as sb
        if not sb.NAME_RE.match(name):
            return False, "名字非法 %r" % name
    return True, ""


# ---------------------------------------------------------------- 校验 + 入池

def _fp(text):
    norm = re.sub(r"\s+", " ", str(text or "")).strip().lower()
    return hashlib.sha1(norm.encode("utf-8")).hexdigest()[:16]


def _registry_bases(reg):
    return {re.sub(r"_v\d+$", "", k) for k in reg}


def _sanity(fn, sb):
    """数值合理性（合成 + 真实收盘价样本）。返回 (ok, reason, sig)。"""
    # 合成 OHLCV（独立 high/low/volume）：真实样本只有 close，用比例 high/low 会让
    # 振幅类因子退化成常数并制造假 ρ=1 重复（实测 a101_054/a101_101/q158_klen）。
    # 真实数据因果复核由 register 内部 default_real_sample() 负责，此处不重复。
    return sb._synthetic(3000, seed=99)


def _check_output(sig):
    n = len(sig) or 1
    nz = [x for x in sig if x]
    share = len(nz) / n
    if not nz:
        return False, "数值合理性：恒为 0"
    if share < 0.01 or share > 0.60:
        return False, "数值合理性：非零占比 %.1f%% 不在 [1%%,60%%]" % (share * 100)
    longs = sum(1 for x in nz if x > 0) / len(nz)
    if longs > 0.95 or longs < 0.05:
        return False, "数值合理性：多空单边 %.0f%%" % (longs * 100)
    return True, ""


def _corr(a, b):
    n = min(len(a), len(b))
    if n < 10:
        return 0.0
    ma = sum(a[:n]) / n
    mb = sum(b[:n]) / n
    sa = sum((x - ma) ** 2 for x in a[:n])
    sbb = sum((x - mb) ** 2 for x in b[:n])
    if sa <= 0 or sbb <= 0:
        return 0.0
    return sum((a[i] - ma) * (b[i] - mb) for i in range(n)) / (sa * sbb) ** 0.5


def validate_and_register(name, code, param_schema, meta, peers=None, run_mode=None):
    """全套校验；on 模式入主池，shadow 模式入 _shadow。返回 dict(outcome, reason, key, stage)。

    peers: {name: sig} 本批已通过者（用于 |ρ|>0.9 去重），会被就地追加。
    run_mode: D-154c 显式模式（开源通道传 oss_mode()）；缺省用 LLM 通道 mode()。
    """
    import signal_sandbox as sb
    m = run_mode if run_mode in MODES else mode()
    if m == "off":
        return {"outcome": "skipped", "stage": "mode", "reason": "mode=off"}
    ok, why = static_check(code, name)
    if not ok:
        return {"outcome": "rejected", "stage": "static", "reason": why}
    try:
        fn = sb.compile_signal(code)
    except ValueError as e:
        return {"outcome": "rejected", "stage": _stage_of(str(e)), "reason": str(e)[:200]}
    defaults = {p["name"]: p.get("default", p.get("low")) for p in (param_schema or []) if isinstance(p, dict) and p.get("name")}
    try:
        data = _sanity(fn, sb)
        aux = sb._synthetic_aux(len(data[0]), seed=5) if sb._accepts_aux(fn) else None
        sig = sb._call(fn, data[0], data[1], data[2], data[3], dict(defaults), data[4], data[5], aux=aux)
        okv, whyv = sb.validate_output(sig, len(data[0]))
        if not okv:
            return {"outcome": "rejected", "stage": "contract", "reason": whyv}
    except Exception as e:  # noqa: BLE001
        return {"outcome": "rejected", "stage": "runtime", "reason": "%s: %s" % (type(e).__name__, str(e)[:120])}
    oks, whys = _check_output(sig)
    if not oks:
        return {"outcome": "rejected", "stage": "sanity", "reason": whys}
    for pn, ps in (peers or {}).items():
        rho = _corr([float(x) for x in sig], [float(x) for x in ps])
        if abs(rho) > 0.9:
            return {"outcome": "rejected", "stage": "duplicate", "reason": "与 %s |ρ|=%.2f>0.9" % (pn, abs(rho))}

    meta = dict(meta or {})
    meta.setdefault("rationale", "")
    base_dir = sb.signals_dir()
    prev_env = os.environ.get("SIGNALS_DIR")
    try:
        if m == "shadow":
            os.environ["SIGNALS_DIR"] = os.path.join(base_dir, SHADOW_SUBDIR)
        entry, key_or_err = sb.register(name, code, param_schema, meta=meta)
    except Exception as e:  # noqa: BLE001
        entry, key_or_err = None, "register 异常 %s: %s" % (type(e).__name__, str(e)[:120])
    finally:
        if prev_env is None:
            os.environ.pop("SIGNALS_DIR", None)
        else:
            os.environ["SIGNALS_DIR"] = prev_env
    if entry is None:
        return {"outcome": "rejected", "stage": _stage_of(key_or_err), "reason": str(key_or_err)[:200]}
    if peers is not None:
        peers[name] = sig
    return {"outcome": "registered" if m == "on" else "shadow_pass", "stage": "ok",
            "reason": "", "key": key_or_err}


def _stage_of(msg):
    s = str(msg or "")
    if "前视" in s or "未来" in s:
        return "lookahead"
    if "因果" in s:
        return "causality"
    if "性能" in s:
        return "perf"
    if "import" in s or "禁止" in s:
        return "static"
    return "other"


# ---------------------------------------------------------------- 开源因子库（确定性）

_HELPERS = '''
def _m(a, i, d):
    s = 0.0
    for k in range(d):
        s += a[i - k]
    return s / d


def _sm(a, i, d):
    s = 0.0
    for k in range(d):
        s += a[i - k]
    return s


def _sd(a, i, d):
    mu = _m(a, i, d)
    s = 0.0
    for k in range(d):
        x = a[i - k] - mu
        s += x * x
    return (s / d) ** 0.5


def _mx(a, i, d):
    v = a[i]
    for k in range(1, d):
        if a[i - k] > v:
            v = a[i - k]
    return v


def _mn(a, i, d):
    v = a[i]
    for k in range(1, d):
        if a[i - k] < v:
            v = a[i - k]
    return v


def _am(a, i, d):
    v = a[i]
    pos = 0
    for k in range(1, d):
        if a[i - k] > v:
            v = a[i - k]
            pos = k
    return float(d - 1 - pos)


def _rk(a, i, d):
    x = a[i]
    c = 0
    for k in range(1, d):
        if a[i - k] < x:
            c += 1
    return c / (d - 1.0)


def _cor(a, b, i, d):
    ma = _m(a, i, d)
    mb = _m(b, i, d)
    sab = 0.0
    saa = 0.0
    sbb = 0.0
    for k in range(d):
        x = a[i - k] - ma
        y = b[i - k] - mb
        sab += x * y
        saa += x * x
        sbb += y * y
    if saa <= 0 or sbb <= 0:
        return 0.0
    return sab / (saa * sbb) ** 0.5
'''


def _build_code(pre, expr, aux=False, warm=120):
    sig = "def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p%s):" % (", aux=None" if aux else "")
    lines = [_HELPERS.strip("\n"), "", "", sig,
             "    n = len(closes)",
             "    C = closes",
             "    H = highs",
             "    L = lows",
             "    V = volumes",
             "    TD = taker_delta",
             "    CV = cvd_norm",
             "    W = %d" % warm,
             "    lb = int(p.get('lookback', 48))",
             "    thr = float(p.get('threshold', 1.0))",
             "    out = [0] * n",
             "    if n <= W + lb:",
             "        return out",
             "    O = [0.0] * n",
             "    R = [0.0] * n",
             "    O[0] = C[0]",
             "    for i in range(1, n):",
             "        O[i] = C[i - 1]",
             "        R[i] = (C[i] / C[i - 1] - 1.0) if C[i - 1] else 0.0"]
    if aux:
        lines += ["    ax = aux if aux else {}",
                  "    FU = ax.get('funding') or [0.0] * n",
                  "    UH = ax.get('utc_hour') or [0.0] * n",
                  "    BR = ax.get('btc_ret') or [0.0] * n"]
    for var, ex in pre:
        lines += ["    %s = [0.0] * n" % var,
                  "    for i in range(W, n):",
                  "        %s[i] = %s" % (var, ex)]
    lines += ["    al = [0.0] * n",
              "    for i in range(W, n):",
              "        al[i] = float(%s)" % expr,
              "    s1 = 0.0",
              "    s2 = 0.0",
              "    for i in range(W, n):",
              "        x = al[i]",
              "        s1 += x",
              "        s2 += x * x",
              "        if i - lb >= W:",
              "            y = al[i - lb]",
              "            s1 -= y",
              "            s2 -= y * y",
              "        if i >= W + lb:",
              "            mu = s1 / lb",
              "            var = s2 / lb - mu * mu",
              "            if var > 1e-18:",
              "                z = (x - mu) / var ** 0.5",
              "                if z > thr:",
              "                    out[i] = 1",
              "                elif z < -thr:",
              "                    out[i] = -1",
              "    return out", ""]
    # 注：aux 版本的 `ax.get(...)` 不是 aux.get 字面量，故静态白名单另在 _OSS 中只用三个键。
    return "\n".join(lines)


_PARAMS = [{"name": "lookback", "default": 48, "low": 12, "high": 200, "is_int": True},
           {"name": "threshold", "default": 1.0, "low": 0.3, "high": 2.5, "is_int": False}]

_RV = ("rv", "_rk(V, i, 10)")
_RH = ("rh", "_rk(H, i, 10)")
_VA = ("va", "V[i] / (_m(V, i, 20) + 1e-12)")
_DC = ("dc", "C[i] - C[i - 1]")

# (library, id, pre, expr, aux, rationale, data_needed)
OSS_LIBRARY = [
    ("alpha101", "a101_002", [("lv", "math.log(V[i] + 1.0)"), ("d2", "lv[i] - lv[i - 2]"),
                              ("co", "(C[i] - O[i]) / (O[i] + 1e-12)"), ("r1", "_rk(d2, i, 6)"), ("r2", "_rk(co, i, 6)")],
     "-_cor(r1, r2, i, 6)", False, "Alpha#2 量变排名与日内收益排名负相关", []),
    ("alpha101", "a101_007", [("ad7", "abs(C[i] - C[i - 7])")],
     "(-_rk(ad7, i, 60) * (1 if C[i] > C[i - 7] else -1)) if _m(V, i, 20) < V[i] else 0.0", False,
     "Alpha#7 放量时 7 期涨跌幅时序排名反转", []),
    ("alpha101", "a101_008", [("s5", "_sm(O, i, 5) * _sm(R, i, 5)"), ("x8", "s5[i] - s5[i - 10]")],
     "-_rk(x8, i, 10)", False, "Alpha#8 开盘和×收益和 10 期变动反转", []),
    ("alpha101", "a101_010", [_DC],
     "dc[i] if _mn(dc, i, 4) > 0 else (dc[i] if _mx(dc, i, 4) < 0 else -dc[i])", False,
     "Alpha#10 连续同向延续否则反转", []),
    ("alpha101", "a101_013", [("rc", "_rk(C, i, 10)"), _RV], "-_cor(rc, rv, i, 5)", False,
     "Alpha#13 价量排名协方差反转", []),
    ("alpha101", "a101_015", [_RH, _RV, ("cc", "_cor(rh, rv, i, 3)")], "-_sm(cc, i, 3)", False,
     "Alpha#15 高点与量排名相关性累计反转", []),
    ("alpha101", "a101_016", [_RH, _RV], "-_cor(rh, rv, i, 5)", False, "Alpha#16 高点量排名协方差反转", []),
    ("alpha101", "a101_017", [("dd", "(C[i] - C[i - 1]) - (C[i - 1] - C[i - 2])"), _VA],
     "-_rk(C, i, 10) * _rk(dd, i, 10) * _rk(va, i, 5)", False, "Alpha#17 价位×加速度×相对量", []),
    ("alpha101", "a101_018", [("ad", "abs(C[i] - O[i])"), ("co2", "C[i] - O[i]")],
     "-(_sd(ad, i, 5) + co2[i]) / (C[i] + 1e-12) - _cor(C, O, i, 10)", False, "Alpha#18 实体波动反转", []),
    ("alpha101", "a101_019", [("cr", "_sm(R, i, 50)")],
     "-(1 if C[i] > C[i - 7] else -1) * (1 + _rk(cr, i, 20))", False, "Alpha#19 7 期方向反转×长期收益排名", []),
    ("alpha101", "a101_022", [("hv", "_cor(H, V, i, 5)"), ("sc", "_sd(C, i, 20)")],
     "-(hv[i] - hv[i - 5]) * _rk(sc, i, 20)", False, "Alpha#22 高量相关变动×波动排名", []),
    ("alpha101", "a101_023", [], "(-(H[i] - H[i - 2]) / (C[i] + 1e-12)) if _m(H, i, 20) < H[i] else 0.0", False,
     "Alpha#23 新高区域的高点变动反转", []),
    ("alpha101", "a101_024", [("mc", "_m(C, i, 50)")],
     "(-(C[i] - _mn(C, i, 50)) if (mc[i] - mc[i - 50]) / (C[i - 50] + 1e-12) <= 0.05 else -(C[i] - C[i - 3])) / (C[i] + 1e-12)",
     False, "Alpha#24 长均线平缓时偏离低点反转", []),
    ("alpha101", "a101_034", [("q", "_sd(R, i, 2) / (_sd(R, i, 5) + 1e-12)"), _DC],
     "(1 - _rk(q, i, 10)) + (1 - _rk(dc, i, 10))", False, "Alpha#34 短/中波动比与日变动排名", []),
    ("alpha101", "a101_040", [("sh", "_sd(H, i, 10)")], "-_rk(sh, i, 10) * _cor(H, V, i, 10)", False,
     "Alpha#40 高点波动×高量相关反转", []),
    ("alpha101", "a101_043", [_VA, ("nd", "-(C[i] - C[i - 7])")], "_rk(va, i, 20) * _rk(nd, i, 8)", False,
     "Alpha#43 相对量排名×7 期跌幅排名", []),
    ("alpha101", "a101_044", [_RV], "-_cor(H, rv, i, 5)", False, "Alpha#44 高点与量排名负相关", []),
    ("alpha101", "a101_046", [("x46", "((C[i - 20] - C[i - 10]) - (C[i - 10] - C[i])) / (10.0 * C[i] + 1e-12)")],
     "-1.0 if x46[i] > 0.0025 else (1.0 if x46[i] < 0 else -(C[i] - C[i - 1]) / (C[i] + 1e-12))", False,
     "Alpha#46 斜率差分段反转", []),
    ("alpha101", "a101_054", [], "-((L[i] - C[i]) * (O[i] / C[i]) ** 5) / ((L[i] - H[i]) - 1e-12)", False,
     "Alpha#54 低点-收盘相对位置×开收比", []),
    ("alpha101", "a101_055", [("st", "(C[i] - _mn(L, i, 12)) / (_mx(H, i, 12) - _mn(L, i, 12) + 1e-12)"),
                              ("rs", "_rk(st, i, 10)"), _RV], "-_cor(rs, rv, i, 6)", False,
     "Alpha#55 随机指标位置与量排名负相关", []),
    ("alpha101", "a101_060", [("cv", "((C[i] - L[i]) - (H[i] - C[i])) / (H[i] - L[i] + 1e-12) * V[i]")],
     "-(2 * _rk(cv, i, 10) - _am(C, i, 10) / 9.0)", False, "Alpha#60 CLV×量排名与价格高点位置", []),
    ("alpha101", "a101_101", [], "(C[i] - O[i]) / ((H[i] - L[i]) + 1e-12)", False, "Alpha#101 实体/振幅", []),
    # Qlib Alpha158（时序版；Alpha360 为 60 期原始价量拼接特征，不是信号，见交付待办）
    ("alpha158", "q158_klen", [], "(H[i] - L[i]) / (O[i] + 1e-12)", False, "Qlib KLEN 振幅", []),
    ("alpha158", "q158_ksft", [], "(2 * C[i] - H[i] - L[i]) / (O[i] + 1e-12)", False, "Qlib KSFT 收盘偏移", []),
    ("alpha158", "q158_roc10", [], "C[i - 10] / (C[i] + 1e-12)", False, "Qlib ROC10", []),
    ("alpha158", "q158_std20", [], "_sd(C, i, 20) / (C[i] + 1e-12)", False, "Qlib STD20", []),
    ("alpha158", "q158_rsv10", [], "(C[i] - _mn(L, i, 10)) / (_mx(H, i, 10) - _mn(L, i, 10) + 1e-12)", False,
     "Qlib RSV10", []),
    ("alpha158", "q158_corr10", [("lv", "math.log(V[i] + 1.0)")], "_cor(C, lv, i, 10)", False, "Qlib CORR10 价与对数量相关", []),
    ("alpha158", "q158_cntp20", [], "_sm([1.0 if R[i - k] > 0 else 0.0 for k in range(20)], 19, 20) / 20.0", False,
     "Qlib CNTP20 上涨占比", []),
    ("alpha158", "q158_vstd20", [], "_sd(V, i, 20) / (V[i] + 1e-12)", False, "Qlib VSTD20 量波动", []),
    ("alpha158", "q158_wvma10", [("aw", "abs(R[i]) * V[i]")], "_sd(aw, i, 10) / (_m(aw, i, 10) + 1e-12)", False,
     "Qlib WVMA10 量加权波动离散度", []),
    # 加密结构因子
    ("crypto", "cs_funding_z", [], "-(FU[i] - _m(FU, i, 24)) / (_sd(FU, i, 24) + 1e-9)", True,
     "资金费率拥挤反转（z 分数，空头拥挤做多）", []),
    ("crypto", "cs_funding_chg", [], "-(FU[i] - FU[i - 8])", True, "资金费率 8 期变动反转", []),
    ("crypto", "cs_session_asia", [], "(C[i] - C[i - 4]) / (C[i] + 1e-12) if UH[i] < 8 else 0.0", True,
     "亚洲时段（UTC0-8）4 期动量", []),
    ("crypto", "cs_btc_leadlag", [], "_sm(BR, i - 1, 3) - (C[i - 1] / (C[i - 4] + 1e-12) - 1.0)", True,
     "BTC 滞后 1 期 3 期累计收益 - 自身同窗收益（跨币 lead-lag 价差）", []),
    ("crypto", "cs_taker_imb", [], "_sm(TD, i, 12) / (_sm(V, i, 12) + 1e-12)", False, "主动买卖失衡 12 期", []),
    ("crypto", "cs_cvd_div", [("pr", "_rk(C, i, 48)"), ("cr", "_rk(CV, i, 48)")], "cr[i] - pr[i]", False,
     "CVD 与价格排名背离", []),
    ("crypto", "cs_oi_price_div", None, None, True, "OI 与价格背离", ["open_interest"]),
    ("crypto", "cs_liq_cascade", None, None, True, "清算瀑布反转", ["liquidation"]),
    ("crypto", "cs_basis_mr", None, None, True, "期现基差均值回归", ["basis"]),
    ("crypto", "cs_book_imb", None, None, False, "盘口挂单失衡", ["orderbook_depth"]),
]

# 已在池中（registry 的 alpha101_XXX_v*）的 Alpha101 编号：吸收时跳过，避免重复
def _existing_alpha_ids(reg):
    out = set()
    for k in reg:
        mm = re.match(r"alpha101_(\d{3})_v\d+$", k)
        if mm:
            out.add(mm.group(1))
    return out


def absorb_oss(force=False):
    """开源因子库批量吸收（确定性，不经 LLM）。幂等：同 mode 下同 id+指纹只处理一次。

    返回 {"by_lib": {lib: {tried, passed, failed: {stage: n}}}, "registered": [...], ...}。
    """
    m = oss_mode()   # D-154c：开源通道独立开关（默认 on）
    rep = {"mode": m, "by_lib": {}, "registered": [], "shadow_pass": [], "skipped": 0}
    if m == "off":
        return rep
    import signal_sandbox as sb
    reg = sb.load_registry()
    bases = _registry_bases(reg)
    have_alpha = _existing_alpha_ids(reg)
    done = {(r.get("fid"), r.get("mode")) for r in _ledger()
            if r.get("channel") == "oss" and r.get("outcome") in ("registered", "shadow_pass", "rejected", "data_gap")}
    peers = {}
    for lib, fid, pre, expr, aux, why, need in OSS_LIBRARY:
        b = rep["by_lib"].setdefault(lib, {"tried": 0, "passed": 0, "failed": {}, "skipped_existing": 0})
        if lib == "alpha101" and fid.split("_")[1] in have_alpha:
            b["skipped_existing"] += 1
            continue
        if fid in bases:
            b["skipped_existing"] += 1
            continue
        code = _build_code(pre or [], expr or "0.0", aux=aux) if expr else None
        fpr = _fp(code or (fid + "|" + ",".join(need)))
        if not force and ((fpr, m) in done or (fid, m) in {(k[0], k[1]) for k in done}):
            rep["skipped"] += 1
            continue
        b["tried"] += 1
        if need:
            record_gap(need, fid, "oss:" + lib)
            b["failed"]["data_gap"] = b["failed"].get("data_gap", 0) + 1
            _append_ledger({"channel": "oss", "lib": lib, "fid": fpr, "name": fid, "mode": m,
                            "outcome": "data_gap", "stage": "data_gap", "reason": ",".join(need)})
            continue
        res = validate_and_register(fid, code, _PARAMS,
                                    {"gate": "factor_miner", "rationale": "[%s] %s" % (lib, why),
                                     "market_state": "oss:" + lib, "invalidation": "IC 衰减/换手异常"},
                                    peers=peers, run_mode=m)
        _append_ledger({"channel": "oss", "lib": lib, "fid": fpr, "name": fid, "mode": m,
                        "outcome": res["outcome"], "stage": res.get("stage"),
                        "reason": res.get("reason", ""), "key": res.get("key")})
        if res["outcome"] in ("registered", "shadow_pass"):
            b["passed"] += 1
            rep[res["outcome"]].append(res.get("key"))
        else:
            st = res.get("stage") or "other"
            b["failed"][st] = b["failed"].get(st, 0) + 1
    _write(_p("factor_miner_oss_report.json"), rep)
    return rep


# ---------------------------------------------------------------- 知识库候选 + LLM 通道

def _card_text(c):
    return " ".join(str(c.get(k) or "") for k in ("name", "idea", "formula", "mechanism", "market_state")) + " " + \
        " ".join(str(x) for x in (c.get("data_needed") or []))


def data_gaps_of(card):
    text = _card_text(card).lower()
    need = [str(x).lower() for x in (card.get("data_needed") or [])]
    gaps = []
    for field, pat in _GAP_PATTERNS:
        if re.search(pat, text) or any(re.search(pat, x) for x in need):
            gaps.append(field)
    return gaps


def _slug(card):
    raw = str(card.get("signal_ref") or card.get("slug") or card.get("name") or "")
    s = re.sub(r"[^a-z0-9]+", "_", raw.lower()).strip("_")
    s = re.sub(r"_v\d+$", "", s)
    return s


def candidates(limit=20):
    """知识库候选：implement_queue(pending) > research_briefs(带 formula) > knowledge/entries。"""
    out = []
    q = _read(os.path.join(_evo(), "implement_queue.json"), [])
    if isinstance(q, dict):
        q = q.get("queue") or q.get("items") or []
    for c in q if isinstance(q, list) else []:
        if isinstance(c, dict) and str(c.get("status") or "pending") == "pending":
            out.append(("queue", c))
    br = _read(os.path.join(_know(), "research_briefs.json"), [])
    if isinstance(br, dict):
        br = br.get("briefs") or []
    for c in br if isinstance(br, list) else []:
        if isinstance(c, dict) and (c.get("formula") or c.get("idea")):
            out.append(("brief", c))
    ed = os.path.join(_know(), "entries")
    try:
        files = sorted(os.listdir(ed))
    except OSError:
        files = []
    for f in files:
        if f.endswith(".json"):
            c = _read(os.path.join(ed, f), None)
            if isinstance(c, dict) and (c.get("idea") or c.get("formula")):
                c.setdefault("_file", f)
                out.append(("entry", c))
    try:
        import signal_sandbox as sb
        reg = sb.load_registry()
        quarantined = sb.quarantined_names()
    except Exception:  # noqa: BLE001
        reg, quarantined = {}, set()
    bases = _registry_bases(reg) | {re.sub(r"_v\d+$", "", q) for q in quarantined}
    falsified = set()
    try:
        import hypothesis_registry as hr
        falsified = {str(x) for x in (hr.falsified_factors_and_mechanisms().get("factors") or [])}
    except Exception:  # noqa: BLE001
        pass
    led = _ledger()
    now = time.time()
    seen, res = set(), []
    for src, c in out:
        fpr = _fp(c.get("formula") or c.get("idea") or c.get("name"))
        slug = _slug(c)
        if fpr in seen or (slug and (slug in bases or slug in falsified)):
            continue
        hist = [r for r in led if r.get("fid") == fpr and r.get("channel") == "llm"]
        if any(r.get("outcome") in ("registered", "shadow_pass") and r.get("mode") == mode() for r in hist):
            continue
        fails = [r for r in hist if r.get("outcome") in ("rejected", "llm_error") and now - float(r.get("ts") or 0) < 7 * 86400]
        if len(fails) >= 2:
            continue   # 冷却 7 天
        if any(r.get("outcome") == "data_gap" for r in hist):
            continue
        seen.add(fpr)
        res.append({"source": src, "card": c, "fid": fpr})
        if len(res) >= limit:
            break
    return res


_PROMPT = """你是量化因子工程师。把下面的因子卡片实现为**单文件纯 Python 信号**。
硬约束（违反任一条即被拒绝）：
1. 只定义一个入口 `def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p, aux=None):`，可另定义辅助函数；
2. 纯标准库，只允许 `math`（无需 import，命名空间已注入）；禁止 import/open/eval/exec/getattr/dunder、文件与网络 IO、任何路径或 URL 字符串；
3. 严格因果：bar i 只能读取下标 <= i 的数据（禁止 i+1、禁止对全序列求 max/mean/分位）；
4. 返回与 closes 等长的 list，元素只能是 -1/0/1；参数只从 p 读取（p.get('名字', 默认)）；
5. aux 只允许键 funding / utc_hour / btc_ret；**禁止用代理量偷换缺失数据**（例如拿 volume 冒充 OI）；
6. 10 万根 bar 内 3 秒算完：用增量/滑动计算，不要逐 bar 重扫全史。
只输出 JSON：{"name": "小写字母开头 3-31 位 [a-z0-9_]", "code": "...", "param_schema": [{"name":..,"low":..,"high":..,"default":..}], "rationale": "一句话"}
卡片：
%s
"""


def _call_llm(card):
    import llm
    body = json.dumps({k: card.get(k) for k in ("name", "family", "idea", "formula", "params", "market_state",
                                                "invalidation", "data_needed") if card.get(k)},
                      ensure_ascii=False)[:3000]
    msgs = [{"role": "system", "content": "你只输出严格 JSON。"},
            {"role": "user", "content": _PROMPT % body}]
    txt = llm._chat_ark(msgs, max_tokens=6000, temperature=0.2, model=llm_model(),
                        reasoning_effort=llm_effort(), role="factor_miner")
    obj = llm.extract_json(txt)
    if not isinstance(obj, dict):
        raise ValueError("LLM 输出非 JSON 对象")
    return obj


def mine_llm(budget=None, llm_fn=None):
    """LLM 通道。budget=本次最多尝试数（仍受当日名额约束）。返回汇总 dict。"""
    m = mode()
    rep = {"mode": m, "candidates": 0, "attempted": 0, "registered": [], "shadow_pass": [],
           "rejected": 0, "data_gaps": 0, "quota_left": quota_left()}
    if m == "off":
        return rep
    budget = daily_n() if budget is None else int(budget)
    fn = llm_fn or _call_llm
    cands = candidates(limit=max(5, budget * 4))
    rep["candidates"] = len(cands)
    peers = {}
    for c in cands:
        card = c["card"]
        gaps = data_gaps_of(card)
        if gaps:
            record_gap(gaps, str(card.get("name") or c["fid"]), c["source"])
            _append_ledger({"channel": "llm", "fid": c["fid"], "name": card.get("name"), "mode": m,
                            "outcome": "data_gap", "stage": "data_gap", "reason": ",".join(gaps)})
            rep["data_gaps"] += 1
            continue
        if rep["attempted"] >= budget:
            break
        if not _consume_quota():
            rep["quota_exhausted"] = True
            break
        rep["attempted"] += 1
        try:
            obj = fn(card)
            name = str(obj.get("name") or "").strip().lower()
            if not name.startswith("fm_"):
                name = ("fm_" + name)[:31]
            code = obj.get("code")
            schema = obj.get("param_schema") or []
            res = validate_and_register(name, code, schema,
                                        {"gate": "factor_miner", "rationale": str(obj.get("rationale") or "")[:280],
                                         "market_state": str(card.get("market_state") or "kb:" + c["source"]),
                                         "invalidation": str(card.get("invalidation") or "未标注")},
                                        peers=peers)
        except Exception as e:  # noqa: BLE001 —— 解析失败不重试（已计费）
            res = {"outcome": "llm_error", "stage": "llm", "reason": "%s: %s" % (type(e).__name__, str(e)[:150])}
            name = None
        _append_ledger({"channel": "llm", "fid": c["fid"], "name": name or card.get("name"), "mode": m,
                        "source": c["source"], "outcome": res["outcome"], "stage": res.get("stage"),
                        "reason": res.get("reason", ""), "key": res.get("key")})
        if res["outcome"] in ("registered", "shadow_pass"):
            rep[res["outcome"]].append(res.get("key"))
        else:
            rep["rejected"] += 1
            log.warning("factor_miner 拒绝 %s：%s/%s", name or card.get("name"), res.get("stage"), res.get("reason"))
    rep["quota_left"] = quota_left()
    return rep


# ---------------------------------------------------------------- graph 接线入口

def tick(state, terminal=False, llm_fn=None):
    """每轮 evolve 收敛点调用。返回一行 note（写进 digest）。

    - 开源吸收：每日一次（幂等）；
    - LLM：非终态每日一次（用当日名额）；lv6 终态时**优先**：当日名额未用完即每轮执行。
    """
    m = mode()
    om = oss_mode()
    if m == "off" and om == "off":
        return "miner=off"
    import sys as _sys
    if "unittest" in _sys.modules and EVO_DIR is None and llm_fn is None:
        # 测试上下文守卫：其他用例驱动 graph.step(evolve) 时，不得写真实 evolution/
        # 或发起真实 LLM 外发（实测 test_d129 曾因此触发 opencode.ai:443 外发闸门）。
        return "miner=skipped(test)"
    d = _day()
    parts = []
    if om != "off" and d.get("oss_on") != om:
        try:
            r = absorb_oss()
            tried = sum(v["tried"] for v in r["by_lib"].values())
            passed = sum(v["passed"] for v in r["by_lib"].values())
            parts.append("oss %d/%d" % (passed, tried))
        except Exception as e:  # noqa: BLE001
            log.warning("factor_miner 开源吸收失败（不入池）：%s: %s", type(e).__name__, e)
            parts.append("oss=failed")
        d = _day()
        d["oss_on"] = om
        _save_day(d)
    run_llm = m != "off" and quota_left() > 0 and (terminal or not d.get("llm_ran"))
    if run_llm:
        try:
            r = mine_llm(budget=quota_left() if terminal else None, llm_fn=llm_fn)
            parts.append("llm 候选%d/尝试%d/入池%d/缺口%d" % (
                r["candidates"], r["attempted"], len(r["registered"]) + len(r["shadow_pass"]), r["data_gaps"]))
        except Exception as e:  # noqa: BLE001
            log.warning("factor_miner LLM 通道失败（不入池）：%s: %s", type(e).__name__, e)
            parts.append("llm=failed")
        d = _day()
        d["llm_ran"] = True
        _save_day(d)
    return "miner[%s|oss=%s]%s" % (m, om, (" " + "; ".join(parts)) if parts else "=idle")


def daily_summary():
    """今日汇总（lv6 每日一次摘要用）：x 候选 / y 入池 / z 缺口。"""
    today = _today()
    recs = [r for r in _ledger() if str(r.get("at", "")).startswith(today)]
    ok = sum(1 for r in recs if r.get("outcome") in ("registered", "shadow_pass"))
    gaps = sum(1 for r in recs if r.get("outcome") == "data_gap")
    return {"candidates": len(recs), "passed": ok, "gaps": gaps, "mode": mode(),
            "llm_calls": int(_day().get("calls") or 0)}


def lv6_digest_due():
    """lv6 终态的每日一次摘要闸：当日首次返回 True。"""
    d = _day()
    if d.get("lv6_digest"):
        return False
    d["lv6_digest"] = True
    _save_day(d)
    return True
