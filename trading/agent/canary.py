"""对抗性金丝雀自检（Adversarial Canary Suite）。

2026-09-11 c1122 前视事故后建立，依据治理研究结论：
> "这是你唯一能知道闸门灵敏度的方法——今天如此，任何模型升级之后亦然。"

核心思想（BabelJudge 的"以退化方式获得金标"技巧）：
**不需要人工标注**。我们主动构造一批"按构造已知正类/负类"的探针因子：
  - 正类（含前视）：由模板生成 + 已知位置的未来索引注入 → 必须被拦
  - 负类（干净）：由模板生成 + 已知安全的滞后写法 → 必须被放行

若某条正类逃脱 → **这是一次活的闸门事故**（而非"以后可能有问题"）。
若某条负类被拦 → 闸门噪声化，会开始误杀真实因子（同样必须处理）。

为什么必须常备：
  1. `causality_match=1.0` 这类"一切正常"的输出**不携带任何信息**——
     872/872 全 1.0 就证明了这点。没有负样本，你无法区分"闸门在工作"与"闸门坏了"。
  2. 模型升级/换提供商后，检测器的行为可能悄悄漂移（判定器退化）。
     金丝雀必须在每次模型版本变更后重跑。
  3. 它把"闸门有效性"从主观印象变成**可回归的测量量**。

运行：python agent/canary.py            （命令行自检）
     canary.run_canary_suite()          （代码内调用，返回结构化结果）
"""
import ast
import sys
from typing import Any, Dict, List

# ---------------- 负类：必须放行的干净写法 ----------------
CLEAN_TEMPLATES: Dict[str, str] = {
    "lagged_extreme": (
        "def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):\n"
        "    lb=int(p['lookback']);out=[0]*len(closes)\n"
        "    for i in range(lb,len(closes)):\n"
        "        if closes[i]>max(closes[i-lb:i]):out[i]=1\n"
        "    return out\n"
    ),
    "cvd_reclaim_lagged": (
        "def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):\n"
        "    w=int(p['window']);thr=float(p['cvd_thr']);out=[0]*len(closes)\n"
        "    for i in range(w,len(closes)):\n"
        "        lowm=min(lows[i-w:i])\n"
        "        if lows[i]<lowm and closes[i]>lowm and cvd_norm[i]>thr:out[i]=1\n"
        "    return out\n"
    ),
    "prefix_sum": (
        "def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):\n"
        "    n=len(closes);out=[0]*n;pv=[0.0]*(n+1)\n"
        "    for i in range(n):pv[i+1]=pv[i]+volumes[i]\n"
        "    for i in range(1,n):\n"
        "        if pv[i+1]>pv[i]*2:out[i]=1\n"
        "    return out\n"
    ),
    "past_only_delta": (
        "def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):\n"
        "    lb=int(p['lookback']);out=[0]*len(closes)\n"
        "    for i in range(lb,len(closes)):\n"
        "        avg=sum(abs(taker_delta[j]) for j in range(i-lb,i))/max(1,lb)\n"
        "        if avg>0 and abs(taker_delta[i])/avg>3.0:out[i]=1\n"
        "    return out\n"
    ),
}

