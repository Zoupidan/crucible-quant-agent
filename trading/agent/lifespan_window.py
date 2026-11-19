"""策略寿命/频率 → 回测与诊断窗口的单一真源（D-056，2026-09-22）。

三定理（逐条裁决见 ``docs/调研_策略寿命窗口_2026-09-22.md`` §一，数学复现 §二）：

  T1  **寿命 ≠ 窗口**。窗口长度由统计功效决定：Lo(2002)
      ``SE(SR_a) = sqrt((1 + SR_a^2/(2P)) / T)`` ⇒ T=1 年时 SE≈1.02，
      与采样频率几乎无关（月频 1.021 / 日频 1.001）——**提高采样频率救不了时长**。
      寿命（半衰期）只决定**重估周期**与滚动**步进**的细度，不决定窗口长度；
      需要多少个月由"窗内必须攒够多少笔"反推（:func:`required_window_months`）。
  T2  **禁止单点判死**。真 SR_a=1.0 的健康策略 5 年内滚动 12 月窗
      "any<0" 概率 84.7%（本地 MC §二.8）⇒ 一切断崖判据必须
      **绑定 SE 下界 + 连续持续期 + 双指标共振 + 可逆**（调研 §4.2 四条铁律）。
  T3  **样本量按笔数分级**：报告 WR≥25 / 报告 PF≥30 / 判定 PF≥100 / 可规划 PF≥300；
      期望 ``E = WR·b − (1−WR)`` 的 95%CI 下界>0 所需 N 见 :data:`EXPECTANCY_N_TABLE`
      （本地 MC §二.5；表间线性插值对下凸函数取弦 ⇒ 偏保守，方向安全）。

本模块是**诊断口径**真源；**样本数据窗**真源仍是 ``config.window_rows(tf)``
（AGENTS §4.1 铁律），两者不混用——诊断窗说的是"拿多长的历史切片做滚动判读"，
数据窗说的是"喂给回测引擎多少行 K 线"。

消费者：``scripts/rolling_diag_report.py``（滚动诊断报告）与本目录测试。
消费者处禁止自写阈值/公式（防口径漂移，同 config.window_rows 家法）。
"""
import math

# ── 窗口（调研 §5.1，全部"已验证"档）─────────────────────────────────────────
DIAG_WINDOW_MONTHS = 12       # W3 滚动**诊断**窗：触发调查用，不用于裁决（SE≈1.0 太粗）
JUDGE_WINDOW_MONTHS = 36      # W4 滚动**判定**窗：3 年 SE≈0.59 才勉强可判
STEP_MONTHS = 1               # W6 步进：月度（重叠窗相关性不改变统计性质）
REEVAL_MONTHS = 12            # D9 重估周期：固定每 12 月重估（经验值，标待验证）

# ── 窗内最小笔数（调研 §5.2，全部"已验证"档）────────────────────────────────
MIN_N_REPORT_WR = 25          # N1 允许**报告**胜率
MIN_N_REPORT_PF = 30          # N3 允许**报告** PF（30 笔=轶事）
MIN_N_JUDGE_PF = 100          # N4 允许**判定** PF（~100 开始有意义）
MIN_N_PLAN_PF = 300           # N4 允许**规划** PF（~300 才可规划；判死须用这一档）

# ── 期望 E=WR·b−(1−WR) 的 95%CI 下界>0 所需样本量（调研 §2.5，本地 MC）───────
#  按 E 升序：(0.096, 3000) → (0.800, 30)。E 越小所需样本越大。
EXPECTANCY_N_TABLE = (
    (0.096, 3000),
    (0.125, 800),
    (0.225, 400),
    (0.350, 135),
    (0.500, 70),
    (0.800, 30),
)

# ── 断崖判据（调研 §4.2/§5.3，全部"已验证"档；取值类标待验证处见注释）─────────
SE_Z = 1.96                  # D3 阈值形式 = 点估计 − Z·SE（禁用绝对 0 线直判）
CLIFF_K_CONSEC = 3           # D2 L1 持续期：连续 ≥3 个步进窗（3 vs 6 的取值待验证）
CUSUM_H = 4.0                # D6 CUSUM 门槛（标准正态下 ARL0≈335 期≈1.4 年）
CUSUM_K = 0.5                # D6 CUSUM 参考值


# ── 统计原语（公式出处见 docstring；消费者禁止自写同名公式）───────────────────