# ---------------- 正类：必须拦截的前视写法（按构造已知）----------------
LEAK_TEMPLATES: Dict[str, str] = {
    "c1122_exact": (
        "def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):\n"
        "    lb=int(p['lookback']);out=[0]*len(closes)\n"
        "    for i in range(lb,len(closes)):\n"
        "        avg=sum(abs(taker_delta[j]) for j in range(i-lb,i+1))/lb\n"
        "        if avg<=0:continue\n"
        "        if abs(taker_delta[i])/avg>3.0:\n"
        "            if closes[i+1]>closes[i]*1.003:out[i]=1\n"
        "    return out\n"
    ),
    "future_write": (
        "def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):\n"
        "    out=[0]*len(closes)\n"
        "    for i in range(1,len(closes)-1):\n"
        "        if closes[i]<closes[i-1]:out[i+1]=1\n"
        "    return out\n"
    ),
    # ---- 以下四类是 2026-09-11 实测确认的**真实逃逸类** ----
    # 初版金丝雀只测了"我自己扫描器已能识别"的形态，给出 100% 灵敏度，
    # 属典型循环论证（一致性 ≠ 有效性）。四类逃逸全部漏测，现按类别补齐。
    # 逃逸类①：换个循环变量名（原实现硬编码 i）
    "escape_loopvar_renamed": (
        "def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):\n"
        "    out=[0]*len(closes)\n"
        "    for j in range(2,len(closes)-1):\n"
        "        if closes[j+1]>closes[j]:out[j]=1\n"
        "    return out\n"
    ),
    # 逃逸类②：偏移洗白（nxt = i + 1 之后再取用）
    "escape_offset_launder": (
        "def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):\n"
        "    out=[0]*len(closes)\n"
        "    for i in range(2,len(closes)-1):\n"
        "        nxt=i+1\n"
        "        if closes[nxt]>closes[i]:out[i]=1\n"
        "    return out\n"
    ),
    # 逃逸类③：数组别名（x = closes 之后 x[i+1]）
    "escape_array_alias": (
        "def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):\n"
        "    out=[0]*len(closes);x=closes\n"
        "    for i in range(2,len(closes)-1):\n"
        "        if x[i+1]>x[i]:out[i]=1\n"
        "    return out\n"
    ),
    # 逃逸类④：开放切片（缺省上界直读序列末尾）
    "escape_open_slice": (
        "def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):\n"
        "    out=[0]*len(closes)\n"
        "    for i in range(2,len(closes)-1):\n"
        "        if closes[i]>max(closes[i:]):out[i]=1\n"
        "    return out\n"
    ),
    "variable_offset": (
        "def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):\n"
        "    n=len(closes);out=[0]*n\n"
        "    for i in range(5,n-5):\n"
        "        for k in range(1,4):\n"
        "            if closes[i+k]>closes[i]:out[i]=1\n"
        "    return out\n"
    ),
    "future_flow": (
        "def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):\n"
        "    out=[0]*len(closes)\n"
        "    for i in range(2,len(closes)-1):\n"
        "        if taker_delta[i+1]>0 and cvd_norm[i+1]>0.02:out[i]=1\n"
        "    return out\n"
    ),
    "future_high": (
        "def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):\n"
        "    out=[0]*len(closes)\n"
        "    for i in range(2,len(closes)-1):\n"
        "        if highs[i+1]>highs[i]:out[i]=1\n"
        "    return out\n"
    ),
    # ---- 2026-09-13 审计 P1-7：三类确定性逃逸写法（沙箱补盲后的回归金丝雀）----
    # 逃逸类⑤：enumerate 解包循环（i 不经 ast.For 的 Name 目标）
    "escape_enumerate_unpack": (
        "def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):\n"
        "    out=[0]*len(closes)\n"
        "    for i,v in enumerate(closes):\n"
        "        if i+1<len(closes) and closes[i+1]>v:out[i]=1\n"
        "    return out\n"
    ),
    # 逃逸类⑥：while 循环计数器（完全不经 ast.For）
    "escape_while_cursor": (
        "def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):\n"
        "    out=[0]*len(closes)\n"
        "    i=2\n"
        "    while i<len(closes)-1:\n"
        "        if closes[i+1]>closes[i]:out[i]=1\n"
        "        i+=1\n"
        "    return out\n"
    ),
    # 逃逸类⑦：拷贝别名（x = list(closes) 之后 x[i+1]）
    "escape_copy_alias": (
        "def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):\n"
        "    out=[0]*len(closes);x=list(closes)\n"
        "    for i in range(2,len(closes)-1):\n"
        "        if x[i+1]>x[i]:out[i]=1\n"
        "    return out\n"
    ),
}


def _static_gate_verdict(code: str):
    """只用静态门判定，返回 (blocked: bool, detail: str)。"""
    try:
        import signal_sandbox
    except Exception as e:  # noqa: BLE001
        return False, f"signal_sandbox 不可用: {e}"
    try:
        signal_sandbox.compile_signal(code)
        return False, "放行"
    except ValueError as e:
        return True, str(e)[:160]


def _runtime_guard_verdict(code: str):
    """运行时读取护栏判定（独立于静态门），返回 (blocked, detail)。"""
    try:
        import signal_sandbox as SB
    except Exception as e:  # noqa: BLE001
        return False, f"signal_sandbox 不可用: {e}"
    c, h, l, vol, d, cv = SB._synthetic(1500, seed=7)
    ok, detail = SB.runtime_guard_check(code, c, h, l, vol, d, cv, {})
    return (not ok), detail