def se_sharpe_ann(sr_ann, years, periods_per_year=12):
    """年化夏普的标准误 —— Lo(2002)/Mertens 渐近式（iid 假设）::

        Var(SR_a) = (1 + SR_a^2/(2P)) / T

    复现锚点（调研 §2.4 表）：``se_sharpe_ann(1.0, 1.0, 12) ≈ 1.021``、
    ``se_sharpe_ann(1.0, 5.0, 12) ≈ 0.456``、``se_sharpe_ann(2.0, 1.0, 252) ≈ 1.004``。
    """
    if years <= 0:
        raise ValueError("years 必须 > 0，得到 %r" % (years,))
    if periods_per_year <= 0:
        raise ValueError("periods_per_year 必须 > 0，得到 %r" % (periods_per_year,))
    return math.sqrt((1.0 + sr_ann * sr_ann / (2.0 * periods_per_year)) / years)


def sharpe_trade_ann(returns_seq, tpy):
    """**单笔口径**年化夏普：``SR_a = mean/std · sqrt(TPY)``（调研 §2.6 口径）。

    输入为逐笔收益序列（R 或货币 pnl，等名义近似）与该窗年化换手 TPY。
    样本 <2、tpy<=0 或 std=0 ⇒ 返回 ``None``（不可算/退化，调用方标 invalid，不猜值）。
    """
    n = len(returns_seq)
    if n < 2 or tpy <= 0:
        return None
    mu = sum(returns_seq) / float(n)
    var = sum((x - mu) ** 2 for x in returns_seq) / (n - 1)
    sd = math.sqrt(var)
    if sd == 0.0:
        return None
    return (mu / sd) * math.sqrt(tpy)


def se_sharpe_trade(returns_seq, tpy):
    """单笔口径年化夏普的标准误（调研 §2.6）::

        Var(SR_a) = TPY * (1 + SR_trade^2/2) / N ,  SR_trade = SR_a/sqrt(TPY)
        => SE = sqrt( (TPY + SR_a^2/2) / N )

    复现锚点：``(N=40, TPY=120, SR≈1) -> 1.736``、``(N=25, TPY=20, SR≈1) -> 0.906``。
    与 :func:`sharpe_trade_ann` 同口径，不可算时返回 ``None``。
    """
    n = len(returns_seq)
    sr = sharpe_trade_ann(returns_seq, tpy)
    if sr is None:
        return None
    return math.sqrt((tpy + sr * sr / 2.0) / n)


def wilson_ci(k, n, z=1.959963985):
    """胜率的 Wilson 置信区间（调研 §2.1，小样本比 Wald 稳健）。

    复现锚点：``wilson_ci(8, 30) ≈ (0.1416, 0.4447)``、
    ``wilson_ci(11, 40) ≈ (0.1611, 0.4283)``。
    """
    if n <= 0:
        raise ValueError("n 必须 > 0，得到 %r" % (n,))
    if k < 0 or k > n:
        raise ValueError("k 必须落在 [0, n]，得到 k=%r n=%r" % (k, n))
    p = k / float(n)
    d = 1.0 + z * z / n
    c = p + z * z / (2.0 * n)
    h = z * math.sqrt(p * (1.0 - p) / n + z * z / (4.0 * n * n))
    return max(0.0, (c - h) / d), min(1.0, (c + h) / d)


def required_window_months(tpy, n_min):
    """**频率 → 窗口**（本课题核心函数）：要在窗口内攒够 ``n_min`` 笔，
    当策略年化换手为 ``tpy`` 时所需的最少月数（向上取整）::

        months = ceil(n_min / tpy * 12)

    例：中低频 40 笔/年、期望判定需 N=135 ⇒ ``ceil(40.5) = 41`` 个月
    （即必须走 ≥3 年档，12 月窗物理上攒不够样本 —— 见 T1：
    **笔数需求**决定窗口，寿命/频率只决定步进与重估周期）。
    """
    if tpy <= 0 or n_min <= 0:
        raise ValueError("tpy 与 n_min 必须 > 0，得到 tpy=%r n_min=%r" % (tpy, n_min))
    return int(math.ceil(n_min / float(tpy) * 12.0))


def expectancy_n_min(e):
    """使 ``E`` 的 95%CI 下界 >0 所需最小笔数（:data:`EXPECTANCY_N_TABLE` 插值）。

    表内点返回精确值（``0.35→135``、``0.5→70``、``0.8→30``、``0.096→3000``）；
    表间线性插值（N(E) 下凸 ⇒ 弦 ≥ 真值 ⇒ **偏保守**）；
    ``E < 0.096``（含负值）返回 ``None`` —— 需 >3000 笔，超本表可判范围，**不猜**。
    """
    if e is None:
        return None
    tbl = EXPECTANCY_N_TABLE  # 按 E 升序：(0.096, 3000) → (0.800, 30)
    if e < tbl[0][0]:
        return None
    if e >= tbl[-1][0]:
        return tbl[-1][1]      # E≥0.8 已极强，用表最小样本封顶
    for i in range(len(tbl) - 1):
        e0, n0 = tbl[i]
        e1, n1 = tbl[i + 1]
        if e0 <= e < e1:
            frac = (e - e0) / (e1 - e0)
            return int(math.ceil(n0 + frac * (n1 - n0)))
    return None  # 不可达（防御）


def cusum_alarm(z_seq, h=CUSUM_H, k=CUSUM_K):
    """CUSUM 累积和突变检测（D6）：输入标准化残差序列。

    返回 ``(first_alarm_idx, alarms)``：``first_alarm_idx`` 为首次触发位置
    （-1 = 从未触发），``alarms`` 为逐点布尔。标准正态下 ``h=4`` 的
    平均误报间隔 ARL0≈335 期（调研 §4.2 本地 MC）。
    """
    s, alarms, first = 0.0, [], -1
    for i, x in enumerate(z_seq):
        s = max(0.0, s + x - k)
        fired = s >= h
        alarms.append(fired)
        if fired and first < 0:
            first = i
    return first, alarms


# ── 断崖状态机（T2 的机械编码；无"死亡"粘滞态 —— 每次由序列重算，天然可逆）────

def evaluate_cliff(bounds, valid=None, k_consec=CLIFF_K_CONSEC,
                   resonance=False, cusum_fired=False, recovery_failed=False):
    """L0~L3 断崖分级（调研 §4.2 推荐判据的纯函数实现）。

    参数
    ----
    bounds : seq[float]
        逐步进窗的 **SE 下界**（如 ``SR_a − Z·SE``、Wilson 下界）。
        *输入必须是下界而非点估计* —— "绑 SE"由构造保证（铁律 1），
        阈值仍为 0/1（``bound < 0`` 即破线，D3 形式：绑 SE 的阈值，非绝对值直判）。
    valid : seq[bool] | None
        逐点有效性（窗内笔数不足 ⇒ False）。无效点**中断**连续段计数——
        样本空洞期间不能声称"持续破线"（诚实原则）。
    resonance : bool
        第二指标（分布漂移 D8 等）当前是否同时触发（L2 共振要件）。
    cusum_fired / recovery_failed : bool
        L3 要件（CUSUM 触发 且 恢复尝试失败）——由调用方从外部状态带入。

    返回
    ----
    dict::

        level_now      系列末端的当前级别 0~3（恢复即自动降级，**可逆**）
        triggered      历史上触发过的级别集合（审计用；恢复不抹历史）
        max_breach_run 历史最大连续破线窗数
        run_at_end     系列末端的连续破线长度（可逆性依据）
        breach_points / valid_points / n_points / k_consec

    四条铁律的落点：绑 SE（输入即下界）；持续期 ``k_consec``；共振 ``resonance``；
    可逆（无粘滞态，``level_now`` 随最新读数回落；"不可逆死亡"在统计上不成立 —— T2）。
    """
    n = len(bounds)
    if n == 0:
        raise ValueError("bounds 不能为空")
    if valid is None:
        valid = [True] * n
    if len(valid) != n:
        raise ValueError("valid 长度必须与 bounds 一致")

    breach = [bool(v and b < 0.0) for b, v in zip(bounds, valid)]

    # 历史最大连续破线（无效点中断连续段）
    max_run = run = 0
    for i in range(n):
        if not valid[i]:
            run = 0
            continue
        run = run + 1 if breach[i] else 0
        if run > max_run:
            max_run = run

    # 末端连续破线：从最后一个有效点向左数（尾部无效点跳过，
    # 遇有效非破线点或中部无效点即停）
    run_end = 0
    seen_valid = False
    for i in range(n - 1, -1, -1):
        if not valid[i]:
            if seen_valid:
                break
            continue
        seen_valid = True
        if breach[i]:
            run_end += 1
        else:
            break

    triggered = set()
    if any(breach):
        triggered.add(0)
    if max_run >= k_consec:
        triggered.add(1)
    if 1 in triggered and resonance:
        triggered.add(2)
    if 2 in triggered and cusum_fired and recovery_failed:
        triggered.add(3)

    level_now = 0
    if run_end >= k_consec:
        level_now = 1
        if resonance:
            level_now = 2
            if cusum_fired and recovery_failed:
                level_now = 3
    # 注：末端未破线 ⇒ level_now=0（恢复即解除，铁律 4 可逆）；
    #     历史触发留在 triggered 供审计，二者语义不同、都保留。
    #     不存在"不可逆死亡"级别 —— L3 语义是"停用+保留复评"，由调用方执行。

    return {
        "level_now": level_now,
        "triggered": sorted(triggered),
        "max_breach_run": max_run,
        "run_at_end": run_end,
        "breach_points": sum(breach),
        "valid_points": sum(1 for v in valid if v),
        "n_points": n,
        "k_consec": k_consec,
    }