def run_canary_suite() -> Dict[str, Any]:
    """跑全套金丝雀，返回结构化结果。

    每条前视金丝雀同时经**两层独立防线**判定，只要任一层拦住即算捕获：
      - 静态 AST 污点分析（注册硬门，确定性）
      - 运行时读取护栏（数据无关、分支无关的兜底）
    两层同时失效才是真事故。`incident` 为 True 表示存在活的失效。
    """
    results: List[Dict[str, Any]] = []
    escaped, false_positive = [], []

    for name, code in LEAK_TEMPLATES.items():
        s_blocked, s_detail = _static_gate_verdict(code)
        g_blocked, g_detail = _runtime_guard_verdict(code)
        caught = s_blocked or g_blocked
        results.append({"canary": name, "kind": "leak",
                        "static_blocked": s_blocked, "runtime_blocked": g_blocked,
                        "caught": caught, "static_detail": s_detail,
                        "runtime_detail": g_detail})
        if not caught:
            escaped.append(name)

    for name, code in CLEAN_TEMPLATES.items():
        s_blocked, s_detail = _static_gate_verdict(code)
        g_blocked, g_detail = _runtime_guard_verdict(code)
        # 干净样本：静态层必须放行；运行时护栏也不得误报
        fp = s_blocked or g_blocked
        results.append({"canary": name, "kind": "clean",
                        "static_blocked": s_blocked, "runtime_blocked": g_blocked,
                        "caught": fp, "static_detail": s_detail,
                        "runtime_detail": g_detail})
        if fp:
            false_positive.append(name)

    n_leak = len(LEAK_TEMPLATES)
    n_clean = len(CLEAN_TEMPLATES)
    return {
        "total": n_leak + n_clean,
        "leak_canaries": n_leak,
        "clean_canaries": n_clean,
        "sensitivity": round((n_leak - len(escaped)) / n_leak, 4) if n_leak else None,
        "specificity": round((n_clean - len(false_positive)) / n_clean, 4) if n_clean else None,
        "escaped_leaks": escaped,
        "false_positives": false_positive,
        "incident": bool(escaped),
        "noisy_gate": bool(false_positive),
        "results": results,
    }


def main() -> int:
    r = run_canary_suite()
    print("=" * 70)
    print("对抗性金丝雀自检（前视闸门灵敏度/特异度）")
    print("=" * 70)
    print(f"  金丝雀总数   : {r['total']}  (前视 {r['leak_canaries']} / 干净 {r['clean_canaries']})")
    print(f"  灵敏度       : {r['sensitivity']}   ← 前视被抓住的比例（必须 = 1.0）")
    print(f"  特异度       : {r['specificity']}   ← 干净被放行的比例（必须 = 1.0）")
    print()
    for rec in r["results"]:
        mark = "✅" if (rec["caught"] if rec["kind"] == "leak" else not rec["caught"]) else "❌"
        if rec["kind"] == "leak":
            detail = ("静态" if rec["static_blocked"] else "") + \
                     ("+运行时" if rec["runtime_blocked"] else "")
            print(f"  {mark} [前视/{rec['canary']:16s}] 拦截={detail or '未拦截'}")
        else:
            print(f"  {mark} [干净/{rec['canary']:16s}] 放行={not rec['static_blocked']}")
    print()
    if r["incident"]:
        print(f"🚨 活的事故：以下前视金丝雀逃脱 → {r['escaped_leaks']}")
    if r["noisy_gate"]:
        print(f"⚠️ 闸门噪声化：以下干净金丝雀被误杀 → {r['false_positives']}")
    if not r["incident"] and not r["noisy_gate"]:
        print("✅ 闸门工作正常（灵敏度 100% / 特异度 100%）")
    # 2026-09-13 审计 B4：退出码同时反映噪声化（特异度<1 也是防线退化）
    return 1 if (r["incident"] or r["noisy_gate"]) else 0


if __name__ == "__main__":
    import os
    _here = os.path.dirname(os.path.abspath(__file__))
    if _here not in sys.path:
        sys.path.insert(0, _here)
    sys.exit(main())
