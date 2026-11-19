# BTCUSDT 量化因子资产库 (Factor Asset Library)

> 更新周期: cycle 1871 | 总因子数: 1271 | 候选: 231 | 活跃: 1040 | 已验证: 0 | 专注标的: BTCUSDT

---

## 1. 因子资产全景表 (Factor Summary Matrix)

| 因子标识 (Factor ID) | 家族 (Family) | 类型 (Type) | 表达式概要 (Formula Summary) | 适用周期 (TFs) | 适用市场状态 (Market State) | 状态 (Status) |
|---|---|---|---|---|---|---|
| `absorb_hold_taker_v1` | 微观结构/订单流量能族 | 离散/连续 | 放量但实体未推进(吸收)+主动买卖流与价格反向=力竭反转，窄止损截断 | 5m, 15m, 1h, 4h | 极端脉冲行情尾段的消耗力竭 | active |
| `absorption_break_v1` | 微观结构/订单流量能族 | 离散/连续 | 高量极小波幅=冰山吸收，吸收区被主动流方向突破时顺势入场，抓清扫后真正 | 5m, 15m, 1h, 4h | 隐性冰山大单吸收后的突破启动 | active |
| `absorption_cvd_follow_v1` | 微观结构/订单流量能族 | 离散/连续 | 放量但实体极小=大资金吸收对手盘，taker与CVD同向确认后跟随机构 | 5m, 15m, 1h, 4h | 趋势中回调伴随大单吸收 | active |
| `absorption_fade_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 主动流猛烈但价格反向不动=cvd背离的流动性吸收，逆向fade吃回归 | 5m, 15m, 1h, 4h | 区间上沿派发/下沿吸筹 | active |
| `absorption_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格守住支撑且主动卖量大(cvd_norm负)=大户吸筹承接抛压，反转 | 5m, 15m, 1h, 4h | 关键支撑/阻力区吸筹派发 | active |
| `absorption_squeeze_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动挤压+放量吸收+主动流同向=真突破，压掉假信号抓干净波段 | 5m, 15m, 1h, 4h | 波动挤压后放量突破 | active |
| `absorption_trend_pullback_v1` | 微观结构/订单流量能族 | 离散/连续 | 趋势中放量但实体收窄=大单吸收抛压，主动流翻正即顺势回补，吃趋势延续波 | 5m, 15m, 1h, 4h | 强趋势中的健康回撤(trend_up/trend_down) | active |
| `adaptive_pullback_entry_v1` | 微观结构/订单流量能族 | 离散/连续 | ATR 自适应回调入场，在移动趋势中捉回撤机会 | 5m, 15m, 1h, 4h | 趋势回调结构 | active |
| `alpha101_001_v1` | WorldQuant 101 改编族 | 离散/连续 | Alpha 1: 波动率调整动量峰值反转 | 5m, 15m, 1h, 4h | vol_expand, trend_reversal | active |
| `alpha101_003_v1` | WorldQuant 101 改编族 | 离散/连续 | Alpha 3: 开盘价与成交量时序排位负相关背离反转 | 5m, 15m, 1h, 4h | vol_expand, volume_divergence | active |
| `alpha101_004_v1` | WorldQuant 101 改编族 | 离散/连续 | Alpha 4: 滚动最低价极值均值回归 | 5m, 15m, 1h, 4h | range_boundary, oversold_bounce | active |
| `alpha101_006_v1` | WorldQuant 101 改编族 | 离散/连续 | Alpha 6: 开盘价与成交量直接相关性负向背离 | 5m, 15m, 1h, 4h | vol_expand, trend_reversal | active |
| `alpha101_009_v1` | WorldQuant 101 改编族 | 离散/连续 | Alpha 9: 连续价格差分动量跟随与震荡反转自适应切换 | 5m, 15m, 1h, 4h | trend_up, trend_down, choppy_range | active |
| `alpha101_012_v1` | WorldQuant 101 改编族 | 离散/连续 | Alpha 12: 成交量变化符号与价格变化逆向脉冲 | 5m, 15m, 1h, 4h | vol_squeeze, choppy_range | active |
| `alpha101_014_v1` | WorldQuant 101 改编族 | 离散/连续 | Alpha 14: 收益率加速度时序排位与开盘成交量相关性乘积 | 5m, 15m, 1h, 4h | trend_exhaustion, vol_expand | active |
| `alpha101_020_v1` | WorldQuant 101 改编族 | 离散/连续 | Alpha 20: 跨Bar跳空跳跌缺口综合时序排位衰减 | 5m, 15m, 1h, 4h | gap_reversal, range_boundary | active |
| `alpha101_026_v1` | WorldQuant 101 改编族 | 离散/连续 | Alpha 26: 峰值成交量与最高价时序相关性极值反转 | 5m, 15m, 1h, 4h | trend_climax, exhaustion | active |
| `alpha101_028_v1` | WorldQuant 101 改编族 | 离散/连续 | Alpha 28: 流动性均量与最低价相关性加中轴位移 | 5m, 15m, 1h, 4h | range_boundary, liquidity_reversion | active |
| `alpha101_033_v1` | WorldQuant 101 改编族 | 离散/连续 | Alpha 33: Bar内开收价差收益率时序排位均值回归 | 5m, 15m, 1h, 4h | intrabar_reversion, choppy_range | active |
| `alpha101_035_v1` | WorldQuant 101 改编族 | 离散/连续 | Alpha 35: 低波低收益高成交量安静吸筹突破准备 | 5m, 15m, 1h, 4h | vol_squeeze | active |
| `alpha101_038_v1` | WorldQuant 101 改编族 | 离散/连续 | Alpha 38: 高位Bar内冲高推升衰竭反向做空 | 5m, 15m, 1h, 4h | high_push_fade, trend_exhaustion | active |
| `alpha101_041_v1` | WorldQuant 101 改编族 | 离散/连续 | Alpha 41: 几何均价与典型均价偏度反转 | 5m, 15m, 1h, 4h | intrabar_skewness, range_reversion | active |
| `alpha101_049_v1` | WorldQuant 101 改编族 | 离散/连续 | Alpha 49: 趋势曲率二阶差分加速度状态切换 | 5m, 15m, 1h, 4h | trend_acceleration, curve_switch | active |
| `alpha101_053_v1` | WorldQuant 101 改编族 | 离散/连续 | Alpha 53: 佳庆收盘位置值(CLV)变动率反转 | 5m, 15m, 1h, 4h | trend_climax, wick_rejection | active |
| `atr_pinbar_reject_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线用ATR缩放而非固定比例，解决零触发并只在趋势同向共振时进，吃爆 | 5m, 15m, 1h, 4h | 恐慌插针后方向拒绝 | active |
| `bar_count_momentum_thrust_v1` | 微观结构/订单流量能族 | 离散/连续 | 连续同向收盘+放量=动量爆发，窄止损截断、放开止盈奔跑 | 5m, 15m, 1h, 4h | 动量脉冲启动段 | active |
| `bar_range_expand_flow_v1` | 微观结构/订单流量能族 | 离散/连续 | 单根波幅显著扩张且主动流同向=突破启动，放量确认方向捕捉爆发主升浪 | 5m, 15m, 1h, 4h | 波动率由压缩向扩张过渡 | active |
| `basis_divergence_fade_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格新高/低但 CVD 背离 = 趋势弱化迹象，顺势退出或逆势入场 | 5m, 15m, 1h, 4h | vol_expand | active |
| `basis_extreme_convergence_v1` | 微观结构/订单流量能族 | 离散/连续 | 动量z分位超限+量能确认=拥挤度极值反转；纯OHLCV合成代理basi | 5m, 15m, 1h, 4h | 现货-合约价差极端偏离 | active |
| `basis_funding_confluence_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 基差+资金费率同向发力+主动买卖确认=资金推动真突破 | 5m, 15m, 1h, 4h | 资金成本异向共振 | active |
| `basis_funding_confluence_v1_v2` | 微观结构/订单流量能族 | 离散/连续 | 基差极值与主动买卖流同向确认跨市场套利爆发 | 5m, 15m, 1h, 4h | 溢价收敛爆发 | active |
| `basis_oi_crowd_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格+CVD同向极端=拥挤反向,做空做多反转 | 5m, 15m, 1h, 4h | 极端拥挤/单边末段 | active |
| `basis_spread_impulse_v1` | 微观结构/订单流量能族 | 离散/连续 | 基差/放量/主动买卖三因子共振识别真突破 | 5m, 15m, 1h, 4h | 资金流冲击波 | active |
| `breakout_failure_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 假突破反向入场止损极窄目标回归区间中线高盈亏比 | 5m, 15m, 1h, 4h | 震荡区间边缘/假突破频发期 | active |
| `causal_test_plugin_v1` | 微观结构/订单流量能族 | 离散/连续 | Plugin causal_test_plugin_v1 | 5m, 15m, 1h, 4h | 未标注 | active |
| `causal_test_plugin_v2` | 微观结构/订单流量能族 | 离散/连续 | Plugin causal_test_plugin_v2 | 5m, 15m, 1h, 4h | 未标注 | active |
| `causal_test_plugin_v3` | 微观结构/订单流量能族 | 离散/连续 | Plugin causal_test_plugin_v3 | 5m, 15m, 1h, 4h | 未标注 | active |
| `causal_test_plugin_v4` | 微观结构/订单流量能族 | 离散/连续 | Plugin causal_test_plugin_v4 | 5m, 15m, 1h, 4h | 未标注 | active |
| `causal_test_plugin_v5` | 微观结构/订单流量能族 | 离散/连续 | Plugin causal_test_plugin_v5 | 5m, 15m, 1h, 4h | 未标注 | active |
| `causal_test_plugin_v6` | 微观结构/订单流量能族 | 离散/连续 | Plugin causal_test_plugin_v6 | 5m, 15m, 1h, 4h | 未标注 | active |
| `causal_test_plugin_v7` | 微观结构/订单流量能族 | 离散/连续 | Plugin causal_test_plugin_v7 | 5m, 15m, 1h, 4h | 未标注 | active |
| `causal_test_plugin_v8` | 微观结构/订单流量能族 | 离散/连续 | Plugin causal_test_plugin_v8 | 5m, 15m, 1h, 4h | 未标注 | active |
| `climactic_volume_exhaustion_v1` | 微观结构/订单流量能族 | 离散/连续 | 连续方向+放量+长影=多空力竭后反转，单根止损于影线外，赔率来自恐慌/ | 5m, 15m, 1h, 4h | 恐慌性抛售末段或贪婪性追涨末段 | active |
| `close_rejection_volume_confirm_v1` | 微观结构/订单流量能族 | 离散/连续 | 影线拒绝突破区+反向放量确认=假突破反转做反向动量 | 5m, 15m, 1h, 4h | 震荡区间边缘的假突破反转 | active |
| `cluster_breakout_flow_v1` | 微观结构/订单流量能族 | 离散/连续 | 识别盘整收窄区间+方向成交量共识突破；止损窄在区间边缘，趋势延续赚大波 | 5m, 15m, 1h, 4h | 横盘蓄力后方向选择 | active |
| `cvd_absorption_diverge_v1` | 微观结构/订单流量能族 | 离散/连续 | CVD单向积累+价格横盘=主力暗中建仓，taker反向确认吸收完成，入 | 5m, 15m, 1h, 4h | 盘整吸筹/出货末期 | active |
| `cvd_absorption_pattern_v1` | 微观结构/订单流量能族 | 离散/连续 | 高成交量但taker_delta萎缩=主动方力竭/被动方吸收，CVD中 | 5m, 15m, 1h, 4h | 关键位缩量吸筹/派发，大单被动吃单而价格不再创新极 | active |
| `cvd_absorption_reclaim_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下影+主动买盘激增+cvd拐头=杠杆清算耗竭后做多，专吃恐慌反弹大赔 | 5m, 15m, 1h, 4h | 恐慌插针耗竭/下影线多头拒绝 | active |
| `cvd_absorption_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创新低但CVD正=机构吸筹，长影拒绝=空头耗竭，抄底吃反转大肉 | 5m, 15m, 1h, 4h | 趋势末端/恐慌插针后 | active |
| `cvd_absorption_reversal_v2` | 微观结构/订单流量能族 | 离散/连续 | CVD与主动买卖量背离即异常吸纳，是假突破反转的高概率信号 | 5m, 15m, 1h, 4h | 波动挤压爆发初期 | active |
| `cvd_acceleration_pullback_v1` | 微观结构/订单流量能族 | 离散/连续 | 强趋势中CVD持续单向加速，回调至ATR支撑/阻力且价格企稳=高胜率顺 | 5m, 15m, 1h, 4h | 趋势回调末端，CVD加速确认趋势延续 | active |
| `cvd_accum_break_v1` | 微观结构/订单流量能族 | 离散/连续 | CVD持续攀升(积累)+突破确认=真实需求突破，止损紧贴突破前低，止盈 | 5m, 15m, 1h, 4h | 趋势启动前蓄力/低位积累末期 | active |
| `cvd_accumulation_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | N根净主动买盘占比高而价未动=吸筹，突破区间上沿为真启动，窄止损于区间 | 5m, 15m, 1h, 4h | 震荡蓄势后放量突破（聪明钱吸筹） | active |
| `cvd_break_confirm_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格突破前高且主动净流入同向确认=真突破，过滤假突破毛刺 | 5m, 15m, 1h, 4h | 波动率扩张突破初期 | active |
| `cvd_break_confirm_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 放量突破且cvd_norm同向飙升=真突破确认，作为趋势gate让利润 | 5m, 15m, 1h, 4h | 波动扩张初期真突破 | active |
| `cvd_break_confirm_v2` | 微观结构/订单流量能族 | 离散/连续 | CVD确认真突破：价格破位+成交量放大+CVD同向=三重共振，过滤假突 | 5m, 15m, 1h, 4h | 波动率压缩后放量突破初期 | active |
| `cvd_breakout_coil_v1` | 微观结构/订单流量能族 | 离散/连续 | 放量突破前高+主动买卖流同向激增=真突破确认，吃主升浪爆发段 | 5m, 15m, 1h, 4h | 波动率扩张初期(vol_expand,PF=6.72) | active |
| `cvd_breakout_confirm_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格破N高且cvd_norm同向激增=主动买盘真突破确认，只吃干净的趋 | 5m, 15m, 1h, 4h | 波动扩张初期/放量真突破 | active |
| `cvd_breakout_confirm_v10` | 微观结构/订单流量能族 | 离散/连续 | 价格突破+N根CVD同向确认过滤假突破，捕捉真突破主升浪 | 5m, 15m, 1h, 4h | 波动率扩张/突破初期 | active |
| `cvd_breakout_confirm_v11` | 微观结构/订单流量能族 | 离散/连续 | 突破前高且CVD同向激增+主动买盘确认，过滤假突破吃真主升浪 | 5m, 15m, 1h, 4h | 波动扩张初期/真突破 | active |
| `cvd_breakout_confirm_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动率压缩后突破且CVD净流入激增=真突破确认，窄止损吃主升浪 | 5m, 15m, 1h, 4h | 波动挤压后放量突破初期 | active |
| `cvd_breakout_confirm_v2` | 微观结构/订单流量能族 | 离散/连续 | 价格突破N根区间高低点且滚动CVD净流入同向激增=真突破确认，过滤无量 | 5m, 15m, 1h, 4h | 放量真突破主升/主跌段 | active |
| `cvd_breakout_confirm_v2_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格放量突破区间且CVD同向激增=真突破，过滤假突破噪音，吃vol_e | 5m, 15m, 1h, 4h | vol_expand 真突破确认 | active |
| `cvd_breakout_confirm_v3` | 微观结构/订单流量能族 | 离散/连续 | 突破前高/前低且CVD净流入同向确认=真突破，极窄初始止损+trail | 5m, 15m, 1h, 4h | 波动扩张初期/真突破 | active |
| `cvd_breakout_confirm_v4` | 微观结构/订单流量能族 | 离散/连续 | 价格突破前高且主动买流CVD同向激增=真突破确认，吃主升浪而非影线毛刺 | 5m, 15m, 1h, 4h | 波动扩张/动量突破初期（放量真突破） | active |
| `cvd_breakout_confirm_v5` | 微观结构/订单流量能族 | 离散/连续 | 价格突破N期高低点且CVD同向激增=真突破确认，过滤假突破杂音 | 5m, 15m, 1h, 4h | 波动扩张初期/突破确认 | active |
| `cvd_breakout_confirm_v6` | 微观结构/订单流量能族 | 离散/连续 | 价破N期高低点+CVD同向激增+主动买/卖确认=真突破，过滤假突破；g | 5m, 15m, 1h, 4h | 波动扩张/趋势突破初段 | active |
| `cvd_breakout_confirm_v7` | 微观结构/订单流量能族 | 离散/连续 | 价格突破N期极值且CVD同向激增=真突破确认，过滤假突破 | 5m, 15m, 1h, 4h | 波动扩张/趋势启动初期 | active |
| `cvd_breakout_confirm_v8` | 微观结构/订单流量能族 | 离散/连续 | 放量突破且CVD同向激增=真突破确认，避开价格创新高而CVD走低的假突 | 5m, 15m, 1h, 4h | 波动率扩张初期(vol_expand)真突破 | active |
| `cvd_breakout_confirm_v9` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高/新低且 cvd_norm 同向激增 + 主动买盘确认=真突 | 5m, 15m, 1h, 4h | vol_expand 突破初期（PF=7.03） | active |
| `cvd_breakout_confirmation_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 用CVD确认突破真实性，假突破反向交易，真突破顺势跟进，实现高盈亏比的 | 5m, 15m, 1h, 4h | 趋势突破与假突破识别 | active |
| `cvd_breakout_thrust_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格突破近窗高低点且cvd_norm同向激增=真突破确认，避免无量假突 | 5m, 15m, 1h, 4h | 方向突破初期（放量突破确认） | active |
| `cvd_coil_break_cvd_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动率挤压后突破+CVD同向确认=真突破，顺势吃主升浪 | 5m, 15m, 1h, 4h | 波动率压缩末期(低波→扩张) | active |
| `cvd_confirmed_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格突破前高且CVD同步放量涌入=真突破确认，过滤无流配合的假突破 | 5m, 15m, 1h, 4h | 波动扩张初期/放量突破 | active |
| `cvd_confirmed_breakout_v2` | 微观结构/订单流量能族 | 离散/连续 | 价格突破结构且cvd_norm同向激增=真突破确认，过滤假突破保护盈亏 | 5m, 15m, 1h, 4h | 波动扩张/真突破初期 | active |
| `cvd_confirmed_breakout_v3` | 微观结构/订单流量能族 | 离散/连续 | 价格突破区间高点+资金净流同向激增=真突破确认，过滤无流假突破，吃主升 | 5m, 15m, 1h, 4h | 波动扩张初期（真突破） | active |
| `cvd_confirmed_breakout_v4` | 微观结构/订单流量能族 | 离散/连续 | 真突破=价格破N期高低点且cvd_norm同向激增确认,过滤无量毛刺, | 5m, 15m, 1h, 4h | 波动扩张初期(vol_expand,PF=9.53) | active |
| `cvd_confirmed_squeeze_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | 压缩期波动率极低,放量+CVD同向突破确认真突破,捕捉爆发主升浪(高赔 | 5m, 15m, 1h, 4h | 波动率压缩→扩张过渡(vol_squeeze→vol_expand) | active |
| `cvd_delta_scissors_fade_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高但CVD与taker_delta双双大幅走低(剪刀差背离)= | 5m, 15m, 1h, 4h | 价量背离/假突破 | active |
| `cvd_div_reclaim_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高而CVD未跟随=资金不认突破，回落 reclaim 后反向吃 | 5m, 15m, 1h, 4h | 假突破型诱多/诱空（价格创新高/低但CVD背离） | active |
| `cvd_diverge_exhaust_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创新极值+CVD背离+长影线确认流动性陷阱，精准捕捉单边市末端的恐 | 5m, 15m, 1h, 4h | 趋势末期极值区/量价背离 | active |
| `cvd_divergence_absorption_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创新低而CVD未创新低=卖压耗竭，taker_delta转正确认吸 | 5m, 15m, 1h, 4h | 下跌末端恐慌出清或上涨末端派发 | active |
| `cvd_divergence_adaptive_fade_v1` | 微观结构/订单流量能族 | 离散/连续 | 用cvd相对变化量自适应阈值替代绝对阈值，修复旧版零触发，逆向吃背离修 | 5m, 15m, 1h, 4h | 价创新高/新低但主动流背离的派发/吸筹末端 | active |
| `cvd_divergence_breakout_filter_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高/新低而CVD背离=主动买卖流不跟随，是机构派发/吸筹陷阱， | 5m, 15m, 1h, 4h | 突破后假突破过滤/震荡区间边缘 | active |
| `cvd_divergence_breakout_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高/新低而CVD净流入背离=主动买卖力枯竭,捕捉假突破反转吃高 | 5m, 15m, 1h, 4h | 趋势延续末端/假突破区间上沿 | active |
| `cvd_divergence_burst_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格突破近期高低但CVD同向放量确认真突破，过滤霓闪假突破 | 5m, 15m, 1h, 4h | vol_expand | active |
| `cvd_divergence_capture_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高但CVD持续走低=买盘衰竭假突破，做空捕捉派发；价格创新低但 | 5m, 15m, 1h, 4h | 趋势末端/派发期 | active |
| `cvd_divergence_confirm_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格突破近期极值但CVD反向=假突破背离；放量+同向CVD=真突破确认 | 5m, 15m, 1h, 4h | 趋势突破或区间边界 | active |
| `cvd_divergence_exhaustion_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高/新低而CVD净流入背离=主动买卖力竭，EMA过滤方向只做顺 | 5m, 15m, 1h, 4h | 趋势末端衰竭/派发吸筹区 | active |
| `cvd_divergence_exhaustion_v2` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高而CVD走低=假突破背离,主动买卖流枯竭预示反转,七参追加真 | 5m, 15m, 1h, 4h | 趋势末端动量衰竭期 | active |
| `cvd_divergence_exhaustion_v3` | 微观结构/订单流量能族 | 离散/连续 | cvd_norm 暴跌同时 taker_delta 极度负背离，价格创 | 5m, 15m, 1h, 4h | 波动率挤压爆发 + CVD exhaustion | active |
| `cvd_divergence_fade_v1` | 微观结构/订单流量能族 | 离散/连续 | 价创新高而cvd背离走低=假突破做空;价新低cvd走高=诱空反弹,压掉 | 5m, 15m, 1h, 4h | 震荡/假突破密集区 | active |
| `cvd_divergence_fade_v10` | 微观结构/订单流量能族 | 离散/连续 | 价格破位但CVD未确认=扫流动性假突破，反向吃均值回归高赔率 | 5m, 15m, 1h, 4h | 区间震荡/假突破回摆 | active |
| `cvd_divergence_fade_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 价创新高而CVD走低=假突破背离，反向吃回吐式大赔率反转 | 5m, 15m, 1h, 4h | 假突破诱多/诱空末端 | active |
| `cvd_divergence_fade_v1_v2` | 微观结构/订单流量能族 | 离散/连续 | 价格穿区间而CVD反向=无真实买盘支撑的假突破，逆势fade抓回归 | 5m, 15m, 1h, 4h | 假突破频发的震荡/突破混合市（价格创新高但CVD背离） | active |
| `cvd_divergence_fade_v2` | 微观结构/订单流量能族 | 离散/连续 | 价创新高而cvd_norm走低=假突破背离,反向fade抓回撤 | 5m, 15m, 1h, 4h | 价格新高而CVD背离的派发/吸筹段 | active |
| `cvd_divergence_fade_v2_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创新低但累积taker_delta转正+cvd_norm回升=大单 | 5m, 15m, 1h, 4h | 恐慌插针/超卖派发后的均值回归段 | active |
| `cvd_divergence_fade_v3` | 微观结构/订单流量能族 | 离散/连续 | 价创新高而滚动CVD反向=假突破预警，反向吃均值回归，压掉噪声假突破 | 5m, 15m, 1h, 4h | 趋势末端价格与资金流背离/区间 | active |
| `cvd_divergence_fade_v4` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高但CVD净流走弱=主动买盘枯竭的诱多，反向抓假突破回吐 | 5m, 15m, 1h, 4h | 假突破/派发区（价升量(流)不续） | active |
| `cvd_divergence_fade_v4_v1` | 微观结构/订单流量能族 | 离散/连续 | 价创新高而CVD走低=主力派发假突破，反向fade吃回撤，专杀牛市Be | 5m, 15m, 1h, 4h | 价格创新高/新低但资金净流入反向（假突破派发区） | active |
| `cvd_divergence_fade_v5` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高而CVD走低=主动买盘背离，反向做空抓回落 | 5m, 15m, 1h, 4h | 假突破背离/派发 | active |
| `cvd_divergence_fade_v6` | 微观结构/订单流量能族 | 离散/连续 | 价创新高而CVD走低=虚假突破背离，反向fade捕捉猎杀回收 | 5m, 15m, 1h, 4h | 假突破/派发区(价创新高量能背离) | active |
| `cvd_divergence_fade_v7` | 微观结构/订单流量能族 | 离散/连续 | 价创新高而CVD走弱=主动买流未确认假突破，反向极窄损吃回撤反转 | 5m, 15m, 1h, 4h | 波动扩张/背离区(价量流背离) | active |
| `cvd_divergence_fade_v8` | 微观结构/订单流量能族 | 离散/连续 | 结构门=价格创新高/低，过滤门=cvd_norm反向(资金未跟随)判定 | 5m, 15m, 1h, 4h | 假突破震荡顶/底(量价背离) | active |
| `cvd_divergence_fade_v9` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高/新低但CVD未确认=CVD背离,反向fade吃衰竭回摆,窄 | 5m, 15m, 1h, 4h | 波动扩张末期/区间假突破衰竭 | active |
| `cvd_divergence_pulse_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格与CVD背离形成爆发性反转信号捕捉趋势转换 | 5m, 15m, 1h, 4h | vol_squeeze → vol_expand transition | active |
| `cvd_divergence_reclaim_v2_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创新低而CVD未创新低=假突破背离，反向吃回归；捕捉分歧而非追逐加 | 5m, 15m, 1h, 4h | 震荡/趋势末端价格-CVD分歧段 | active |
| `cvd_divergence_regime_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 价新高但cvd_norm走低=虚破背离，做反向吸附尾行情 | 5m, 15m, 1h, 4h | 资金情绪背离极值 | active |
| `cvd_divergence_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格新高/新低而CVD背离=假突破信号，捕捉聪明钱撤退后的反转 | 5m, 15m, 1h, 4h | 趋势末端或派发期 | active |
| `cvd_divergence_reversal_v10` | 微观结构/订单流量能族 | 离散/连续 | 价格破位而cvd_norm反向走弱=假突破背离，逆向抓力竭反转，专治无 | 5m, 15m, 1h, 4h | 价格创新高(低)但资金流背离的力竭点 | active |
| `cvd_divergence_reversal_v11` | 微观结构/订单流量能族 | 离散/连续 | 价创新高而CVD走低=假突破背离，反向吃回调，极窄止损控风险 | 5m, 15m, 1h, 4h | 价格新高但资金流背离 | active |
| `cvd_divergence_reversal_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 价创新高/低而滚动CVD反向=订单流背离，逆势反转抓拐点 | 5m, 15m, 1h, 4h | 动能衰减顶部/底部背离 | active |
| `cvd_divergence_reversal_v1_v2` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高而cvd_norm走低=假突破背离(警惕)，反之亦然，逆向f | 5m, 15m, 1h, 4h | 价格创新高/新低但资金流背离的派发/吸筹末端 | active |
| `cvd_divergence_reversal_v2` | 微观结构/订单流量能族 | 离散/连续 | 价格新低但CVD抬升+主动买量转正=卖盘被吸收，抓恐慌底反弹的非对称赔 | 5m, 15m, 1h, 4h | 恐慌插针末端/抛压耗竭 | active |
| `cvd_divergence_reversal_v2_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创新低而CVD未创新低=下跌动能耗竭的隐藏买盘，背离反转抓恐慌插针 | 5m, 15m, 1h, 4h | 趋势末端衰竭/底背离 | active |
| `cvd_divergence_reversal_v2_v2` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高/新低而cvd_norm反向背离=主动流不确认，假突破猎杀反 | 5m, 15m, 1h, 4h | 震荡/假突破诱多诱空窗口 | active |
| `cvd_divergence_reversal_v2_v3` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高(低)而CVD净流向反向=假突破背离,反向吃回归,专抓猎杀与 | 5m, 15m, 1h, 4h | 趋势末端/波动扩张初期的价量背离 | active |
| `cvd_divergence_reversal_v2_v4` | 微观结构/订单流量能族 | 离散/连续 | 价格创区间极值但cvd_norm反向走弱=假突破扫流动性,反向抓回收, | 5m, 15m, 1h, 4h | 区间/压缩态的假突破(vol_squeeze失效假动作) | active |
| `cvd_divergence_reversal_v3` | 微观结构/订单流量能族 | 离散/连续 | 价格创新低但CVD净流入占比抬升=隐形买盘吸收，订单流背离反转抓干净波 | 5m, 15m, 1h, 4h | 震荡背离筑底/筑顶（价创新低而净流入占比走高） | active |
| `cvd_divergence_reversal_v4` | 微观结构/订单流量能族 | 离散/连续 | 价创新低但CVD净流入抬升=抛压耗竭假破底，逆向下破位抄反转吃爆发，靠 | 5m, 15m, 1h, 4h | 价格新低/新高而CVD背离的转折点（动能枯竭反转） | active |
| `cvd_divergence_reversal_v5` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高而CVD未同步=假突破背离，反向入场捕捉均值回归；用归一化百 | 5m, 15m, 1h, 4h | 趋势末段/动量衰竭 | active |
| `cvd_divergence_reversal_v6` | 微观结构/订单流量能族 | 离散/连续 | 价创新高而cvd走低=假突破背离，taker转负确认，反向吃回落；反之 | 5m, 15m, 1h, 4h | 价格创新高/新低但资金流背离的耗竭点 | active |
| `cvd_divergence_reversal_v7` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高而CVD未确认=主动买力衰竭,反向做空 | 5m, 15m, 1h, 4h | 震荡市 or 趋势尾部 | active |
| `cvd_divergence_reversal_v8` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高而CVD走低=假突破背离，反向捕获机构猎杀回摆，窄止损放止盈 | 5m, 15m, 1h, 4h | 突破后波动扩张初期 | active |
| `cvd_divergence_reversal_v9` | 微观结构/订单流量能族 | 离散/连续 | 价格创新低而CVD抬升=主动买盘暗中吸筹背离，反转抓干净波段；配合tr | 5m, 15m, 1h, 4h | 区间震荡/趋势末端 exhaustion | active |
| `cvd_divergence_revert_v1` | 微观结构/订单流量能族 | 离散/连续 | 价新低而CVD走高=抛压枯竭抄底，价新高而CVD走低=派发做空 | 5m, 15m, 1h, 4h | 假突破派发末端 | active |
| `cvd_divergence_revert_v2` | 微观结构/订单流量能族 | 离散/连续 | 价格创新低/高而CVD未同向创新=主动流背离反转，抓干净波段避假突破 | 5m, 15m, 1h, 4h | 震荡市量价背离 | active |
| `cvd_divergence_revert_v3` | 微观结构/订单流量能族 | 离散/连续 | 价创新高而CVD走低=假突破背离，反向抓反转，压掉牛市Beta陷阱 | 5m, 15m, 1h, 4h | 背离顶/底部 | active |
| `cvd_divergence_squeeze_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | 布林挤压释放+主动买卖流同向激增=真突破确认，吃爆发主升浪，避免假突破 | 5m, 15m, 1h, 4h | 波动率压缩后的扩张突破初期 | active |
| `cvd_divergence_sweep_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高但CVD走弱=假突破背离，捕捉流动性诱捕后的反向爆发 | 5m, 15m, 1h, 4h | 波动扩张初期 | active |
| `cvd_divergence_sweep_v2` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高/低但CVD反向=假突破背离，扫荡后反向截断小亏吃回摆 | 5m, 15m, 1h, 4h | 假突破/扫荡衰竭市(CVD背离) | active |
| `cvd_divergence_trap_entry_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 捕捉价格钝化(cvd_norm移动时价格基本不动)后的反转机会,这种是 | 5m, 15m, 1h, 4h | range_or_vol_squeeze | active |
| `cvd_divergence_trap_fade_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高/新低而CVD净流背离=主动资金不跟随，结合EMA趋势过滤只 | 5m, 15m, 1h, 4h | 趋势末端背离/派发吸筹区 | active |
| `cvd_divergence_trap_loose_v1` | 微观结构/订单流量能族 | 离散/连续 | 价创新高而CVD走低=假突破背离,反向抓均值回归 | 5m, 15m, 1h, 4h | 区间震荡/顶底背离 | active |
| `cvd_divergence_trap_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高/新低而CVD背离=主动买卖力枯竭，捕捉高赔率反转入场 | 5m, 15m, 1h, 4h | 趋势末端背离/假突破区 | active |
| `cvd_divergence_trap_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格突破关键高低点但主动买卖流背离且放量，揭示被动成交吸纳主动单、大单 | 5m, 15m, 1h, 4h | 趋势末端/派发吸筹区（价格创新高低但CVD背离+放量确认陷阱） | active |
| `cvd_divergence_trap_v2` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高/新低但CVD归一化净流入背离=主动买卖力枯竭，结合价格极值 | 5m, 15m, 1h, 4h | 趋势末端派发/吸筹、波动扩张后背离 | active |
| `cvd_divergence_trap_v3` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高/新低但CVD背离+主动单反向=流动性陷阱/诱多诱空，反向捕 | 5m, 15m, 1h, 4h | 波动扩张初期·假突破陷阱 | active |
| `cvd_divergence_trap_v4` | 微观结构/订单流量能族 | 离散/连续 | CVD背离+主动卖压反转=假突破识别，窄止损(突破失败即撤)截断亏损， | 5m, 15m, 1h, 4h | 分布派发顶部/假突破陷阱 | active |
| `cvd_divergence_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创新低/高但cvd反向=扫荡背离，反转方向入场做均值回归 | 5m, 15m, 1h, 4h | 区间震荡末端扫荡 | active |
| `cvd_exhaustion_fade_v1` | 微观结构/订单流量能族 | 离散/连续 | CVD极端但价格无法新高=买卖力耗尽，反向fade抓反转 | 5m, 15m, 1h, 4h | 派发/动能耗竭末端 | active |
| `cvd_exhaustion_reversal_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | CVD滚动窗口极值(>0.7或<-0.7)代表多空单边拥挤，随后CVD | 5m, 15m, 1h, 4h | CVD达到极值区间后掉头、价格同步反向确认的耗竭反转 | active |
| `cvd_extreme_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | cvd_norm处于滚动区间极端值时反向交易，taker确认反转启动 | 5m, 15m, 1h, 4h | 资金流向极端后的均值回归 | active |
| `cvd_extreme_revert_v1` | 微观结构/订单流量能族 | 离散/连续 | cvd_norm达极端但价格出现反向长影线拒绝=主动流与价格背离，反向 | 5m, 15m, 1h, 4h | 资金流极端后的均值回归窗 | active |
| `cvd_fail_fade_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高(低)而CVD净流出(入)=假突破背离，反向fade抓震荡回 | 5m, 15m, 1h, 4h | 派发/诱多诱空震荡 | active |
| `cvd_fail_fade_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高而cvd_norm走低=主动买盘背离的假突破，逆向fade吃 | 5m, 15m, 1h, 4h | 波动率扩张/假突破密集区 | active |
| `cvd_fail_fade_v2` | 微观结构/订单流量能族 | 离散/连续 | 价创新高而cvd走低=主动买盘枯竭的假突破，逆向fade | 5m, 15m, 1h, 4h | 假突破诱多/诱空派发 | active |
| `cvd_fail_fade_v2_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格破位新高但CVD反而创新低=空头回补推价的派发假突破，反向fade | 5m, 15m, 1h, 4h | 假突破派发区 | active |
| `cvd_flow_accel_trend_v1` | 微观结构/订单流量能族 | 离散/连续 | 滚动窗口内主动买卖流与CVD累计同向发散=趋势加速，沿资金方向进场让利 | 5m, 15m, 1h, 4h | 趋势延续期资金持续净流入 | active |
| `cvd_flow_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | 突破gate定方向+cvd净流入filter同向确认(组合门)过滤假突 | 5m, 15m, 1h, 4h | 波动扩张/趋势启动初期 | active |
| `cvd_flow_divergence_fade_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高而CVD净流入不跟(背离)=买盘枯竭假突破，反向fade；仅 | 5m, 15m, 1h, 4h | 趋势末端动能衰竭 | active |
| `cvd_flow_gate_v1` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖量+累积CVD同向确认=真实资金流驱动方向，非噪音 | 5m, 15m, 1h, 4h | 资金流方向确认态 | active |
| `cvd_funding_divergence_break_v1` | 微观结构/订单流量能族 | 离散/连续 | CVD牛背离+资金费率极值共振确认真突破，放量后主动买卖平衡撑价 | 5m, 15m, 1h, 4h | 资金费率极值交织波动率放量突破 | active |
| `cvd_funding_divergence_sweep_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | cvd_norm extreme divergence under f | 5m, 15m, 1h, 4h | range_regime | active |
| `cvd_funding_divergence_trap_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格突破新高/低但CVD/funding反向为陷阱信号 | 5m, 15m, 1h, 4h | 突破假打脸 | active |
| `cvd_lag_divergence_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创新低但CVD未创新低=主动买盘已介入，扫流动性后均值回归吃反弹 | 5m, 15m, 1h, 4h | 区间震荡扫荡后反转 | active |
| `cvd_momentum_acceleration_v1` | 微观结构/订单流量能族 | 离散/连续 | CVD加速度>阈值+价格动量正+放量=真实突破确认，假突破时CVD加速 | 5m, 15m, 1h, 4h | 趋势启动初期，CVD流加速涌入 | active |
| `cvd_momentum_acceleration_v2` | 微观结构/订单流量能族 | 离散/连续 | CVD加速度急释+价格同步上涨，确认真实突破而非获利了结陷阱 | 5m, 15m, 1h, 4h | 动量脉冲初期的快速放大 | active |
| `cvd_momentum_break_v1` | 微观结构/订单流量能族 | 离散/连续 | 放量突破区间且CVD同向激增=真突破确认，顺势切入让利润奔跑 | 5m, 15m, 1h, 4h | 波动率扩张初期/放量突破 | active |
| `cvd_momentum_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | CVD正向流入确认真实买盘推动突破，排除假突破噪音 | 5m, 15m, 1h, 4h | 放量突破+资金流确认趋势启动 | active |
| `cvd_momentum_conf_v1` | 微观结构/订单流量能族 | 离散/连续 | 组合gate(价格方向)+filter(滚动CVD同向净流入)双确认真 | 5m, 15m, 1h, 4h | 趋势加速段 | active |
| `cvd_momentum_continuation_v1` | 微观结构/订单流量能族 | 离散/连续 | gate=价格突破 + filter=CVD连续k根同向递增的订单流动 | 5m, 15m, 1h, 4h | 趋势加速段（CVD持续同向累积 + 价格创新高/低） | active |
| `cvd_momentum_ignition_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | CVD连续加速+放量确认=真动量爆发，追趋势主升浪不吃假突破 | 5m, 15m, 1h, 4h | 动量加速启动期 | active |
| `cvd_momentum_thrust_v1` | 微观结构/订单流量能族 | 离散/连续 | 成交量动量趋势+价格动量方向同向确认=CVD归一替代（用成交量变化方向 | 5m, 15m, 1h, 4h | 波动扩张初期/动量爆发 | active |
| `cvd_norm_divergence_trap_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高/新低而归一化CVD背离=主动资金不跟随/悄悄对手盘接单，结 | 5m, 15m, 1h, 4h | 趋势末端/关键位派发吸筹 | active |
| `cvd_norm_sweep_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 扫描流动性后cvd_norm快速反转 = 真实突破 or 假突破陷阱 | 5m, 15m, 1h, 4h | 震荡区间 | active |
| `cvd_pivot_divergence_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创新低而CVD未创新低=主动卖压耗尽,扫盘背离反转吃均值回归爆发 | 5m, 15m, 1h, 4h | 区间震荡/假突破扫盘后反转 | active |
| `cvd_price_divergence_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高而CVD走低=假突破背离(主动买盘枯竭)，放量确认后反向入场 | 5m, 15m, 1h, 4h | 趋势末端量价背离/假突破识别 | active |
| `cvd_price_divergence_v2` | 微观结构/订单流量能族 | 离散/连续 | 价格与CVD背离表明主动买卖力量与价格方向不一致，预示反转 | 5m, 15m, 1h, 4h | 趋势反转初期 | active |
| `cvd_pullback_continuation_v1` | 微观结构/订单流量能族 | 离散/连续 | 用滚动均价定趋势方向，回踩中cvd_norm重新同向发散即顺趋势续攻， | 5m, 15m, 1h, 4h | trend_up强趋势中的健康回踩(trend_up状态PF偏高) | active |
| `cvd_pullback_resume_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 趋势向上+回踩被主动买盘(cvd_norm)接住=健康回踩续涨，流确认 | 5m, 15m, 1h, 4h | 上升趋势中的缩量回踩段 | active |
| `cvd_pulse_surge_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | CVD归一化快速上升配合价格突破确认做多 | 5m, 15m, 1h, 4h | CVD脉冲激增 | active |
| `cvd_range_break_confirm_v1` | 微观结构/订单流量能族 | 离散/连续 | 突破N根区间边界且放量与cvd_norm同向激增=真实突破动能确认，过 | 5m, 15m, 1h, 4h | 区间突破确认(放量+CVD同向) | active |
| `cvd_reclaim_range_v1` | 微观结构/订单流量能族 | 离散/连续 | 影线扫过近期流动性池后收回归位且CVD转向=扫止损后重新定价,反向吃回 | 5m, 15m, 1h, 4h | 区间震荡/蓄力期流动性扫荡(liquidity_grab场景) | active |
| `cvd_regime_switch_v1` | 微观结构/订单流量能族 | 离散/连续 | CVD标准化分位穿越±1.8σ且价格动量同向=资金流极端拥挤，等待均值 | 5m, 15m, 1h, 4h | CVD极端分位反转/趋势耗竭 | active |
| `cvd_reset_thrust_v1` | 微观结构/订单流量能族 | 离散/连续 | CVD从极值回归零轴=主动卖压耗尽，扫低点后反转做多 | 5m, 15m, 1h, 4h | 日内震荡/CVD极值回归零轴 | active |
| `cvd_rolling_divergence_v1` | 微观结构/订单流量能族 | 离散/连续 | 价跌而CVD走高=隐藏买盘背离，前瞻底部反转 | 5m, 15m, 1h, 4h | 底背离蓄力 | active |
| `cvd_slope_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | cvd_norm斜率持续走强且价格创新高=资金驱动主升，放开止盈跑趋势 | 5m, 15m, 1h, 4h | 资金流加速推动的趋势段 | active |
| `cvd_slope_divergence_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高但CVD未确认=假突破背离，反向收割吃回撤 | 5m, 15m, 1h, 4h | 震荡区间假突破 | active |
| `cvd_slope_trend_v1` | 微观结构/订单流量能族 | 离散/连续 | cvd_norm斜率持续为正且价在均线上=真实资金推动趋势,顺势持仓吃 | 5m, 15m, 1h, 4h | 资金持续净流入的动量趋势段 | active |
| `cvd_squeeze_breakout_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 布林带宽度处于历史低位识别波动率挤压，突破时要求CVD同向偏离均值确认 | 5m, 15m, 1h, 4h | 波动率极度压缩（带宽历史低分位）后的CVD确认放量突破 | active |
| `cvd_squeeze_breakout_v1_v2` | 微观结构/订单流量能族 | 离散/连续 | 布林带宽压缩到低分位=波动率挤压蓄能，放量突破且cvd_norm同向激 | 5m, 15m, 1h, 4h | 波动压缩后扩张初期 | active |
| `cvd_squeeze_breakout_v2` | 微观结构/订单流量能族 | 离散/连续 | 挤压后突破仅当主动流cvd同向确认才进场，过滤无买盘支撑的假突破扫损 | 5m, 15m, 1h, 4h | 波动挤压释放初期(低带宽后放量突破) | active |
| `cvd_squeeze_breakout_v3` | 微观结构/订单流量能族 | 离散/连续 | 内层区间压缩+外层带宽突破，CVD同向激增确认真突破而非猎杀 | 5m, 15m, 1h, 4h | 波动率挤压后放量突破 | active |
| `cvd_squeeze_breakout_v4` | 微观结构/订单流量能族 | 离散/连续 | 区间压缩+收盘突破+滚动CVD同向激增=真突破确认，只吃带订单流背书的 | 5m, 15m, 1h, 4h | 波动率压缩后真突破（区间收敛末端放量选择方向） | active |
| `cvd_squeeze_breakout_v5` | 微观结构/订单流量能族 | 离散/连续 | 区间波动率压缩后放量扩张突破,且cvd_norm同向确认=真突破,放开 | 5m, 15m, 1h, 4h | vol_expand(波动率扩张突破) | active |
| `cvd_squeeze_breakout_v6` | 微观结构/订单流量能族 | 离散/连续 | 布林带压缩蓄能后放量突破，叠加cvd_norm同向激增确认真突破，放开 | 5m, 15m, 1h, 4h | 波动率压缩→扩张（vol_squeeze→vol_expand） | active |
| `cvd_squeeze_burst_v1` | 微观结构/订单流量能族 | 离散/连续 | 布林挤压(区间相对均幅收窄)后突破,须cvd_norm同向爆发+主动流 | 5m, 15m, 1h, 4h | 波动率压缩后扩张过渡期(vol_squeeze→vol_expand) | active |
| `cvd_squeeze_ignition_v1` | 微观结构/订单流量能族 | 离散/连续 | 短窗波动被长窗压制=挤压成型，价破长窗带且CVD同向=真突破点火，吃主 | 5m, 15m, 1h, 4h | 波动率压缩后爆发（Squeeze Release） | active |
| `cvd_sweep_confirm_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格扫荡关键位后CVD确认反转方向，七参追加订单流过滤假突破 | 5m, 15m, 1h, 4h | 区间震荡+流动性扫荡 | active |
| `cvd_sweep_divergence_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创新低而CVD未创新低=空头力竭背离，扫荡猎杀后反转吃反弹 | 5m, 15m, 1h, 4h | 区间震荡/均值回归，流动性扫荡后 | active |
| `cvd_swing_divergence_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高而资金流净流出=假突破 CvD背离极窄止损高赔率 | 5m, 15m, 1h, 4h | 趋势末端/资金流背离期 | active |
| `cvd_taker_breakout_thrust_v1` | 微观结构/订单流量能族 | 离散/连续 | 放量突破+cvd同向激增+taker同向=真突破确认,过滤假突破吃主升 | 5m, 15m, 1h, 4h | 波动扩张初期/真突破 | active |
| `cvd_taker_divergence_fade_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高/低而主动买卖流背离,捕捉脉冲衰竭后的均值回归高赔率插针 | 5m, 15m, 1h, 4h | 极端恐慌/狂热尖峰后衰竭(vol_expand尾部) | active |
| `cvd_taker_divergence_trap_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高/新低而主动买卖流(taker_delta)与累积净流入(c | 5m, 15m, 1h, 4h | 趋势末端派发/吸筹完成、波动扩张初期 | active |
| `cvd_trap_breakout_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格突破区间但CVD反向=空头回补/多头回补推价非真实买/卖盘=流动性 | 5m, 15m, 1h, 4h | 突破假突破猎杀 | active |
| `cvd_trend_confirm_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格突破近期边界且CVD同向净流入确认=真突破，避免无量假突破被洗 | 5m, 15m, 1h, 4h | 波动率扩张初期/趋势启动 | active |
| `cvd_trend_continuation_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格突破区间且CVD均线同向累积=真实趋势延续，规避量价背离陷阱 | 5m, 15m, 1h, 4h | 趋势延续确认段 | active |
| `cvd_trend_exhaustion_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格延续趋势但CVD已达极值且主动买卖流衰减=趋势动能耗尽，捕捉高赔率 | 5m, 15m, 1h, 4h | 趋势末端CVD极值背离+动量衰减 | active |
| `cvd_trend_exhaustion_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格与CVD同向趋势但CVD斜率急剧反转=主动资金撤退先于价格,捕捉趋 | 5m, 15m, 1h, 4h | 单边趋势加速末段(主升/主跌后半程) | active |
| `cvd_trend_pullback_entry_v1` | 微观结构/订单流量能族 | 离散/连续 | CVD持续单向确认主动资金单边流入/流出趋势，回调时CVD暂时回撤但未 | 5m, 15m, 1h, 4h | CVD确认的持续趋势中回调入场 | active |
| `cvd_trend_pullback_entry_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 双EMA定趋势方向，回调至快慢均线之间黄金区域时，CVD同向+主动买卖 | 5m, 15m, 1h, 4h | 趋势回调至均线区域的CVD确认入场 | active |
| `cvd_trend_pullback_entry_v1_v2` | 微观结构/订单流量能族 | 离散/连续 | CVD norm确立趋势方向+回调期CVD回撤+主动流反向确认=趋势中 | 5m, 15m, 1h, 4h | 主流单边趋势中的健康回调、资金流回补后的二次启动 | active |
| `cvd_trend_pullback_entry_v2` | 微观结构/订单流量能族 | 离散/连续 | CVD确立明确趋势方向，回调期taker_delta反向极大(恐慌性获 | 5m, 15m, 1h, 4h | 强趋势回调中继 | active |
| `cvd_trend_pullback_resume_v1` | 微观结构/订单流量能族 | 离散/连续 | 趋势回撤触及均线后CVD翻正+taker回归确认买方,顺势续涨吃整段主 | 5m, 15m, 1h, 4h | 已确立趋势中的健康回撤(趋势吸收跟单) | active |
| `cvd_trend_pullback_v1` | 微观结构/订单流量能族 | 离散/连续 | 趋势方向门(均线斜率)+cvd_filter(回踩时净流入仍正)双确认 | 5m, 15m, 1h, 4h | 趋势中段的资金净流入回踩 | active |
| `cvd_trend_pullback_v2` | 微观结构/订单流量能族 | 离散/连续 | combo: gate=cvd_norm方向判定趋势态 + filte | 5m, 15m, 1h, 4h | 资金流主导的持续性趋势（CVD单向堆积）中的回踩 | active |
| `cvd_vol_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | 放量突破且CVD同向激增=主动买盘确认真突破，过滤假突破降低磨损 | 5m, 15m, 1h, 4h | 放量真突破初期 | active |
| `cvd_vol_expand_break_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动扩张K线+cvd同向=真突破确认，顺势吃主升浪 | 5m, 15m, 1h, 4h | vol_expand状态(PF=1.48) | active |
| `cvd_volume_momentum_confirm_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格+资金流+成交量三维共振过滤假突破，提高信号纯净度 | 5m, 15m, 1h, 4h | 放量突破确认期 | active |
| `cvd_wick_revert_v1` | 微观结构/订单流量能族 | 离散/连续 | CVD极端值+反向长影线+taker反转=失衡回归 | 5m, 15m, 1h, 4h | CVD极值后的均值回归 | active |
| `cvd_zero_reclaim_reversion_v1` | 微观结构/订单流量能族 | 离散/连续 | CVD从极值回归零轴=主动压耗尽,微观供需重置反向入场 | 5m, 15m, 1h, 4h | 日内震荡CVD极值回归 | active |
| `cvd_zscore_expansion_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | cvd_norm偏离其滚动z分位=主动买卖流异常放大，与价格突破同向= | 5m, 15m, 1h, 4h | 波动率扩张/资金流突变的突破初段 | active |
| `cvd_zscore_reversion_v1` | 微观结构/订单流量能族 | 离散/连续 | cvd_norm滚动z-score极端值回归=聪明钱流向超买超卖修复， | 5m, 15m, 1h, 4h | 资金流极端偏离后的回归 | active |
| `cvgd_breakout_confirm_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格突破近N高/低但cvd_norm未同向确认视为假突破滞空；cvd归 | 5m, 15m, 1h, 4h | 趋势延续/突破确认 | active |
| `delta_absorb_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 创波段新低却出现主动买量净流入(CVD回升)=抛压被吸收，左侧接恐慌反 | 5m, 15m, 1h, 4h | 恐慌抛售末端/插针耗竭 | active |
| `delta_absorption_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格突破箱体且出现大单反向吸收(Delta逆向巨大)=主动单被被动单吃 | 5m, 15m, 1h, 4h | 关键位突破确认期 | active |
| `delta_absorption_reverse_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创窗口新低但主动买盘窗口净流为正=杠杆清算被吸收，反向进场吃事件后 | 5m, 15m, 1h, 4h | 恐慌插针末端/清算耗竭 | active |
| `delta_absorption_reverse_v2` | 微观结构/订单流量能族 | 离散/连续 | 大跌放量但主动买回归+价格不新低=大单吸收，反转入场 | 5m, 15m, 1h, 4h | 趋势回撤末端 | active |
| `delta_absorption_sweep_v1` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖差吸收+放量扫荡后反转,用delta耗竭判定真假突破,震荡低波 | 5m, 15m, 1h, 4h | vol_expand/vol_squeeze | active |
| `delta_absorption_v1` | 微观结构/订单流量能族 | 离散/连续 | 放量且主动买卖方向与价格同向=真实吸收推动，顺势跟单吃整段 | 5m, 15m, 1h, 4h | 趋势回撤中的大单吸收 | active |
| `delta_accum_break_v1` | 微观结构/订单流量能族 | 离散/连续 | 滑动主动买量净额累积+价格突破+净流入确认,持续持仓吃整段单边(非对称 | 5m, 15m, 1h, 4h | 主动买盘累积后的突破段 | active |
| `delta_accumulation_breakout_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 窗口内净主动买量占比持续为正且价格突破区间高点=资金驱动突破，流过滤掉 | 5m, 15m, 1h, 4h | 底部资金持续流入后的放量突破 | active |
| `delta_break_thrust_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格短窗位移+主动买卖流同向累积=动量脉冲确认，放开止盈奔跑 | 5m, 15m, 1h, 4h | 放量动量脉冲主升/主跌 | active |
| `delta_cvd_breakout_confirm_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格突破N期高低点且主动买量同向激增、CVD净流入确认=真突破，过滤无 | 5m, 15m, 1h, 4h | 波动扩张/趋势确立初期 | active |
| `delta_cvd_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | 突破N高且主动买量同向激增+CVD净流入确认=真突破，过滤无flow配 | 5m, 15m, 1h, 4h | 波动扩张初期/突破启动 | active |
| `delta_cvd_squeeze_break_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 布林带宽度历史低分位识别挤压，CVD增量同向激增+主动买卖量确认=真突 | 5m, 15m, 1h, 4h | 波动率极度压缩后的方向性释放 | active |
| `delta_cvd_thrust_confirm_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 三因子共振过滤假动量脉冲，确保突破有订单流支撑再追 | 5m, 15m, 1h, 4h | 波动率扩张初期的真实动量爆发（价/主动流/CVD三者同向） | active |
| `delta_distribution_rejection_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 价价突破新高但滚动taker_delta净负(派发吸收)→逆向做空；跌 | 5m, 15m, 1h, 4h | 假突破吸收/派发初期 | active |
| `delta_divergence_exhaustion_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格新高但主动买量递减=买方力竭；价格新低但主动卖量递减=卖方力竭；捕 | 5m, 15m, 1h, 4h | 趋势末期/动量衰竭 | active |
| `delta_divergence_fade_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高而CVD与主动卖盘净流出=动量背离，反向fade抓均值回归 | 5m, 15m, 1h, 4h | 假突破诱多/诱空（价格新高但CVD走弱） | active |
| `delta_divergence_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创新低而主动卖压未同步放大=量价背离，抓恐慌插针反转 | 5m, 15m, 1h, 4h | 下跌/上涨末端抛压或买盘耗竭 | active |
| `delta_exhaustion_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 主动卖量极值+CVD负值+价格新低=抛压耗竭反转；做多版捕捉恐慌插针底 | 5m, 15m, 1h, 4h | 单边趋势末段/恐慌极值 | active |
| `delta_exhaustion_reversal_v2` | 微观结构/订单流量能族 | 离散/连续 | 价格触及区间极值+放量但taker_delta反向背离=主动推动力衰竭 | 5m, 15m, 1h, 4h | 极端波动后力竭 | active |
| `delta_flow_acceleration_v1` | 微观结构/订单流量能族 | 离散/连续 | CVD快线超越慢线且价格同向=主动买卖流加速入场，捕捉趋势起涨瞬间的真 | 5m, 15m, 1h, 4h | 波动率扩张初期/动量脉冲启动 | active |
| `delta_momentum_acceleration_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖比例急放且cvd同向加速为入场，兼顾放量与单向承压(或做空承压 | 5m, 15m, 1h, 4h | 动量脉冲启动/主动买卖扩张 | active |
| `delta_momentum_thrust_v1` | 微观结构/订单流量能族 | 离散/连续 | 成交量激增且主动买卖流强同向推价=真实动量脉冲，切入后由trailin | 5m, 15m, 1h, 4h | 放量脉冲+主动流同向驱动的动量爆发段 | active |
| `delta_pin_rejection_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线=价格拒绝极值，叠加同侧主动买卖流(taker_delta)确认 | 5m, 15m, 1h, 4h | 波动扩张初期/插针拒绝 | active |
| `delta_pin_rejection_v2` | 微观结构/订单流量能族 | 离散/连续 | 长下影+主动买盘吸收=多头拒绝下跌，抓恐慌反弹极值 | 5m, 15m, 1h, 4h | 恐慌插针/清算耗竭末端 | active |
| `delta_pin_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下影+主动买盘吸收=多头拒绝下跌，趋势同向共振进场吃爆发，配极窄止损 | 5m, 15m, 1h, 4h | 波动扩张初期/恐慌插针反弹 | active |
| `delta_pinbar_breakout_filter_v1` | 微观结构/订单流量能族 | 离散/连续 | pinbar+突破位反向+CVD同向确认三重共振，7参验证真反转 | 5m, 15m, 1h, 4h | 假突破后pinbar反转确认期 | active |
| `delta_pinbar_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下/上影=多空拒绝，须主动买流与CVD同向确认才扣扳机，过滤假插针 | 5m, 15m, 1h, 4h | 波动扩张初期/插针拒绝后放量延续 | active |
| `delta_pinbar_rejection_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下影+主动买盘确认=多头拒绝下跌，趋势同向共振进场吃爆发 | 5m, 15m, 1h, 4h | 恐慌插针/流动性扫荡反转 | active |
| `delta_pressure_swing_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 窗口内净主动买盘巨大但价格反跌=暗池吸筹耗尽抛压，逆向反转 | 5m, 15m, 1h, 4h | 恐慌插针后吸筹/派发反转 | active |
| `delta_price_divergence_fade_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格新高/低但delta和CVD背离=假突破信号，均值回归反向进场 | 5m, 15m, 1h, 4h | 趋势末端/动量衰竭 | active |
| `delta_range_accumulation_v1` | 微观结构/订单流量能族 | 离散/连续 | 区间内净主动买持续累积后向上突破=蓄势为真突破，delta门过滤假突破 | 5m, 15m, 1h, 4h | 区间震荡蓄势后的方向突破 | active |
| `delta_squeeze_break_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动挤压后放量突破且主动买流同向确认=真突破，过滤假突破 | 5m, 15m, 1h, 4h | 波动率压缩后扩张初期 | active |
| `delta_squeeze_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动率压缩后由主动买流确认的真突破，窄止损设于挤压区间外，放开吃主升浪 | 5m, 15m, 1h, 4h | 波动挤压后放量突破初期 | active |
| `delta_thrust_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | 突破N期高低点且Taker主动买量占比与CVD同向确认=真突破，过滤影 | 5m, 15m, 1h, 4h | 突破爆发段（放量+主动买盘+Taker净流入同向激增） | active |
| `delta_thrust_pulse_v1` | 微观结构/订单流量能族 | 离散/连续 | 滚动主动买量净累积+价创新高=资金驱动脉冲，吃动量延续的非对称空间 | 5m, 15m, 1h, 4h | 放量动量脉冲启动 | active |
| `delta_volume_break_v1` | 微观结构/订单流量能族 | 离散/连续 | 累积delta净方向+价格突破+放量三重确认，捕捉动量爆发的高赔率启动 | 5m, 15m, 1h, 4h | 放量动量突破初期 | active |
| `delta_volume_surge_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | 唐奇安突破+成交量放大+taker_delta单向主导+CVD同向=真 | 5m, 15m, 1h, 4h | 波动率挤压后放量突破，主动买卖单同向确认 | active |
| `delta_wick_absorption_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线=杠杆被扫，须有同向主动买卖流承接且放量确认拒绝，吃事件后动量 | 5m, 15m, 1h, 4h | 恐慌插针/清算耗竭后的方向拒绝 | active |
| `delta_wick_absorption_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下影=多头拒绝下跌，叠加当根主动买量(taker_delta>0)确 | 5m, 15m, 1h, 4h | 恐慌插针/清算耗竭反弹 | active |
| `delta_wick_absorption_v1_v2` | 微观结构/订单流量能族 | 离散/连续 | 长影线+当根主动买量净流入(delta>0)=真实吸收抛压而非诱多，插 | 5m, 15m, 1h, 4h | 恐慌插针/流动性猎杀后的耗竭反转 | active |
| `delta_wick_rejection_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下影+当根主动买量激增=杠杆清算耗竭后多头拒绝下跌，吃爆发反弹 | 5m, 15m, 1h, 4h | 恐慌插针/波动扩张初期 | active |
| `delta_wick_rejection_v2_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下影+当根主动买量确认=多头拒绝下跌，事件后动量延续进场，吃爆发主升 | 5m, 15m, 1h, 4h | 恐慌插针/流动性扫荡后（长影线+主动反向吃单拒绝） | active |
| `donchian_breakout_hold_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 董事会D-022假设H1(趋势跟踪)：唐奇安突破+量能确认入场，固定持 | 5m, 15m, 1h, 4h | 波动扩张期的趋势启动段：放量突破N期高低点（枪十七C-04扩张态） | active |
| `ema_taker_div_macrowave_v1` | 微观结构/订单流量能族 | 离散/连续 | EMA交叉+当根主动买卖流同向爆发同步确认趋势有效性，非高频乱交 | 5m, 15m, 1h, 4h | 趋势启动初期动量确认放量背冲 | active |
| `engulf_volume_confirm_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 吞没形态+放量确认，捕捉K线级反转信号的高盈亏比进场 | 5m, 15m, 1h, 4h | 趋势回调/反弹末端 | active |
| `engulfing_momentum_shift_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 经典K线吞没形态+CVD方向确认+放量共振=纯价格行为信号，不需要任何 | 5m, 15m, 1h, 4h | trend_down区间反转/trend_up中回调吸收 | active |
| `exhaustion_climax_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 放量超长影线K线=情绪极端释放后的反转信号，形态越极端信号越强 | 5m, 15m, 1h, 4h | 趋势末期放量长影线 | active |
| `exhaustion_fade_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 当taker_delta极端但价格拒绝跟随，表明主动买/卖已耗竭，反向 | 5m, 15m, 1h, 4h | 波动扩张期/动量耗竭转折 | active |
| `false_breakout_cvd_divergence_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格突破新高但累积CVD未跟随=机构出货散户接盘=假突破，反向做空吃均 | 5m, 15m, 1h, 4h | 区间震荡/趋势末期假突破频发 | active |
| `flow_confirmed_breakout_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格突破区间极值且主动买/卖流同向+净流入确认，过滤假突破，吃真突破主 | 5m, 15m, 1h, 4h | 波动扩张初期真突破 | active |
| `flow_confirmed_breakout_v2` | 微观结构/订单流量能族 | 离散/连续 | 放量突破且CVD主动买盘同向激增=真突破确认，过滤无flow配合的假突 | 5m, 15m, 1h, 4h | 波动扩张初期/趋势加速段 | active |
| `flow_exhaustion_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | RSI极端+放量衰竭+CVD回收=卖压三重耗竭反转信号，taker流向 | 5m, 15m, 1h, 4h | 恐慌性抛售后卖压耗竭 | active |
| `flow_momentum_continuation_v1` | 微观结构/订单流量能族 | 离散/连续 | 结构门=价格回收N-bar高低点(突破)，过滤门=滚动taker_de | 5m, 15m, 1h, 4h | 动量延续(vol_expand) | active |
| `flow_squeeze_breakout_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 压缩区间+当根taker_delta同向激增=真实动量脉冲起点，截断快 | 5m, 15m, 1h, 4h | 波动率压缩后主动买单涌入的动量脉冲 | active |
| `flow_squeeze_release_v1` | 微观结构/订单流量能族 | 离散/连续 | 结构门=波动率压缩后range爆发突破定方向，过滤门=cvd_norm | 5m, 15m, 1h, 4h | 波动扩张初期(vol_expand)：压缩后放量突破 | active |
| `flow_trend_ignition_v1` | 微观结构/订单流量能族 | 离散/连续 | 双窗斜率定趋势方向+主动买卖净流与CVD同向确认，专吃trend状态高 | 5m, 15m, 1h, 4h | trend_up/trend_down 趋势加速期 | active |
| `funding_basis_confluence_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 结合资金费率偏移与价格突破结构，双重确认趋势方向后进入，过滤掉单边噪声 | 5m, 15m, 1h, 4h | trend_up_or_trend_down | active |
| `funding_basis_divergence_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 历史性最低资金费率与价格上涨背离指示做多 | 5m, 15m, 1h, 4h | 资金利率背离收敛 | active |
| `funding_basis_extreme_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 极端cvd_norm+资金费率激增+价格创新低=恐慌抄底；反之做空 | 5m, 15m, 1h, 4h | vol_expand | active |
| `funding_crowd_fade_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 资金费率极端+cvd背离=拥挤交易反转信号，做反向吃去杠杆波段 | 5m, 15m, 1h, 4h | 拥挤度极端反转 | active |
| `funding_cvd_divergence_trap_v1` | 微观结构/订单流量能族 | 离散/连续 | 永续合约特有：费率极高+价格推高但主动买流不跟=杠杆拥挤无现货支撑，高 | 5m, 15m, 1h, 4h | 资金费率极值+价格创新高但CVD背离=多头陷阱/空头陷阱 | active |
| `funding_cvd_extreme_reversal_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 永续合约资金费率极值对应多空拥挤，CVD背离揭示主动流撤退，捕捉拥挤平 | 5m, 15m, 1h, 4h | 资金费率极值+CVD背离的拥挤度反转 | active |
| `funding_cvd_extreme_reversion_v1` | 微观结构/订单流量能族 | 离散/连续 | 极端资金费率代理+CVD单向拥挤=多空单边拥挤度极限，高胜率恐慌均值回 | 5m, 15m, 1h, 4h | 资金费率极端+单边CVD拥挤 | active |
| `funding_cvd_regime_pump_v1` | 微观结构/订单流量能族 | 离散/连续 | 结合资金费率利多信号与真实 CVD/taker 确认防止永续烂反弹假突 | 5m, 15m, 1h, 4h | 资金费率利多+真实买盘推动下行情启动 | active |
| `funding_cvd_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 极端资金费率=Crowded Position信号，配合CVD背离确认 | 5m, 15m, 1h, 4h | 极端拥挤反转期 | active |
| `funding_extreme_reversion_v1` | 微观结构/订单流量能族 | 离散/连续 | 极端正/负资费+价格情绪过热/过冷触发反向 | 5m, 15m, 1h, 4h | 极端资费市 | active |
| `funding_extreme_spring_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 融合资金费率极值陷阱信号，低波窗口爆发下影线进场吃恐慌扫尾反弹。 | 5m, 15m, 1h, 4h | 极端恐慌均值反弹 + 负超资金费率 | active |
| `funding_rate_extreme_fade_v1` | 微观结构/订单流量能族 | 离散/连续 | 极端正/负资金费率+动量极值=拥挤头寸反转信号；用动量+量价替代资金费 | 5m, 15m, 1h, 4h | 极端资金费率拥挤 | active |
| `funding_rate_extreme_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 极端funding+cvd背离=多/空头过度拥挤后的反转信号，逆拥挤方 | 5m, 15m, 1h, 4h | 极端拥挤仓位反转期 | active |
| `funding_rate_extreme_reverse_v1` | 微观结构/订单流量能族 | 离散/连续 | 极端资金费率与价格背离反映市场过热迹象，捕捉反转机会 | 5m, 15m, 1h, 4h | trend_up | active |
| `funding_shock_reversion_v1` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖量骤然反转+远离历史均值，触发爆仓后的快速均值回归，捕捉恐慌性 | 5m, 15m, 1h, 4h | 极端资金费率驱动的短线反转 | active |
| `funding_skew_divergence_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格新高/新低但资金流背离=恐慌性清盘后反转 | 5m, 15m, 1h, 4h | 极限情绪/资金流背离 | active |
| `funding_skew_divergence_v1_v2` | 微观结构/订单流量能族 | 离散/连续 | 多空仓位极端分歧 + 价格新高同时cvd_norm走弱预判反转 | 5m, 15m, 1h, 4h | 极端杠杆钛高 | active |
| `funding_skew_reversion_v1` | 微观结构/订单流量能族 | 离散/连续 | 极端 taker skew + 巨幅反向 = 获利了结反转信号 | 5m, 15m, 1h, 4h | 极端情绪 or 瞬时爆发后 | active |
| `funding_skew_reversion_v2_v1` | 微观结构/订单流量能族 | 离散/连续 | 极端 Funding 费率 + CVD 背离 = 多空情绪极端化反转信 | 5m, 15m, 1h, 4h | vol_squeeze | active |
| `funding_squeeze_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | CVD持续极化+价格同向=市场单边拥挤至极端，反转时序概率升高；捕捉轧 | 5m, 15m, 1h, 4h | 极端拥挤反转期 | active |
| `gap_zone_reclaim_v1` | 微观结构/订单流量能族 | 离散/连续 | 跳空缺口=天然供需断层，回测缺口半区确认支撑/阻力后反向入场，风控用缺 | 5m, 15m, 1h, 4h | 缺口后的均值回归/突破后回踩 | active |
| `grab_cvd_confirm_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线扫流动性后CVD确认反转方向，吃供需失衡回摆 | 5m, 15m, 1h, 4h | 区间震荡市扫止损猎杀后反转 | active |
| `iceberg_absorb_break_v1` | 微观结构/订单流量能族 | 离散/连续 | 区间内异常放量而价格不偏离=隐藏冰山大单吸收,吸收完成后沿cvd方向突 | 5m, 15m, 1h, 4h | 震荡吸筹区间突破 | active |
| `iceberg_absorb_reclaim_v1` | 微观结构/订单流量能族 | 离散/连续 | 极小波幅+巨量=冰山吸收于某价位，cvd流向定突破方向，捕捉清洗后爆发 | 5m, 15m, 1h, 4h | 隐藏冰山单吸收(重复价位大单积累) | active |
| `iceberg_absorb_reclaim_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 连续放量但价格不推进=大单吸收，突破吸收区顺势跟进 | 5m, 15m, 1h, 4h | 趋势中回调/冰山吸收区 | active |
| `iceberg_absorb_rev_v1` | 微观结构/订单流量能族 | 离散/连续 | 放量不涨=隐藏大单吸收,底部吸收后均值反弹(窄损宽盈) | 5m, 15m, 1h, 4h | 区间震荡市的供需吸收区 | active |
| `iceberg_absorb_sweep_v1` | 微观结构/订单流量能族 | 离散/连续 | 放量但实体极小=冰山大单吸收，配合扫荡与taker方向确认反转 | 5m, 15m, 1h, 4h | 盘整吸筹/区间震荡 | active |
| `iceberg_absorption_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | 检测冰山订单吸收后突破，确认机构吸筹完成后的趋势启动点 | 5m, 15m, 1h, 4h | 趋势启动/蓄力突破 | active |
| `iceberg_absorption_proxy_v1` | 微观结构/订单流量能族 | 离散/连续 | 巨量窄幅=冰山单吸收流动性，沿原趋势方向突破 | 5m, 15m, 1h, 4h | 关键价位大单吸收 | active |
| `iceberg_absorption_pull_v1` | 微观结构/订单流量能族 | 离散/连续 | 成交量萎缩且主动量能减弱表明大单吸收，价格可能反转 | 5m, 15m, 1h, 4h | vol_squeeze | active |
| `iceberg_absorption_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 巨量但实体极小=冰山单吸收，taker_delta 由负翻正确认抛压枯 | 5m, 15m, 1h, 4h | 大单隐藏吸收、薄档扫荡后反转 | active |
| `iceberg_absorption_v1` | 微观结构/订单流量能族 | 离散/连续 | 隐藏大单吸收卖压+价格吸收+CVD确认，顺势入场吃主升浪 | 5m, 15m, 1h, 4h | 趋势回调 | active |
| `iceberg_cvd_reclaim_v1` | 微观结构/订单流量能族 | 离散/连续 | 同价位反复吸收大单且CVD reclaim=冰山护盘,突破方向跟随 | 5m, 15m, 1h, 4h | 区间震荡吸筹/派发 | active |
| `iceberg_level_absorption_v1` | 微观结构/订单流量能族 | 离散/连续 | 巨量窄幅=冰山单吸收，方向随CVD倾斜，吃后续突破主升浪 | 5m, 15m, 1h, 4h | 盘口薄档/隐藏冰山大单吸收区间 | active |
| `iceberg_orderflow_confluence_v1` | 微观结构/订单流量能族 | 离散/连续 | 识别价格反复吸收的冰山价位+放量+方向性taker确认=大资金完成收集 | 5m, 15m, 1h, 4h | 吸筹/出货末期→突破 | active |
| `iceberg_orderflow_confluence_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 超额成交量+主动买卖流同向=冰山大单吸收入场 | 5m, 15m, 1h, 4h | 订单簿厚度异动/资金流入 | active |
| `impulse_cvd_thrust_v1` | 微观结构/订单流量能族 | 离散/连续 | 短周期收益脉冲+CVD同向确认=趋势启动，顺趋势让利润奔跑捕捉2.5: | 5m, 15m, 1h, 4h | 动量爆发初期(trend_up/trend_down) | active |
| `inside_bar_delta_v1` | 微观结构/订单流量能族 | 离散/连续 | 内包线压缩后突破+主动流确认，做低波动后的方向爆发 | 5m, 15m, 1h, 4h | 盘整收缩后的方向选择窗 | active |
| `inside_bar_volatility_break_v1` | 微观结构/订单流量能族 | 离散/连续 | inside bar=波动率压缩蓄力，放量突破区间=爆发启动，顺势入场 | 5m, 15m, 1h, 4h | 波动压缩后突破 | active |
| `institutional_absorption_v1` | 微观结构/订单流量能族 | 离散/连续 | 放量但价格不推进=大单吸收，吸收后方向性突破确认进场，适合捕捉机构建仓 | 5m, 15m, 1h, 4h | 吸筹末期/蓄力突破 | active |
| `liq_grab_cvd_confirm_v1` | 微观结构/订单流量能族 | 离散/连续 | 扫荡止损猎杀(spring/upthrust)给方向，cvd同向净流入 | 5m, 15m, 1h, 4h | 区间边缘流动性扫荡后回收 | active |
| `liq_grab_cvd_divergence_v1` | 微观结构/订单流量能族 | 离散/连续 | 扫荡止损流动性后CVD背离=假突破猎杀，反向吃回区间，窄止损宽止盈高盈 | 5m, 15m, 1h, 4h | 区间震荡边缘的流动性扫荡（假突破插针回收） | active |
| `liq_grab_cvd_reclaim_v1` | 微观结构/订单流量能族 | 离散/连续 | 扫荡流动性后回收+CVD转多确认，吃止损猎杀反转，窄损截断震荡失血 | 5m, 15m, 1h, 4h | 区间扫荡后反转（Range边缘止损猎杀） | active |
| `liq_sweep_cvd_reclaim_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格刺穿区间边界猎杀止损后收回，且CVD由负转正确认主动买盘回流，反向 | 5m, 15m, 1h, 4h | 区间震荡边缘的流动性扫荡（假突破插针回收） | active |
| `liq_sweep_cvd_reclaim_v2` | 微观结构/订单流量能族 | 离散/连续 | 价格刺穿近期流动性区(止损猎杀)后回收且CVD同向回归=聪明钱真实方向 | 5m, 15m, 1h, 4h | 波动率扩张/扫荡后反转 | active |
| `liq_sweep_reclaim_flow_v1` | 微观结构/订单流量能族 | 离散/连续 | 扫流动性(破前低/高)后快速回收+CVD反转=机构重新定价回摆 | 5m, 15m, 1h, 4h | 区间震荡/扫止损后反转 | active |
| `liq_sweep_reclaim_taker_v1` | 微观结构/订单流量能族 | 离散/连续 | 扫荡前低后收回+放量确认猎杀完成+taker翻多吸收,反向吃回收波段( | 5m, 15m, 1h, 4h | 区间震荡边缘流动性扫荡(止损猎杀后回收) | active |
| `liquidation_exhaustion_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线+放量=清算耗竭，收盘收回确认买方接管，止损设影线外侧0.5AT | 5m, 15m, 1h, 4h | 恐慌性插针末端/流动性耗竭 | active |
| `liquidation_exhaustion_v2_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线+放量=清算事件，影线方向反向入场吃事件后动量延续，初始止损在影 | 5m, 15m, 1h, 4h | 恐慌性插针后动量延续 | active |
| `liquidation_spike_rejection_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线拒绝=清算事件后多/空头反扑，cvd_norm确认主动买/卖方向 | 5m, 15m, 1h, 4h | 波动扩张初期或恐慌插针后 | active |
| `liquidation_sweep_reentry_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 扫过近N期极值且taker_delta极端反向=清算耗竭反转，反手跟随 | 5m, 15m, 1h, 4h | vol_expand | active |
| `liquidation_sweep_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线+放量确认=清算耗竭，捕捉插针后反弹延续大波段 | 5m, 15m, 1h, 4h | 恐慌插针后反转 | active |
| `liquidation_wick_absorption_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下/上影+放量+同向主动买/卖流吸收=清算耗竭后订单簿真空回弹，事件 | 5m, 15m, 1h, 4h | 恐慌插针/清算猎杀后 | active |
| `liquidation_wick_climax_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线+影线段放量+快速收回=爆仓清算后订单簿真空回弹，t+1吃事件后 | 5m, 15m, 1h, 4h | 长期下跌末段恐慌插针/杠杆清算耗竭 | active |
| `liquidity_absorption_pinbar_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线+主动卖流未放大=假突破猎杀后回收，高赔率反转 | 5m, 15m, 1h, 4h | 关键位流动性扫荡后反转 | active |
| `liquidity_absorption_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 极窄止损(影线外)+CVD确认机构吸筹→不对称大赔率反转；七参用cvd | 5m, 15m, 1h, 4h | 波动放大的关键位测试 | active |
| `liquidity_gap_engine_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 跳空缺口+大影线识别流动性猎杀后反转 | 5m, 15m, 1h, 4h | vol_expand + high_volatility_breakout | active |
| `liquidity_grab_absorption_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 烟末式巨量长影+次日低吸收=流动性猎杀陷阱，向价值区中位回归 | 5m, 15m, 1h, 4h | 低动能区间扫流后吸收 | active |
| `liquidity_grab_cvd_diverge_v1` | 微观结构/订单流量能族 | 离散/连续 | 刺穿近期高低点扫流动性后收回，且CVD未同向创新=机构重新定价，反向吃 | 5m, 15m, 1h, 4h | 扫止损流动性猎杀后反转 | active |
| `liquidity_grab_cvd_divergence_v1` | 微观结构/订单流量能族 | 离散/连续 | 刺穿前低扫止损但收盘收回+CVD未创新低背离=空方衰竭反转 | 5m, 15m, 1h, 4h | 区间震荡市流动性扫荡 | active |
| `liquidity_grab_cvd_reclaim_v1` | 微观结构/订单流量能族 | 离散/连续 | 扫荡止损流动性后CVD反向确认=假突破猎杀反转，极窄止损截断、反转空间 | 5m, 15m, 1h, 4h | 区间震荡边缘流动性扫荡 | active |
| `liquidity_grab_cvd_reclaim_v2_v1` | 微观结构/订单流量能族 | 离散/连续 | 扫掉前低/前高猎杀止损后收盘回收，且cvd_norm同向转正/负确认买 | 5m, 15m, 1h, 4h | 区间边缘流动性扫荡后回收 | active |
| `liquidity_grab_cvd_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 扫荡近期极值后回撤吸收+CVD背离确认，反转吃均值回归 | 5m, 15m, 1h, 4h | 区间震荡流动性扫荡 | active |
| `liquidity_grab_fvg_confirm_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 经典流动性扫荡+价格行为PinBar影线确认+FVG结构+cvd方向三 | 5m, 15m, 1h, 4h | 区间震荡/波动扩张 | active |
| `liquidity_grab_orderflow_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线拒绝+CVD未极端=流动性猎杀后反转，捕捉止损清洗后的供需失衡 | 5m, 15m, 1h, 4h | 区间震荡/流动性扫荡 | active |
| `liquidity_grab_reclaim_v1` | 微观结构/订单流量能族 | 离散/连续 | 插针扫止损后放量收回=猎杀完成,沿原趋势方向进场,紧止损于影线外吃干净 | 5m, 15m, 1h, 4h | 区间扫荡回收(流动性猎杀) | active |
| `liquidity_grab_reversal_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 扫荡止损后反转,窄止损+开放止盈吃爆发 | 5m, 15m, 1h, 4h | 区间震荡边缘/波动扩张初期 | active |
| `liquidity_grab_sweep_v1` | 微观结构/订单流量能族 | 离散/连续 | 扫荡区间边界插针回收+放量确认止损猎杀完成，反向吃流动性回补脉冲 | 5m, 15m, 1h, 4h | 区间震荡边缘流动性扫荡 | active |
| `liquidity_pool_sweep_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 识别扫过关键等高/等低流动性池后陪CVD确认反转 | 5m, 15m, 1h, 4h | vol_expand | active |
| `liquidity_rejection_fade_v1` | 微观结构/订单流量能族 | 离散/连续 | 扫荡流动性后影线拒绝=止损猎杀完成，反向入场吃回归 | 5m, 15m, 1h, 4h | 区间震荡边缘/假突破后回收 | active |
| `liquidity_rejection_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线拒绝+等待确认=高赔率反转入场，胜率允许低但单笔R>2.5 | 5m, 15m, 1h, 4h | 流动性清扫后反转初期 | active |
| `liquidity_sweep_cvd_confirm_v1` | 微观结构/订单流量能族 | 离散/连续 | 刺穿近期高低点扫流动性,CVD背离确认假突破,反向吃回归(窄损高赔率) | 5m, 15m, 1h, 4h | 区间震荡市扫止损流动性后反转 | active |
| `liquidity_sweep_cvd_reclaim_v1` | 微观结构/订单流量能族 | 离散/连续 | 刺穿近期极值扫止损后快速收回(reclaim),CVD同向确认机构重新 | 5m, 15m, 1h, 4h | 区间震荡扫流动性后反转 | active |
| `liquidity_sweep_cvd_reverse_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格刺穿近期高低点扫流动性(gate)+CVD反向偏转(filter) | 5m, 15m, 1h, 4h | 区间震荡市流动性扫盘(止损猎杀) | active |
| `liquidity_sweep_cvd_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格扫荡关键位后CVD背离确认假突破，反转进场高盈亏比 | 5m, 15m, 1h, 4h | range震荡 | active |
| `liquidity_sweep_divergence_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格扫流动性极值但CVD未创新低/高=假突破背离,反向吃均值回归 | 5m, 15m, 1h, 4h | 区间震荡猎杀扫荡后 | active |
| `liquidity_sweep_exhaustion_v1` | 微观结构/订单流量能族 | 离散/连续 | 流动性清扫后成交量骤降+cvd_norm变化率<0.03=卖方力竭，反 | 5m, 15m, 1h, 4h | 假突破后量价背离、卖方力竭 | active |
| `liquidity_sweep_flow_confirm_v1` | 微观结构/订单流量能族 | 离散/连续 | 扫低点后收盘收回+CVD确认方向+放量=流动性猎杀后真反转，过滤假突破 | 5m, 15m, 1h, 4h | 区间震荡边缘流动性扫荡 | active |
| `liquidity_sweep_flow_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格扫过关键高低点后以小实体反转+主动买卖流确认衰竭，非对称捕获假突破 | 5m, 15m, 1h, 4h | 低波横盘假突破/扫盘反转 | active |
| `liquidity_sweep_orderflow_fade_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格扫过前低/前高后收盘回撤+主动卖/买确认反转方向，吃假突破后的单边 | 5m, 15m, 1h, 4h | 震荡市/假突破频发 | active |
| `liquidity_sweep_orderflow_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格刺穿前高低点(扫止损)+放量+CVD反向确认=流动性猎杀后真反转 | 5m, 15m, 1h, 4h | 流动性扫荡后反转 | active |
| `liquidity_sweep_pinbar_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格刺穿近期高低点猎杀止损后长影线回收，反向吃流动性陷阱反转 | 5m, 15m, 1h, 4h | 区间震荡扫止损后反转 | active |
| `liquidity_sweep_reclaim_cvd_v1` | 微观结构/订单流量能族 | 离散/连续 | 扫止损后收回+CVD同向确认=猎杀失败反向,极窄止损抓赔率 | 5m, 15m, 1h, 4h | 区间边缘流动性扫荡(假突破插针回收) | active |
| `liquidity_sweep_reclaim_cvd_v2` | 微观结构/订单流量能族 | 离散/连续 | 扫荡区间边界后收盘收回、CVD确认主动方回归，反向吃止损猎杀反转 | 5m, 15m, 1h, 4h | 区间震荡边缘流动性扫荡(假突破插针回收) | active |
| `liquidity_sweep_reclaim_v1` | 微观结构/订单流量能族 | 离散/连续 | 刺穿近期极值扫流动性后收回，cvd确认方向，捕捉止损猎杀后的回摆 | 5m, 15m, 1h, 4h | 区间震荡扫盘反转 | active |
| `liquidity_sweep_reclaim_v2` | 微观结构/订单流量能族 | 离散/连续 | 价格扫荡近期流动性池后站回并CVD同向，识别机构重新定价回摆 | 5m, 15m, 1h, 4h | 扫止损猎杀后的均值回归 | active |
| `liquidity_sweep_reject_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 插针扫清止损后快速回收+放量确认=清算事件后动量延续，吃大赔率 | 5m, 15m, 1h, 4h | 区间边缘流动性扫荡 | active |
| `liquidity_sweep_rejection_v1` | 微观结构/订单流量能族 | 离散/连续 | 猎杀流动性后价格回收=虚假突破确认，窄止损捕捉回归主段，赔率依赖假突破 | 5m, 15m, 1h, 4h | 区间震荡边缘或趋势中继假突破 | active |
| `liquidity_sweep_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格刺破近期极值后高成交量收回，扫掉止损单获利清算 | 5m, 15m, 1h, 4h | 震荡区间边缘流动性扫荡 | active |
| `liquidity_sweep_reversal_v2` | 微观结构/订单流量能族 | 离散/连续 | 刺穿近期高低点猎杀止损后长影线拒绝=流动性扫荡反转，窄损设于影线外、放 | 5m, 15m, 1h, 4h | 区间震荡/趋势回撤猎杀窗 | active |
| `liquidity_void_reentry_v1` | 微观结构/订单流量能族 | 离散/连续 | 识别流动性void(巨幅缺口+低体积)后再次回补时cvd异同确认真突破 | 5m, 15m, 1h, 4h | vol_squeeze | active |
| `low_reclaim_absorption_v2_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创lb根新低但主动买量转正(卖压被吸收)=吸筹反转；对称顶部派发。 | 5m, 15m, 1h, 4h | 趋势末端吸筹/派发反转 | active |
| `mock_cvd_flow_test_v1` | 微观结构/订单流量能族 | 离散/连续 | Plugin mock_cvd_flow_test_v1 | 5m, 15m, 1h, 4h | 未标注 | active |
| `mock_cvd_flow_test_v2` | 微观结构/订单流量能族 | 离散/连续 | Plugin mock_cvd_flow_test_v2 | 5m, 15m, 1h, 4h | 未标注 | active |
| `mock_cvd_flow_test_v3` | 微观结构/订单流量能族 | 离散/连续 | Plugin mock_cvd_flow_test_v3 | 5m, 15m, 1h, 4h | 未标注 | active |
| `momentum_burst_trail_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 董事会D-022假设H2(动量突破)：m期动量超阈值且当根波幅>1.5 | 5m, 15m, 1h, 4h | 单边动量释放段：急涨/急跌伴随波幅同步放大（惯性延续窗口） | active |
| `momentum_regime_shift_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 双均线动量突破阈值时入场，捕捉趋势加速段，初始止损设在突破前区间，盈亏 | 5m, 15m, 1h, 4h | 动量加速初期 | active |
| `momentum_shift_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 捕捉动量方向突变点，前期动量为负+近期转正=下跌趋势反转启动，追击趋势 | 5m, 15m, 1h, 4h | 趋势加速段动量突变 | active |
| `momentum_stall_fade_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高但RSI超买=上涨动能衰竭，逆向入场吃崩塌回调，赔率靠恐慌抛 | 5m, 15m, 1h, 4h | 趋势末端动量耗竭 | active |
| `multi_bar_rejection_v1` | 微观结构/订单流量能族 | 离散/连续 | 多根连续影线拒绝=市场结构反转信号，比单根pinbar更可靠 | 5m, 15m, 1h, 4h | 下跌/上涨末段出现连续影线拒绝 | active |
| `multi_cond_engulfing_trend_v1` | 微观结构/订单流量能族 | 离散/连续 | 经典吞没+放量+趋势/资金流双过滤=高质方向确认；止损仅一根K线宽度实 | 5m, 15m, 1h, 4h | 趋势内动量加速 | active |
| `multi_tf_momentum_burst_v1` | 微观结构/订单流量能族 | 离散/连续 | 快慢MA交叉+放量确认+delta动量+CVD方向四重过滤，只吃干净爆 | 5m, 15m, 1h, 4h | 趋势启动/动量爆发期 | active |
| `multi_tf_vol_divergence_v1` | 微观结构/订单流量能族 | 离散/连续 | 短周期与长周期价格动量背离+短周期放量确认=真正反转信号，过滤假背离 | 5m, 15m, 1h, 4h | 量价背离确认 | active |
| `multi_tf_volatility_squeeze_v1` | 微观结构/订单流量能族 | 离散/连续 | 双周期波动率收缩比+放量突破=高赔率波动率爆发交易 | 5m, 15m, 1h, 4h | 波动率压缩后扩张初期 | active |
| `oi_funding_regime_transition_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | OI急缩同时funding转正=空头清算完毕吸筹，反之做空布局派发 | 5m, 15m, 1h, 4h | OI骤收+资费反转的建仓切换 | active |
| `opening_range_breakout_flow_v1` | 微观结构/订单流量能族 | 离散/连续 | 开盘区间突破+资金流确认方向过滤假突破高盈亏比日内 | 5m, 15m, 1h, 4h | 开盘流动性脉冲/方向确认期 | active |
| `order_block_retest_entry_v1` | 微观结构/订单流量能族 | 离散/连续 | 放量大阳/阴构建需求区，回踩不破前低确认区有效性，跟吃后续趋势延续 | 5m, 15m, 1h, 4h | 区间回踩确认 | active |
| `orderblock_reject_delta_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 机构大单驱动形成订单块+价格回踩OB区域+delta确认买方回归=高概 | 5m, 15m, 1h, 4h | 强趋势中的健康回撤到OB区域 | active |
| `orderflow_absorption_spike_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 机构在支撑位吸收筹码(价格止跌但taker_delta持续巨量反向+C | 5m, 15m, 1h, 4h | expansion高波区间支撑阻力位附近 | active |
| `orderflow_imbalance_breakout_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 放量+主动买卖方向失衡确认真突破 | 5m, 15m, 1h, 4h | 波动扩张/放量突破 | active |
| `orderflow_imbalance_burst_v1` | 微观结构/订单流量能族 | 离散/连续 | 成交量尖峰+主动买卖失衡同向，捕捉taker驱动的真实脉冲而非毛刺 | 5m, 15m, 1h, 4h | 放量动量脉冲/资金流异动 | active |
| `orderflow_imbalance_thrust_v1` | 微观结构/订单流量能族 | 离散/连续 | 成交量尖峰+主动买卖量同向失衡+ cvd_norm 激增三方确认真突破 | 5m, 15m, 1h, 4h | 放量动量脉冲、波动率扩张初期 | active |
| `orderflow_squeeze_explosion_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | cvd被长期压制(低分位窗口)后单边爆发穿越阈值倍数确认方向性突破，吃 | 5m, 15m, 1h, 4h | 波动挤压释放初期(cvd低分位→单边爆发) | active |
| `owner_gapplay_v1` | 微观结构/订单流量能族 | 离散/连续 | 用户指定：隔夜跳空延续性验证 | 5m, 15m, 1h, 4h | 跳空突破日 | active |
| `owner_gapplay_v2` | 微观结构/订单流量能族 | 离散/连续 | 用户指定：隔夜跳空延续性验证 | 5m, 15m, 1h, 4h | 跳空突破日 | active |
| `owner_gapplay_v3` | 微观结构/订单流量能族 | 离散/连续 | 用户指定：隔夜跳空延续性验证 | 5m, 15m, 1h, 4h | 跳空突破日 | active |
| `owner_gapplay_v4` | 微观结构/订单流量能族 | 离散/连续 | 用户指定：隔夜跳空延续性验证 | 5m, 15m, 1h, 4h | 跳空突破日 | active |
| `owner_gapplay_v5` | 微观结构/订单流量能族 | 离散/连续 | 用户指定：隔夜跳空延续性验证 | 5m, 15m, 1h, 4h | 跳空突破日 | active |
| `owner_gapplay_v6` | 微观结构/订单流量能族 | 离散/连续 | 用户指定：隔夜跳空延续性验证 | 5m, 15m, 1h, 4h | 跳空突破日 | active |
| `owner_gapplay_v7` | 微观结构/订单流量能族 | 离散/连续 | 用户指定：隔夜跳空延续性验证 | 5m, 15m, 1h, 4h | 跳空突破日 | active |
| `owner_gapplay_v8` | 微观结构/订单流量能族 | 离散/连续 | 用户指定：隔夜跳空延续性验证 | 5m, 15m, 1h, 4h | 跳空突破日 | active |
| `owner_gapplay_v9` | 微观结构/订单流量能族 | 离散/连续 | 用户指定：隔夜跳空延续性验证 | 5m, 15m, 1h, 4h | 跳空突破日 | active |
| `panic_absorption_revert_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下影+放量+主动买回补=清算耗竭，吃事件后动量 | 5m, 15m, 1h, 4h | 恐慌插针放量耗竭 | active |
| `pinbar_absorption_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下影=多头拒绝下跌而主动卖流(taker<0)被吸收=机构承接，趋势 | 5m, 15m, 1h, 4h | 趋势回撤中的价格拒绝（pinbar吸收），trend态延续 | active |
| `pinbar_aggression_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下/上影线=多空拒绝，叠加taker同向主动流确认，趋势同向共振进场 | 5m, 15m, 1h, 4h | 关键支撑/阻力拒绝位 | active |
| `pinbar_cvd_confluence_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | pin-bar rejection + cvd_norm opposi | 5m, 15m, 1h, 4h | range_regime | active |
| `pinbar_cvd_divergence_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线拒绝下跌+CV走平回升，恐慌均值反弹高盈亏比非对称入场 | 5m, 15m, 1h, 4h | 趋势末端插针/恐慌反弹 | active |
| `pinbar_cvd_divergence_v2` | 微观结构/订单流量能族 | 离散/连续 | 价格新低但CVD未新低=假突破背离，长影线拒绝后反向高盈亏比 | 5m, 15m, 1h, 4h | 关键位长下/上影线拒绝 | active |
| `pinbar_cvd_reject_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线=订单流拒绝，叠加CVD回流确认，止损仅设影线外极窄 | 5m, 15m, 1h, 4h | 插针拒绝/关键位洗盘后反转 | active |
| `pinbar_cvd_reject_v2` | 微观结构/订单流量能族 | 离散/连续 | 长影线=价格拒绝，趋势同向且cvd确认时进场吃反转爆发 | 5m, 15m, 1h, 4h | 震荡末端/插针拒绝 | active |
| `pinbar_cvd_reject_v3` | 微观结构/订单流量能族 | 离散/连续 | 长影线拒绝+CVD方向配合=扫流动性后反转 | 5m, 15m, 1h, 4h | 区间边界流动性扫荡拒绝 | active |
| `pinbar_cvd_reject_v4` | 微观结构/订单流量能族 | 离散/连续 | 长下/上影线拒绝+CVD同向确认，捕捉插针反转高赔率 | 5m, 15m, 1h, 4h | 关键支撑阻力附近长影线拒绝 | active |
| `pinbar_cvd_rejection_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下影+CVD转强=多头拒绝下跌，影线进场吃反弹爆发 | 5m, 15m, 1h, 4h | 关键位长影线拒绝 | active |
| `pinbar_cvd_rejection_v10` | 微观结构/订单流量能族 | 离散/连续 | 长下影=多头拒绝下跌，须CVD同向发散确认才进场吃爆发，压掉单纯影线假 | 5m, 15m, 1h, 4h | 波动扩张初期/趋势回踩拒绝位 | active |
| `pinbar_cvd_rejection_v2` | 微观结构/订单流量能族 | 离散/连续 | 长下影+CVD回补=多头拒绝下跌，趋势同向共振进场 | 5m, 15m, 1h, 4h | 恐慌插针反弹 | active |
| `pinbar_cvd_rejection_v3` | 微观结构/订单流量能族 | 离散/连续 | 长下影=多头拒绝下跌,趋势同向且cvd未背离共振时进场吃爆发 | 5m, 15m, 1h, 4h | 关键位流动性扫荡后拒绝 | active |
| `pinbar_cvd_rejection_v4` | 微观结构/订单流量能族 | 离散/连续 | 长影线拒绝+CVD同向恢复，抓恐慌插针反转，窄损高赔率吃反弹 | 5m, 15m, 1h, 4h | 插针拒绝区（恐慌插针反弹） | active |
| `pinbar_cvd_rejection_v5` | 微观结构/订单流量能族 | 离散/连续 | 长影线=价格拒绝，叠加cvd_norm同向确认过滤假信号，吃反转爆发 | 5m, 15m, 1h, 4h | 波动扩张初期/扫盘反转 | active |
| `pinbar_cvd_rejection_v6` | 微观结构/订单流量能族 | 离散/连续 | 长影线=价格拒绝极值，叠加CVD同向确认=机构重新定价反转，极窄止损放 | 5m, 15m, 1h, 4h | 回调末端/扫荡后拒绝 | active |
| `pinbar_cvd_rejection_v7` | 微观结构/订单流量能族 | 离散/连续 | 长下/上影线价格拒绝(gate)+CVD动能反转(filter)共振， | 5m, 15m, 1h, 4h | 回调末端/关键支撑阻力长影拒绝 | active |
| `pinbar_cvd_rejection_v8` | 微观结构/订单流量能族 | 离散/连续 | 长影线=价格拒绝,叠加CVD同向=高赔率反转,非对称截断亏损让利润奔跑 | 5m, 15m, 1h, 4h | 波动扩张初期/回踩支撑位 | active |
| `pinbar_cvd_rejection_v9` | 微观结构/订单流量能族 | 离散/连续 | 长下/上影线=多/空拒绝，叠加CVD同向右移确认，过滤无资金配合的噪音 | 5m, 15m, 1h, 4h | 任何有主动资金确认的反转点 | active |
| `pinbar_cvd_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线=价格拒绝+趋势同向；叠加CVD由负转正/主动买流确认，压掉纯影 | 5m, 15m, 1h, 4h | 恐慌插针反弹/波动扩张初期 | active |
| `pinbar_delta_reject_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下/上影=多/空拒绝，须主动买卖流同向确认方向，避免接飞刀与假影线 | 5m, 15m, 1h, 4h | 关键位长影线拒绝/方向选择 | active |
| `pinbar_delta_reject_v2` | 微观结构/订单流量能族 | 离散/连续 | 长下影=多头拒绝，叠加主动买量确认吃事件后动量延续 | 5m, 15m, 1h, 4h | 关键支撑/阻力插针拒绝 | active |
| `pinbar_delta_reject_v3` | 微观结构/订单流量能族 | 离散/连续 | 长下/上影线=多/空拒绝，叠加主动买卖方向过滤假信号，沿方向共振进场吃 | 5m, 15m, 1h, 4h | 关键支撑/阻力插针拒绝 | active |
| `pinbar_delta_reject_v3_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下影=多头拒绝下跌，且当根主动买量转正确认承接，过滤纯影线噪音，极窄 | 5m, 15m, 1h, 4h | 关键位拒绝/插针 | active |
| `pinbar_delta_reject_v4` | 微观结构/订单流量能族 | 离散/连续 | 长下影刺穿近期低点但主动买量转正=杠杆清算耗竭后多头拒绝下跌，顺势接刀 | 5m, 15m, 1h, 4h | 关键支撑/阻力插针拒绝（扫止损后收回） | active |
| `pinbar_fakey_rejection_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线=价格拒绝，收盘回收半幅之上同向共振，吃假突破反转爆发 | 5m, 15m, 1h, 4h | 插针反转/波动扩张初期 | active |
| `pinbar_flow_confirm_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线拒绝+趋势同向+CVD方向确认，过滤假信号吃干净波段 | 5m, 15m, 1h, 4h | 波动扩张初期 | active |
| `pinbar_flow_reject_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下影=多头拒绝下跌，主动买流+CVD确认后进场吃爆发 | 5m, 15m, 1h, 4h | 回调末端/支撑阻力拒绝 | active |
| `pinbar_flow_rejection_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线订单流拒绝+主动买卖流同向激增+CVD回升=拒绝下跌/上涨，抓插 | 5m, 15m, 1h, 4h | 关键支撑/阻力插针拒绝 | active |
| `pinbar_flow_rejection_v2` | 微观结构/订单流量能族 | 离散/连续 | 长下影=多头拒绝下跌，叠加当根主动买盘(taker_delta>0)确 | 5m, 15m, 1h, 4h | 插针反转/波动扩张初期 | active |
| `pinbar_liquidity_reclaim_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线拒绝+放量确认=流动性猎杀完成,收盘回结构内反向入场,窄损宽盈 | 5m, 15m, 1h, 4h | 扫流动性后的单根拒绝(区间边缘插针回收) | active |
| `pinbar_liquidity_reject_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下影=多头拒绝下跌，CVD拐头确认拒止有效，顺趋势方向抓爆发 | 5m, 15m, 1h, 4h | 趋势回撤末端长影线拒绝 | active |
| `pinbar_rejection_cvd_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下/上影线=多/空拒绝下跌，趋势同向且CVD确认时进场吃爆发 | 5m, 15m, 1h, 4h | 关键位长影线拒绝 | active |
| `pinbar_rejection_cvd_v2` | 微观结构/订单流量能族 | 离散/连续 | 长下影=多头拒绝下跌,趋势同向共振+CVD确认时进场吃爆发 | 5m, 15m, 1h, 4h | 波动扩张初期长影线拒绝 | active |
| `pinbar_rejection_flow_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线=多空一方拒绝，叠加主动买卖流同向确认，过滤假针吃爆发 | 5m, 15m, 1h, 4h | 关键支撑阻力附近拒绝 | active |
| `pinbar_rejection_taker_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线=流动性猎杀后拒绝，taker_delta确认主动买卖方向+cv | 5m, 15m, 1h, 4h | 波动扩张初期或恐慌插针后动量延续 | active |
| `pinbar_rejection_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下影=多头拒绝下跌，趋势同向共振时进场吃爆发大波段 | 5m, 15m, 1h, 4h | 波动扩张初期 | active |
| `pinbar_rejection_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下影线 = 流动性扫荡后反转确认，结合价格趋势同向进场 | 5m, 15m, 1h, 4h | vol_squeeze | active |
| `pinbar_rejection_v2` | 微观结构/订单流量能族 | 离散/连续 | 长影线拒绝=市场消化极端价格后反转,窄止损截断亏损,趋势同向共振捕捉爆 | 5m, 15m, 1h, 4h | 趋势回调末端或震荡区间边缘 | active |
| `pinbar_rejection_v2_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下影线=多头拒绝下跌趋势同向共振 | 5m, 15m, 1h, 4h | 波动扩张初期 | active |
| `pinbar_rejection_v3` | 微观结构/订单流量能族 | 离散/连续 | 长影线拒绝+量价配合+CVD不背离=高概率反转形态，窄止损放止盈追求高 | 5m, 15m, 1h, 4h | 关键支撑阻力位的流动性扫荡 | active |
| `pinbar_rejection_v4` | 微观结构/订单流量能族 | 离散/连续 | 长下影=多头拒绝下跌，趋势同向共振时进场吃爆发 | 5m, 15m, 1h, 4h | 波动扩张初期 | active |
| `pinbar_rejection_v5` | 微观结构/订单流量能族 | 离散/连续 | 长下影=多头拒绝下跌，趋势同向共振时进场吃爆发 | 5m, 15m, 1h, 4h | 波动扩张初期 | active |
| `pinbar_rejection_v6` | 微观结构/订单流量能族 | 离散/连续 | 长下影=多头拒绝下跌,趋势同向共振时进场吃爆发;长上影同理做空 | 5m, 15m, 1h, 4h | 波动扩张初期 | active |
| `pinbar_rejection_v7` | 微观结构/订单流量能族 | 离散/连续 | 长下影=多头拒绝下跌，趋势同向共振时进场吃爆发 | 5m, 15m, 1h, 4h | 波动扩张初期 | active |
| `pinbar_taker_confirm_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下影=多头拒绝下跌，主动买流同向确认时进多吃爆发，组合价格行为+订单 | 5m, 15m, 1h, 4h | 回调末端/支撑阻力位拒绝 | active |
| `pinbar_taker_reject_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下影=多头拒绝下跌，叠加taker主动买量确认吸收，趋势同向共振进场 | 5m, 15m, 1h, 4h | 波动扩张初期（插针拒绝后趋势同向） | active |
| `pinbar_taker_rejection_v1` | 微观结构/订单流量能族 | 离散/连续 | 单根长下影=多头拒绝下跌，须taker_delta主动买量转正(订单流 | 5m, 15m, 1h, 4h | 关键位长影线拒绝 + 主动买卖流共振 | active |
| `pinbar_taker_rejection_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下影+主动买盘=多头拒绝下跌，与趋势同向共振进场 | 5m, 15m, 1h, 4h | 区间震荡假突破后反转 | active |
| `pinbar_taker_rejection_v2` | 微观结构/订单流量能族 | 离散/连续 | 长影线拒绝+当根主动买卖流同向吸收=多头(空头)拒绝下跌(上涨),趋势 | 5m, 15m, 1h, 4h | 恐慌插针反弹/波动扩张初期 | active |
| `pinbar_taker_rejection_v3` | 微观结构/订单流量能族 | 离散/连续 | 长影线=价格拒绝,叠加主动买卖方向确认=高胜率反转扳机 | 5m, 15m, 1h, 4h | 关键位长影线拒绝+主动买卖确认 | active |
| `pinbar_taker_rejection_v4` | 微观结构/订单流量能族 | 离散/连续 | 长下影=价格拒绝下跌且当根主动买量转正=多头承接，趋势同向共振进场吃爆 | 5m, 15m, 1h, 4h | 回踩趋势线后的长影拒绝 | active |
| `pinbar_trend_bands_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线拒绝+EMA200趋势过滤+布林带边界确认=高胜率反转切入点 | 5m, 15m, 1h, 4h | 趋势回调至布林带边界出现反转K线 | active |
| `pinbar_trend_filter_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线=多头/空头拒绝，EMA趋势同向共振过滤假信号，捕捉流动性猎杀后 | 5m, 15m, 1h, 4h | 趋势回调/反弹阶段 | active |
| `pinbar_volume_rejection_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线+放量拒绝+价格趋势共振，捕捉关键支撑/阻力位的震荡反转机会 | 5m, 15m, 1h, 4h | 震荡市中的流动性猎杀后反弹 | active |
| `pinbar_volume_rejection_v2` | 微观结构/订单流量能族 | 离散/连续 | 长影线拒绝+放量确认=订单流反转，吃极端恐慌反弹 | 5m, 15m, 1h, 4h | 恐慌插针/趋势反转初期 | active |
| `pinbar_volume_rejection_v3` | 微观结构/订单流量能族 | 离散/连续 | 长影线拒绝+放量+趋势同向=机构拒绝价位,吃爆发主升浪 | 5m, 15m, 1h, 4h | 波动扩张初期方向拒绝 | active |
| `pinbar_wick_continuation_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下/上影=多空拒绝反向，趋势同向共振时进场吃爆发延续 | 5m, 15m, 1h, 4h | 趋势中途回踩拒绝 | active |
| `pinbar_wick_rejection_taker_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下影=价格拒绝下跌，叠加当根主动买量>0过滤假插针，只进被订单流确认 | 5m, 15m, 1h, 4h | 关键支撑/阻力位长影线拒绝对抗（插针测底/测顶） | active |
| `pinbar_wick_rejection_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线=价格被拒绝，回调趋势方向进场吃爆发；lookback内高低点确 | 5m, 15m, 1h, 4h | 波动扩张初期/趋势延续段 | active |
| `pinbar_wick_rejection_v2` | 微观结构/订单流量能族 | 离散/连续 | 长下影线(>2.5倍实体)=多头拒绝下跌止损猎杀完成，配合lookba | 5m, 15m, 1h, 4h | 波动扩张初期/恐慌插针后反转 | active |
| `pivot_break_cvd_flow_v1` | 微观结构/订单流量能族 | 离散/连续 | 滚动高低点突破+CVD同向资金流确认=真突破，过滤无flow配合的假突 | 5m, 15m, 1h, 4h | 波动率扩张初期(vol_expand)/真突破 | active |
| `pressure_cooker_squeeze_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动率极低收缩(ATR归一化区间极窄)时，CVD净方向暗示突破方向，双 | 5m, 15m, 1h, 4h | 低波动压缩盘整后即将突破 | active |
| `price_cvd_divergence_fade_v1` | 微观结构/订单流量能族 | 离散/连续 | 价创新高但收盘更低且cvd_norm走低=主动流背离假突破,反向fad | 5m, 15m, 1h, 4h | 震荡/假突破猎杀区间 | active |
| `price_cvd_divergence_v1` | 微观结构/订单流量能族 | 离散/连续 | 价创新高而cvd_norm从峰值腰斩=主动流背离假突破，反向抓反转赔率 | 5m, 15m, 1h, 4h | 顶部派发/底部恐慌后的背离反转 | active |
| `price_vol_divergence_fade_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格新高+量缩+CVD背离=假突破，反向进场捕捉崩塌主跌浪；反向同理做 | 5m, 15m, 1h, 4h | 趋势末期/假突破前夕 | active |
| `pullback_flow_continuation_v1` | 微观结构/订单流量能族 | 离散/连续 | 上升趋势回踩中CVD由负转正=抄底资金回流，顺势续多，止损窄止盈宽 | 5m, 15m, 1h, 4h | 强趋势中的小幅回调 | active |
| `range_breakout_vol_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格突破近期区间+放量确认=有效突破，窄区间突破配高赔率追趋势，区别于 | 5m, 15m, 1h, 4h | 区间突破/趋势启动 | active |
| `range_compression_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | 双触边界确认区间+放量突破=有效突破，窄止损于区间内，赔率来自区间宽度 | 5m, 15m, 1h, 4h | 区间震荡后方向选择 | active |
| `range_compression_thrust_v1` | 微观结构/订单流量能族 | 离散/连续 | 区间压缩后放量突破边界=真突破，顺势吃爆发主升浪 | 5m, 15m, 1h, 4h | 波动率压缩末端向扩张切换 | active |
| `range_cvd_fade_v1` | 微观结构/订单流量能族 | 离散/连续 | 突破但CVD背离=假突破，回归区间内做反转，专为压掉追突破假信号 | 5m, 15m, 1h, 4h | 区间突破假突破，量能/CVD未确认 | active |
| `range_expansion_continuation_v1` | 微观结构/订单流量能族 | 离散/连续 | 只认波动率真实扩张且收盘强烈站向一方的bar，顺势吃爆发主升浪，回避毛 | 5m, 15m, 1h, 4h | 波动率扩张初期（range expansion 放量突破） | active |
| `range_fakeout_revert_v1` | 微观结构/订单流量能族 | 离散/连续 | 刺破区间后收盘回区间内部=假突破，反向吃回归，窄损宽盈控震荡市回撤 | 5m, 15m, 1h, 4h | 区间震荡假突破 | active |
| `rsi_cvd_reversion_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | RSI超卖给方向，CVD由负转正过滤假反弹，双信号压掉震荡市假信号 | 5m, 15m, 1h, 4h | 区间震荡超卖反弹（gate=RSI超卖 + filter=CVD转正） | active |
| `session_liquidity_sweep_v1` | 微观结构/订单流量能族 | 离散/连续 | UTC 00:00/08:00 机构结算窗前后流动性真空，价格假突破后 | 5m, 15m, 1h, 4h | 震荡市/状态转换期 | active |
| `session_volume_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | 开盘时段放量突破=机构进场确认，跟随吃日内大波动段 | 5m, 15m, 1h, 4h | 时段突破/机构进场 | active |
| `shadow_pattern_confluence_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线拒绝+趋势方向共振+量能确认=双层过滤压制假信号，窄损宽盈让大赔 | 5m, 15m, 1h, 4h | 趋势回调后的单针拒绝反转点 | active |
| `squeeze_break_cvd_confirm_v1` | 微观结构/订单流量能族 | 离散/连续 | 布林挤压释放+价破区间+CVD同向激增=真突破，过滤震荡毛刺，放开止盈 | 5m, 15m, 1h, 4h | 波动率压缩（带宽低分位）后放量突破的扩张初期 | active |
| `squeeze_break_cvd_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动率压缩(标准差坍缩)后放量突破，cvd同向确认真突破才入场，专吃挤 | 5m, 15m, 1h, 4h | vol_squeeze压缩末端向vol_expand切换 | active |
| `squeeze_breakout_cvd_v1` | 微观结构/订单流量能族 | 离散/连续 | 压缩态突破+CVD同向放量确认真突破，避假突破毛刺 | 5m, 15m, 1h, 4h | 波动率压缩后扩张初期(低波动→突破) | active |
| `squeeze_breakout_gate_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动率压缩后首次突破捕捉爆发主升浪，状态edge数据显示vol_squ | 5m, 15m, 1h, 4h | vol_squeeze→vol_expand过渡期 | active |
| `squeeze_breakout_trigger_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动率挤压后突破=价格脱离压缩区间的爆发时刻，双向捕捉真假突破 | 5m, 15m, 1h, 4h | 低波动盘整后突破 | active |
| `squeeze_breakout_vol_v1` | 微观结构/订单流量能族 | 离散/连续 | BB带宽极窄压缩后价格放量突破上轨=波动率扩张启动，顺势吃主升浪 | 5m, 15m, 1h, 4h | 波动率收缩后扩张初期 | active |
| `squeeze_coil_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动压缩后放量突破+CVD同向确认为真突破，顺势捕捉主升浪(对应sta | 5m, 15m, 1h, 4h | 波动率压缩末期转扩张(vol_squeeze→vol_expand) | active |
| `squeeze_cvd_break_v1` | 微观结构/订单流量能族 | 离散/连续 | 滚动标准差收缩(挤压)后破位,叠加CVD同向激增确认真突破,放开止盈抓 | 5m, 15m, 1h, 4h | 波动率压缩末段→扩张(vol_squeeze) | active |
| `squeeze_cvd_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | 布林带宽压缩后放量突破且CVD同向确认=真突破，窄止损放开止盈吃主升浪 | 5m, 15m, 1h, 4h | 波动率挤压释放初期 | active |
| `squeeze_cvd_breakout_v2` | 微观结构/订单流量能族 | 离散/连续 | 用高低区间压缩度识别波动率挤压，突破须有cvd_norm同向激增+ta | 5m, 15m, 1h, 4h | 波动挤压后扩张初期（带宽压缩释放） | active |
| `squeeze_cvd_breakout_v2_v1` | 微观结构/订单流量能族 | 离散/连续 | 布林挤压低波后用CVD同向激增确认真突破，过滤无flow配合的毛刺假突 | 5m, 15m, 1h, 4h | 波动率压缩释放初期（Squeeze→扩张） | active |
| `squeeze_cvd_breakout_v3` | 微观结构/订单流量能族 | 离散/连续 | 布林带宽压缩(标准差近N期最低)后放量突破上轨且cvd_norm同向激 | 5m, 15m, 1h, 4h | 波动挤压后扩张初期(vol_squeeze→vol_expand) | active |
| `squeeze_cvd_expand_v1` | 微观结构/订单流量能族 | 离散/连续 | 带宽压缩判定区间态，释放时放量突破+CVD同向=挤压爆发，放开止盈吃整 | 5m, 15m, 1h, 4h | 波动率挤压释放初期 | active |
| `squeeze_cvd_expand_v2` | 微观结构/订单流量能族 | 离散/连续 | 波动率压缩后首次扩张+CVD方向确认=真突破信号，避免假突破磨损 | 5m, 15m, 1h, 4h | 波动率压缩→扩张过渡 | active |
| `squeeze_cvd_ignition_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 用多窗极差比识别挤压，仅当CVD同向激增才点火，规避震荡假毛刺 | 5m, 15m, 1h, 4h | 波动率压缩（挤压）后的真实方向释放（区间收窄+突破+CVD确认） | active |
| `squeeze_cvd_release_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动率挤压后首次方向突破且CVD同向=真释放，捕捉压缩后爆发主升浪，杜 | 5m, 15m, 1h, 4h | vol_squeeze压缩末端向vol_expand过渡 | active |
| `squeeze_cvd_thrust_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动率挤压(gate)+CVD同向放量确认(filter)，只做真突破 | 5m, 15m, 1h, 4h | 波动率压缩末期(bollinger/ATR挤压) | active |
| `squeeze_cvd_thrust_v2` | 微观结构/订单流量能族 | 离散/连续 | 窄幅压缩后放量突破+CVD同向发散=真突破，顺势吃整段 | 5m, 15m, 1h, 4h | 波动率压缩末期向扩张过渡 | active |
| `squeeze_delta_break_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动率压缩识别+放量突破+CVD确认=经典 squeeze break | 5m, 15m, 1h, 4h | 低波动压缩后放量突破 | active |
| `squeeze_delta_ignition_v1` | 微观结构/订单流量能族 | 离散/连续 | 布林带宽度历史低位(挤压成型)+收盘价突破轨道+Delta同向确认+C | 5m, 15m, 1h, 4h | 极度波动率压缩后的方向性选择 | active |
| `squeeze_delta_ignition_v2_v1` | 微观结构/订单流量能族 | 离散/连续 | 布林挤压+CVD主动买盘同向激增=真突破确认，避开假突破扫损，放开止盈 | 5m, 15m, 1h, 4h | 波动压缩后放量突破初期 | active |
| `squeeze_directional_expand_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | BB带宽压缩后首次放量突破+CVD+Taker同向确认=波动率扩张真突 | 5m, 15m, 1h, 4h | 波动率压缩后扩张 | active |
| `squeeze_expansion_entry_v1` | 微观结构/订单流量能族 | 离散/连续 | BB带宽收缩+ATR分位突破确认真突破，避免假突破磨损 | 5m, 15m, 1h, 4h | 波动率压缩→扩张切换初期 | active |
| `squeeze_flow_detonator_v1` | 微观结构/订单流量能族 | 离散/连续 | 布林带宽低分位挤压+放量+taker_delta和CVD同向确认=真突 | 5m, 15m, 1h, 4h | 波动率压缩→扩张初期 | active |
| `squeeze_flow_gate_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 布林压缩识别蓄势+cvd方向门过滤假突破，只吃波动率释放+资金流共振的 | 5m, 15m, 1h, 4h | 波动率压缩后释放 | active |
| `squeeze_ignition_flow_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动率挤压(vol_squeeze状态)后突破+CVD同向确认=真突破 | 5m, 15m, 1h, 4h | 波动压缩末期/爆发前夜 | active |
| `squeeze_mom_break_v1` | 微观结构/订单流量能族 | 离散/连续 | 挤压后放量突破顺动量,配合窄止损抓爆发主升浪 | 5m, 15m, 1h, 4h | 波动率压缩末期的方向选择(vol_squeeze→vol_expand) | active |
| `squeeze_momentum_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动挤压→放量突破+CVD同向=真突破确认；窄止损在挤压区间外，趋势延 | 5m, 15m, 1h, 4h | 低波动压缩后方向选择 | active |
| `squeeze_momentum_breakout_v2` | 微观结构/订单流量能族 | 离散/连续 | BB收窄入KC=经典squeeze信号，压缩后爆发概率高；要求方向确认 | 5m, 15m, 1h, 4h | 波动压缩收敛态（布林带收入凯特纳通道内） | active |
| `squeeze_momentum_pulse_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动率压缩后放量突破+CVd同向确认=真突破概率高；双重条件过滤假突破 | 5m, 15m, 1h, 4h | 波动率压缩后扩张初期 | active |
| `squeeze_release_brk_v1` | 微观结构/订单流量能族 | 离散/连续 | 布林带宽突破叠加N根高低点破位双确认，专吃压缩后主升浪 | 5m, 15m, 1h, 4h | 波动率压缩后扩张释放 | active |
| `squeeze_release_momentum_v1` | 微观结构/订单流量能族 | 离散/连续 | 压缩期窄幅波动+放量突破=波动率扩张初期动量，窄止损于压缩区间外，赔率 | 5m, 15m, 1h, 4h | 低波动压缩后放量突破 | active |
| `squeeze_release_vol_v1` | 微观结构/订单流量能族 | 离散/连续 | 压缩态放量突破=波动率扩张主升浪启动；窄止损=突破位回测即可止损，目标 | 5m, 15m, 1h, 4h | 波动率压缩→扩张切换期（布林带收窄后放量突破） | active |
| `squeeze_taker_thrust_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动率挤压末端放量+Taker同向激增=真突破确认，顺势吃主升浪 | 5m, 15m, 1h, 4h | 波动率压缩→扩张过渡(vol_expand PF=5.9) | active |
| `squeeze_thrust_cvd_confirm_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动率挤压后仅当CVD与主动买卖流同向激增才确认真突破,过滤假突破挤出 | 5m, 15m, 1h, 4h | 波动率挤压末期→扩张突破(bollinger/ATR压缩后真突破) | active |
| `sweep_absorb_cvd_v1` | 微观结构/订单流量能族 | 离散/连续 | 刺穿近期高低点猎杀止损后快速收回+主动流反转确认，抓清扫后均值回归，止 | 5m, 15m, 1h, 4h | 区间震荡市的流动性扫荡后反转 | active |
| `sweep_absorption_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格扫荡近期极值后长影线吸收拒绝+CVD反向确认=流动性猎杀后反转，窄 | 5m, 15m, 1h, 4h | 区间震荡/均值回归 | active |
| `sweep_cvd_div_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格扫新低/新高触发止损猎杀，但CVD未同步创新低/高=假突破背离，t | 5m, 15m, 1h, 4h | 区间震荡扫流动性后反转 | active |
| `sweep_cvd_divergence_fade_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格扫穿前期流动性边界但CVD不确认(背离)即判定止损猎杀陷阱，反向回 | 5m, 15m, 1h, 4h | 区间震荡/vol_squeeze扫荡回收段 | active |
| `sweep_cvd_divergence_reclaim_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格扫新低但cvd不新低=CVD底背离回收,确认反转方向反手 | 5m, 15m, 1h, 4h | 区间震荡扫荡后反转 | active |
| `sweep_cvd_divergence_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格扫荡前低但CVD未新低=空头力量枯竭背离，反转吃反弹；纯价格+CV | 5m, 15m, 1h, 4h | 区间震荡扫荡(liquidity sweep) | active |
| `sweep_cvd_divergence_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格扫新高低但CVD背离=止损猎杀假突破，反向均值回归 | 5m, 15m, 1h, 4h | 区间扫荡反转(流动性猎杀后) | active |
| `sweep_cvd_divergence_v2` | 微观结构/订单流量能族 | 离散/连续 | 价格刺穿近期高低点扫流动性止损，但CVD未同步创新低(背离)并回收，确 | 5m, 15m, 1h, 4h | 流动性扫荡后的反转区间(止损猎杀区) | active |
| `sweep_cvd_divergence_v3` | 微观结构/订单流量能族 | 离散/连续 | 价格扫新低但CVD未新低=背离衰竭，均值回归做多 | 5m, 15m, 1h, 4h | vol_squeeze 区间震荡 | active |
| `sweep_cvd_divergence_v4` | 微观结构/订单流量能族 | 离散/连续 | 价格扫荡前低但 CVD 未创新低=主动卖压耗尽背离，反转均值回归，控震 | 5m, 15m, 1h, 4h | 区间震荡扫荡（Range Regime） | active |
| `sweep_cvd_divergence_v5` | 微观结构/订单流量能族 | 离散/连续 | 价格刺穿近期极值(扫流动性)但CVD未确认(背离)，回撤收线即反向吃猎 | 5m, 15m, 1h, 4h | 区间震荡扫止损后反转 | active |
| `sweep_cvd_reclaim_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | Spring/Upthrust假突破结构+CVD主动流反向=止损猎杀完 | 5m, 15m, 1h, 4h | 区间边界流动性扫荡收回+CVD反向确认 | active |
| `sweep_cvd_reclaim_v2` | 微观结构/订单流量能族 | 离散/连续 | 刺穿前区间边界但收盘收回+cvd反向拐头=止损猎杀完成，反向吃回归 | 5m, 15m, 1h, 4h | 区间震荡边缘流动性扫荡(Spring/Upthrust) | active |
| `sweep_cvd_reclaim_v3` | 微观结构/订单流量能族 | 离散/连续 | 插针扫穿区间极值后收回且CVD确认方向=假突破猎杀反转 | 5m, 15m, 1h, 4h | 区间震荡边缘流动性扫荡 | active |
| `sweep_cvd_reclaim_v4` | 微观结构/订单流量能族 | 离散/连续 | 扫荡止损流动性后+CVD买压同向确认回收=假突破反转扳机,吃区间反转高 | 5m, 15m, 1h, 4h | 区间震荡边缘流动性扫荡(假突破猎杀) | active |
| `sweep_cvd_reclaim_v5` | 微观结构/订单流量能族 | 离散/连续 | 插针扫止损后收回区间且CVD转正=空方耗尽，反向吃反弹；震荡市低回撤， | 5m, 15m, 1h, 4h | 区间边缘流动性扫荡后回收 | active |
| `sweep_cvd_reclaim_v6` | 微观结构/订单流量能族 | 离散/连续 | 扫流动性后CVD确认回补方向，吃猎杀回摆 | 5m, 15m, 1h, 4h | 区间震荡扫止损后回补(流动性猎杀) | active |
| `sweep_cvd_reclaim_v7` | 微观结构/订单流量能族 | 离散/连续 | 扫流动性创极值后CVD同向回收=机构重新定价，极窄止损截断假突破反向吃 | 5m, 15m, 1h, 4h | 震荡蓄势后的流动性扫荡反转 | active |
| `sweep_cvd_reclaim_v8` | 微观结构/订单流量能族 | 离散/连续 | 价格刺穿近期极值扫止损后迅速回收，CVD确认回收方向才反向入场，捕捉机 | 5m, 15m, 1h, 4h | 区间震荡边缘的流动性猎杀后复位 | active |
| `sweep_cvd_reversal_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 流动性扫荡制造插针+CVD背离确认主动卖压耗竭=干净反转信号 | 5m, 15m, 1h, 4h | 区间震荡与趋势回撤均适用 | active |
| `sweep_cvd_squeeze_detonator_v1` | 微观结构/订单流量能族 | 离散/连续 | 识别扫荡区间末端低波+极度恐慌清算耗竭后反向入场放量离突爆发 | 5m, 15m, 1h, 4h | 波动率极度收缩+清算耗尽后震荡离厂爆发 | active |
| `sweep_fade_cvd_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格刺穿近期极值后回撤(扫止损)+CVD背离确认，反向吃均值回归 | 5m, 15m, 1h, 4h | 区间震荡市的流动性扫荡假突破 | active |
| `sweep_pinbar_reject_v1` | 微观结构/订单流量能族 | 离散/连续 | 刺穿区间后长影线拒绝=流动性扫荡猎杀，反向吃回归 | 5m, 15m, 1h, 4h | 区间震荡扫单末期 | active |
| `sweep_reclaim_delta_v1` | 微观结构/订单流量能族 | 离散/连续 | 扫荡止损猎杀+主动买盘回归双确认，窄止损抓插针反弹的非对称结构 | 5m, 15m, 1h, 4h | 区间震荡边缘流动性扫荡后回收 | active |
| `sweep_reclaim_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 多根条件价格结构(D-012示例类)：区间边界止损猎杀+当根收回+量能 | 5m, 15m, 1h, 4h | 区间边缘流动性扫荡：插针刺穿W期高低点且当根收回（spring/upthrust） | active |
| `sweep_reclaim_revert_v1` | 微观结构/订单流量能族 | 离散/连续 | 刺穿前期低点猎止损后长下影收复=空头力竭，反向做多抓反弹爆发，窄损宽盈 | 5m, 15m, 1h, 4h | 区间震荡/扫荡末期 | active |
| `sweep_reclaim_taker_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格刺穿近期极值扫流动性后回缩，须回缩根主动流+CVD同向确认才反向入 | 5m, 15m, 1h, 4h | 流动性扫荡后回缩反转 | active |
| `sweep_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格刺穿近期高低点扫流动性后收盘回区间内，捕捉猎杀反转，极窄止损截断亏 | 5m, 15m, 1h, 4h | 区间震荡/扫荡止损猎杀反转 | active |
| `sweep_reversal_wick_v1` | 微观结构/订单流量能族 | 离散/连续 | 刺穿前swing极值后长影线拒绝并收回=流动性猎杀反转，窄损高赔率 | 5m, 15m, 1h, 4h | 区间震荡扫流动性后 | active |
| `sweep_reversal_wick_v2` | 微观结构/订单流量能族 | 离散/连续 | 刺穿近期高低点猎杀止损后长影线回收=流动性扫荡反转，窄止损截断、放利润 | 5m, 15m, 1h, 4h | 趋势回撤/区间边界流动性扫荡 | active |
| `sweep_taker_revert_v1` | 微观结构/订单流量能族 | 离散/连续 | 扫荡止损流动性后主动买盘回流确认假突破,吃反转赔率 | 5m, 15m, 1h, 4h | 流动性扫荡后的反转窗口(区间/震荡) | active |
| `sweep_volatility_reclaim_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 扫描前窗口插针刺破但立即收回造成的清算耗竭，做反向回归获取波段利润。 | 5m, 15m, 1h, 4h | 震荡区间扫荡后清理止损反向 | active |
| `sweep_wick_revert_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格刺穿近期极值扫流动性后长影线拒绝，且主动买卖流同向确认，吃猎杀后的 | 5m, 15m, 1h, 4h | 流动性扫荡（止损猎杀）后的反向爆发初期 | active |
| `swing_absorption_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | swing附近长影线=多空主力交锋，伴随放量+价格快速收回=机构吸收确 | 5m, 15m, 1h, 4h | 趋势回调中的关键位支撑/阻力 | active |
| `taker_absorp_wick_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下/上影线=多/空拒绝，主动买卖流同向吸收确认拒绝有效 | 5m, 15m, 1h, 4h | 波动扩张初期插针 | active |
| `taker_absorption_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | 关键位放量突破且taker_delta同向激增=真突破确认，窄止损吃主 | 5m, 15m, 1h, 4h | 区间震荡后放量突破+主动买卖流确认 | active |
| `taker_absorption_edge_v1` | 微观结构/订单流量能族 | 离散/连续 | 放量长影线实体小+主动买卖单极度不平衡但价格未跟随=大单被吸收/冰山单 | 5m, 15m, 1h, 4h | 关键支撑/阻力位·量价背离吸筹 | active |
| `taker_absorption_fade_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 大主动买卖量被微小实体吸收=被动方承接/派发完成，反向捕捉伪突破回马枪 | 5m, 15m, 1h, 4h | 区间震荡边缘/流动性扫荡后 | active |
| `taker_absorption_flip_v1` | 微观结构/订单流量能族 | 离散/连续 | 大成交量小实体=大单吸收，taker_delta转向+cvd确认捕捉反 | 5m, 15m, 1h, 4h | 趋势回撤吸收期 | active |
| `taker_absorption_flip_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | taker异向巨幅反转后与CVD背离为反转信号 | 5m, 15m, 1h, 4h | vol_squeeze | active |
| `taker_absorption_reclaim_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 区间边界长影线+主动流反向吸收=止损猎杀完成，顺应机构回收流动性方向进 | 5m, 15m, 1h, 4h | 关键支阻位的流动性扫荡后主动买卖单吸收反转 | active |
| `taker_absorption_rejection_v2_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下影+主动买盘delta为正=清算耗竭后absorption反弹，趋 | 5m, 15m, 1h, 4h | 恐慌插针/杠杆清算后的流动性低点 | active |
| `taker_absorption_rejection_v3_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下影=价格拒绝下跌，taker_delta转正=真实主动买盘吸收抛压 | 5m, 15m, 1h, 4h | 恐慌插针/关键支撑的订单流拒绝（影线+主动买流共振） | active |
| `taker_absorption_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格新低但主动买量净流入=下方absorption拒跌，捕捉均值反弹 | 5m, 15m, 1h, 4h | 恐慌下跌末端/清算插针 | active |
| `taker_absorption_reversal_v10` | 微观结构/订单流量能族 | 离散/连续 | taker_delta极端放大但价格未动=大单吸收完成，反转启动前的静 | 5m, 15m, 1h, 4h | 震荡市/回调末期 | active |
| `taker_absorption_reversal_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 价跌但主动买占比激增=大单吸收恐慌盘，delta背离逆向反转，止损极窄 | 5m, 15m, 1h, 4h | 急跌/急涨后筹码吸收区 | active |
| `taker_absorption_reversal_v2` | 微观结构/订单流量能族 | 离散/连续 | 主动卖单巨大但价格上收(多头吸收)/主动买单巨大但价格下收(空头吸收) | 5m, 15m, 1h, 4h | 关键位流动性扫荡后吸收反转 | active |
| `taker_absorption_reversal_v3` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高但主动买单被大量吸收(taker_delta反向巨大)且CV | 5m, 15m, 1h, 4h | 趋势末端/关键位扫荡 | active |
| `taker_absorption_reversal_v4` | 微观结构/订单流量能族 | 离散/连续 | 长下影=多头拒绝下跌，主动买量差转正确认吸收完成，顺趋势方向抄恐慌底 | 5m, 15m, 1h, 4h | 恐慌插针后的杠杆清算耗竭 | active |
| `taker_absorption_reversal_v5` | 微观结构/订单流量能族 | 离散/连续 | 大额主动买卖被吸收(cvd反向)=机构对手盘埋伏,价格反转概率高 | 5m, 15m, 1h, 4h | 恐慌超卖/逼空顶部 | active |
| `taker_absorption_reversal_v6` | 微观结构/订单流量能族 | 离散/连续 | 价格创近期新低但主动买量(taker_delta)骤然转正且cvd_n | 5m, 15m, 1h, 4h | 急跌末段主动卖盘耗竭、恐慌插针反弹 | active |
| `taker_absorption_reversal_v7` | 微观结构/订单流量能族 | 离散/连续 | 新低下探却现净主动买流=杠杆清算耗竭/吸筹,抓恐慌反弹而非接刀 | 5m, 15m, 1h, 4h | 恐慌插针/波动挤压末端(vol_squeeze,PF=5.14) | active |
| `taker_absorption_reversal_v8` | 微观结构/订单流量能族 | 离散/连续 | 放量但实体极小=大单吸收，Taker翻向确认后反向，窄损放盈 | 5m, 15m, 1h, 4h | 趋势回撤大单吸收 | active |
| `taker_absorption_reversal_v9` | 微观结构/订单流量能族 | 离散/连续 | 放量但振幅收窄=大单吸收抛压，主动买卖流反向即反转起点，窄损宽盈 | 5m, 15m, 1h, 4h | 区间震荡/回撤末端大单吸收 | active |
| `taker_absorption_sweep_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 大主动买卖量差但CVD净流入温和+实体小=大单被吸收/冰山单防守，价格 | 5m, 15m, 1h, 4h | 关键位流动性扫荡/吸筹完成 | active |
| `taker_absorption_sweep_v1_v2` | 微观结构/订单流量能族 | 离散/连续 | 长影线+主动买卖量极大反向吸收=止损猎杀完成,主动流确认真吸筹而非被动 | 5m, 15m, 1h, 4h | 关键支撑/阻力附近的流动性扫荡 | active |
| `taker_absorption_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖量尖峰+价格吸收确认，捕捉大单吸收后的方向性突破 | 5m, 15m, 1h, 4h | 趋势中回调吸收 | active |
| `taker_break_confirm_v1` | 微观结构/订单流量能族 | 离散/连续 | 突破+主动买盘净额+资金流同向确认,过滤假突破吃主升浪 | 5m, 15m, 1h, 4h | 波动率扩张初期的真突破 | active |
| `taker_break_confirm_v2` | 微观结构/订单流量能族 | 离散/连续 | 收盘价突破N根区间且主动买卖量同向=真突破确认，顺势吃主升浪，仅双条件 | 5m, 15m, 1h, 4h | 波动率扩张突破初期 | active |
| `taker_breakout_confirm_v1` | 微观结构/订单流量能族 | 离散/连续 | 放量突破+N根高点+主动买流同向激增(cvd_norm同向)=真突破确 | 5m, 15m, 1h, 4h | 波动扩张初期(vol_expand真突破) | active |
| `taker_breakout_confirm_v2` | 微观结构/订单流量能族 | 离散/连续 | 突破N根高低点必须伴随主动买卖流净占比同向放大(真突破确认)，过滤无量 | 5m, 15m, 1h, 4h | 趋势启动/突破扩张期 | active |
| `taker_breakout_true_v1` | 微观结构/订单流量能族 | 离散/连续 | 价破N期高低点且主动买卖量占比同向激增=真实突破确认，过滤无量毛刺 | 5m, 15m, 1h, 4h | 波动扩张初期真突破 | active |
| `taker_burst_continuation_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 成交量突放+主动买卖流同向爆发+价格创新高，捕捉放量动量脉冲的启动点， | 5m, 15m, 1h, 4h | 放量脉冲启动的趋势段 | active |
| `taker_capitulation_rebound_v1` | 微观结构/订单流量能族 | 离散/连续 | 主动卖盘极端宣泄后当根买盘转正+cvd回升=抛压枯竭,吃恐慌插针高盈亏 | 5m, 15m, 1h, 4h | 极端恐慌插针/下跌末段 | active |
| `taker_capitulation_rebound_v2` | 微观结构/订单流量能族 | 离散/连续 | 累计主动卖量占比极端+反转K线=抛压耗尽反弹，专吃恐慌插针赔率 | 5m, 15m, 1h, 4h | 极度恐慌抛售末端 | active |
| `taker_capitulation_rebound_v3` | 微观结构/订单流量能族 | 离散/连续 | 放量抛售+长下影+主动卖盘衰竭并反转=恐慌底反弹，极窄止损吃均值反弹 | 5m, 15m, 1h, 4h | 恐慌抛售末端插针 | active |
| `taker_capitulation_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 窗口内净主动卖盘后单根主动买量激增+长下影=空头回补/吸筹反转，窄止损 | 5m, 15m, 1h, 4h | 下跌末段抛压耗竭后的主动买盘反转 | active |
| `taker_capitulation_spike_v1` | 微观结构/订单流量能族 | 离散/连续 | 主动卖量极端spike打出下影但CVD未崩=抛压耗竭,抄恐慌反弹 | 5m, 15m, 1h, 4h | 恐慌抛售插针末端(CVD未确认彻底崩塌) | active |
| `taker_cascade_absorb_v1` | 微观结构/订单流量能族 | 离散/连续 | 回撤期主动卖压后单根主动买量反超=大单吸收买方回归,顺势跟单 | 5m, 15m, 1h, 4h | 强趋势中健康回撤(trend_up/trend_down) | active |
| `taker_cascade_absorption_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | taker_delta sudden spike + cvd dive | 5m, 15m, 1h, 4h | orderflow_imbalance | active |
| `taker_cascade_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | 放量+主动买占比高+收盘突破近期区间+CVD确认=真突破，顺向吃爆发 | 5m, 15m, 1h, 4h | 放量突破初期 | active |
| `taker_cascade_regime_v1` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖量尖峰+CVD方向确认，捕捉机构资金流驱动的爆发行情 | 5m, 15m, 1h, 4h | vol_expand | active |
| `taker_cascade_shift_v1` | 微观结构/订单流量能族 | 离散/连续 | 最近N根taker相对历史均值的Z-score突变+放量=资金流方向性 | 5m, 15m, 1h, 4h | 趋势延续/动量转换期 | active |
| `taker_cascade_shift_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖量标准差激增+单边爆时=资金链迅速反转 | 5m, 15m, 1h, 4h | 订单流剧烈反转/波动率激增 | active |
| `taker_cascade_shift_v2_v1` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖流持续偏离+价格新高新低共振确认趋势延续，过滤假突破 | 5m, 15m, 1h, 4h | trend_up/trend_down | active |
| `taker_cascade_snapback_v1` | 微观结构/订单流量能族 | 离散/连续 | Taker卖出过度集中后CVD回转为买方所控，流动性耗尽后价格必然反弹 | 5m, 15m, 1h, 4h | orderflow_exhaustion_recovery | active |
| `taker_cascade_snapback_v2` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖流持续单向但价格无法创新高/低(gate)+价格反向(filt | 5m, 15m, 1h, 4h | 脉冲行情尾段主动方力竭 | active |
| `taker_climax_exhaustion_v1` | 微观结构/订单流量能族 | 离散/连续 | 放量+主动卖极致后delta翻正=抛压耗尽反转，专吃恐慌插针反弹，窄止 | 5m, 15m, 1h, 4h | 恐慌抛售末端/放量见底 | active |
| `taker_climax_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 结构门=价格无法创新高/低(耗竭)，过滤门=主动买卖流z-score极 | 5m, 15m, 1h, 4h | 极度超买/超卖耗竭(恐慌插针反弹) | active |
| `taker_climax_reversal_v2` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖流极端单边堆积于高低位=买盘/卖盘耗竭,反向吃恐慌反弹或脉冲回 | 5m, 15m, 1h, 4h | 放量脉冲末端(动量耗竭) | active |
| `taker_climax_reversal_v3` | 微观结构/订单流量能族 | 离散/连续 | 长影线拒绝+主动买卖流同向确认=脉冲衰竭反转，极窄止损截断亏损 | 5m, 15m, 1h, 4h | 极端恐慌/ euphoria 脉冲后的衰竭阶段 | active |
| `taker_climax_thrust_v1` | 微观结构/订单流量能族 | 离散/连续 | 放量+主动买卖同向+价格确认=动量脉冲，窄止损截断、trailing吃 | 5m, 15m, 1h, 4h | 放量动量脉冲爆发 | active |
| `taker_confirmed_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | 压缩后放量突破且主动买卖量同向激增=真突破确认，放开止盈吃主升浪 | 5m, 15m, 1h, 4h | 波动率压缩末期→扩张过渡 | active |
| `taker_cvd_breakout_confirm_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格突破N周期高低点时，若CVD归一化指标同步确认资金流向，则突破更可 | 5m, 15m, 1h, 4h | 波动扩张初期 | active |
| `taker_cvd_breakout_confirm_v2` | 微观结构/订单流量能族 | 离散/连续 | 放量突破+CVD同向激增=真突破确认，避开假突破，吃主升浪 | 5m, 15m, 1h, 4h | 波动扩张/趋势启动初期 | active |
| `taker_cvd_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | 价破区间且cvd_norm同向激增=真突破确认，过滤假突破，对应vol | 5m, 15m, 1h, 4h | 波动扩张/真突破 | active |
| `taker_cvd_breakout_v2` | 微观结构/订单流量能族 | 离散/连续 | 放量突破且cvd_norm同向激增=真突破确认，过滤无量假突破，顺势吃 | 5m, 15m, 1h, 4h | 波动率扩张初期/真突破 | active |
| `taker_cvd_breakout_v3` | 微观结构/订单流量能族 | 离散/连续 | 放量突破+CVD同向激增=真突破确认，过滤假突破毛刺 | 5m, 15m, 1h, 4h | 波动率扩张初期 | active |
| `taker_cvd_breakout_v4` | 微观结构/订单流量能族 | 离散/连续 | 放量突破且CVD同向激增=主动买卖流真突破确认，压掉假突破毛刺，顺突破 | 5m, 15m, 1h, 4h | 波动率扩张初期/真突破 | active |
| `taker_cvd_confluence_break_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | cvd_norm滚动累积与主动买卖量差同向放大=真突破确认，过滤影线/ | 5m, 15m, 1h, 4h | 波动扩张 + 主动买卖流确认突破 | active |
| `taker_cvd_divergence_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | cvd_norm走平而taker_delta异向冲击=流动性快速抽干后 | 5m, 15m, 1h, 4h | 波动率突破初期 | active |
| `taker_cvd_divergence_entry_v1` | 微观结构/订单流量能族 | 离散/连续 | taker_delta累积背离+价格新低未破，cvd_norm历史高位 | 5m, 15m, 1h, 4h | 波动率挤压爆发后的回调 | active |
| `taker_cvd_divergence_entry_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | taker_delta与cvd_norm同向背离=流动性耗尽反转；正背 | 5m, 15m, 1h, 4h | vol_expand, vol_squeeze | active |
| `taker_cvd_divergence_entry_v2` | 微观结构/订单流量能族 | 离散/连续 | CVD 归零回拉确认流动性耗尽，配合价格撤破前栏极值锁定低胜率陷阱 | 5m, 15m, 1h, 4h | 震荡市 CVD 极值反转 | active |
| `taker_cvd_divergence_fade_v1` | 微观结构/订单流量能族 | 离散/连续 | 价创新高而CVD净流背离走低=假突破，反向做回归，专吃诱多陷阱 | 5m, 15m, 1h, 4h | 假突破诱多/诱空（派发） | active |
| `taker_cvd_divergence_fade_v2` | 微观结构/订单流量能族 | 离散/连续 | 价创新高但滚动CVD走软=无真实买盘推升，做空猎杀假突破，止损极窄于刺 | 5m, 15m, 1h, 4h | 区间上沿假突破（价格新高而CVD净流入回落） | active |
| `taker_cvd_divergence_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高/低而CVD反向，识别假突破耗竭反转(极度恐慌均值反弹) | 5m, 15m, 1h, 4h | 价格极值+CVD背离反转 | active |
| `taker_cvd_divergence_v2` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高但cvd_norm不创新高=资金流不支持突破，反向做空 | 5m, 15m, 1h, 4h | 假突破识别/背离交易 | active |
| `taker_cvd_fvg_lipoison_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线+极度恐慌CVD背离+主动卖量枯竭三因子共振做多，方向相反做空 | 5m, 15m, 1h, 4h | 低波震荡+恐慌插针后流动性清算耗竭 | active |
| `taker_cvd_range_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格突破N根区间且CVD同向+主动买流确认=真突破，顺势吃主升浪避免假 | 5m, 15m, 1h, 4h | 波动扩张/趋势启动初期 | active |
| `taker_cvd_thrust_v1` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖流与CVD同向持续累加=真实资金推动，过滤无量毛刺，顺主升浪放 | 5m, 15m, 1h, 4h | 波动率扩张初期真突破 | active |
| `taker_cvd_thrust_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格脉冲+主动买卖同向+CVD确认=真突破，压掉弱信号 | 5m, 15m, 1h, 4h | 放量动量脉冲初期 | active |
| `taker_delta_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格突破N期高低点且主动买量占比同向激增=真突破确认,过滤无量毛刺 | 5m, 15m, 1h, 4h | 放量突破真突破段(主动买盘确认) | active |
| `taker_delta_divergence_fade_v1` | 微观结构/订单流量能族 | 离散/连续 | cvd_norm极值+价格未能新高/新低+taker_delta反转= | 5m, 15m, 1h, 4h | vol_squeeze | active |
| `taker_delta_divergence_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格新低而主动买量回升=抛压枯竭背离，吃恐慌反转后的非对称爆发，cvd | 5m, 15m, 1h, 4h | 下跌/上涨末端动能衰竭、价格创新低/高但主动买盘背离 | active |
| `taker_delta_divergence_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格新高而taker_delta为负 = 主动买入乏力，假突破背离 | 5m, 15m, 1h, 4h | 波动扩张初期 | active |
| `taker_delta_divergence_v2` | 微观结构/订单流量能族 | 离散/连续 | 价创新低但主动买量>卖量=底部吸收背离做多，价新高主动卖>买做空 | 5m, 15m, 1h, 4h | 吸筹/派发背离 | active |
| `taker_delta_exhaustion_fade_v1` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖量差耗尽+持续CVD背离为趋势反转预警 | 5m, 15m, 1h, 4h | 趋势末端流动性耗尽 | active |
| `taker_delta_exhaustion_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高但主动买量转负=派发耗尽，反向拦截衰竭拐点 | 5m, 15m, 1h, 4h | 脉冲行情尾段主动方力竭 | active |
| `taker_delta_momentum_burst_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | taker_delta捕捉主动买/卖盘的瞬时力量对比，爆发阈值过滤噪声 | 5m, 15m, 1h, 4h | 主动买卖量差瞬间爆发(>均值3倍)+CVD同向对齐的动量脉冲 | active |
| `taker_delta_momentum_ignition_v1` | 微观结构/订单流量能族 | 离散/连续 | taker_delta连续多根放大且加速=主动攻击型资金入场，捕捉动量 | 5m, 15m, 1h, 4h | 主动买卖流突然点火+持续加速+价格同步爆发 | active |
| `taker_delta_peak_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖力达到峰值后衰竭，配合cvd确认反向，捕捉动量耗尽后的反转 | 5m, 15m, 1h, 4h | 波动扩张末期/动量衰竭 | active |
| `taker_delta_reversal_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖量急转为空翻为反转信号 | 5m, 15m, 1h, 4h | orderflow_exhaustion_reversion | active |
| `taker_delta_surge_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | taker delta z-score极端+价格反转确认=情绪耗竭后的 | 5m, 15m, 1h, 4h | 极端情绪反转，taker流量耗竭 | active |
| `taker_div_cvd_snapback_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高/低但CVD反向=主动流背离,警惕诱多诱空后回摆 | 5m, 15m, 1h, 4h | 假突破配对震荡/扩张初期 | active |
| `taker_divergence_break_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格破位而CVD反向=假突破反手;同向=真突破确认,多指标合作过滤假信 | 5m, 15m, 1h, 4h | 波动率扩张/假突破识别 | active |
| `taker_divergence_exhaustion_v1` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖量与CVD背离为交易方向反转提供高质量入场信号 | 5m, 15m, 1h, 4h | vol_expand | active |
| `taker_divergence_fade_v1` | 微观结构/订单流量能族 | 离散/连续 | 价创新高而CVD背离走低=主动买盘枯竭假突破，逆向收割；仅在区间边缘触 | 5m, 15m, 1h, 4h | 假突破顶部/底部(区间边缘) | active |
| `taker_divergence_fade_v2` | 微观结构/订单流量能族 | 离散/连续 | 价创新高而主动买卖差转负=顶部派发背离，逆向吃回落 | 5m, 15m, 1h, 4h | 假突破背离(价创新高主动卖压) | active |
| `taker_divergence_rejection_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 捕捉‘价格创新高/低而 CVD 反向挤出’的流动性耗竭假突破，结合窄  | 5m, 15m, 1h, 4h | 波动率挤压爆发 + 主动买卖流背离 | active |
| `taker_divergence_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 价创新低/高但窗口内主动买卖净流反向=吸收耗竭反转；gate=极值结构 | 5m, 15m, 1h, 4h | 下跌/上涨末端杠杆清算耗竭 | active |
| `taker_divergence_reversal_v2` | 微观结构/订单流量能族 | 离散/连续 | 价创新高而CVD走低=假突破背离，长影线确认后反向，极窄止损博弈反转大 | 5m, 15m, 1h, 4h | 价格创新高/新低但资金流背离 | active |
| `taker_divergence_reversal_v3` | 微观结构/订单流量能族 | 离散/连续 | 价量背离+CVD反转确认抄底逃顶，捕捉均值回归 | 5m, 15m, 1h, 4h | 区间震荡/下跌末端(价格新低但资金不跟) | active |
| `taker_divergence_reversal_v4` | 微观结构/订单流量能族 | 离散/连续 | 价创新高而taker净卖出=虚假突破背离，反向抓回摆 | 5m, 15m, 1h, 4h | 价格创新高/新低但主动买盘力竭 | active |
| `taker_divergence_revert_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创新高而CVD未跟上=假突破背离，反向做均值回归，捕捉分歧后的反转 | 5m, 15m, 1h, 4h | 价格创新高/低但CVD背离 | active |
| `taker_drive_breakout_v2_v1` | 微观结构/订单流量能族 | 离散/连续 | 放量突破区间高点且主动买量超均值才确认真突破，过滤无资金推动的毛刺，抓 | 5m, 15m, 1h, 4h | 波动扩张突破初期（真突破伴随主动买盘涌入） | active |
| `taker_exhaust_fade_v1` | 微观结构/订单流量能族 | 离散/连续 | 巨量K线但主动买卖流与价格反向=资金衰竭，逆向吃回摆，窄损放盈 | 5m, 15m, 1h, 4h | 放量脉冲末端/动量衰竭 | active |
| `taker_exhaust_flip_v1` | 微观结构/订单流量能族 | 离散/连续 | 价创新低而taker_delta转正=抛压耗竭主动买盘进场，抓恐慌反转 | 5m, 15m, 1h, 4h | 价格创新低/高但主动买卖流反转 | active |
| `taker_exhaust_flip_v2` | 微观结构/订单流量能族 | 离散/连续 | 单根主动买卖量突变高于历史3倍=情绪穷尽，反向进场抓挖泄缓区间 | 5m, 15m, 1h, 4h | 单边情绪 extreme 主动性枯竭 | active |
| `taker_exhaust_flip_v2_v1` | 微观结构/订单流量能族 | 离散/连续 | 一段净买盘后当根主动流骤然翻负=多头耗竭，逆向翻转吃均值回归，极窄止损 | 5m, 15m, 1h, 4h | 动量末端主动买卖耗竭 | active |
| `taker_exhaust_pin_v1` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖流连续衰减+长影线拒绝=推动者力竭，反向开仓捕捉回摆，止损贴影 | 5m, 15m, 1h, 4h | 脉冲行情尾段主动买卖力竭（taker_drive衰减） | active |
| `taker_exhaustion_absorption_v1` | 微观结构/订单流量能族 | 离散/连续 | 放量但主动买卖方向与价格背离=单向耗竭，反向抓反转，极窄初始止损截断亏 | 5m, 15m, 1h, 4h | 趋势末端/脉冲后的主动买卖量能耗竭 | active |
| `taker_exhaustion_fade_v1` | 微观结构/订单流量能族 | 离散/连续 | 急跌后主动买量占比激增=抛压枯竭抄底；急涨后主动卖量激增=追涨力竭做空 | 5m, 15m, 1h, 4h | 极度恐慌/逼空后的耗竭反转 | active |
| `taker_exhaustion_fade_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格创极值但taker_delta出现拐头，cvd_norm走软确认获 | 5m, 15m, 1h, 4h | 动量枯竭后的流动性反转 | active |
| `taker_exhaustion_fade_v2` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖流连续单边后价格停滞=力竭，反向窄止损截断捕捉回摆 | 5m, 15m, 1h, 4h | 脉冲行情尾段/消耗力竭 | active |
| `taker_exhaustion_fade_v2_v1` | 微观结构/订单流量能族 | 离散/连续 | 价升但主动买流耗尽且CVD背离=衰竭反抽,吃反向爆发 | 5m, 15m, 1h, 4h | 放量冲顶/赶底衰竭(动量末端) | active |
| `taker_exhaustion_flip_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖量消耗完毕后CVD背离反转做均值回归 | 5m, 15m, 1h, 4h | vol_squeeze + trend_transmit | active |
| `taker_exhaustion_flip_v1_v2` | 微观结构/订单流量能族 | 离散/连续 | taker delta spike followed by aggre | 5m, 15m, 1h, 4h | orderflow_exhaustion / vol_expand | active |
| `taker_exhaustion_flowflip_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖差极值反转 + cvd 背离确认真突破 | 5m, 15m, 1h, 4h | 动量衰竭反爆 | active |
| `taker_exhaustion_reclaim_v1` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖量在关键位耗竭+价格回收区间=流动性陷阱，反向入场 | 5m, 15m, 1h, 4h | 区间震荡边缘/假突破后回收 | active |
| `taker_exhaustion_reversal_cvd_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格触极值但主动买卖流翻负/翻正且CVD背离=抛压/买盘枯竭，反向抓拐 | 5m, 15m, 1h, 4h | 脉冲末端主动买卖耗竭反转 | active |
| `taker_exhaustion_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 极端taker_delta+放量+CVD反向=流动性清算耗竭，影线管扣 | 5m, 15m, 1h, 4h | 恐慌性插针/冲顶，主动流单向耗尽且CVD背离 | active |
| `taker_exhaustion_reversal_v10` | 微观结构/订单流量能族 | 离散/连续 | 价格仍创新高但主动买量近根骤衰减转负=买入耗竭,反向截顶;配合窄损实现 | 5m, 15m, 1h, 4h | 脉冲爆发后主动流耗竭(thrust exhaustion) | active |
| `taker_exhaustion_reversal_v11` | 微观结构/订单流量能族 | 离散/连续 | 价格与CVD背离+成交量萎缩确认主动买卖力枯竭，捕捉趋势反转点 | 5m, 15m, 1h, 4h | 趋势末期/动量衰竭 | active |
| `taker_exhaustion_reversal_v12` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖流极端放量但价格长影拒绝=买方耗尽反转，博高盈亏比反转 | 5m, 15m, 1h, 4h | 脉冲行情尾段主动方力竭 | active |
| `taker_exhaustion_reversal_v13` | 微观结构/订单流量能族 | 离散/连续 | 主动卖压耗尽且末根主动性翻多=空方力竭反转，吃恐慌插针 | 5m, 15m, 1h, 4h | 脉冲行情尾段/极端超卖反弹 | active |
| `taker_exhaustion_reversal_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 主动卖量连续极端后插针拒绝=抛压枯竭，逆向抓恐慌反弹非对称赔率 | 5m, 15m, 1h, 4h | 单边抛售/逼空后的主动流动耗尽 | active |
| `taker_exhaustion_reversal_v1_v2` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖力衰竭+CVD背离,抓反转爆发 | 5m, 15m, 1h, 4h | 趋势末端/极端拥挤 | active |
| `taker_exhaustion_reversal_v1_v3` | 微观结构/订单流量能族 | 离散/连续 | 当主动买卖量差极端化(significant taker_delta) | 5m, 15m, 1h, 4h | trend_exhaustion_or_vol_expand | active |
| `taker_exhaustion_reversal_v2` | 微观结构/订单流量能族 | 离散/连续 | 主动卖量达统计极值而价格止跌+CVD回升= capitulation耗 | 5m, 15m, 1h, 4h | 恐慌抛售高潮末段（主动卖量极端但价不新低） | active |
| `taker_exhaustion_reversal_v3` | 微观结构/订单流量能族 | 离散/连续 | 极端主动流+长影线反向=杠杆清算真空后回弹，taker_delta方向 | 5m, 15m, 1h, 4h | 极度恐慌/贪婪插针清算耗竭 | active |
| `taker_exhaustion_reversal_v3_v1` | 微观结构/订单流量能族 | 离散/连续 | 极度恐慌下 taker_delta 骤缩为抛压耗竭信号，反转进入放量反 | 5m, 15m, 1h, 4h | vol_squeeze→vol_expand | active |
| `taker_exhaustion_reversal_v4` | 微观结构/订单流量能族 | 离散/连续 | 一段同向主动买盘耗尽后当根反向主动流反转=脉冲衰竭，逆小反转吃回归 | 5m, 15m, 1h, 4h | 动量脉冲末端/放量滞涨 | active |
| `taker_exhaustion_reversal_v5` | 微观结构/订单流量能族 | 离散/连续 | 价格创N期新低但当根主动买量转正且均量偏空=抛压耗竭反转做多；对称做空 | 5m, 15m, 1h, 4h | 恐慌抛售末端/逼空末端 | active |
| `taker_exhaustion_reversal_v6` | 微观结构/订单流量能族 | 离散/连续 | 价格急跌后主动买盘delta翻正=抛压枯竭反转吃反弹 | 5m, 15m, 1h, 4h | 趋势末端耗竭/恐慌插针 | active |
| `taker_exhaustion_reversal_v7` | 微观结构/订单流量能族 | 离散/连续 | 连跌后长下影+主动买盘翻正=抛压枯竭反转,吃恐慌插针赔率 | 5m, 15m, 1h, 4h | 下跌末段恐慌插针/杠杆清算耗竭 | active |
| `taker_exhaustion_reversal_v8` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖量极值 + 价格未能击新高/低 = 流动性耗竭反转信号 | 5m, 15m, 1h, 4h | 波动率扩张初期 | active |
| `taker_exhaustion_reversal_v9` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖流极端z值后反转+价格拒绝，抓脉冲末端反转，高盈亏比反向切入 | 5m, 15m, 1h, 4h | 放量脉冲末端耗竭 | active |
| `taker_exhaustion_snapback_v1_v2` | 微观结构/订单流量能族 | 离散/连续 | 主动吃单极度过度但实体无法推进=买方/卖方力竭，反向snapback | 5m, 15m, 1h, 4h | 脉冲行情尾段/力竭 | active |
| `taker_exhaustion_snapback_v2` | 微观结构/订单流量能族 | 离散/连续 | 单边暴冲后 taker_delta 极值衰竭,快速反向 | 5m, 15m, 1h, 4h | 波动率扩张初期 | active |
| `taker_exhaustion_snapback_v3` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖量尖峰后价格不跟=消耗方力竭，反向吃回摆，CVD/量价背离过滤 | 5m, 15m, 1h, 4h | 脉冲行情尾段/消耗者力竭 | active |
| `taker_exhaustion_snapback_v4` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖量差极度单向耗尽后反向回摆,极窄止损抓订单流拐点 | 5m, 15m, 1h, 4h | 脉冲行情尾段/主动单力竭 | active |
| `taker_exhaustion_snapback_v5` | 微观结构/订单流量能族 | 离散/连续 | 滚动主动买卖量持续单向后当根翻向=推动者力竭，反向吃超卖/超买回弹 | 5m, 15m, 1h, 4h | 脉冲行情尾段/趋势末期主动方力竭 | active |
| `taker_exhaustion_snapback_v6` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖极端但价格未创新高=推手力竭，反向吃均值回归小止损大赔率 | 5m, 15m, 1h, 4h | 脉冲行情末端主动单力竭 | active |
| `taker_exhaustion_snapback_v7` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖流持续单向后骤反转=推动者力竭，反向抓均值回摆 | 5m, 15m, 1h, 4h | 脉冲行情尾段消耗力竭 | active |
| `taker_exhaustion_snapback_v8` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖量集中爆发+价格未能延续=力竭反转，抓挖爆发主升浪初翻盘时机 | 5m, 15m, 1h, 4h | vol_expand | active |
| `taker_exhaustion_snapback_v9` | 微观结构/订单流量能族 | 离散/连续 | taker_delta极值反转后快速反向=主动买卖双爆发穿透后的吸收性 | 5m, 15m, 1h, 4h | volatility_expansion | active |
| `taker_exhaustion_swing_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格接近区间边界但cvd未同步确认=主动买卖力耗竭，反向入场捕捉区间回 | 5m, 15m, 1h, 4h | 区间震荡+趋势末端反转 | active |
| `taker_exhaustion_v2_v1` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖量爆发+均线回归快速反转 | 5m, 15m, 1h, 4h | vol_expand | active |
| `taker_flow_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | 主动买量激增+破位=CVD同向真突破，放开止盈吃主升浪 | 5m, 15m, 1h, 4h | 波动扩张初期放量突破 | active |
| `taker_flow_burst_v1` | 微观结构/订单流量能族 | 离散/连续 | 放量突破区间+主动买流同向激增+CVD确认=真突破，窄损进趋势吃主升浪 | 5m, 15m, 1h, 4h | 波动扩张初期(放量真突破) | active |
| `taker_flow_confluence_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖流持续净转账+价格创新高=真突破 | 5m, 15m, 1h, 4h | vol_expand/趋势动量确认 | active |
| `taker_flow_momentum_v1` | 微观结构/订单流量能族 | 离散/连续 | 双时间框架taker+CV同步确认=高置信动量启动，止损紧贴波动扩张前 | 5m, 15m, 1h, 4h | 波动率扩张初期/趋势启动信号 | active |
| `taker_flow_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 主动卖压极端放大且价格拒绝维持=恐慌清洗后均值回归，高赔率 | 5m, 15m, 1h, 4h | 恐慌插针+动量衰竭后的反转 | active |
| `taker_flow_trend_v1` | 微观结构/订单流量能族 | 离散/连续 | 滚动主动买卖流同向+价格创新高(低)且CVD确认=趋势有真金白银驱动， | 5m, 15m, 1h, 4h | 中大周期趋势延续（资金持续同向流入） | active |
| `taker_momentum_break_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 动量突破+ATR强度门+主动买卖量方向共振确认，三重过滤假突破，窄止损 | 5m, 15m, 1h, 4h | 波动率扩张初期/趋势启动 | active |
| `taker_momentum_burst_v1` | 微观结构/订单流量能族 | 离散/连续 | 滚动主动买卖流净额为正的动量脉冲，配合cvd同向确认真突破，放开止盈让 | 5m, 15m, 1h, 4h | 主动买盘持续涌入的动量加速段 | active |
| `taker_momentum_burst_v2` | 微观结构/订单流量能族 | 离散/连续 | 放量+主动买盘主导+价格推力+CVD同向=真突破确认，顺势吃动量主升浪 | 5m, 15m, 1h, 4h | 放量突破初期(vol_expand) | active |
| `taker_momentum_burst_v3` | 微观结构/订单流量能族 | 离散/连续 | taker_delta持续单向积累表明主动买卖力量倾斜，配合价格方向确 | 5m, 15m, 1h, 4h | 波动扩张初期 | active |
| `taker_momentum_exhaustion_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖量偏离指数衰减平均时异常抖动，且cvd_norm仍保持方向确认 | 5m, 15m, 1h, 4h | 动量衰竭初期 | active |
| `taker_momentum_impulse_v1` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖流(taker_delta)与价格同向激增=真突破动量确认,过 | 5m, 15m, 1h, 4h | 波动扩张/放量动量脉冲 | active |
| `taker_pin_reclaim_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下影(多头拒绝下跌)且当根主动买量>主动卖量(taker_delta | 5m, 15m, 1h, 4h | 恐慌插针反转/超卖均值反弹 | active |
| `taker_pin_rejection_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下影=多头拒绝下跌，且当根主动买量(taker_delta>0)确认 | 5m, 15m, 1h, 4h | 恐慌插针/杠杆清算末端 | active |
| `taker_pinbar_rejection_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下影=多头拒绝下跌,taker同向+趋势同向共振进场吃爆发 | 5m, 15m, 1h, 4h | 波动扩张初期/吞没反转 | active |
| `taker_pinbar_rejection_v2` | 微观结构/订单流量能族 | 离散/连续 | 长影线=多空拒绝，主动买卖流同向确认过滤噪音，窄止损吃爆发 | 5m, 15m, 1h, 4h | 波动扩张初期/扫盘反转 | active |
| `taker_pressure_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | 滚动窗口主动买卖净流持续同向叠加价格突破前高/前低，靠真实资金流推力切 | 5m, 15m, 1h, 4h | 波动扩张初期/趋势延续 | active |
| `taker_pressure_fade_v1` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖流持续单向后单根反向剧变=耗尽，反向吃均值回归 | 5m, 15m, 1h, 4h | 动量耗尽极值反转 | active |
| `taker_reclaim_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | taker主动买量翻正+价格收复前高=机构重新定价突破 | 5m, 15m, 1h, 4h | 波动率扩张/趋势启动初期 | active |
| `taker_regime_flip_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖量骤转+价格反转=被动方陷阱落空，顺势吃爆发 | 5m, 15m, 1h, 4h | 主动买卖反转爆发初期 | active |
| `taker_structural_breakout_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 主动吃单净差突破阈值且CVD同向确认为真突破 | 5m, 15m, 1h, 4h | 动量异质爆发期 | active |
| `taker_surge_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖量差z-score尖峰=真实资金涌入,叠加CVD同向与突破确认 | 5m, 15m, 1h, 4h | 放量动能脉冲启动 | active |
| `taker_sweep_divergence_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格刺穿近期高低点扫流动性，但CVD未同向创新(背离)=假突破猎杀，反 | 5m, 15m, 1h, 4h | 区间震荡市(range regime)，流动性扫荡后均值回归 | active |
| `taker_sweep_reclaim_v1` | 微观结构/订单流量能族 | 离散/连续 | 扫荡止损猎杀后主动买盘回流确认反转，窄止损截断假信号 | 5m, 15m, 1h, 4h | 区间震荡边缘流动性扫荡 | active |
| `taker_sweep_reject_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格扫新低但主动买流与CVD回升=空头流动性被吸收，反转做多 | 5m, 15m, 1h, 4h | 流动性扫荡后反转（区间震荡/吸筹末期） | active |
| `taker_sweep_rejection_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下影+当根主动买量占比极高=杠杆扫损后被吸筹，taker_delta | 5m, 15m, 1h, 4h | 插针扫损后主动买盘反向涌入的拒绝位 | active |
| `taker_sweep_reversal_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖量急转反转为流动性抽空信号，抓机构扫尾 | 5m, 15m, 1h, 4h | orderflow_imbalance | active |
| `taker_sweep_vol_expansion_v1` | 微观结构/订单流量能族 | 离散/连续 | 放量+主动买量确认+CVD方向发散,吃高波动扩张突破 | 5m, 15m, 1h, 4h | vol_expand | active |
| `taker_thrust_break_v1` | 微观结构/订单流量能族 | 离散/连续 | 成交量尖峰+主动买卖流方向性激增+突破近期区间，识别真突破顺势切入，放 | 5m, 15m, 1h, 4h | 放量动量脉冲突破初始段 | active |
| `taker_thrust_breakout_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 唐奇安突破+主动买量超均值m倍+CVD同向激增=真突破确认，吃爆发主升 | 5m, 15m, 1h, 4h | 波动扩张突破初期 | active |
| `taker_thrust_confirm_v1` | 微观结构/订单流量能族 | 离散/连续 | 主动买卖流尖峰+突破前高+CVP同向=真突破确认,顺势切入让利润奔跑 | 5m, 15m, 1h, 4h | 波动率扩张初期动量脉冲 | active |
| `taker_vwap_squeeze_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动率压缩+放量+主动买卖流同向确认=高概率突破启动点，窄止损+宽止盈 | 5m, 15m, 1h, 4h | 波动率压缩期+方向性资金流 | active |
| `taker_wick_absorp_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下影+主动卖量枯竭=多头拒绝下跌,同向共振进场吃爆发 | 5m, 15m, 1h, 4h | 波动扩张初期/恐慌插针拒绝 | active |
| `taker_wick_rejection_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下/上影线=多空拒绝，配合当根主动买卖流反向(taker_delta | 5m, 15m, 1h, 4h | 波动率扩张初期长影线拒绝 | active |
| `thrust_break_cvd_v1` | 微观结构/订单流量能族 | 离散/连续 | 短周期动量急剧爆发(均幅倍数)+CVD同向激增确认真脉冲，放开止盈奔跑 | 5m, 15m, 1h, 4h | 放量动量脉冲启动初期 | active |
| `thrust_exhaustion_fade_v1` | 微观结构/订单流量能族 | 离散/连续 | 巨量窄幅+资金流背离=抛压耗竭，反向吃反转脉冲，捕捉恐慌反弹赔率 | 5m, 15m, 1h, 4h | 放量滞涨/派发末端 | active |
| `trend_cvd_confirm_v1` | 微观结构/订单流量能族 | 离散/连续 | gate=价格突破N-bar高低点(方向) + filter=CVD同 | 5m, 15m, 1h, 4h | trend_up/trend_down 趋势态（state_edge PF=2.12/1.93为正期望区） | active |
| `trend_flow_resonance_v1` | 微观结构/订单流量能族 | 离散/连续 | N根价格趋势方向+CVD同向净流入滑动共振，只在真实资金流推动的趋势态 | 5m, 15m, 1h, 4h | 趋势态(trend_up/trend_down, PF>1.3) | active |
| `trend_pullback_volume_confirm_v1` | 微观结构/订单流量能族 | 离散/连续 | 趋势方向+回调低量+反弹放量+CVD同向=机构在回调中吸筹后二次启动 | 5m, 15m, 1h, 4h | 强趋势中回调/反弹末端 | active |
| `value_area_cvd_migration_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 价值区代表机构成交集中区，价格离区且主动流反向=不平衡修复，高胜率均值 | 5m, 15m, 1h, 4h | 价格偏离成交量价值区后CVD确认回归 | active |
| `value_area_edge_rejection_v1` | 微观结构/订单流量能族 | 离散/连续 | 真正的成交密集区（Volume Profile/VPVR）必须由价格分 | 5m, 15m, 1h, 4h | 区间震荡/均值回归市；价值区内成交密集、上下沿为公认的供需分界 | active |
| `value_area_migration_v1` | 微观结构/订单流量能族 | 离散/连续 | D-014附带审查点名的Volume Profile/价值区方向落地： | 5m, 15m, 1h, 4h | 震荡区间内价格离开成交量价值区后的回收迁移段 | active |
| `velocity_exhaustion_flip_v1` | 微观结构/订单流量能族 | 离散/连续 | 单方向动量极化(>85%同向bar)+长影线拒绝+反向突破近期极值=经 | 5m, 15m, 1h, 4h | 趋势末端动量耗竭 | active |
| `velocity_slowdown_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 一阶导(速度)为正但二阶导(加速度)转负=上升动量正在减速，趋势即将耗 | 5m, 15m, 1h, 4h | 趋势运行中后段，动量开始衰减 | active |
| `vol_absorb_cvd_follow_v1` | 微观结构/订单流量能族 | 离散/连续 | 放量却极小实体=冰山/大单吸收，taker与CVD同向确认后跟随方向， | 5m, 15m, 1h, 4h | 大单吸收区（巨量成交换手但价格不推进） | active |
| `vol_break_flow_confirm_v1` | 微观结构/订单流量能族 | 离散/连续 | 真实波动扩张突破需主动流+CVD同向才确认，过滤vol_squeeze | 5m, 15m, 1h, 4h | 波动率压缩后扩张突破初期 | active |
| `vol_breakout_cvd_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动率扩张+布林突破+CVD确认三重共振，捕捉爆发主升浪 | 5m, 15m, 1h, 4h | vol_expand | active |
| `vol_climax_cvd_divergence_v1` | 微观结构/订单流量能族 | 离散/连续 | 巨量创新高但CVD未同步走高=主动性买盘枯竭背离，反向抓脉冲衰竭反转 | 5m, 15m, 1h, 4h | 放量脉冲后量价背离（ exhaustion） | active |
| `vol_climax_delta_flip_v1` | 微观结构/订单流量能族 | 离散/连续 | 成交量尖峰+主动买卖delta方向翻转=主力派发/吸筹耗竭，逆向极窄止 | 5m, 15m, 1h, 4h | 动量脉冲顶部/底部耗竭（放量极端后反转） | active |
| `vol_climax_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 异常放量+长反向影线=多空衰竭节点，吃恐慌插针反弹的爆发赔率 | 5m, 15m, 1h, 4h | 情绪极端放量见顶/底 | active |
| `vol_climax_revert_v1` | 微观结构/订单流量能族 | 离散/连续 | 放量长下影=抛压耗尽，恐慌极值均值反弹，专吃高盈亏比插针 | 5m, 15m, 1h, 4h | 恐慌放量抛售尾段 | active |
| `vol_coil_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | 压缩后扩张突破+CVD同向=真突破确认，放开止盈追踪吃主升浪 | 5m, 15m, 1h, 4h | 波动率压缩末期爆发 | active |
| `vol_coil_cvd_break_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动率挤压（近窗标准差骤降）后方向突破且cvd确认，捕捉压缩爆发主升浪 | 5m, 15m, 1h, 4h | 波动率压缩末期→扩张过渡（vol_squeeze/vol_expand） | active |
| `vol_coil_cvd_thrust_v1` | 微观结构/订单流量能族 | 离散/连续 | 低波动蓄力后放量扫荡突破，仅当taker与CVD同向确认才入场，过滤假 | 5m, 15m, 1h, 4h | 波动率压缩末期向扩张过渡（vol_squeeze→vol_expand） | active |
| `vol_coil_thrust_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动率压缩后被放量突破，须CVD方向性推力确认才是真突破而非毛刺 | 5m, 15m, 1h, 4h | 低波动压缩末期向高波动扩张过渡 | active |
| `vol_compress_break_v1` | 微观结构/订单流量能族 | 离散/连续 | 滚动波动率降至历史低分位=挤压，放量突破且taker同向=真突破，吃主 | 5m, 15m, 1h, 4h | 波动率压缩末期向扩张切换 | active |
| `vol_compress_delta_burst_v1` | 微观结构/订单流量能族 | 离散/连续 | 布林带宽处于近期低位(压缩)且价格带外突破+cvd同向确认=真突破,吃 | 5m, 15m, 1h, 4h | 波动率压缩→扩张转换(vol_squeeze→vol_expand) | active |
| `vol_compress_taker_burst_v1` | 微观结构/订单流量能族 | 离散/连续 | 布林压缩后taker主动流脉冲确认方向突破 | 5m, 15m, 1h, 4h | 波动率压缩末期向扩张过渡 | active |
| `vol_compression_orderflow_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | ATR分位BB压缩检测波动蓄能+放量orderflow主动流入确认方向 | 5m, 15m, 1h, 4h | 低波动压缩末期→波动扩张初期 | active |
| `vol_cvd_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | 放量突破且CVD同向激增=真突破确认，顺势放开止盈让利润奔跑 | 5m, 15m, 1h, 4h | 波动率扩张初期(放量突破) | active |
| `vol_cvd_squeeze_break_v1` | 微观结构/订单流量能族 | 离散/连续 | BB压缩+ATR扩张三重共振，CVD确认真突破方向，捕捉压缩释放主升浪 | 5m, 15m, 1h, 4h | vol_squeeze→vol_expand过渡期 | active |
| `vol_cvd_squeeze_confirm_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动压缩后假突破被CVD+量价双重否决→真突破才入场，7参完整链路 | 5m, 15m, 1h, 4h | 波动压缩→释放过渡期 | active |
| `vol_cvd_squeeze_release_v1` | 微观结构/订单流量能族 | 离散/连续 | 区间振幅压缩后扩张且CVD同向=挤压爆发吃主升浪 | 5m, 15m, 1h, 4h | 波动率压缩后释放 | active |
| `vol_delta_squeeze_ignition_v1` | 微观结构/订单流量能族 | 离散/连续 | 成交量+CVD双重压缩后首根放量+Delta定向=挤压点燃瞬间，捕捉主 | 5m, 15m, 1h, 4h | 波动率挤压/量能CVD双压缩 | active |
| `vol_delta_thrust_v1` | 微观结构/订单流量能族 | 离散/连续 | 量能骤增+主动买卖同向=动量脉冲真启动，敏捷抓取 | 5m, 15m, 1h, 4h | 动量脉冲爆发段 | active |
| `vol_expand_breakout_cvd_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动扩张+主动买盘确认顺势追突破 | 5m, 15m, 1h, 4h | 波动率扩张趋势市(vol_expand状态) | active |
| `vol_expand_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | 纯OHLCV runway-safe结构：识别区间压缩后放量突破边界， | 5m, 15m, 1h, 4h | 波动率压缩后扩张过渡期 | active |
| `vol_expand_breakout_v2` | 微观结构/订单流量能族 | 离散/连续 | 当根振幅远超近期均值(波动扩张)且主动流与CVD同向确认，捕捉突破延续 | 5m, 15m, 1h, 4h | 波动率由压缩转向扩张 | active |
| `vol_expand_cvd_break_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动率骤扩且CVD同向激增=真突破确认,顺势吃主升浪(只做vol_ex | 5m, 15m, 1h, 4h | 波动率扩张(vol_expand) | active |
| `vol_expand_cvd_breakout_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动率扩张突破+资金流同向确认=真突破，过滤毛刺假突破 | 5m, 15m, 1h, 4h | 波动率扩张初期(vol_expand) | active |
| `vol_expand_cvd_thrust_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动放大(振幅中位数倍数突破)+CVD同向发散确认真突破,顺势吃爆发主 | 5m, 15m, 1h, 4h | 波动扩张初期(vol_expand) | active |
| `vol_expand_fade_cvd_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动扩张+CVD背离=假突破衰竭，反向均值回归吃回撤 | 5m, 15m, 1h, 4h | 波动率骤扩张但资金流未确认（假突破） | active |
| `vol_expand_flow_continue_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动率从压缩扩张时顺势跟进，且要求CVD同向流确认方向，捕捉主升/主跌 | 5m, 15m, 1h, 4h | 波动率扩张初期(vol_expand) | active |
| `vol_expand_momentum_cvd_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动率扩张突破+CVD同向激增=真突破确认，趋势段吃3:1以上 | 5m, 15m, 1h, 4h | 波动率扩张初期(Vol_Expand) | active |
| `vol_expand_momentum_trap_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动率扩张+收盘突破前高/低+CVD方向确认，捕捉动量爆发但拒绝震荡市 | 5m, 15m, 1h, 4h | 波动率扩张初期/动量爆发 | active |
| `vol_expand_taker_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | vol_state扩张为主指标 + 主动买卖流(taker)与CVD双 | 5m, 15m, 1h, 4h | 波动率扩张初期(vol_expand + 强CVD同向确认，把raw vol_expand负EV过滤成正EV) | active |
| `vol_expand_taker_thrust_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动率扩张+主动买占比高+CVD同向=真突破确认，顺向吃主升浪 | 5m, 15m, 1h, 4h | vol_expand 突破初期 | active |
| `vol_expand_thrust_flow_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动扩张+放量脉冲+主动买流确认=真突破动量，放开止盈跑趋势 | 5m, 15m, 1h, 4h | 波动扩张初期(vol_expand状态) | active |
| `vol_expansion_delta_thrust_v1` | 微观结构/订单流量能族 | 离散/连续 | 量能与波幅同步扩张且主动流同向=动量爆发真信号，配合窄止损放开止盈吃整 | 5m, 15m, 1h, 4h | 动量脉冲/波动率扩张启动 | active |
| `vol_expansion_momentum_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格+ATR+成交量三重加速=趋势爆发确认，吃整段主升浪不做小止盈 | 5m, 15m, 1h, 4h | 波动率压缩后扩张初期 | active |
| `vol_pin_exhaustion_v1` | 微观结构/订单流量能族 | 离散/连续 | 放量长上影收跌=多头耗竭顶部，放量长下影收涨=空头耗竭底部，极致情绪反 | 5m, 15m, 1h, 4h | 极度恐慌/狂热放量极点 | active |
| `vol_price_breakout_confirm_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格突破N周期区间+成交量超均量ratio倍确认真突破，用ATR过滤噪 | 5m, 15m, 1h, 4h | 波动压缩后放量突破 | active |
| `vol_spike_pullback_v1` | 微观结构/订单流量能族 | 离散/连续 | 成交暴增但价格暂时回撤，且流向仍支持趋势时抓取回调转折入场 | 5m, 15m, 1h, 4h | 放量回调入场 | active |
| `vol_squeeze_breakout_cvd_v1` | 微观结构/订单流量能族 | 离散/连续 | 挤压后CVD同向放量突破=真突破,极窄止损抓爆发主升浪 | 5m, 15m, 1h, 4h | 波动率挤压末期向扩张过渡(vol_squeeze→vol_expand) | active |
| `vol_squeeze_breakout_cvd_v2` | 微观结构/订单流量能族 | 离散/连续 | 布林式压缩后放量突破，须CVD同向确认才是真突破，截断假突破亏损 | 5m, 15m, 1h, 4h | 波动率压缩末端突破 | active |
| `vol_squeeze_breakout_cvd_v3` | 微观结构/订单流量能族 | 离散/连续 | 波动率压缩后突破+CVD方向确认+放量共振，过滤假突破，精准捕捉爆发主 | 5m, 15m, 1h, 4h | 波动率压缩末期→扩张初期 | active |
| `vol_squeeze_breakout_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | BB带宽压缩至极值后放量突破，捕捉波动率regime切换的爆发首段 | 5m, 15m, 1h, 4h | 波动率压缩→扩张过渡初期 | active |
| `vol_squeeze_breakout_v2` | 微观结构/订单流量能族 | 离散/连续 | 识别波动率压缩态再突破，cvd_norm确认方向，捕捉挤压后主升浪 | 5m, 15m, 1h, 4h | vol_squeeze压缩后扩张 | active |
| `vol_squeeze_coil_v1` | 微观结构/订单流量能族 | 离散/连续 | 短期振幅被压缩进长周期区间内(挤压)+cvd同向=突破爆发前夜扣扳机 | 5m, 15m, 1h, 4h | 波动率压缩后扩张(vol_squeeze→vol_expand,PF=2.66→6.72) | active |
| `vol_squeeze_cvd_break_v1` | 微观结构/订单流量能族 | 离散/连续 | 布林式波动压缩后,CVD同向确认的方向突破才入场,把噪音突破转成压缩释 | 5m, 15m, 1h, 4h | 波动率压缩→扩张释放 | active |
| `vol_squeeze_cvd_break_v2` | 微观结构/订单流量能族 | 离散/连续 | 窗口总跨度小于单根均幅*系数=波动率挤压末段，放量突破且CVD同向激增 | 5m, 15m, 1h, 4h | 低波压缩→扩张过渡(vol_squeeze) | active |
| `vol_squeeze_cvd_break_v3` | 微观结构/订单流量能族 | 离散/连续 | 区间压缩（蓄力）后由 cvd_norm 方向确认突破启动，吃膨胀主升浪 | 5m, 15m, 1h, 4h | vol_squeeze→扩张过渡（PF=3.74） | active |
| `vol_squeeze_cvd_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | 压缩后突破+CVD同向激增=真突破确认，state_edge显示vol | 5m, 15m, 1h, 4h | 波动率压缩末期向扩张过渡（vol_squeeze） | active |
| `vol_squeeze_cvd_burst_v1` | 微观结构/订单流量能族 | 离散/连续 | 挤压后放量+CVD同向突破=真突破确认,吃扩张主升浪(PF=3.88) | 5m, 15m, 1h, 4h | 波动率压缩后扩张初期(vol_squeeze→vol_expand) | active |
| `vol_squeeze_cvd_ignition_v1` | 微观结构/订单流量能族 | 离散/连续 | 窄幅K线(压缩)+CVD脱离中性轴=积压能量点火,非对称吃主升/主跌 | 5m, 15m, 1h, 4h | 波动率压缩末期向扩张过渡 | active |
| `vol_squeeze_cvd_release_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动率压缩后放量突破+CVD同向确认=真突破，窄止损吃爆发主升浪 | 5m, 15m, 1h, 4h | 波动压缩末期(Squeeze)向扩张过渡 | active |
| `vol_squeeze_cvd_thrust_v1` | 微观结构/订单流量能族 | 离散/连续 | 低波动压缩后放量突破+CVD方向性确认，捕捉主升/主跌爆发浪 | 5m, 15m, 1h, 4h | 波动挤压末期向扩张过渡 | active |
| `vol_squeeze_delta_burst_v1` | 微观结构/订单流量能族 | 离散/连续 | 滚动波动率挤压+主动买流同向确认=真突破，放开止盈跑主升浪 | 5m, 15m, 1h, 4h | 低波动压缩后突破 | active |
| `vol_squeeze_delta_burst_v3_v1` | 微观结构/订单流量能族 | 离散/连续 | 窄幅压缩后放量突破且CVD同向才出击，捕捉挤压释放的主升/主跌爆发浪 | 5m, 15m, 1h, 4h | 波动率挤压（布林压缩）后的释放突破 | active |
| `vol_squeeze_expansion_v1` | 微观结构/订单流量能族 | 离散/连续 | 布林挤压后放量突破捕捉主升浪，方向随突破给出，窄止损截断假突破让利润奔 | 5m, 15m, 1h, 4h | 波动率压缩末期向扩张过渡 | active |
| `vol_squeeze_ignition_v1` | 微观结构/订单流量能族 | 离散/连续 | 识别波动挤压末端+放量点火+CVD同向确认，捕捉爆发主升浪起点 | 5m, 15m, 1h, 4h | 波动率压缩转扩张 | active |
| `vol_squeeze_launch_v1` | 微观结构/订单流量能族 | 离散/连续 | 先识别波动率挤压态(状态级gate)，突破须CVD同向激增确认为真突破 | 5m, 15m, 1h, 4h | vol_squeeze压缩末期向vol_expand过渡 | active |
| `vol_squeeze_launch_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 挤压后放量突破+CVD同向确认过滤假突破，捕捉主升浪 | 5m, 15m, 1h, 4h | 波动率压缩末期向扩张过渡 | active |
| `vol_squeeze_momentum_combo_v1` | 微观结构/订单流量能族 | 离散/连续 | 结合布林带带宽收缩判定低波动陷阱，放量突破+主动买卖流确认为真突破，杜 | 5m, 15m, 1h, 4h | 波动率压缩→扩张过渡期 | active |
| `vol_squeeze_momentum_v1` | 微观结构/订单流量能族 | 离散/连续 | 超低波动后放量突破 = 动量启动信号 | 5m, 15m, 1h, 4h | 波动率压缩 | active |
| `vol_squeeze_release_v1` | 微观结构/订单流量能族 | 离散/连续 | 布林带宽降至历史低分位后放量释放,顺动量方向切入吃整段单边(纯K线,跑 | 5m, 15m, 1h, 4h | 波动率压缩→扩张过渡期(vol_expand) | active |
| `vol_squeeze_taker_ignition_v1` | 微观结构/订单流量能族 | 离散/连续 | BB带宽低位(波动率锥低位)后放量扩张且主动买卖流确认方向,吃启动爆发 | 5m, 15m, 1h, 4h | 波动率压缩未端向扩张过渡(vol_squeeze→vol_expand) | active |
| `vol_squeeze_taker_thrust_v1` | 微观结构/订单流量能族 | 离散/连续 | 挤压→释放的瞬间放量+主动流同向冲击，捕捉脉冲起点让利润奔跑 | 5m, 15m, 1h, 4h | 波动率挤压释放的放量脉冲 | active |
| `vol_squeeze_thrust_v1` | 微观结构/订单流量能族 | 离散/连续 | 压缩区间放量刺突破=波动率挤压爆发，窄损放盈吃主升浪，对应state_ | 5m, 15m, 1h, 4h | 波动压缩末期/vol_squeeze | active |
| `vol_squeeze_thrust_v2` | 微观结构/订单流量能族 | 离散/连续 | 压缩后放量突破+CVD同向确认=真突破,极窄止损截断假突破,放开止盈吃 | 5m, 15m, 1h, 4h | 波动率挤压后扩张初期(vol_squeeze,PF=1.64) | active |
| `vol_state_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动率扩张突破配合成交量放大，确认真突破 | 5m, 15m, 1h, 4h | 波动率扩张期 | active |
| `vol_state_transition_surge_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | vol_state作为主指标: 当缩量横盘后成交量爆发(vol_rat | 5m, 15m, 1h, 4h | vol_squeeze_to_vol_expand_transition | active |
| `vol_taker_sync_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | 放量+taker_delta同向+cvd确认=三重过滤真突破，避免假突 | 5m, 15m, 1h, 4h | 波动率扩张初期/真突破确认 | active |
| `vol_thrust_cvd_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | 放量刺穿近期区间且CVD同向激增=真突破确认，顺势吃主升/主跌浪 | 5m, 15m, 1h, 4h | 波动率扩张初期，放量突破 | active |
| `vol_thrust_cvd_trend_v1` | 微观结构/订单流量能族 | 离散/连续 | 放量宽幅K线为gate、CVD斜率同向为filter，双性质信号压假脉 | 5m, 15m, 1h, 4h | 放量动量启动段 | active |
| `vol_thrust_cvd_v1` | 微观结构/订单流量能族 | 离散/连续 | 成交量突增且主动买流同向确认、价格越过窗口基线=动量脉冲真启动，放开止 | 5m, 15m, 1h, 4h | 放量动量脉冲启动段 | active |
| `vol_thrust_delta_v1` | 微观结构/订单流量能族 | 离散/连续 | 放量突破+N根高低点突破+主动买卖方向确认，抓动量脉冲主升浪 | 5m, 15m, 1h, 4h | 波动率扩张初期的放量突破 | active |
| `vol_weighted_breakout_orderflow_v1` | 微观结构/订单流量能族 | 离散/连续 | 窄幅压缩蓄势+主动买/卖流同步确认方向=机构真突破，避免假突破噪音 | 5m, 15m, 1h, 4h | vol_squeeze→vol_expand过渡态 | active |
| `vol_wick_absorption_v1` | 微观结构/订单流量能族 | 离散/连续 | 放量长影线=隐形大单吸收，价格不推进反向吃回归，纯量价不依赖flow | 5m, 15m, 1h, 4h | 趋势回撤/区间中的大单吸收 | active |
| `volatility_expansion_cvd_thrust_v1` | 微观结构/订单流量能族 | 离散/连续 | 真实放量突破须CVD同向激增确认，过滤假突破毛刺，放止盈吃主升浪 | 5m, 15m, 1h, 4h | 波动率扩张初期(vol_expand) | active |
| `volatility_squeeze_breakout_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 波动率挤压后放量突破是经典非对称机会，初始止损窄于潜在趋势空间，盈亏比 | 5m, 15m, 1h, 4h | 波动率压缩后扩张初期 | active |
| `volatility_squeeze_breakout_v1_v2` | 微观结构/订单流量能族 | 离散/连续 | BB挤压+放量+CVD方向共振捕捉波动扩张首段爆发 | 5m, 15m, 1h, 4h | 波动率压缩后扩张初期 | active |
| `volatility_squeeze_cvd_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | 布林带宽度历史低分位识别波动挤压，CVD同向确认过滤假突破，突破入场不 | 5m, 15m, 1h, 4h | 波动率极度压缩后的方向性爆发启动 | active |
| `volatility_squeeze_cvd_breakout_v2` | 微观结构/订单流量能族 | 离散/连续 | 布林带宽度收缩至历史低分位(波动挤压)且CVD提前建仓(taker_d | 5m, 15m, 1h, 4h | 波动率挤压后的方向性突破 | active |
| `volume_absorption_breakout_v1` | 微观结构/订单流量能族 | 离散/连续 | 巨量小实体=大单吸收流动性,CVD同向确认方向,突破吸收区后跟趋势奔跑 | 5m, 15m, 1h, 4h | 吸筹/派发区间(震荡蓄力) | active |
| `volume_absorption_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 大单在关键位被吸收(放量但价格停)=多空僵持后反转，高赔率左侧入场 | 5m, 15m, 1h, 4h | 震荡市/趋势中回调触及支撑阻力 | active |
| `volume_absorption_reversal_v2` | 微观结构/订单流量能族 | 离散/连续 | 价缩量缩至均线附近+放量长影线=大资金吸收对手盘后反转；量能确认非假吸 | 5m, 15m, 1h, 4h | 震荡市/均值回归阶段 | active |
| `volume_absorption_revert_v1` | 微观结构/订单流量能族 | 离散/连续 | 放量长影但实体极小=大单吸收对手盘,主动买卖方向耗尽后反转,吃反向爆发 | 5m, 15m, 1h, 4h | 趋势回撤大单吸收 | active |
| `volume_breakout_confirmation_v1` | 微观结构/订单流量能族 | 离散/连续 | 放量突破+N期高低点+CVD确认三重共振,过滤假突破,放止盈让利润奔跑 | 5m, 15m, 1h, 4h | 波动压缩后的方向选择期 | active |
| `volume_climax_exhaustion_v1` | 微观结构/订单流量能族 | 离散/连续 | 极端放量+价格仅探极值未回撤=流动性耗竭；量化'天量见天价'经验，PR | 5m, 15m, 1h, 4h | 上涨末端放量滞涨/下跌末端放量滞跌（量能衰竭型反转） | active |
| `volume_climax_exhaustion_v2` | 微观结构/订单流量能族 | 离散/连续 | 巨量但收盘贴近低点=抛压耗尽 capitulation，逆势接恐慌插针 | 5m, 15m, 1h, 4h | 恐慌抛售/逼空末端的成交量 climax 耗尽 | active |
| `volume_climax_fade_v1` | 微观结构/订单流量能族 | 离散/连续 | 天量+量能骤降=买/卖力耗尽，反向做均值回归 | 5m, 15m, 1h, 4h | 极端单边后量能衰竭 | active |
| `volume_climax_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 极端放量+长影线拒绝=市场情绪耗竭反转点，捕捉V型反弹或顶部反转大赔率 | 5m, 15m, 1h, 4h | 恐慌抛售末端或贪婪派发顶端 | active |
| `volume_climax_reversal_v3` | 微观结构/订单流量能族 | 离散/连续 | 新低/新高+爆量+收盘收回上/下半身=恐慌抛售耗竭，左侧接反转吃大赔率 | 5m, 15m, 1h, 4h | 极度恐慌放量插针（capitulation 抛压枯竭） | active |
| `volume_climax_reversal_v4` | 微观结构/订单流量能族 | 离散/连续 | 巨量长实体反向收盘=抛压耗竭，极窄损接恐慌反弹博高赔率 | 5m, 15m, 1h, 4h | 恐慌抛售量能枯竭末端 | active |
| `volume_climax_reversal_v5` | 微观结构/订单流量能族 | 离散/连续 | 巨量长下影+阴线收盘=卖压耗尽，均值反弹抓恐慌插针 | 5m, 15m, 1h, 4h | 放量恐慌极值/抛压耗竭 | active |
| `volume_climax_reversal_v6` | 微观结构/订单流量能族 | 离散/连续 | 量能尖峰+反向长影线+主动流反转=耗尽性拐点，极窄止损反向吃回归 | 5m, 15m, 1h, 4h | 恐慌抛售/暴涨的量能 climax | active |
| `volume_climax_taker_reversal_v1` | 微观结构/订单流量能族 | 离散/连续 | 量能尖峰+主动买卖方向反向(买盘高潮却主动卖单主导)=消耗殆尽，逆向抓 | 5m, 15m, 1h, 4h | 脉冲放量见局部极端后的力竭反转 | active |
| `volume_delta_climax_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 成交量与主动买卖流同向极值Z-score>2.5且价格反向收盘=单边力 | 5m, 15m, 1h, 4h | 恐慌性抛售/逼空高潮单根K线 | active |
| `volume_price_breakout_structure_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格突破前期区间+放量确认+收盘站稳=真突破，比单根K线突破更可靠 | 5m, 15m, 1h, 4h | 区间压缩后放量突破 | active |
| `volume_price_divergence_v1` | 微观结构/订单流量能族 | 离散/连续 | 缩量创新高=诱多放量创新低=恐慌耗竭高盈亏比反转 | 5m, 15m, 1h, 4h | 趋势末端/量价背离期 | active |
| `volume_price_imbalance_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线比例异常+放量=供需失衡证据，上影长+放量=卖压拒绝=做空；下影 | 5m, 15m, 1h, 4h | 放量异常区域（可能是假突破或派发） | active |
| `volume_thrust_flow_v1` | 微观结构/订单流量能族 | 离散/连续 | 量能突发放大+主动买卖流同向+收盘确认方向=真动量脉冲，放开止盈吃整段 | 5m, 15m, 1h, 4h | 放量动量脉冲（Momentum Thrust） | active |
| `volume_thrust_pulse_v1` | 微观结构/订单流量能族 | 离散/连续 | ROC动量+倍量+主动买卖流与cvd同向三重确认放量脉冲，放开止盈让主 | 5m, 15m, 1h, 4h | 放量动量脉冲启动段 | active |
| `volume_thrust_taker_v1` | 微观结构/订单流量能族 | 离散/连续 | 放量尖峰+主动买卖同向=taker驱动的真实动量脉冲，窄止损+trai | 5m, 15m, 1h, 4h | 放量动量脉冲(vol_expand) | active |
| `volume_weighted_close_hold_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线+收盘强势回到半区+放量确认=真实拒绝，吞噬小实体伪拒绝 | 5m, 15m, 1h, 4h | 影线拒绝确认 | active |
| `volume_weighted_liquidity_sweep_v1` | 微观结构/订单流量能族 | 离散/连续 | 扫描近期高低点流动性→插针刺穿后收盘回入+放量确认=止损猎杀完成，反向 | 5m, 15m, 1h, 4h | 区间震荡边缘流动性扫荡/止损猎杀后反转 | active |
| `volume_weighted_momentum_burst_v1` | 微观结构/订单流量能族 | 离散/连续 | 放量+大实体=动量爆发确认，追踪止损吃满主升浪 | 5m, 15m, 1h, 4h | 放量动量脉冲期 | active |
| `volume_wick_reject_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线拒绝+放量确认=真拒绝vs假影线，精准捕捉流动性扫荡后的反转 | 5m, 15m, 1h, 4h | 震荡区间边缘/插针后确认 | active |
| `vwap_anchor_exhaust_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格大幅偏离VWAP锚定+CVD确认流入/流出耗竭=回归力量蓄势，反向 | 5m, 15m, 1h, 4h | 超涨超跌后动能衰竭的均值回归窗口 | active |
| `vwap_dev_pullback_v1` | 微观结构/订单流量能族 | 离散/连续 | 价格偏离VWAP均值后回归=均值回归交易；VWAP是公认的公允价值锚点 | 5m, 15m, 1h, 4h | 均值回归/区间震荡 | active |
| `wick_absorption_flow_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下/上影线=多/空拒绝，叠加趋势同向与主动买流+CVD确认，捕捉吸收 | 5m, 15m, 1h, 4h | 波动扩张初期的长影线拒绝位 | active |
| `wick_absorption_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线占K线50%以上+方向同向收盘=价格拒绝极端水平,市场消化失败动 | 5m, 15m, 1h, 4h | 恐慌插针或流动性扫荡后回收 | active |
| `wick_cvd_reject_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下/上影线拒绝+订单流同向确认，趋势同向共振进场吃爆发 | 5m, 15m, 1h, 4h | 波动扩张初期/回调拒绝 | active |
| `wick_cvd_rejection_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下/上影线=价格被拒，叠加CVD同向转向确认真实主动流拒绝，顺势进场 | 5m, 15m, 1h, 4h | 关键位长影线拒绝（流动性扫荡后收回） | active |
| `wick_cvd_rejection_v2` | 微观结构/订单流量能族 | 离散/连续 | 长下影=多头拒绝下跌，叠加cvd_norm同向激增确认真拒接，过滤影线 | 5m, 15m, 1h, 4h | 波动扩张初期/插针拒绝 | active |
| `wick_delta_exhaustion_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线(>2.5x实体)+主动单反向极度不平衡+CVD同向确认=杠杆清 | 5m, 15m, 1h, 4h | 恐慌插针/射箭顶·清算耗竭 | active |
| `wick_delta_rejection_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下影+主动买量激增+CVD转正=清算耗竭/多头强力拒绝下跌；长上影+ | 5m, 15m, 1h, 4h | 关键支撑/阻力位的流动性猎杀后反转 | active |
| `wick_flow_reject_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下影=多头拒绝下跌，须有主动买量(taker>0)与CVD同向确认才 | 5m, 15m, 1h, 4h | 波动扩张初期/恐慌插针后 | active |
| `wick_flow_rejection_v1_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下影+CVd正=多头拒绝+主动买流确认=清算事件后动量做多；比纯pi | 5m, 15m, 1h, 4h | 插针后趋势同向共振 | active |
| `wick_flow_rejection_v2_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线拒绝+CVD幅度确认资金流参与+delta方向验证，三重过滤假影 | 5m, 15m, 1h, 4h | 恐慌插针/流动性事件后 | active |
| `wick_orderflow_confirm_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线拒绝配合CVD确认主动买卖方向，过滤假影线信号 | 5m, 15m, 1h, 4h | 波动压缩后反转 | active |
| `wick_reject_cvd_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下/上影线=价格拒绝，叠加CVD同向确认过滤假影线，吃反转爆发 | 5m, 15m, 1h, 4h | 区间下沿/上沿长影线拒绝（震荡/转折） | active |
| `wick_reject_flow_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下影=多头拒绝下跌，CVD同向确认=机构主动接盘，趋势同向共振进场 | 5m, 15m, 1h, 4h | 波动扩张初期长影线拒绝 | active |
| `wick_rejection_confirm_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线=止损猎杀完成后的回收，结合lookback区间极值确认方向过滤 | 5m, 15m, 1h, 4h | 关键支撑阻力位的流动性扫荡（假突破洗盘后回收） | active |
| `wick_rejection_taker_flow_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线=价格行为拒绝,叠加taker主动流同向确认,吃趋势爆发段干净头 | 5m, 15m, 1h, 4h | 趋势同向长影线拒绝(多头/空头拒接) | active |
| `wick_rejection_taker_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下/上影线=价格拒绝，taker_delta同向确认主动方回归，极窄 | 5m, 15m, 1h, 4h | 插针拒绝段（长影线测单后回归） | active |
| `wick_rejection_taker_v2` | 微观结构/订单流量能族 | 离散/连续 | 长下/上影线=价格拒绝，须有taker主动流同向确认且趋势同向，过滤假 | 5m, 15m, 1h, 4h | 区间边缘/回踩需求区的拒接 | active |
| `wick_rejection_trend_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线拒绝+趋势同向共振=洗盘结束确认，顺势进场吃主升浪延续 | 5m, 15m, 1h, 4h | 趋势回踩关键支撑/阻力后的拒绝 | active |
| `wick_rejection_volume_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线+放量是价格行为拒绝信号，趋势同向共振时进场吃爆发主升浪 | 5m, 15m, 1h, 4h | 放量长影线方向拒绝 | active |
| `wick_taker_absorption_v1` | 微观结构/订单流量能族 | 离散/连续 | 长下影=多头拒绝下跌,要求当根taker_delta同向为正确认主动买 | 5m, 15m, 1h, 4h | 波动扩张初期/恐慌插针回收段 | active |
| `wick_trend_reject_v1` | 微观结构/订单流量能族 | 离散/连续 | 上升趋势中长下影拒绝下跌=多头吸筹，回撤买点顺势，窄止损截断亏损放开止 | 5m, 15m, 1h, 4h | 趋势中的健康回撤末端 | active |
| `wick_volume_absorption_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线+放量+收盘确认=清算耗竭后的动量反转，单根影线假信号多需次根确 | 5m, 15m, 1h, 4h | 恐慌插针后反转，流动性扫荡完成 | active |
| `wick_volume_rejection_v1` | 微观结构/订单流量能族 | 离散/连续 | 长影线(拒绝)+放量(确认)+趋势同向(过滤)三重共振，过滤假突破后反 | 5m, 15m, 1h, 4h | 假突破后拒绝反转 | active |
| `关键位吞噬反转` | 蜡烛图形态 | discrete | 在经回溯确认的支撑/阻力区附近出现看涨/看跌吞没形态时反向入场；止损放形态极值外 | 5m, 15m, 1h, 4h | 加密货币合约（多空双向） | active |
| `内包线突破` | 蜡烛图形态 | discrete | 波动收敛期出现内包线(inside bar)后，价格突破其高低区间时沿突破方向入 | 5m, 15m, 1h, 4h | 加密货币合约（多空双向） | active |
| `双底颈线突破` | 图表形态 | discrete | 识别双底/双顶形态，价格收盘突破颈线后入场，目标按形态高度等距投射，止损置于形态 | 5m, 15m, 1h, 4h | 加密货币合约（多空双向） | active |
| `吞噬反转` | 价格行为·蜡烛图 | discrete | 看涨吞噬/看跌吞噬确认趋势反转，结合关键支撑阻力位过滤，站上/跌破后反向入场。 | 5m, 15m, 1h, 4h | 加密货币合约（多空双向） | active |
| `市场结构突破趋势跟踪` | 价格行为·结构/趋势 | discrete | 以上升/下降趋势中的HH/HL(LH/LL)定义市场结构，结构确认后入场跟踪，结 | 5m, 15m, 1h, 4h | 加密货币合约（多空双向） | active |
| `支撑阻力波段反转` | 价格行为·水平位 | discrete | 用分位数/摆动高低点动态构建支撑阻力区间，价格触及区间边界且出现反转K线即反向入 | 5m, 15m, 1h, 4h | 加密货币合约（多空双向） | active |
| `突破回踩` | 支撑阻力 | discrete | 价格以收盘价突破关键水平位后，等待回踩该位且未重新收回区间内时顺势入场；止损置于 | 5m, 15m, 1h, 4h | 加密货币合约（多空双向） | active |
| `突破回踩策略` | 价格行为·支撑阻力 | discrete | 价格突破前高/前低后回踩确认支撑/阻力位不破，再沿突破方向入场，提高突破策略胜率 | 5m, 15m, 1h, 4h | 加密货币合约（多空双向） | active |
| `结构突破` | 市场结构 | discrete | 识别有效摆动高/低点确立市场结构，价格以收盘价突破该结构位后顺势入场；止损置于结 | 5m, 15m, 1h, 4h | 加密货币合约（多空双向） | active |
| `锤子线回落买入` | 价格行为·蜡烛图+支撑 | discrete | 下跌趋势末端出现锤子线(长下影)，在下影线低点设损，收盘价入场做多，利用支撑位反 | 5m, 15m, 1h, 4h | 加密货币合约（多空双向） | active |
| `ROC双阈值动量开关` | 价格动量 | discrete | 用N日ROC的正负及幅度决定持仓：ROC上穿零轴且超过正阈值时开多，跌破负阈值时 | 5m, 15m, 1h, 4h | 加密货币合约（多空双向） | active |
| `动量回撤再入场` | 价格动量 | discrete | 仅做多处于强势动量（ROC为正）的标的，等待其从近期高点回撤一定幅度后作为回调买 | 5m, 15m, 1h, 4h | 加密货币合约（多空双向） | active |
| `动量轮动TopN持仓` | 动量轮动 | discrete | 在股票池/币池中按N日收益率与ROC综合评分排序，每期持有排名前N的标的并等权配 | 5m, 15m, 1h, 4h | 加密货币合约（多空双向） | active |
| `唐奇安通道突破确认` | 突破确认 | discrete | 收盘价突破N日最高价且成交量放大至M日均量的倍数时入场，跌破K日最低价离场，用量 | 5m, 15m, 1h, 4h | 加密货币合约（多空双向） | active |
| `相对强弱RS加权组合` | 相对强弱 | discrete | 以标的相对基准指数的RS(相对强弱)比值及其趋势为权重依据，RS高于阈值且上行的 | 5m, 15m, 1h, 4h | 加密货币合约（多空双向） | active |
| `周末回补` | 均值回归 | discrete | 加密货币7x24交易且周末做市商缺席、流动性骤降，少量订单即可推动价格大幅偏离公 | 5m, 15m, 1h, 4h | 低流动性的周末薄市场 | active |
| `波动挤压突破` | 趋势跟踪/突破 | discrete | 高波动周期通常由低波动压缩期孕育，压缩越久扩张越猛（波动率聚集性）。当布林带带宽 | 5m, 15m, 1h, 4h | 低波动压缩向高波动扩张的转换期 | active |
| `波动率状态跟随` | 趋势跟踪（波动率自适应） | discrete | 高波动周期具有强聚集性：realized volatility一旦跳升，未来一段 | 5m, 15m, 1h, 4h | 高波动趋势市（波动率聚类期） | active |
| `活跃时段动量` | 动量/时间因子 | discrete | 7x24市场中波动率与成交量呈日内U型聚集，欧美重叠时段（约UTC 12-20） | 5m, 15m, 1h, 4h | 高波动的活跃交易时段 | active |
| `资金费收割` | 套利/持仓成本(Carry) | discrete | 永续合约资金费率反映多空拥挤度。当资金费率进入极端高/低分位时，构建现货与永续的 | 5m, 15m, 1h, 4h | 单边行情末端的极端情绪期（杠杆拥挤） | active |
| `12-1 截面动量` | 趋势/截面动量因子 | discrete | 剔除最近1个月的短期反转噪音后，过去12个月的相对强弱会延续；按月调仓做多高动量 | 5m, 15m, 1h, 4h | 强趋势市、板块轮动明确、指数处于上升通道的牛市环境 | active |
| `财报前波动收缩突破` | 突破/波动率收缩(VCP) | discrete | 财报临近时历史波动率收敛至极窄区间(布林带宽压缩)，一旦放量突破窄带上沿，视为被 | 5m, 15m, 1h, 4h | 财报季前低波动蓄势、突破后进入高波动趋势启动期的市场 | active |
| `财报后漂移` | 事件驱动/盈利动量(PEAD) | discrete | 财报超预期(SUE)后，市场对新信息定价不充分，未来20-60个交易日股价沿盈利 | 5m, 15m, 1h, 4h | 盈利驱动的高信息披露期、趋势缓慢但方向明确的市场(低换手、无系统性冲击) | active |
| `隔夜强势日内反转` | 日内/隔夜周期套利 | discrete | 加密货币存在隔夜与日内收益的结构性分化：隔夜涨幅过大的币种，开盘后动量耗尽、日内 | 5m, 15m, 1h, 4h | 高波动震荡市、日内流动性充裕而隔夜定价不足的市场 | active |
| `隔夜跳空回补` | 均值回归/缺口回补 | discrete | 开盘跳空幅度超过历史常态(如ATR倍数)时，缺口多为流动性不足与情绪过度反应造成 | 5m, 15m, 1h, 4h | 区间震荡市、盘前流动性薄、无连续趋势的横盘环境 | active |
| `RSI 超卖脉冲反转` | RSI 超卖反转 | discrete | 快速 RSI(2) 跌入超卖区代表短期动量已经衰竭,但价格可能仍惯性下探,此时做 | 5m, 15m, 1h, 4h | 区间震荡市、下跌末段的技术性超跌反弹 | active |
| `Z分数乖离回归` | 统计均值回归(乖离率) | discrete | 计算价格相对均线的 Z 分数,当 /Z/ 超过阈值且 ATR 波动率处于中低分位 | 5m, 15m, 1h, 4h | 高波动但无方向性的市场、事件驱动后的情绪超调阶段 | active |
| `区间边界高抛低吸` | 区间震荡逆势 | discrete | 用滚动 N 日高低点界定震荡区间(要求边界被多次测试以确认区间有效),价格触及边 | 5m, 15m, 1h, 4h | 可识别的区间震荡市——高点与低点反复被测试且未有效突破 | active |
| `布林带极值回归` | 布林带均值回归 | discrete | 价格跌破布林带下轨(%B<0)且带宽未出现扩张开口,视为暂时性超卖而非趋势启动, | 5m, 15m, 1h, 4h | 宽幅震荡市、波动率稳定且无明显方向的市场 | active |
| `ATR波动率扩张突破` | 波动率过滤趋势跟踪 | discrete | 仅当波动率处于扩张状态（ATR站上N期均值一定倍数）时才允许执行突破开仓，过滤低 | 5m, 15m, 1h, 4h | 高波动扩张市：波动率放大驱动趋势启动，走出放量主升/主跌段 | active |
| `ROC动量轮动` | 动量轮动 | discrete | 用ROC衡量各资产过去N期收益率，每个调仓周期末只持有动量得分前K名的资产，追强 | 5m, 15m, 1h, 4h | 强趋势市：指数方向明确、资产间普遍同涨同跌且趋势延续性强 | active |
| `RS比率突破确认` | 相对强弱 | discrete | 计算标的相对基准的RS比率，只有RS比率突破自身通道且价格同时创阶段新高时才做多 | 5m, 15m, 1h, 4h | 结构性分化市：指数横盘或慢牛，板块/币种间强弱分化明显但呈持续格局 | active |
| `假突破反转` | 区间均值回归（反转） | discrete | 价格突破前N期极值后，在确认期内收盘回落回通道内视为假突破并反向开仓，赚震荡市箱 | 5m, 15m, 1h, 4h | 区间震荡市：箱体清晰、波幅稳定、趋势性弱且无重大新闻驱动 | active |
| `唐奇安通道突破` | 突破趋势跟踪 | discrete | 收盘价突破前N期最高价开多、跌破前N期最低价开空，以ATR倍数设初始止损与加仓点 | 5m, 15m, 1h, 4h | 趋势初期及单边强趋势市：突破后动能持续、回调温和 | active |
| `ATR带过滤反转` | 波动率过滤 / 区间回归 | discrete | 仅在ATR低于其长期中位数(波动率收缩)时做均值回归：价格触及布林带外轨且ATR | 5m, 15m, 1h, 4h | 高流动性、低波动、有清晰上下边界的区间震荡市 | active |
| `ATR趋势金字塔` | 趋势跟踪 / 波动率定位 | discrete | 趋势启动后用ATR(14)动态止盈止损并按固定风险预算(每笔亏损=风险金额/AT | 5m, 15m, 1h, 4h | 中低波动、方向明确的强趋势市 | active |
| `ATR通道唐奇安` | 趋势跟踪 / 波动率通道 | discrete | 以ATR动态加宽唐奇安通道(上轨=最高价+ATR×k)，价格收盘突破通道上轨做多 | 5m, 15m, 1h, 4h | 波动率中等且能持续放大的强趋势市(牛熊皆可) | active |
| `波动率压缩突破` | Squeeze 突破 / 均值回归反转 | discrete | 当布林带带宽收窄到Keltner通道内部(波动率被压缩)时等待方向选择，放量/宽 | 5m, 15m, 1h, 4h | 长期盘整后波动率即将扩张的趋势启动市 | active |
| `波动率目标仓位` | 波动率目标 / 风险平价 | discrete | 把组合仓位反比于实时波动率(目标波动率/当前ATR)，行情安静时加大杠杆、剧烈时 | 5m, 15m, 1h, 4h | 波动率中枢稳定的常态市，适合中长期持仓 | active |
| `布林带上轨突破` | 突破 | discrete | 收盘突破布林上轨顺势做多，跌回中轨离场 | 5m, 15m, 1h, 4h | 加密货币合约（多空双向） | active |
| `经典双均线趋势跟踪` | 趋势跟踪 | discrete | 快慢均线金叉做多、死叉平仓，捕捉中长期趋势 | 5m, 15m, 1h, 4h | 加密货币合约（多空双向） | active |
| `VRC_001_BBW_Squeeze_Breakout_v1` | 波动率状态 | hybrid | mw = ts_mean(close, bb_period); sw = ts_ | 5m, 15m, 1h | ['vol_squeeze', 'vol_expand'] | candidate |
| `VRC_002_KC_BB_Squeeze_Momentum_v1` | 波动率状态 | continuous | kc_mid = ts_ema(close, kc_period); atr14 | 5m, 15m, 1h | ['vol_squeeze', 'vol_expand'] | candidate |
| `VRC_003_Parkinson_ContractionRatio_v1` | 波动率状态 | hybrid | park_vol = sqrt((1/(4*ln2)) * ts_mean(ln | 5m, 15m, 1h | ['vol_squeeze', 'vol_expand', 'trend_up', 'trend_down'] | candidate |
| `VRC_004_FractalEfficiency_Regime_v1` | 波动率状态 | hybrid | path_sum = ts_sum(abs(close - close.shif | 5m, 15m, 1h | ['vol_squeeze', 'vol_expand'] | candidate |
| `FundingRate_Dispersion_OI_Skew_v1` | 资金流微观结构 | hybrid | z_score(ts_std(funding_rate, lookback) * | 5m, 15m | ['vol_expand', 'trend_down'] | candidate |
| `Funding_Momentum_Extremity_v1` | 均值反转 | continuous | ema_weighted_funding * (-1) * (ts_rank(t | 5m, 15m, 1h | ['trend_up', 'trend_down', 'vol_expand'] | candidate |
| `Funding_OI_RegimeSwitch_v1` | 波动率状态 | hybrid | ifelse(ts_rank(ts_var(funding_rate, look | 15m, 1h | ['vol_expand'] | candidate |
| `OI_Weighted_Funding_Divergence_v1` | 资金流微观结构 | continuous | ts_sum(oi_delta * funding_rate, lookback | 5m, 15m, 1h | ['trend_up', 'trend_down', 'vol_expand'] | candidate |
| `FRACCEL_OI_001` | 订单流微观结构 | continuous | tanh( (Δ²FR_8h / ts_std(ΔFR_8h, lookback | 5m, 15m, 1h | ['trend_up', 'vol_expand'] | candidate |
| `FRDIVERGE_OI_002` | 订单流微观结构 | hybrid | rank( (ts_mean(FR_8h, w_short) - ts_mean | 15m, 1h | ['trend_up', 'trend_down', 'vol_expand'] | candidate |
| `FR_OI_REGIME_004` | 价量动量 | hybrid | sign(ΔFR_8h) × sign(ΔOI) × (/ΔFR_8h × ΔO | 15m, 1h | ['trend_up', 'trend_down', 'vol_expand', 'vol_squeeze'] | candidate |
| `FR_ZSCORE_OI_003` | 波动率状态 | continuous | sign(FR_8h) × /FR_zscore/^α × (1 - exp(- | 5m, 15m, 1h | ['trend_up', 'trend_down', 'vol_expand'] | candidate |
| `FRD_Basis_Zscore_v1` | 价量动量 | continuous | (funding_rate * 3 - log(close / mark_pri | 5m, 15m, 1h | ['trend_up', 'trend_down'] | candidate |
| `FRD_CVD_Divergence_v1` | 订单流微观结构 | hybrid | sign(corr(ts_delta(funding_rate, 1), cvd | 5m, 15m, 1h | ['trend_up', 'trend_down'] | candidate |
| `FRD_Momentum_Reversal_v1` | 均值反转 | hybrid | ts_rank(ts_delta(funding_rate, 8) * ts_d | 5m, 15m, 1h | ['trend_up', 'trend_down', 'vol_expand'] | candidate |
| `FRD_OI_Divergence_v1` | 波动率状态 | continuous | zscore(ts_delta(open_interest, 6) - ts_d | 15m, 1h | ['vol_expand', 'vol_squeeze'] | candidate |
| `ExchangeWhaleDelta5m_v1` | 订单流微观结构 | continuous | zscore(ts_sum(taker_delta, 12) - ts_sum( | 5m, 15m | ['trend_down', 'vol_expand'] | candidate |
| `NetflowReversionSignal_v1` | 均值反转 | discrete | (-1) * ts_rank(taker_delta, 24) * sign(t | 5m, 15m, 1h | ['trend_down', 'vol_expand'] | candidate |
| `OnchainAccumulationDivergence_v1` | 价量动量 | continuous | ts_regression_slope(close, 20) - ts_regr | 15m, 1h | ['trend_down', 'vol_squeeze'] | candidate |
| `WhaleInflowMomentum_v1` | 波动率状态 | hybrid | ts_rank(ts_sum(exchange_netflow_large, 8 | 15m, 1h | ['vol_squeeze', 'vol_expand'] | candidate |
| `cvd_trend_pullback_v1` | 订单流微观结构 | hybrid | ts_rank(cvd_norm * (1 - ts_rank(close /  | 5m, 15m | ['trend_down', 'vol_expand'] | candidate |
| `cvd_volume_breakout_v1` | 价量动量 | continuous | (cvd_norm - ts_mean(cvd_norm, 50)) / ts_ | 15m, 1h | ['trend_up', 'vol_expand'] | candidate |
| `microstructure_regime_shift_v1` | 波动率状态 | hybrid | if(ts_std(taker_delta, 10) > 2 * ts_std( | 5m, 15m | ['vol_expand'] | candidate |
| `taker_imbalance_reversal_v1` | 订单流微观结构 | continuous | (-1) * ts_zscore(taker_delta / (taker_de | 5m, 15m, 1h | ['trend_down', 'vol_squeeze'] | candidate |
| `alpha101_006_v1` | 价量动量 | continuous | ts_rank(close - ts_delay(close, 5), 10)  | 5m, 15m, 1h | trend_up, vol_expand | candidate |
| `cvd_absorption_reversal_v1` | 订单流微观结构 | hybrid | ts_delta(cvd_norm, 5) * (low == ts_min(l | 5m, 15m | trend_down, vol_expand | candidate |
| `squeeze_breakout_trigger_v1` | 波动率状态 | continuous | (close - ts_mean(close, 20)) / (ts_std(c | 15m, 1h | vol_squeeze | candidate |
| `OBI_Reversion_100` | 均值反转 | continuous | -ts_zscore(ts_mean((bids_volume - asks_v | 5m, 15m, 1h | ['vol_squeeze'] | candidate |
| `OBI_SkewBreak_v1` | 订单流微观结构/趋势确认 | hybrid | if(ts_zscore((bids_volume - asks_volume) | 5m, 15m, 1h | ['trend_up', 'trend_down', 'vol_expand'] | candidate |
| `OBI_TakerFlow_Confirm_30` | 订单流微观结构 | continuous | ts_zscore(ts_mean(((bids_volume - asks_v | 5m, 15m, 1h | ['trend_up', 'trend_down', 'vol_expand'] | candidate |
| `OBI_Z_20` | 订单流微观结构 | continuous | ts_zscore(ts_mean((bids_volume - asks_vo | 5m, 15m, 1h | ['trend_up', 'vol_expand'] | candidate |
| `VolSqRev_CvdOsc_v1` | 订单流微观结构 | hybrid | squeeze = max(0, 1 - ts_std(close, lookb | 5m, 15m, 1h | ['vol_squeeze'] | candidate |
| `VolSqRev_RSIExt_v1` | 价量动量 | hybrid | up = max(close - ts_delay(close, 1), 0); | 5m, 15m, 1h | ['vol_squeeze'] | candidate |
| `VolSqRev_RangePos_v1` | 波动率状态 | hybrid | tr = max(high - low, abs(high - ts_delay | 5m, 15m, 1h | ['vol_squeeze'] | candidate |
| `VolSqRev_ZScore_v1` | 均值反转 | hybrid | squeeze = max(0, 1 - ts_std(close, lookb | 5m, 15m, 1h | ['vol_squeeze'] | candidate |
| `BollingerSqueezeReversal_v1` | 均值反转 | continuous | mid = sma(close,N); sd = stdev(close,N); | 5m, 15m, 1h | ['vol_squeeze'] | candidate |
| `SqueezeDeltaReversal_v1` | 订单流微观结构 | continuous | range_width = (rolling_max(high,N)-rolli | 5m, 15m, 1h | ['vol_squeeze'] | candidate |
| `VolSqueezeRangeReversal_v1` | 波动率状态/均值反转 | continuous | range_width = (rolling_max(high,N)-rolli | 5m, 15m, 1h | ['vol_squeeze'] | candidate |
| `VolumeSqueezeRangeReversal_v1` | 价量动量/均值反转 | continuous | vol_ma = sma(volume,N); vr = volume / (v | 5m, 15m, 1h | ['vol_squeeze'] | candidate |
| `AlphaVolSqueezeDiscreteTrigger_v1` | 均值反转 | discrete | pos = (close - ts_min(low, n)) / (ts_max | 5m, 15m, 1h | ['vol_squeeze'] | candidate |
| `AlphaVolSqueezeOBIReversal_v1` | 订单流微观结构 | continuous | pos = (close - ts_min(low, n)) / (ts_max | 5m, 15m, 1h | ['vol_squeeze'] | candidate |
| `AlphaVolSqueezeOBITakerConsensus_v1` | 订单流微观结构 | continuous | pos = (close - ts_min(low, n)) / (ts_max | 5m, 15m, 1h | ['vol_squeeze'] | candidate |
| `AlphaVolSqueezeTakerFlowReversal_v1` | 订单流微观结构 | continuous | pos = (close - ts_min(low, n)) / (ts_max | 5m, 15m, 1h | ['vol_squeeze'] | candidate |
| `InvMicroRev_CostAdj_v1` | 均值反转 | continuous | -(close - ts_min(low,20)) / (ts_max(high | 5m, 15m, 1h | ['vol_squeeze', 'trend_down'] | candidate |
| `InvMicroRev_PressureDecay_v1` | 订单流微观结构 | continuous | -ts_decay_linear(close / ts_max(high,15) | 5m, 15m | ['vol_expand', 'trend_down'] | candidate |
| `InvMicroRev_TakerImbalance_v1` | 价量动量 | hybrid | -rank(ts_sum(sign(taker_delta) * (1 - cl | 15m, 1h | ['vol_squeeze'] | candidate |
| `InvMicroRev_WickReclaim_v1` | 波动率状态 | continuous | -(high - close) / (high - low + 1e-9) *  | 5m, 15m, 1h | ['vol_expand', 'trend_up'] | candidate |
| `BTC_c1400_CVD_FlowConfirm_v1` | 订单流微观结构 | continuous | flow = tanh(ts_mean(taker_delta, td_win) | 5m, 15m, 1h | ['trend_up', 'trend_down', 'vol_expand'] | candidate |
| `BTC_c1400_TrendExhaustion_Reversion_v1` | 均值反转 / 趋势衰竭 | hybrid | trend = tanh((EMA(close, ema_fast) - EMA | 5m, 15m, 1h | ['trend_up', 'trend_down', 'vol_squeeze'] | candidate |
| `BTC_c1400_TrendGate_EMA_ATR_v1` | 趋势状态门控 | continuous | g = tanh((EMA(close, ema_fast) - EMA(clo | 5m, 15m, 1h | ['trend_up', 'trend_down', 'vol_expand'] | candidate |
| `BTC_c1400_VolSqueeze_Breakout_v1` | 波动率状态 / 突破 | continuous | sq = ts_rank(ts_std(returns, vol_win), r | 5m, 15m, 1h | ['vol_squeeze', 'vol_expand'] | candidate |
| `RangeCompressionBreakoutGate_v1` | 波动率状态/突破 | discrete | breakout = +1 if close > ts_max(high, ra | 5m, 15m, 1h | ['vol_expand', 'trend_up', 'trend_down'] | candidate |
| `TakerDeltaCVDImpulse_v1` | 订单流微观结构 | continuous | gate_vol_expand * zscore( ts_sum(taker_d | 5m, 15m | ['vol_expand', 'trend_up', 'trend_down'] | candidate |
| `VolExpandTrendPersistence_v1` | 趋势动量/波动率状态 | hybrid | gate_vol_expand * tanh( (ema(close, fast | 5m, 15m, 1h | ['trend_up', 'trend_down', 'vol_expand'] | candidate |
| `VolSqueezeMeanReversion_v1` | 均值反转/波动率状态 | hybrid | gate_vol_squeeze * ( - zscore( close / ( | 5m, 15m, 1h | ['vol_squeeze'] | candidate |
| `MR_VolShock_Reversal_v1` | 均值反转 / 价量 | continuous | -zscore(close/ts_delay(close,1)-1,48) *  | 5m, 15m | ['vol_expand'] | candidate |
| `OFI_Continuation_v1` | 订单流微观结构 | continuous | zscore(taker_delta,96) * ts_rank(volume/ | 5m, 15m | ['trend_up', 'trend_down', 'vol_expand'] | candidate |
| `TrendBreakout_VolConfirm_v1` | 趋势 / 价量动量 | continuous | ts_rank(close/ts_max(high,96),96) * ts_r | 5m, 15m, 1h | ['trend_up', 'vol_expand'] | candidate |
| `VolSqueeze_Expansion_v1` | 波动率状态 / 突破 | continuous | (close-ts_mean(close,48))/ts_std(close,4 | 5m, 15m, 1h | ['vol_squeeze', 'vol_expand'] | candidate |
| `CostAware_TrendUp_MomentumQuality_v1` | 成本后动量质量 | hybrid | ret1 = close / ts_delay(close,1) - 1; at | 5m, 15m, 1h | ['trend_up'] | candidate |
| `TrendDown_CVD_MeanRev_v1` | 订单流微观结构/均值反转 | hybrid | rsi_rank = ts_rank(rsi(close,14),50); pr | 5m, 15m | ['trend_down'] | candidate |
| `TrendUpWeak_BreakoutQuality_v1` | 价量动量/状态门控突破 | hybrid | gate = (ema(close,12) > ema(close,48)) & | 5m, 15m, 1h | ['trend_up'] | candidate |
| `VolSqueeze_TrendUp_Expansion_v1` | 波动率状态/压缩突破 | hybrid | atr_pct = atr(14)/(close+1e-9); squeeze  | 5m, 15m, 1h | ['trend_up', 'vol_squeeze'] | candidate |
| `CVD_Momentum_Confirm_v1` | 订单流微观结构 | continuous | signal = ts_zscore(cvd_norm, cvd_len) *  | 5m, 15m, 1h | ['trend_up', 'trend_down', 'vol_expand'] | candidate |
| `TrendUpGate_MTF_v2` | 趋势状态门控 | discrete | gate = 1 if close > ts_mean(close, fast_ | 5m, 15m, 1h | ['trend_up'] | candidate |
| `TrendUp_Pullback_Revert_v1` | 均值反转 | continuous | signal = clip(-ts_zscore(close / ts_mean | 5m, 15m, 1h | ['trend_up'] | candidate |
| `VolSqueeze_Breakout_5m_v1` | 波动率状态 | hybrid | bbw = ts_std(close, bb_len) / ts_mean(cl | 5m, 15m, 1h | ['trend_up', 'vol_squeeze', 'vol_expand'] | candidate |
| `Alpha101_006_v1` | 价量动量 | continuous | -1 * ts_corr(open, volume, 10) | 5m, 15m, 1h | ['trend_up', 'trend_down'] | candidate |
| `CVD_Exhaustion_Reversion_v1` | 订单流微观结构 | continuous | ts_zscore(cvd_norm, 20) | 5m, 15m, 1h | ['vol_squeeze'] | candidate |
| `RangeMeanReversion_v1` | 均值反转 | continuous | -1 * (close - ts_mean(close, 48)) / (ts_ | 5m, 15m, 1h | ['vol_squeeze'] | candidate |
| `VolSqueeze_Breakout_v1` | 波动率状态 | continuous | ((close - ts_mean(close, 20)) / (ts_std( | 5m, 15m, 1h | ['vol_expand', 'trend_up', 'trend_down'] | candidate |
| `Alpha101_041_v1` | 价量均值反转 / VWAP 偏离 | continuous | a41 = ((high * low) ^ 0.5 - rolling_vwap | 5m, 15m, 1h | ['vol_squeeze', 'trend_up', 'trend_down'] | candidate |
| `CvdVelocityDivergence_v1` | 订单流微观结构 / 主动成交背离 | continuous | px_slope = ts_sum(close - ts_delay(close | 5m, 15m | ['vol_expand', 'trend_up', 'trend_down'] | candidate |
| `VEF_A041_Confluence_v1` | 复合门控 / 动量-反转交叉确认 | hybrid | vef_z = zscore(vef, 96); rev_z = zscore( | 5m, 15m | ['vol_expand', 'trend_up', 'trend_down'] | candidate |
| `VelocityExhaustionFlip_v1` | 价量动量 / 微观结构动量 | continuous | v_t = (close - ts_delay(close,1)) / ts_m | 5m, 15m | ['vol_expand', 'trend_up', 'trend_down'] | candidate |
| `C1710_AbsorptionBounceGuard_v1` | 均值反转 / 订单流微观结构 | hybrid | ext = (close - ts_mean(close, 48)) / (ts | 5m, 15m, 1h | ['trend_down', 'vol_expand'] | candidate |
| `C1710_DownsideAsymBeta_v1` | 波动率状态 / 非对称风险 | continuous | ret = close / ts_delay(close, 1) - 1; dn | 5m, 15m, 1h | ['trend_down', 'vol_expand'] | candidate |
| `C1710_SqueezeBreakdownRisk_v1` | 波动率状态 | hybrid | ret = close / ts_delay(close, 1) - 1; vo | 5m, 15m, 1h | ['trend_down', 'vol_squeeze'] | candidate |
| `C1710_Ternary_DownFlowGate_v1` | 订单流微观结构 | hybrid | ret = close / ts_delay(close, 1) - 1; vo | 5m, 15m, 1h | ['trend_down', 'vol_expand'] | candidate |
| `CVD_BearDivergence_Fade_v10` | 订单流微观结构 / 均值反转 | continuous | ts_zscore( ((cvd_norm - ts_min(cvd_norm, | 5m, 15m, 1h | ['trend_down', 'vol_squeeze'] | candidate |
| `CVD_Velocity_Exhaustion_Composite_v10` | 复合入场 / 订单流微观结构 | hybrid | w1 * ts_zscore( ((cvd_norm - ts_min(cvd_ | 5m, 15m, 1h | ['trend_down', 'vol_expand', 'vol_squeeze'] | candidate |
| `Velocity_Exhaustion_Flip_v1` | 价量动量 / 订单流微观结构 | continuous | ts_zscore( -((close - ts_delay(close, vl | 5m, 15m | ['trend_down', 'vol_expand'] | candidate |
| `VolSqueeze_CVD_Fade_Filter_v1` | 波动率状态 / 订单流微观结构 | continuous | ts_zscore( ((cvd_norm - ts_min(cvd_norm, | 5m, 15m, 1h | ['trend_down', 'vol_squeeze'] | candidate |
| `双动量防御轮动` | 动量配置与状态切换 (Dual Momentum / Regime Switching) | discrete | 绝对动量（自身近期回报>0）决定是否在场，相对动量决定持有哪些进攻资产；市场走坏 | 5m, 15m, 1h, 4h | 结构性行情与风格切换市（板块/币种分化明显，资金在少数方向集中） | active |
| `双均线趋势跟随` | 趋势跟踪 (Trend Following) | discrete | 快慢均线交叉识别主升趋势，顺势持有、逆势离场，在强趋势市吃足趋势段。 | 5m, 15m, 1h, 4h | 强趋势市（单边牛/熊，指数或币价呈明显方向性漂移） | active |
| `吊灯止损移动出场` | 趋势跟踪/下游离 (Chandelier Exit) | discrete | 以ATR衡量趋势噪声，从滚动高点回落超过N倍ATR即离场，让利润奔跑同时锁定回撤 | 5m, 15m, 1h, 4h | 强趋势市与牛市尾部加速段（有足够波幅允许ATR止损成立，能容忍回撤换取趋势延续） | active |
| `布林带回归网格` | 均值回归 (Mean Reversion) | discrete | 价格偏离布林带上下轨视为超买超卖，做反向回归；带内平均，赚取价格围绕中枢往复的差 | 5m, 15m, 1h, 4h | 区间震荡市（价格在中枢上下反复波动、无明确方向） | active |
| `波动率目标风险平价` | 风险配置/组合保险 (Volatility Targeting & Risk Parity) | discrete | 用资产近期已实现波动率反推仓位目标，使组合波动恒定；高波动期自动降杠杆防守，低波 | 5m, 15m, 1h, 4h | 高波动与危机状态（V型崩盘、急涨急跌、流动性收缩，波动率急剧抬升） | active |
| `FundingRateChangeReversion_v1` | 资金费率 / 持仓拥挤 | continuous | zscore(ts_delta(funding_rate, 1), 96) | 15m, 1h | ['trend_up', 'trend_down', 'vol_expand'] | candidate |
| `LiqDivergenceReversion_v1` | 流动性差异 / 订单流微观结构 | continuous | zscore(taker_delta / (volume + eps), 24) | 5m, 15m, 1h | ['vol_squeeze'] | candidate |
| `LiquidityAdjustedBreakout_v1` | 价量动量 / 流动性差异 | continuous | ts_mean(close / ts_delay(close, 1) - 1,  | 5m, 15m, 1h | ['trend_up', 'trend_down', 'vol_expand'] | candidate |
| `VolSqueezeMeanRev_v1` | 波动率状态 / 均值反转 | continuous | zscore(close, 96) * (1 - ts_rank(ts_std( | 5m, 15m, 1h | ['vol_squeeze'] | candidate |
| `BTC_15m_VolSqueezeBreakoutGate_v1` | 波动率状态/趋势突破 | hybrid | atr_14 = ts_mean(true_range, 14); bbw =  | 5m, 15m, 1h | ['vol_squeeze', 'vol_expand', 'trend_up', 'trend_down'] | candidate |
| `FundingRateCrowdingReversion_BTC_15m_v1` | 资金费率/均值反转 | continuous | fr_z = ts_zscore(funding_rate, 96); fr_e | 15m, 1h | ['vol_squeeze', 'trend_down', 'trend_up'] | candidate |
| `LiquidityAdjustedCVDImpact_BTC_15m_v1` | 订单流微观结构/流动性 | continuous | cvd_z = ts_zscore(cvd_norm, 96); cvd_mom | 5m, 15m, 1h | ['trend_up', 'trend_down', 'vol_expand'] | candidate |
| `SqueezeBreakoutLowFundingLiquidityGate_BTC_15m_v1` | 波动率状态/资金费率/流动性复合 | hybrid | atr_14 = ts_mean(true_range, 14); bbw =  | 5m, 15m, 1h | ['vol_squeeze', 'vol_expand', 'trend_up', 'trend_down'] | candidate |
| `FundingRateChangeCrowding_v1` | 资金费率 / 情绪反转 | continuous | ts_zscore(ts_delta(funding_rate_pred, 3) | 15m, 1h | ['trend_up', 'trend_down', 'vol_expand'] | candidate |
| `LiqDepthImbalance_v1` | 流动性 / 订单流微观结构 | continuous | ts_zscore((depth_bid_5 - depth_ask_5) /  | 5m, 15m | ['trend_up', 'trend_down', 'vol_squeeze'] | candidate |
| `LiquidityVacuumMeanReversion_v1` | 均值反转 / 流动性 | continuous | -ts_zscore(close / ts_mean(close, 96) -  | 5m, 15m, 1h | ['vol_squeeze', 'trend_up', 'trend_down'] | candidate |
| `VolCompressionBreakout_v1` | 波动率状态 / 趋势突破 | continuous | sign(close - ts_mean(close, 48)) * (1 -  | 15m, 1h | ['vol_squeeze', 'trend_up', 'trend_down'] | candidate |
| `动量趋势跟随` | 趋势跟踪 / 时间序列动量 | discrete | 当标的自身的价格趋势强度（如60日累计收益或价格高于长期均线）超过阈值时持有，趋 | 5m, 15m, 1h, 4h | 强趋势市（存在持续单边方向、波动率温和抬升、趋势因子收益为正） | active |
| `区间高抛低吸均值回归` | 区间交易 / 统计均值回归 | discrete | 在无趋势的震荡区间内，利用布林带/Z-score度量价格偏离均值的程度，超卖买入 | 5m, 15m, 1h, 4h | 区间震荡市（价格围绕均值往复波动、波动率稳定、无显著单边趋势） | active |
| `波动率压缩爆发跟踪` | 波动率择时突破 / 挤压突破 | discrete | 监测波动率挤压（布林带宽度或ATR处于历史低位），在压缩末端配合价格突破入场，赌 | 5m, 15m, 1h, 4h | 高波动启动前期（波动率由低位快速扩张、伴随方向突破，典型为盘整后的放量突破段） | active |
| `波动率目标防御仓` | 波动率目标 / 风险平价防御 | discrete | 按目标波动率反推组合仓位（仓位=目标波动率/已实现波动率），并叠加低波资产（如短 | 5m, 15m, 1h, 4h | 中低波动、流动性充裕的常态市（波动率稳定、可借贷与执行成本低，风险预算可被精确控制） | active |
| `状态自适应双引擎轮动` | Regime自适应多引擎 / 状态检测+子策略加权 | discrete | 用长期趋势斜率/均线排列/ADX/相关性等状态指标在线判定当前市场状态，分配资金 | 5m, 15m, 1h, 4h | 全状态自适应（趋势市/震荡市/高波动市之间切换的市场，状态信号切换频率适中、可辨识） | active |
| `双动量景气轮动` | 动量轮动(Momentum Rotation) | discrete | 用相对强弱(短/中周期收益率排序)在资产池内选择最强标的持有，弱势资产全部清仓、 | 5m, 15m, 1h, 4h | 结构性行情(板块/资产间存在持续相对强弱与产业景气分化) | active |
| `均线价差趋势跟随` | 趋势跟踪(Trend Following) | discrete | 用双均线上行斜率+唐奇安通道突破确认趋势方向，只在趋势已确立且ADX放大时持有， | 5m, 15m, 1h, 4h | 强趋势市(单边上涨/下跌、ADX>25、斜率持续为正) | active |
| `布林带区间反转` | 均值回归(Mean Reversion) | discrete | 用ATR归一化的波动带和Z-score衡量短期超买超卖，在‘无趋势的箱体震荡’中 | 5m, 15m, 1h, 4h | 区间震荡市(价格长期在某箱体内、ADX<20、波动率中等且稳定) | active |
| `成交量能趋同确认` | 流动性状态策略(Liquidity Regime) | discrete | 以成交量能(相对均量倍率)与价格发散度共同刻画流动性水位，量能放大且价差收敛时判 | 5m, 15m, 1h, 4h | 流动性充裕且参与者活跃的普涨/主升浪状态(放量上攻、买卖盘深度佳) | active |
| `波动率预算仓位巡航` | 波动率目标(Volatility Targeting) | discrete | 以历史已实现波动率估计未来波动，反比设定目标头寸使组合波动恒定，在波动率交替切换 | 5m, 15m, 1h, 4h | 波动率切换期与高波动市(VIX抬升、波动聚集、暴涨暴跌交替) | active |
| `ADX/DMI 趋势强度算法` | 指标算法/趋势过滤 | discrete | 纯 Python 实现要点：+DM = H_t-H_{t-1}（当且仅当大于 L | 5m, 15m, 1h, 4h | 所有状态均可用作过滤：趋势市 ADX 高企、震荡市 ADX 低位盘桓；ADX 本身不指示方向，只给强度 | active |
| `ATR 真实波幅算法（Wilder 平滑）` | 指标算法/波动率 | discrete | 纯 Python 实现要点：TR_t = max(H_t - L_t, /H_t | 5m, 15m, 1h, 4h | 所有市场状态；低波动挤压末期 ATR 分位数是爆发前兆，高波动期 ATR 直接放大止损距离 | active |
| `CCI 顺势指标算法（统计偏离）` | 指标算法/动量 | discrete | 纯 Python 实现要点：典型价 TP = (H+L+C)/3；CCI_t = | 5m, 15m, 1h, 4h | 趋势启动与延续段最有效（±100 突破信号）；震荡市 CCI 在 ±100 内往返，突破信号即假信号 | active |
| `EMA/WMA 基础递推算法（种子规范）` | 指标算法/基础 | discrete | 纯 Python 实现要点（全系统指标地基，必须与 backtest_lib.p | 5m, 15m, 1h, 4h | 全状态通用地基；EMA 权重集中近期（快速响应），WMA 线性衰减（平滑过渡），SMA 等权（抗噪） | active |
| `HMA 赫尔移动平均算法（低滞后）` | 指标算法/趋势跟随 | discrete | 纯 Python 实现要点：WMA 为线性加权均（权重 = 周期内位置），HMA | 5m, 15m, 1h, 4h | 趋势市斜率信号清晰；震荡市 HMA 转折频繁但幅度小，交叉信号噪声与 SMA 相当 | active |
| `Keltner 通道算法（EMA + ATR）` | 指标算法/趋势通道 | discrete | 纯 Python 实现要点：中轨 = EMA_n(close)；上/下轨 = 中 | 5m, 15m, 1h, 4h | 趋势市（Bull/Bear）中价格沿轨道运行；挤压-扩张转换期信号最强 | active |
| `MACD 指标算法（EMA 差离 + 信号线）` | 指标算法/动量 | discrete | 纯 Python 实现要点：EMA 递推式 ema_t = ema_prev + | 5m, 15m, 1h, 4h | 单边趋势市（Bull/Bear）中柱状图扩张信号最有效；震荡市柱状图频繁归零引发抖动 | active |
| `OBV 能量潮算法（量价背离）` | 指标算法/量价 | discrete | 纯 Python 实现要点：OBV_0 = 0；OBV_t = OBV_{t-1 | 5m, 15m, 1h, 4h | 趋势末端背离信号最有效（衰竭预警）；突破时刻量能确认有效 | active |
| `VWAP 成交量加权均价算法` | 指标算法/量价 | discrete | 纯 Python 实现要点：以每日 0 点（UTC）为周期起点，累计 VWAP_ | 5m, 15m, 1h, 4h | 日内波动均衡的震荡段回归最有效；趋势段 VWAP 跟随上行/下行，偏离后惯性延续而非回归 | active |
| `Williams %R 动量算法` | 指标算法/动量 | discrete | 纯 Python 实现要点：%R_t = (HH_n - C_t) / (HH_ | 5m, 15m, 1h, 4h | 区间震荡市与极端超买超卖区最有效；趋势市钝化（强单边 %R 长期贴 -100/0） | active |
| `随机指标 Stochastic Oscillator 算法（%K/%D）` | 指标算法/均值回归 | discrete | 纯 Python 实现要点：%K_t = (C_t - LL_n)/(HH_n  | 5m, 15m, 1h, 4h | 区间震荡市（Range）与超卖/超买极端区最有效；趋势市钝化（强单边下 %K 长期贴 0/100 不回归） | active |
| `动量轮动选时` | 跨资产动量 | discrete | 在资产池中按N日累积动量排序,做多排名前百分位,定期再平衡至排名末段低动量资产。 | 5m, 15m, 1h, 4h | 风格轮动或板块强弱分化市 | active |
| `区间均值回归` | 均值回归 | discrete | 在价宽稳定信道内,RSI超买超卖与布林中轨反向作为开仓信号,回归至均线附价时平仓 | 5m, 15m, 1h, 4h | 可预测区间震荡市 | active |
| `波动率收敛开仓` | 波动率策略 | discrete | 当过去20日已实现波动率跌至历史第20百分位数以下时,在价格突破指定百分比时建立 | 5m, 15m, 1h, 4h | 低波动率收缩蓄势市 | active |
| `流动性定价套利` | 微观流动性 | discrete | 在高成交量价区域形成后,将支撑阻力关映射到近期交易清单中,当价格回触历史大宗交易 | 5m, 15m, 1h, 4h | 具一致性日内流动性分布的正常交易市 | active |
| `趋势突破追踪` | 趋势跟踪 | discrete | 价格站上20日均线且动量持续放量时跟进,借助ATR通道锁定趋势,跌破通道或动量拐 | 5m, 15m, 1h, 4h | 强单边趋势市 | active |
| `条件优势门（Conditional Edge Gate）` | 市场状态自适应 | discrete | 不要追求单一参数在所有行情通用——同一策略在不同市场状态下期望差异巨大，全量回测 | 5m, 15m, 1h, 4h | 趋势与震荡交替的非平稳市场（重点：15m/5m 高频期） | active |
| `双均线趋势进攻` | 趋势跟踪 | discrete | 快线上穿慢线且价格站上慢线时做多，捕捉单边主升段；跌破ATR止损带或死叉即离场， | 5m, 15m, 1h, 4h | 强趋势市（单边上涨、回调浅、延续性强） | active |
| `布林带均值回归防守` | 均值回归 | discrete | 在无趋势的箱体中，价格触下轨且RSI超卖时买入、回到中轨附近止盈，赚价格围绕均值 | 5m, 15m, 1h, 4h | 区间震荡市（低趋势性、波动率平稳、支撑阻力有效） | active |
| `截面动量轮动` | 截面动量/轮动 | discrete | 定期按过去N日收益率给一篮子标的排序，只持有排名前K的强者并辅以绝对动量现金开关 | 5m, 15m, 1h, 4h | 结构性牛市/板块分化市（存在清晰且持续的领涨主线） | active |
| `状态识别双模切换` | 元策略/状态机 | discrete | 用ADX判趋势强度、波动率历史分位判环境压力，实时把市场标注为'趋势态'或'震荡 | 5m, 15m, 1h, 4h | 全状态自适应（有效性完全取决于状态分类器的准确性与及时性） | active |
| `ATR波动率突破` | 突破策略 | discrete | 当价格突破N日ATR通道上沿且成交量/波动率放大时入场，捕捉行情启动的动量。 | 5m, 15m, 1h, 4h | 高波动/趋势启动市（波动率扩张、突破有效性高） | active |
| `动量强弱轮动` | 资产配置/轮动 | discrete | 持有过去N日动量最强的标的，按固定周期调仓，牛市中进攻性配置强势资产。 | 5m, 15m, 1h, 4h | 风险偏好上行、板块/资产轮动市（强者恒强） | active |
| `均线趋势跟踪` | 趋势跟踪 | discrete | 快慢均线金叉做多、死叉平仓，并叠加ATR跟踪止损以捕捉中长期单边趋势。 | 5m, 15m, 1h, 4h | 强趋势市（单边上涨，趋势清晰且回撤浅） | active |
| `布林带均值回归` | 均值回归 | discrete | 价格触及布林带下轨且RSI超卖时做多，回归中轨附近平仓，赚取震荡回归收益。 | 5m, 15m, 1h, 4h | 区间震荡市（低波动、价格围绕均值往复） | active |
| `等距网格交易` | 区间交易 | discrete | 在设定价格区间内等距挂买卖单，下跌低买、上涨高卖，震荡中持续赚取价差。 | 5m, 15m, 1h, 4h | 区间震荡市（无明确方向、波动反复） | active |
| `区间震荡回归` | 均值回归 | discrete | 价格触及布林带下轨且RSI超卖时做多，触及上轨且RSI超买时做空，赚取价格回归均 | 5m, 15m, 1h, 4h | 区间震荡市（布林带宽度稳定或收窄、价格在固定区间内反复波动、无明显单边趋势） | active |
| `波动率状态切换` | 自适应混合 | discrete | 用近期波动率相对于长期波动率的比值判断市场状态：低波动时做趋势跟随，高波动时做均 | 5m, 15m, 1h, 4h | 复合状态（低波动时的趋势市执行进攻逻辑，高波动时的震荡市执行防守逻辑，状态边界需要平滑过渡） | active |
| `流动性动量衰减` | 流动性动量 | discrete | 在成交量放大且价格动量为正时入场做多，当量能萎缩或价量背离时减仓或退出，利用资金 | 5m, 15m, 1h, 4h | 放量趋势市（上涨伴随成交量递增、资金持续流入、市场参与度高且情绪偏乐观） | active |
| `自适应均线趋势` | 自适应趋势 | discrete | 用ATR动态调整移动平均线周期：趋势明确时缩短周期紧跟趋势，震荡时拉长周期过滤噪 | 5m, 15m, 1h, 4h | 中等趋势市至强趋势市（趋势存在但并非一帆风顺，中间有正常回调和洗盘，需要过滤假信号） | active |
| `趋势动量突破` | 趋势跟随 | discrete | 价格突破N日高点且ADX高于阈值时入场做多，跌破M日低点平仓，核心假设是趋势具有 | 5m, 15m, 1h, 4h | 强趋势市（ADX>25、价格沿20日均线单向运行、回撤浅且快速修复） | active |
| `ADX状态开关混合` | Regime自适应/元策略 | discrete | 用ADX（或波动率/趋势过滤器）实时判定市场状态：强趋势时启用均线趋势子策略，震 | 5m, 15m, 1h, 4h | 全状态通用，但依赖状态指标能及时区分趋势/震荡；最适配牛熊交替、状态缓慢迁移的市况 | active |
| `布林带区间防守` | 均值回归 | discrete | 价格触及布林带下轨且未创新低时做多、触及上轨时止盈，赚震荡市中价格向均线回归的钱 | 5m, 15m, 1h, 4h | 区间震荡市（低波动横盘，价格围绕均值波动，ADX低于阈值） | active |
| `横截面动量轮动` | 截面动量/风格轮动 | discrete | 定期按过去N日收益率对标的排序，持有排名靠前的Top-N等权组合，押注强弱分化的 | 5m, 15m, 1h, 4h | 结构分化市（板块/币种间动量延续性强，资金集中流向强势资产） | active |
| `双模自适应切换` | 自适应元策略 (Regime-Adaptive Meta) | discrete | 用ADX判断当前市场是否处于趋势状态：趋势期自动切换为趋势跟踪模式，震荡期切换为 | 5m, 15m, 1h, 4h | 自适应：趋势市（ADX>阈值→趋势跟踪模式，进攻）与震荡市（ADX<阈值→均值回归模式，防守）自动切换 | active |
| `资金流防守减仓` | 流动性/资金流 (Liquidity / Flow Defense) | discrete | 监控ETF资金净流出和市场宽度（下跌家数比）判断流动性压力，当资金持续外流且市场 | 5m, 15m, 1h, 4h | 流动性收紧/资金外流期（ETF连续净流出、VIX上升、市场宽度收缩、信用利差走阔） | active |
| `超跌反弹抄底` | 均值回归 (Mean Reversion) | discrete | 在区间震荡市中，当价格偏离均值超过统计阈值（RSI极端+布林带外）时反向入场，等 | 5m, 15m, 1h, 4h | 区间震荡市（布林带宽度稳定、价格在固定区间内运行、无单边趋势） | active |
| `ADX过滤双均线趋势进攻` | 趋势跟踪 | discrete | 快慢均线交叉捕捉趋势启动，仅当ADX确认趋势强度足够时才开仓，用ATR移动止损跟 | 5m, 15m, 1h, 4h | 强趋势市（单边上行/下行、ADX持续走高） | active |
| `带宽过滤布林均值回归` | 均值回归 | discrete | 先用布林带宽下限确认市场处于压缩的区间状态，再在价格触及下轨且RSI超卖时买入、 | 5m, 15m, 1h, 4h | 区间震荡市（低趋势性、带宽收窄、价格围绕均值往复） | active |
| `波动率目标动态仓位` | 风险管理/仓位叠加层 | discrete | 不预测方向，用已实现波动率反比缩放敞口使组合年化波动逼近目标值，高波动自动减仓、 | 5m, 15m, 1h, 4h | 全天候/波动率状态切换期（牛熊方向未知，仅需控制暴露） | active |
| `绝对动量资产轮动` | 横截面动量轮动 | discrete | 按过去数月风险调整涨幅对资产池排序并持有前N名，叠加绝对动量闸门：若最强资产的动 | 5m, 15m, 1h, 4h | 宽基牛市或板块显著分化且有持续领涨主线的市况（动量延续性强） | active |
| `ATR斜率翻转退出` | 趋势动量衰减 | discrete | 趋势跟踪入场后，监控ATR的差分斜率；当ATR从扩张转为收缩（斜率由正转负），表 | 5m, 15m, 1h, 4h | 趋势加速市——价格沿单一方向运行且波动率同步放大，趋势自我强化 | active |
| `日内波动集中度衰减退出` | 微观结构衰减 | discrete | 强势趋势市中，成交量和价格波动集中在特定时段（如开盘首小时）；当日内波动在各时段 | 5m, 15m, 1h, 4h | 动量加速市——行情由集中性买/卖盘推动，时段内波动率呈现明显聚集特征 | active |
| `波动率状态自适应跟踪止损` | 动态止损/波动率调整 | discrete | 传统固定ATR倍数止损在波动率变化时反应迟钝；本策略根据持仓期内波动率状态（高/ | 5m, 15m, 1h, 4h | 趋势市中的波动率状态转换——趋势本身仍在但波动率结构发生变化（如从高波动收敛或突然放大） | active |
| `波动率脉冲衰减退出` | 波动率衰减检测 | discrete | 突破入场后跟踪滚动实现波动率，当当前波动率降至入场日波动率的某一比例以下时，说明 | 5m, 15m, 1h, 4h | 高波动突破延续市——价格因事件或动量突破后，波动率脉冲逐步收敛，行情在脉冲余温中延续 | active |
| `波动率锥分位穿越退出` | 波动率状态切换 | discrete | 利用历史波动率锥定义不同时间窗口的分位区间；持仓期内若实现波动率从高分位区间跌穿 | 5m, 15m, 1h, 4h | 波动率收缩转换期——市场经历一段高波动后正在向低波动过渡，趋势可能在此过程中消亡 | active |
| `ADX调谐吊灯追踪止盈` | 趋势跟踪出场 | discrete | 吊灯止损=区间最高价−ATR×m，乘数m随ADX在[adx_lo,adx_hi] | 5m, 15m, 1h, 4h | 单边强趋势市（ADX持续高于阈值、方向性效率高的阶段） | active |
| `ATR分位数自适应初始止损` | 波动率自适应风险出场 | discrete | 把当前ATR在过去N根K线中的分位数排名线性映射为止损宽度乘数：高波动区自动放宽 | 5m, 15m, 1h, 4h | 波动率均值回复、无结构性跳变的常态市 | active |
| `动量时限证明止损` | 时效性出场/动量确认 | discrete | 入场后若T根内浮动盈利未达到g×ATR即判定动量证伪离场；允许的时间窗T按ATR | 5m, 15m, 1h, 4h | 动量启动初期有效性高的市场阶段（信息扩散快、热点轮动或事件驱动后延续段） | active |
| `快慢ATR比率状态门控双模出场` | 状态切换/元出场架构 | discrete | 以r=ATR(短)/ATR(长)作即时波动状态探针并加滞回带防抖：r超阈切入快速 | 5m, 15m, 1h, 4h | 波动率聚集显著、快慢比率可清晰分离状态的持续性行情 | active |
| `波动挤压区间分位数回归` | 均值回归/区间交易 | discrete | 用布林带宽处于历史低分位且ADX低迷识别波动挤压后的区间态，在区间边缘逆势入场， | 5m, 15m, 1h, 4h | 低波动区间震荡市（带宽低分位+方向指标钝化） | active |
| `单日波动冲击熔断离场` | 事件风控/流动性保护 | discrete | 当单日真实波幅超过近M日ATR分布的高分位数（或其q倍）时判定波动状态发生突变， | 5m, 15m, 1h, 4h | 正常流动性的可预测市：单日极端波幅为小概率事件且随后回归 | active |
| `快慢ATR状态切换止损` | 波动状态切换风控 | discrete | 用ATR_fast/ATR_slow比值划分高/低波动子状态：比值越过阈值并带迟 | 5m, 15m, 1h, 4h | 波动聚集市：GARCH式高/低波动交替出现，趋势段与震荡段均可 | active |
| `时间衰减均值回归离场` | 均值回归 | discrete | 价格偏离均线z个ATR时反向入场，盈利目标与最大容忍亏损均以ATR为单位并随持仓 | 5m, 15m, 1h, 4h | 区间震荡市：无趋势、波动水平稳定、均值回复有效 | active |
| `波动分位自适应吊灯出场` | 趋势跟踪出场 | discrete | 以N日最高价为锚的吊灯止损，ATR倍数按当前ATR在过去一年的分位数在[下限倍数 | 5m, 15m, 1h, 4h | 强趋势市：单边推进、波动温和扩张 | active |
| `突破ATR目标时间衰减阶梯` | 动量突破 | discrete | 突破N日高点入场，以ATR为单位的盈利目标逐日线性衰减（target_t = m | 5m, 15m, 1h, 4h | 趋势启动初期：低位盘整后放量突破、波动由低向高扩张 | active |
| `二探收盘守位纪律` | 结构判定/出场纪律 | discrete | 关键位有效性只认收盘确认：盘中破位但收盘收回=猎杀止损型无效破位（洗盘）；同一价 | 5m, 15m, 1h, 4h | 震荡区间、关键水平结构位；单边急行情中确认滞后是其代价而非缺陷 | active |
| `插针清算耗竭测底` | 订单流/流动性事件 | discrete | 长下影+影线段放量+快速收回=杠杆清算事件的探测记录（爆仓→订单簿真空→回弹）。 | 5m, 15m, 1h, 4h | 长期下跌末段+波动率压缩后的恐慌插针；或关键支撑/阻力位的流动性扫荡 | active |
| `缩量二次冲顶诱多识别` | 订单流/派发识别 | discrete | 因果安全模板：比较'过去N根最高close'与其'前M根最高close'，若前者 | 5m, 15m, 1h, 4h | 派发期/上涨末端；逼空驱动（价涨OI不增）时置信度更高（待OI数据累积后启用该判据） | active |
| `Hurst趋势持续性自适应出场` | 趋势跟随 + 自适应出场 | discrete | 用Hurst指数判断当前趋势的自相似性强度，Hurst>0.55时放宽trail | 5m, 15m, 1h, 4h | 强趋势市（Hurst>0.55，价格呈现分形趋势特征） | active |
| `VWAP日内回归区间策略` | 均值回归 + 时段自适应 | discrete | 日内价格偏离VWAP超过一定标准差时入场回归，但回归出场的距离根据当日波动率状态 | 5m, 15m, 1h, 4h | 区间震荡市，日内价格围绕VWAP上下波动但无明确趋势方向 | active |
| `波动率分位数动态止损` | 波动率自适应风险控制 | discrete | 计算滚动ATR在历史分位数中的位置，高分位（波动率高于历史75%分位）时扩大止损 | 5m, 15m, 1h, 4h | 任何趋势方向，但波动率分布具有明显的regime特征（低→高→低的聚类周期） | active |
| `波动率膨胀抢先出场` | 事件驱动 + 波动率突变检测 | discrete | 检测ATR或实现波动率突然膨胀（当前值突破N期均值的K倍标准差），在波动率reg | 5m, 15m, 1h, 4h | 低波动平静市向高波动市切换的过渡期（regime transition window） | active |
| `价值区迁移回归（Volume Profile 价值区）` | 量价结构 | discrete | 滚动 W 根成交量加权典型价((H+L+C)/3)均值 m 与加权标准差 s 构 | 5m, 15m, 1h, 4h | 震荡区间内价格脱离成交量价值区后的回收迁移段 | active |
| `扫荡回收反转（Spring/Upthrust 假突破猎杀）` | 价格结构 | discrete | W 期区间（不含当根）高低点为流动性边界。当根插针刺穿边界但收盘收回区间内（向下 | 5m, 15m, 1h, 4h | 区间震荡边缘的流动性扫荡（假突破插针回收） | active |
| `Regime转换陷阱Delta方向确认` | Regime检测 + 流动性验证 | discrete | 专门捕捉波动率regime切换的假突破陷阱：当波动率从低波急升至高波时（传统上视 | 5m, 15m, 1h, 4h | 波动率regime切换临界点（低波→高波的过渡窗口，通常持续3-10根K线） | active |
| `低波区间Delta耗竭反向退出` | 均值回归 + 流动性耗竭退出 | discrete | 在低波动率区间震荡市中做均值回归交易（价格触及布林带边界反向入场），当delta | 5m, 15m, 1h, 4h | 低波动率区间震荡市，价格在固定通道内反复运行 | active |
| `波动率压缩突破后Regime切换退出` | 趋势突破 + 波动率regime感知退出 | discrete | 在波动率压缩区间（ATR持续低于历史分位）识别突破入场，当波动率regime从低 | 5m, 15m, 1h, 4h | 低波动率压缩收敛→向高波动率切换的过渡期；方向性突破行情初期 | active |
| `波动率状态自适应跟踪退出` | 趋势跟踪 + 动态Regime退出 | discrete | 根据当前波动率regime动态调整跟踪止损宽度和退出条件：低波regime使用窄 | 5m, 15m, 1h, 4h | 波动率regime可能随时切换的混合市态，策略在趋势和震荡之间动态适应 | active |
| `高波动趋势中Delta量背离减仓` | 趋势跟踪 + 量价背离退出 | discrete | 在已确认的高波动趋势中持仓，监控逐根K线的delta volume与价格高点的关 | 5m, 15m, 1h, 4h | 高波动率环境下的强单边趋势市（趋势已运行至少一个ATR周期） | active |
| `ATR分位止盈止损` | 趋势跟踪 | discrete | 用滚动ATR分位数动态调整止盈止损倍数：高分位(高波动)放宽止盈止损，低分位(低 | 5m, 15m, 1h, 4h | 中强趋势市(ADX>25)，波动率呈聚类特征(高波动后接高波动、低波动后接低波动) | active |
| `ATR 相对波幅与 1-100x 动态杠杆缩放（解绑传统硬控）` | 资金管理/波动率杠杆 | discrete | Wilder_EMA(max(H-L, /H-C_prev/, /L-C_pre | 5m, 15m, 1h, 4h | 所有市场状态；低波动极度压缩期提供极窄止损的高杠杆爆发弹性，高波动扩张期自动收缩名义倍数防穿仓 | active |
| `双时间框架波动率共振` | 多周期共振 | discrete | 在低周期(如4H)用ATR分位数确定入场精度，在高周期(如日线)用ATR分位数确 | 5m, 15m, 1h, 4h | 大周期趋势+小周期波动率聚类转换点(波动率从低聚类向高聚类跃迁，方向与大周期一致) | active |
| `波动率分层区间突破` | 波动率突破 | discrete | 将ATR归一化到滚动分位数后分层(低/中/高)，仅在ATR突破中→高分位时做突破 | 5m, 15m, 1h, 4h | 波动率从压缩转向扩张(如布林带收窄后ATR分位突破0.7)，属于爆发前的蓄力阶段 | active |
| `波动率聚类状态切换` | 状态识别 | discrete | 用ATR的自相关系数检测波动率聚类状态，聚类强时持仓跟踪趋势，聚类弱(波动率无记 | 5m, 15m, 1h, 4h | 聚类强态(高自相关)→趋势可延续；聚类弱态(低自相关)→市场方向不明，需快进快出 | active |
| `自适应移动止盈` | 跟踪止损 | discrete | 用ATR当前值与过去N根ATR均值的比值动态调整移动止盈的回撤容忍度：比值>1( | 5m, 15m, 1h, 4h | 趋势中期到后期，趋势方向明确但波动率在波动(聚类特征使波动率有惯性可预测) | active |
| `cvd_divergence_reversal_v1` | 订单流/微观结构 | discrete | ts_sum(taker_delta, w) / ts_sum(volume,  | 5m, 15m, 1h, 4h | 高流动性主流永续合约（BTC/ETH/SOL）在区间边缘、关键水平位或波段末期的吸收滞胀阶段；震荡箱体边界或趋势衰竭点 | active |
| `funding_rate_extreme_reversal_v1` | 衍生品特征/持仓与费率 | discrete | funding_rate > thr && delta_OI > OI_thr | 5m, 15m, 1h, 4h | 长期阴跌后的盘整筑底期、横盘箱体底部，或高拥挤度做空情绪爆发的加密衍生品市场 | active |
| `pinbar_aggression_v1` | 价格行为/流动性抓取 | discrete | liquidity_sweep(high, low, n) | 5m, 15m, 1h, 4h | 箱体震荡、水平通道、显著结构区间边界，或大级别数据发布前后的流动性试探行情 | active |
| `liquidation_spike_rejection_v1` | 清算特征/非理性脉冲 | discrete | wick_ratio > thr && volume > SMA(volume, | 5m, 15m, 1h, 4h | 恐慌恐慌踩踏底、极端宏观事件冲击后的流动性断崖清算，或高杠杆合约的瞬时插针洗盘 | active |
| `squeeze_breakout_trigger_v1` | 波动率动力学/挤压突破 | discrete | Formula[高波山寨双轨波动率挤压定向爆发]: 针对高 Beta 山寨合约（ | 5m, 15m, 1h, 4h | 高 Beta 山寨币在经历长时间低波动横盘、缩量沉寂后的波动率临界释放期 | active |
| `均值回归自适应边界` | 均值回归 / 波动率标度出场 | discrete | 在区间震荡市中于均值附近开仓，以自适应标准差通道的上下沿为止盈目标；止损根据当前 | 5m, 15m, 1h, 4h | 区间震荡市（价格在相对稳定区间内来回运动，无明显趋势方向，Hurst指数<0.5或接近0.5） | active |
| `波动率分位双轨止盈止损` | 动量磨利 / 分位数自适应出场 | discrete | 根据滚动窗口的历史波动率所处的百分位数，将市场划分为低波动、中波动、高波动三个区 | 5m, 15m, 1h, 4h | 中等波动率环境（波动率处于历史25-75分位），趋势和震荡均可适应但需波动率状态稳定不剧变 | active |
| `波动率压缩突破出场` | 波动率突破 / 自适应扩张出场 | discrete | 在布林带宽度持续收窄（波动率压缩）后，等价格突破带边界入场；入场后初始止损紧设于 | 5m, 15m, 1h, 4h | 波动率压缩→扩张过渡期（BB带宽降至历史低分位，价格即将选择方向突破） | active |
| `流动性冲击紧急缩损` | 流动性风控 / 危机自适应出场 | discrete | 实时监控买卖价差和成交深度作为流动性代理指标，当价差异常扩大或深度骤降时（流动性 | 5m, 15m, 1h, 4h | 正常交易环境伴随偶发流动性事件（市场整体可交易，但盘中可能出现突发的流动性枯竭） | active |
| `趋势追踪ATR止盈` | 趋势跟踪 / 动态出场 | discrete | 在强趋势中以ATR倍数设置追踪止损，止损距离随波动率自适应伸缩：高波动放宽以避免 | 5m, 15m, 1h, 4h | 强趋势市（ADX>25，价格持续沿单一方向运行，回调幅度小于1-2倍ATR） | active |
| `伦敦定盘猎杀反转` | liquidity_sweep_reversal | discrete | 外汇/加密在伦敦定盘窗口(15:00-16:00 UTC)前后，价格系统性扫过亚 | 5m, 15m, 1h, 4h | 亚洲时段窄幅震荡(振幅<日均振幅40%)，伦敦开盘后出现方向性波动 | active |
| `供需区假突破回归` | liquidity_sweep_reversal | discrete | 在4H级别的供给/需求区边界，价格假突破区间后形成吞没/针形K线，回归区间内部时 | 5m, 15m, 1h, 4h | 中期区间震荡市，价格在明确的供需区间内运行至少5个交易日 | active |
| `扫盘反转策略` | liquidity_sweep_reversal | discrete | 价格刺穿前一小时级别的等高/等低点(猎取止损流动性)后，在微观供需区快速反转，收 | 5m, 15m, 1h, 4h | 区间震荡市，波动率处于近期均值附近，无明确日线趋势方向 | active |
| `流动性真空反转` | liquidity_sweep_reversal | discrete | 在盘口微观供需区(订单簿厚度骤降的区域)，大单扫过薄档后触发级联止损，价格快速到 | 5m, 15m, 1h, 4h | 低波动率横盘市，order book呈现明显的非对称厚度，一侧薄一侧厚 | active |
| `缺口回补猎杀` | liquidity_sweep_reversal | discrete | 微观供需区与当日开盘缺口重合时，价格先扫缺口外流动性(触发散户止损)后回补缺口， | 5m, 15m, 1h, 4h | 隔夜缺口未被即时回补的震荡市或弱趋势市，缺口宽度在0.3%-1.2%之间 | active |
| `扫荡背离反转` | 流动性扫荡+CVD背离 | discrete | 价格扫荡关键支撑/阻力区域后，CVD与价格形成背离（价格创新低但CVD未创新低） | 5m, 15m, 1h, 4h | 区间震荡市，价格在明确的水平支撑阻力区间内运行，流动性集中在区间两端 | active |
| `盘中流动性重置` | 日内时段+流动性扫荡+CVD归零 | discrete | 日内价格扫荡隔夜高/低或亚盘高/低后，CVD从极端值回归至零轴附近，表明主动卖压 | 5m, 15m, 1h, 4h | 日内震荡市，无重大催化剂，波动率处于正常水平，时段间存在流动性转移 | active |
| `等位扫荡衰竭` | 微观结构+等高/等低+CVD衰竭 | discrete | 价格扫荡等高点或等低点（锁仓止盈/止损聚集区）后，CVD显示主动方力量急剧衰竭（ | 5m, 15m, 1h, 4h | 盘整/吸筹末期，市场在关键等位附近反复测试，流动性池即将耗尽 | active |
| `脉冲扫荡方向确认` | 波动率扩张+扫荡+CVD方向性确认 | discrete | 低波动压缩后出现单根放量扫荡K线突破近期区间，CVD在扫荡后3~5根K线内持续朝 | 5m, 15m, 1h, 4h | 低波动压缩末期向高波动扩张过渡，市场积蓄能量待释放，扫荡打开方向 | active |
| `趋势吸收跟单` | 趋势回撤+大单吸收+CVD确认 | discrete | 在已确立趋势中，回撤触发空头流动性扫荡后，大单吸收（成交量放大但价格未继续下行） | 5m, 15m, 1h, 4h | 强趋势市伴随健康回撤，趋势方向存在明确的机构订单流支撑 | active |
| `流动性枯竭监测反转策略` | liquidity_regime | discrete | 监控买卖盘深度总和与挂单集中度，当深度降至近期极值时预示流动性真空，市场随后倾向 | 5m, 15m, 1h, 4h | 订单簿深度降至30日均值的40%以下且bid-ask spread扩大至均值2倍以上，持续至少3根K线后等待流动性恢复信号触发反向入场 | active |
| `流动性真空突破策略` | volatility_breakout | discrete | 当市场经历低波动低成交量的'流动性真空'期后，一旦波动率和成交量同时扩张，顺势入 | 5m, 15m, 1h, 4h | 流动性真空期→突破初期：前20日ATR低于近60日ATR均值的70%，随后单日波动率放大至真空期的1.5倍以上 | active |
| `真空回补反向策略` | mean_reversion | discrete | 流动性真空期往往伴随订单簿变薄，价格因微量交易产生漂移偏离公允价值，当成交量回归 | 5m, 15m, 1h, 4h | 成交量萎缩至20日均量50%以下且价格在真空期内偏离VWAP超过2个标准差，随后成交量回归至20日均量80%以上触发入场 | active |
| `真空期波动率锥分位策略` | volatility_regime | discrete | 利用波动率锥判断当前波动率处于历史什么分位，在流动性真空期波动率跌至历史低位时买 | 5m, 15m, 1h, 4h | 当前实现波动率处于近90日波动率锥的20分位以下，且成交量连续5日低于均量的60%，预示流动性真空即将打破 | active |
| `跨市场流动性真空传导策略` | cross_market_regime | discrete | 流动性真空常先在关联市场间传导如国债→股市→加密市场，监测先导市场的流动性恢复信 | 5m, 15m, 1h, 4h | 先导市场如美国国债期货成交量和波动率先恢复正常后6-24小时内，滞后市场如加密市场开始出现波动率扩张和成交量放大 | active |
| `双侧清扫反转` | 流动性清扫与吸收 | discrete | 识别价格同时扫过近期高点和低点形成的双侧流动性猎杀（震仓），在双侧清扫完成且价格 | 5m, 15m, 1h, 4h | 窄幅盘整市，价格在小范围内波动，上下两侧均有密集止损单分布 | active |
| `吸收突破确认入场` | 流动性清扫与吸收 | discrete | 在关键水平位反复清扫流动性后，观察最后一次清扫是否伴随价格吸收（长影线/内包K线 | 5m, 15m, 1h, 4h | 趋势启动前的蓄力阶段，主力反复清扫散户止损后完成吸筹/派发，即将选择方向 | active |
| `流动性缺口吸收入场` | 流动性清扫与吸收 | discrete | 当价格快速清扫流动性后在某价位出现成交量骤降但价格不再推进，表明卖方/买方力量被 | 5m, 15m, 1h, 4h | 趋势中的回调或反弹阶段，大趋势方向明确但短期出现流动性清扫回调 | active |
| `清扫回缩入场` | 流动性清扫与吸收 | discrete | 价格快速扫过关键流动性区域（前高/前低/订单簿密集区）后迅速回缩，在回缩确认后反 | 5m, 15m, 1h, 4h | 区间震荡市/盘整末期，价格在已知支撑阻力间运行，存在大量止损单堆积的明显水平位 | active |
| `级联清扫过滤入场` | 流动性清扫与吸收 | discrete | 在多个时间框架上等待流动性清扫同时发生（高时间框架扫大级别流动性+低时间框架扫小 | 5m, 15m, 1h, 4h | 关键价位附近的高波动等待期，市场等待方向选择，各周期流动性位对齐 | active |
| `冰山偏移跟随` | iceberg_order_level_detection | discrete | 追踪冰山挂单重心的移动方向——买方冰山上移表明大资金抬高吸筹价位看多，卖方冰山下 | 5m, 15m, 1h, 4h | 趋势延续市（已有明确方向性走势，偏移与趋势同向） | active |
| `冰山击穿跟随` | iceberg_order_level_detection | discrete | 当检测到的冰山订单层被市场力量完全消耗（击穿），跟随突破方向入场，认为隐藏流动性 | 5m, 15m, 1h, 4h | 趋势启动市或关键价位突破市（波动率从低位扩张，成交量放大） | active |
| `冰山吸筹做多` | iceberg_order_level_detection | discrete | 检测到买方冰山挂单在某价位反复吸收卖压而价格不跌破，确认大资金在该区域吸筹后做多 | 5m, 15m, 1h, 4h | 区间震荡市（价格在明确支撑阻力内波动，成交量适中） | active |
| `冰山墙做空` | iceberg_order_level_detection | discrete | 检测到卖方冰山挂单在阻力位反复成交但价格无法突破，确认该价位存在大量隐藏抛压后做 | 5m, 15m, 1h, 4h | 区间震荡市或上涨动能衰减的顶部区域（价格多次触及阻力但量能萎缩） | active |
| `冰山撤单流动性预警` | iceberg_order_level_detection | discrete | 检测到某价位冰山挂单突然大幅减少或完全撤单（流动性空洞），预示该侧防守力量消失， | 5m, 15m, 1h, 4h | 高波动市或事件驱动市（价格处于关键位附近，等待催化剂） | active |
| `假突破回踩猎杀` | liquidity_grab | discrete | 价格快速刺穿关键支撑/阻力后迅速回撤，在流动性被扫后反向入场，捕捉机构重新定价的 | 5m, 15m, 1h, 4h | 区间震荡市，波动率适中，流动性集中在明显水平位附近 | active |
| `分形流动性诱捕` | liquidity_grab | discrete | 在高时间框架关键位附近，低时间框架出现多根K线形成'假性突破序列'——连续突破后 | 5m, 15m, 1h, 4h | 趋势回调市（主趋势向上的回调阶段或反之），高时间框架结构清晰但短期出现混沌 | active |
| `波动率压缩突破诱捕` | liquidity_grab | discrete | 在波动率极度压缩后首次突破往往为假突破（流动性诱导），通过BB带宽/ATR百分位 | 5m, 15m, 1h, 4h | 低波动压缩市（即将变盘前夜），市场参与者等待方向，流动性在突破位单侧堆积 | active |
| `流动性扫盘反转` | liquidity_grab | discrete | 识别近期等高/等低点形成的流动性池，当价格以大影线刺穿并快速收回时做反向，本质是 | 5m, 15m, 1h, 4h | 横盘整理市，价格在明确箱体运行，一侧流动性堆积明显 | active |
| `订单块扫盘复位` | liquidity_grab | discrete | 定位由大实体K线形成的订单块区域，当价格快速穿越该区域完成流动性获取后立即出现反 | 5m, 15m, 1h, 4h | 中等趋势市，存在可识别的订单块结构，成交量在扫盘时有明显放大 | active |
| `挂单防御博弈` | 微观结构-事件驱动 | discrete | 某价位被动挂单被大单击穿后，同一方向迅速出现新的大额被动挂单（防御性补充），表明 | 5m, 15m, 1h, 4h | 震荡市或宽幅波动中的关键支撑/阻力位，有大资金在此价位附近做市或建仓 | active |
| `流动性抽空均值回归` | 微观结构-均值回归 | discrete | 当某价位被动挂单被市价单快速扫光（深度瞬间归零），若随后无跟风买/卖盘，价格倾向 | 5m, 15m, 1h, 4h | 区间震荡市，波动率中低，订单簿双向有深度但单侧被突发大单击穿 | active |
| `流动性真空突破跟踪` | 微观结构-趋势突破 | discrete | 当单侧被动流动性被持续消耗后迅速撤单重组（订单簿出现深度真空带），价格在真空中加 | 5m, 15m, 1h, 4h | 趋势启动初期或盘整后突破，一侧被动流动性被定向清除且未补充，形成单侧真空 | active |
| `消耗者力竭反转` | 微观结构-反转 | discrete | 主动吃单方（市价单发起者）持续消耗被动挂单，但自身单笔量和频率开始递减（力竭）， | 5m, 15m, 1h, 4h | 趋势末期或脉冲行情尾段，市场已出现单边被动流动性消耗但消耗方动能衰减 | active |
| `深度偏移漂移追踪` | 微观结构-动量 | discrete | 订单簿双向被动挂单的深度比（bid depth / ask depth）发生持续 | 5m, 15m, 1h, 4h | 趋势酝酿期或状态转换期（从震荡转趋势），市场参与者正在单侧重新布防 | active |
| `Kyle Lambda梯度反转入场` | order_flow_microstructure | discrete | Kyle's lambda(价格冲击系数)衡量每单位成交量的价格影响。当lamb | 5m, 15m, 1h, 4h | 流动性从枯竭到恢复的过渡态,此前经历了短暂的流动性真空或闪崩 | active |
| `挂单簿毒素不对称入场` | order_flow_microstructure | discrete | 检测买卖两侧挂单流的毒性不对称:当卖侧被知情交易者持续扫描(consume)而买 | 5m, 15m, 1h, 4h | 方向性震荡市(有微弱趋势倾向),单侧流动性被系统性消耗 | active |
| `挂单簿深度耗尽回补顺势` | liquidity_replenishment | discrete | 当limit order book在某一价位被连续吃单导致深度骤降至历史低位,随 | 5m, 15m, 1h, 4h | 区间震荡市中的局部流动性耗尽事件,整体市场有明确的价格共识区间 | active |
| `毒性流衰减后被动限价入场` | hybrid_toxicity_passive | discrete | 在高毒性(VIN/VPIN高)阶段不入场,等毒性指标回落至低分位且挂单簿spre | 5m, 15m, 1h, 4h | 高波动事件后的冷却期,市场从信息不对称状态回归正常做市状态 | active |
| `毒性耗散回补入场` | order_flow_microstructure | discrete | 当bid-ask毒性指标(VPIN)飙升后快速回落,且挂单簿在消耗后出现流动性回 | 5m, 15m, 1h, 4h | 高波动→波动收敛过渡期,大单冲击后流动性正在恢复的短暂窗口 | active |
| `区间双向抓取对冲` | orderflow_imbalance × liquidity_grab | discrete | 在已知震荡区间内，价格会在上下沿分别制造liquidity grab（假突破扫止 | 5m, 15m, 1h, 4h | 区间震荡市（价格在明确箱体内运行至少20根K线，波动率收敛） | active |
| `波动爆发前流动性探测` | orderflow_imbalance × liquidity_grab | discrete | 在低波动率收缩期末，大资金提前在关键价位一侧制造小规模liquidity gra | 5m, 15m, 1h, 4h | 高波动爆发前夜（波动率收缩至历史低位，Bollinger带宽<阈值，成交量萎缩） | active |
| `流动性真空衰竭反转` | orderflow_imbalance × liquidity_grab | discrete | 在极端行情末期，单边liquidity grab反复出现在同一方向（连续抓取同侧 | 5m, 15m, 1h, 4h | 极端单边行情末期（连续涨/跌超过5倍ATR，融资利率极端，持仓量见顶回落） | active |
| `趋势回踩型吸筹` | orderflow_imbalance × liquidity_grab | discrete | 在已确认的强趋势中，庄家利用短期流动性真空区制造价格急跌抓取止损盘（liquid | 5m, 15m, 1h, 4h | 强趋势市（日线级别趋势明确，ADX>25，资金费率持续正向/负向） | active |
| `墙后深度不对称反转` | 流动性耗尽回补 | discrete | 被动挂单墙被消耗后，买卖两侧的挂单深度出现显著不对称(一侧被掏空而另一侧完整)， | 5m, 15m, 1h, 4h | 均值回归市场，存在大资金反复在固定价位设置被动墙进行吸筹或出货 | active |
| `大单墙耗尽反转` | 流动性耗尽回补 | discrete | 检测某一价位的被动大单(冰山单/限价墙)被完全吃穿后，价格因流动性真空产生瞬时单 | 5m, 15m, 1h, 4h | 区间震荡市，价格在明确的支撑/阻力位附近反复运行，存在大量被动挂单 | active |
| `扫盘后缩量整理突破` | liquidity_grab_orderflow_momentum | discrete | 流动性扫盘后价格进入低波动缩量整理(已被充分换手)，等待累积delta方向明确后 | 5m, 15m, 1h, 4h | 状态转换市，从高波动扫盘过渡到低波动整理，即将选择方向 | active |
| `扫盘后顺势动量突破` | liquidity_grab_orderflow_momentum | discrete | 价格扫过流动性区域后若未反转，反而以强势订单流(主动买入/卖出持续占优)确认突破 | 5m, 15m, 1h, 4h | 强趋势市，价格沿单一方向运行，回调后继续原趋势 | active |
| `挂单密度衰减预警` | 流动性耗尽回补 | discrete | 持续监控盘口两侧被动挂单密度，当一侧密度衰减至近期均值的低比例时，预判该侧即将出 | 5m, 15m, 1h, 4h | 低波动整理市，做市商和机构限价单稳定存在，盘口密度有周期性特征 | active |
| `止猎后量价背离淡出` | liquidity_grab_orderflow_momentum | discrete | 大额止换单被扫出后(订单簿出现大单消失或成交突增)，若成交量激增但价格未能延续该 | 5m, 15m, 1h, 4h | 低波动率震荡市，大单冲击后市场快速恢复平衡 | active |
| `流动性点火动量追踪` | liquidity_grab_orderflow_momentum | discrete | 识别主要流动性池(大量止损单聚集区)被触发后，若订单流呈现持续单向攻击(连续多根 | 5m, 15m, 1h, 4h | 高波动率突破市，市场在关键事件或数据驱动下剧烈波动 | active |
| `流动性真空深度扫描` | 流动性耗尽回补 | discrete | 在大单耗尽事件触发后，立即扫描耗尽方向后方的订单簿深度；若深度低于正常水平的特定 | 5m, 15m, 1h, 4h | 常规流动性市场，偶尔出现单侧被动大单集群被集中消耗的事件 | active |
| `耗尽后价差跳变回补` | 流动性耗尽回补 | discrete | 大单被动耗尽瞬间导致做市商撤退、bid-ask价差急剧扩大，检测价差从正常水平跳 | 5m, 15m, 1h, 4h | 正常做市环境，做市商活跃，价差通常稳定在窄幅区间 | active |
| `rvol_scaled_roc` | volatility_state_momentum | discrete | direction_prior=1; factor = ts_rank(clos | 5m, 15m, 1h | ['vol_expand', 'trend_up'] | candidate |
| `squeeze_breakout_vol` | volatility_state_momentum | continuous | direction_prior=0; factor = (close - ts_ | 5m, 15m, 1h | ['vol_squeeze'] | candidate |
| `state_adaptive_ts_mom` | trend_following_momentum | hybrid | direction_prior=1; factor = ts_rank(clos | 5m, 15m, 1h | ['trend_up', 'trend_down'] | candidate |
| `vol_regime_amp_mom` | volatility_state_momentum | continuous | direction_prior=1; factor = (close - ts_ | 5m, 15m, 1h | ['vol_expand', 'trend_up', 'trend_down'] | candidate |
| `sqz_cvd_slope_div_v1` | 波动率状态 | continuous | squeeze_flag × ts_slope(cvd_norm, n_slop | 5m, 15m, 1h | ['vol_squeeze', 'vol_expand'] | candidate |
| `sqz_delta_accum_v1` | 订单流微观结构 | continuous | squeeze_flag × sign(ts_sum(taker_delta,  | 5m, 15m, 1h | ['vol_squeeze'] | candidate |
| `sqz_flow_kurtosis_v1` | 订单流微观结构 | continuous | squeeze_flag × ts_kurtosis(taper_delta,  | 5m, 15m | ['vol_squeeze'] | candidate |
| `sqz_obi_breakout_v1` | 均值反转 | continuous | squeeze_flag × (ts_mean(taker_delta, fas | 5m, 15m, 1h | ['vol_squeeze', 'trend_up', 'trend_down'] | candidate |
| `FundingVol_MeanRevert_v1` | 均值反转 | continuous | ts_mean(funding_rate, fr_lookback) * ts_ | 5m, 15m, 1h | ['trend_up', 'trend_down'] | candidate |
| `SqueezeBreak_Funding_v2` | 波动率状态 | continuous | zscore(close - ts_min(close, squeeze_len | 15m, 1h | ['vol_squeeze', 'vol_expand'] | candidate |
| `VolFunding_Divergence_v1` | 波动率状态 | hybrid | sign(taker_delta) * ts_rank(close, vol_l | 15m, 1h | ['vol_expand'] | candidate |
| `VolRegime_FundingFlow_v1` | 订单流微观结构 | hybrid | (taker_buy_vol - taker_sell_vol) / (take | 5m, 15m | ['vol_expand', 'trend_down'] | candidate |
| `VLRC_001_vol_liq_cascade_momentum` | 波动率状态 | continuous | sign(taker_delta) * ts_zscore(atr(close, | 5m, 15m, 1h | ['vol_expand', 'trend_up', 'trend_down'] | candidate |
| `VLRC_002_squeeze_burst_liq_exhaustion` | 订单流微观结构 | hybrid | (-1) * ts_delta(ts_sum(abs(taker_delta), | 5m, 15m | ['vol_squeeze'] | candidate |
| `VLRC_003_vol_state_weighted_liquidation_pressure` | 订单流微观结构 | continuous | ema( (taker_delta / ema(abs(taker_delta) | 5m, 15m, 1h | ['vol_expand', 'vol_squeeze'] | candidate |
| `VLRC_004_liquidation_vol_regime_switch` | 波动率状态 | continuous | (ts_max(taker_delta,20) - ts_min(taker_d | 15m, 1h | ['vol_expand', 'trend_up', 'trend_down'] | candidate |
| `OI_ACCEL_TREND_V4` | 价量动量 | continuous | ts_delta(ts_delta(open_interest, k), k)  | 15m, 1h | ['trend_up', 'trend_down', 'vol_expand'] | candidate |
| `OI_CVD_DIVERGE_V2` | 订单流微观结构 | continuous | ts_corr(ts_delta(open_interest, 1), take | 5m, 15m, 1h | ['trend_up', 'trend_down', 'vol_expand'] | candidate |
| `OI_D_MOM_V1` | 订单流微观结构 | continuous | ts_zscore(ts_delta(open_interest, k) / t | 5m, 15m, 1h | ['trend_up', 'trend_down'] | candidate |
| `OI_MOM_REGIME_V3` | 波动率状态 | hybrid | ts_delta(open_interest, k_oi) / ts_delay | 5m, 15m, 1h | ['trend_up', 'trend_down', 'vol_expand'] | candidate |
| `ADTM_Trend_V1` | 价量动量 | continuous | (sum(max(0,high-low_prev_close),5)-sum(m | 5m, 15m, 1h | trend_up | candidate |
| `Keltner_VolSqueeze_V1` | 波动率状态 | hybrid | (close-ts_max(high,20))/(1.5*ts_avg(true | 5m, 15m, 1h | vol_squeeze | candidate |
| `TakerCVD_Divergence_V1` | 订单流微观结构 | continuous | ts_corr(taker_delta_norm,cvd_norm,15) | 5m, 15m, 1h | vol_expand | candidate |
| `ZigZag_Break_Price_V1` | 均值反转 | discrete | abs(close-prev_turning_point)*direction_ | 5m, 15m, 1h | trend_down | candidate |
| `delta_vol_zscore_fade_v1` | 订单流微观结构 | continuous | taker_delta = taker_buy_vol - taker_sell | 5m, 15m | ['vol_expand', 'trend_up', 'trend_down'] | candidate |
| `funding_reversal_pressure_v1` | 价格动量 | continuous | funding_pct = (funding_rate - ts_mean(fu | 15m, 1h | ['vol_expand', 'trend_up', 'trend_down'] | candidate |
| `microstructure_breakout_momo_v1` | 均值反转 | hybrid | vwwap = sum(close * volumes, 20) / sum(v | 15m, 1h | ['trend_up', 'trend_down', 'vol_expand'] | candidate |
| `vol_skew_atr_funding_regime_v1` | 波动率状态 | discrete | state = sign(vol_skew) * sign(atr_slope) | 15m, 1h | ['vol_expand', 'vol_squeeze', 'trend_up', 'trend_down'] | candidate |
| `FundOIMom_001_v1` | 资金流微观结构 | continuous | ts_corr(ts_delta(funding_rate, 1), ts_de | 5m, 15m, 1h | ['trend_up', 'trend_down'] | candidate |
| `FundOIMom_002_v1` | 波动率状态 | continuous | ts_rank(ts_delta(open_interest, k) / ts_ | 15m, 1h | ['vol_expand', 'trend_up', 'trend_down'] | candidate |
| `FundOIMom_003_v1` | 订单流微观结构 | hybrid | zscore(ts_delta(open_interest, 1), windo | 5m, 15m | ['trend_up', 'trend_down'] | candidate |
| `FundOIMom_004_v1` | 均值回归与状态切换 | continuous | clip(ts_delta(funding_rate, 1) / ts_std( | 15m, 1h | ['trend_up', 'trend_down', 'vol_expand', 'vol_squeeze'] | candidate |
| `Alpha_CumFR_OI_Corr_v3` | 波动率状态 | continuous | -ts_corr(ts_sum(funding_rate, cum_wnd),  | 15m, 1h | ['vol_expand', 'vol_squeeze'] | candidate |
| `Alpha_FR_OI_Divergence_v1` | 订单流微观结构 | continuous | -rank_z(ts_mean(funding_rate, fwnd)) * r | 5m, 15m, 1h | ['vol_expand', 'trend_up', 'trend_down'] | candidate |
| `Alpha_FR_Zscore_CrowdFade_v2` | 均值反转 | continuous | -((funding_rate - ts_ewm_mean(funding_ra | 5m, 15m, 1h | ['vol_expand', 'trend_up', 'trend_down'] | candidate |
| `Alpha_FundingOI_RegimeShift_v4` | 价量动量 | hybrid | (sign(ts_delta(funding_rate, 1)) * -1) * | 5m, 15m, 1h | ['vol_expand', 'trend_up', 'trend_down'] | candidate |
| `CVD_REGIME_MOMENTUM_v1` | 订单流微观结构 | continuous | cvd = ts_sum(taker_delta, lookback_regim | 5m, 15m, 1h | ['trend_up', 'trend_down', 'vol_expand', 'vol_squeeze'] | candidate |
| `OFI_IMPACT_REGIME_v1` | 订单流微观结构 | hybrid | impact_raw = abs(ts_delta(close, 1)) / ( | 15m, 1h | ['vol_expand', 'trend_up', 'trend_down'] | candidate |
| `OFI_SQUEEZE_BREAKOUT_v1` | 波动率状态 | discrete | squeeze_flag = (ts_bbw(close, bb_period) | 15m, 1h | ['vol_squeeze', 'vol_expand'] | candidate |
| `VOL_REGIME_OFI_v1` | 波动率状态 | continuous | ofi_raw = (taker_buy_vol - taker_sell_vo | 5m, 15m, 1h | ['vol_expand', 'vol_squeeze'] | candidate |
| `FR_CVD_DIVERGENCE_REGIME_V1` | 价量动量 | continuous | (ts_rank(cvd_norm, n) - ts_rank(close, n | 15m, 1h | ['trend_up', 'trend_down'] | candidate |
| `FR_EXHAUSTION_DELTA_REGIME_V1` | 订单流微观结构 | continuous | sign(funding_rate) * (1 - ts_corr(taker_ | 5m, 15m, 1h | ['trend_up', 'trend_down', 'vol_expand'] | candidate |
| `FR_TAKER_EXHAUSTION_VELOCITY_V1` | 订单流微观结构 | continuous | sign(funding_rate) * (-1 * ts_delta(ts_e | 5m, 15m | ['trend_up', 'trend_down', 'vol_expand'] | candidate |
| `FR_TAKER_PRESSURE_DECAY_V1` | 均值反转 | continuous | sign(funding_rate) * (ts_ema(taker_buy_r | 5m, 15m, 1h | ['trend_up', 'vol_expand'] | candidate |
| `CVD_Divergence_Z` | 价量动量 | continuous | cvd_norm = ts_standardize(cvd, 21); z_sc | 15m, 1h | ['trend_down', 'trend_up'] | candidate |
| `OrderBook_Depth_Imbalance` | 订单流微观结构 | continuous | imb = (bid_sz[0]-ask_sz[0]) / (bid_sz[0] | 5m, 15m | ['vol_squeeze', 'trend_up'] | candidate |
| `TakerExhaustion_Ratio` | 订单流微观结构 | continuous | te_ratio = abs(taker_delta) / (vol * pct | 5m, 15m | ['vol_expand', 'trend_up'] | candidate |
| `Volatility_Regime_Shift` | 波动率状态 | continuous | vol_5m = ts_std(return, 5); vol_15m = ts | 5m, 15m, 1h | ['vol_squeeze'] | candidate |
| `ATR_Vol_Squeeze_ZZ` | volatility_state | continuous | atr = ts_mean(tr, n); vol_ratio = atr /  | 5m, 15m, 1h | vol_squeeze | candidate |
| `CVD_Norm_Oversubscribed` | price_volume_momentum | discrete | cvd = taker_buy_vol - taker_sell_vol; cv | 5m, 15m, 1h | trend_up, trend_down | candidate |
| `VP_POC_Divergence` | price_volume_momentum | continuous | poc_oi = volume_profile_poc(highs, lows, | 5m, 15m, 1h | trend_up, trend_down, vol_expand | candidate |
| `Volume_Delta_Imbalance` | order_flow_microstructure | continuous | delta = taker_buy_vol - taker_sell_vol;  | 5m, 15m, 1h | trend_up, trend_down, vol_expand | candidate |
| `CascadeClusterMagnitude_v1` | 波动率状态 | continuous | eps=1e-8; wick_long=(close-low)/(high-lo | 5m, 15m | ['vol_expand'] | candidate |
| `DislocVwapRecovery_v1` | 均值反转 | continuous | eps=1e-8; vwap_dev=(close-tb_sum(close*v | 5m, 15m | ['vol_expand', 'trend_down', 'trend_up'] | candidate |
| `ExhaustionSnapback_v1` | 订单流微观结构 | hybrid | eps=1e-8; wick_long=(close-low)/(high-lo | 5m, 15m, 1h | ['vol_expand', 'vol_squeeze'] | candidate |
| `LiqSweepDensity_v1` | 订单流微观结构 | continuous | eps=1e-8; wick_long=(close-low)/(high-lo | 5m, 15m, 1h | ['vol_expand', 'trend_down'] | candidate |
| `AlphaVol_breakout_v1` | 波动率状态 | hybrid | (close - ts_max(high, lookback)) / ts_st | 15m, 1h | ['trend_up', 'vol_expand'] | candidate |
| `CVD_momentum_regime_v1` | 订单流微观结构 | continuous | ts_regression_slope(cvd_norm, reg_len) * | 5m, 15m | ['trend_up'] | candidate |
| `MeanRev_squeeze_revert_v1` | 均值反转 | hybrid | -(close - vwap_session) / atr_period * t | 15m, 1h | ['vol_expand'] | candidate |
| `Microstructural_gap_fill_v1` | 订单流微观结构 | continuous | sum(taker_buy_volume - taker_sell_volume | 5m, 15m | ['trend_up', 'vol_expand'] | candidate |
| `LiQuid_Cascade_Fractal_04` | 价量动量 | continuous | ema(ts_max(volume, 5) / ema(volume, 50), | 5m, 15m | ['trend_down', 'trend_up', 'vol_expand'] | candidate |
| `LiQuid_Cascade_Mom_01` | 订单流微观结构 | continuous | z_score(taker_buy_vol - taker_sell_vol,  | 5m, 15m | ['trend_down', 'vol_expand'] | candidate |
| `LiQuid_Rebound_Damp_02` | 均值反转 | continuous | ts_max(close, bars_since_liq) - close) / | 5m, 15m, 1h | ['vol_expand', 'trend_down'] | candidate |
| `LiQuid_Vol_Regime_03` | 波动率状态 | hybrid | if(oi_delta_pct > oi_threshold AND taker | 5m, 15m, 1h | ['vol_expand', 'vol_squeeze'] | candidate |
| `MeanRevert_HighFreq_RSI_VWAP_Deviation_v1` | 均值反转 | continuous | vwap = cumsum(close * volume) / cumsum(v | 5m, 15m, 1h | ['vol_expand', 'vol_squeeze'] | candidate |
| `Microstructure_TakerImbal_CVDZscore_v1` | 订单流微观结构 | hybrid | delta = taker_buy_vol - taker_sell_vol;  | 5m, 15m | ['trend_up', 'trend_down', 'vol_expand', 'vol_squeeze'] | candidate |
| `RegimeAdapt_MultiTF_MomentumRank_v1` | 价量动量 | continuous | alpha = ts_rank(close / ts_delay(close,  | 5m, 15m, 1h | ['trend_up', 'trend_down', 'vol_expand'] | candidate |
| `TrendRegime_VolAdj_ReturnBreakout_v1` | 价量动量 | continuous | ret_5 = close / ts_delay(close, 5) - 1;  | 5m, 15m, 1h | ['trend_up', 'trend_down', 'vol_expand'] | candidate |
| `VolRegime_KeltnerATR_ChannelBreak_v1` | 波动率状态 | continuous | atr = ts_mean(max(high - low, max(abs(hi | 5m, 15m, 1h | ['vol_expand', 'vol_squeeze'] | candidate |
| `OFI_persistence_score_v1` | 订单流微观结构 | continuous | ts_mean(sign(taker_delta) == sign(ts_del | 5m, 15m, 1h | ['trend_up', 'trend_down'] | candidate |
| `cvd_price_divergence_v1` | 订单流微观结构 | continuous | ts_rank(ts_delta(close, lookback), lookb | 15m, 1h | ['trend_up', 'trend_down'] | candidate |
| `delta_impulse_absorb_v1` | 订单流微观结构 | continuous | abs(ts_sum(taker_delta, impulse_window)) | 5m, 15m | ['trend_up', 'trend_down', 'vol_expand'] | candidate |
| `ofi_volregime_adaptive_v1` | 波动率状态 | hybrid | (ts_ema(abs(taker_delta), ema_fast) / ts | 5m, 15m | ['trend_up', 'trend_down', 'vol_expand'] | candidate |
| `FR_OI_SQUEEZE_002_v1` | 资金费率与持仓结构 | continuous | z_fr = (funding_rate - ts_ema(funding_ra | 1h | ['vol_expand', 'trend_up', 'trend_down'] | candidate |
| `OI_LIQ_PRESSURE_004_v1` | 均值反转 | continuous | oi_norm = open_interest / ts_ema(open_in | 15m, 1h | ['vol_expand', 'vol_squeeze'] | candidate |
| `OI_MOM_DIVERGE_001_v1` | 持仓量动量背离 | continuous | factor = ts_corr(change(open_interest, k | 15m, 1h | ['trend_up', 'trend_down', 'vol_expand'] | candidate |
| `OI_PRICE_REGIME_003_v1` | 订单流微观结构 | hybrid | ret_5m = (close - ts_delay(close, 5)) /  | 5m, 15m | ['trend_up', 'trend_down', 'vol_expand'] | candidate |
| `COMPLX_003` | 价量动量 | hybrid | ts_rank(close / ts_min(close, lookback)  | 15m, 1h | ['trend_up', 'trend_down', 'vol_expand'] | candidate |
| `PFIMOM_001` | 订单流微观结构 | continuous | ts_corr(ts_delta(cvd_norm,1), ts_delta(c | 5m, 15m, 1h | ['trend_up', 'vol_squeeze'] | candidate |
| `TEXS_002` | 订单流微观结构 | continuous | -ts_rank(taker_delta, decay_window) * ta | 5m, 15m | ['vol_squeeze', 'vol_expand'] | candidate |
| `VOLREGIME_004` | 波动率状态 | continuous | tanh(ts_zscore(ts_atr(highs, lows, close | 5m, 15m, 1h | ['vol_expand', 'vol_squeeze'] | candidate |
| `cvDivergence_v1` | 订单流微观结构 | continuous | price_rank = ts_rank(high, L); cvd_rank  | 5m, 15m, 1h | ['trend_up', 'trend_down'] | candidate |
| `cvdPersistDiv_v1` | 订单流微观结构 | hybrid | div_sign = sign(ts_rank(high, L1) - ts_r | 5m, 15m, 1h | ['trend_up', 'trend_down'] | candidate |
| `cvdSlopeCross_v1` | 订单流微观结构 | continuous | price_slope = ts_linreg_slope(close, L); | 5m, 15m, 1h | ['trend_up', 'trend_down', 'vol_expand'] | candidate |
| `cvdVolProfileDiv_v1` | 订单流微观结构 | continuous | vol_ratio = volume / (ts_ewm(volume, L)  | 5m, 15m, 1h | ['vol_expand', 'trend_up', 'trend_down'] | candidate |
| `EXP_CONFIRM_003` | 订单流微观结构 | continuous | recent_squeeze = ts_mean(squeeze_state,  | 5m, 15m, 1h | ['vol_expand'] | candidate |
| `SQZ_DEPTH_001` | 波动率状态 | continuous | squeeze_ratio = (bb_upper - bb_lower) /  | 5m, 15m, 1h | ['vol_squeeze'] | candidate |
| `SQZ_RELEASE_002` | 波动率状态 | hybrid | squeeze_state = (bb_upper < kc_upper) AN | 5m, 15m, 1h | ['vol_squeeze', 'vol_expand'] | candidate |
| `VOL_JERK_004` | 波动率状态 | continuous | vol_fast = ts_atr(highs, lows, closes, f | 5m, 15m, 1h | ['vol_squeeze', 'vol_expand'] | candidate |
| `LiquidityHysteresis_v1` | 订单流微观结构 | continuous | ts_regression_slope(depth_imbalance, ret | 5m, 15m | ['trend_up', 'trend_down', 'vol_expand'] | candidate |
| `TakerFlowMomentum_v1` | 订单流微观结构 | continuous | ts_rank(cvd_norm / (ts_std(cvd_norm, loo | 5m, 15m, 1h | ['trend_up', 'trend_down'] | candidate |
| `VWAPCostAdaptive_v1` | 均值回归 | hybrid | (vwap_intra - close) / atr_dynamic * cos | 5m, 15m | ['vol_squeeze', 'vol_expand'] | candidate |
| `VolRegimeCarry_v1` | 波动率状态 | continuous | (ts_std(returns, short_w) / ts_std(retur | 15m, 1h | ['vol_expand', 'vol_squeeze'] | candidate |
| `CostResilientFlowDivergence_v1` | 订单流微观结构 | hybrid | ts_rank(taker_delta_norm, lb1) - sign(ts | 15m, 1h | ['trend_up', 'trend_down', 'vol_squeeze'] | candidate |
| `TakerFlowImpulse_v1` | 订单流微观结构 | continuous | ts_sum(taker_delta, lookback) / ts_sum(v | 5m, 15m, 1h | ['trend_up', 'trend_down', 'vol_expand'] | candidate |
| `TakerRegimePersistence_v1` | 订单流微观结构 | continuous | clamp(taker_ratio_ma - taker_ratio_slow_ | 5m, 15m | ['trend_up', 'trend_down'] | candidate |
| `VolumePressureVolSqueeze_v1` | 波动率状态 | continuous | ts_std(returns, squeeze_lb) / ts_std(ret | 15m, 1h | ['vol_squeeze', 'vol_expand'] | candidate |
| `cvd_abs_break_v1` | 价量动量 | hybrid | abs_ratio = sign(ts_sum(taker_delta, W_a | 5m, 15m | ['vol_squeeze', 'vol_expand'] | candidate |
| `cvd_abs_regime_v1` | 订单流微观结构 | continuous | cvd_abs_ratio = sign(ts_sum(taker_delta, | 5m, 15m, 1h | ['vol_squeeze', 'vol_expand'] | candidate |
| `vacuum_cvd_imbal_v1` | 订单流微观结构 | continuous | vol_range = ts_max(high, W_outer) - ts_m | 5m | ['vol_squeeze'] | candidate |
| `vacuum_depth_5m_v1` | 波动率状态 | continuous | vol_range = ts_max(high, W_outer) - ts_m | 5m, 15m | ['vol_squeeze'] | candidate |
| `CrossTimeframeConsensus_1h_v1` | 均值反转 | continuous | r5m = ts_regression_residual(close, clos | 5m, 15m, 1h | ['trend_up', 'trend_down', 'vol_squeeze', 'vol_expand'] | candidate |
| `CvdAbsorptionReversal_5m_v1` | 订单流微观结构 | continuous | signal = -sign(cvd_norm) * ts_regression | 5m | ['vol_squeeze', 'trend_down'] | candidate |
| `TakerPressureDecay_5m_v1` | 订单流微观结构 | hybrid | taker_delta = taker_buy_vol - taker_sell | 5m | ['trend_up', 'vol_expand'] | candidate |
| `VolRegimeAdaptiveMomentum_15m_v1` | 波动率状态 | continuous | vol_regime = ts_ewm_vol(close, 60) / ts_ | 15m | ['trend_up', 'trend_down', 'vol_squeeze'] | candidate |
| `AbsorptionIntensityRatio_v2` | 订单流微观结构 | continuous | intensity = sum(abs(taker_delta), N) / ( | 5m, 15m, 1h | ['vol_squeeze', 'trend_down', 'trend_up'] | candidate |
| `CvdExtremumReversal_v1` | 均值反转 | hybrid | cvd_z = (cvd_norm - ts_mean(cvd_norm, N) | 5m, 15m, 1h | ['trend_down', 'trend_up', 'vol_squeeze'] | candidate |
| `CvdPriceDivergence_v1` | 订单流微观结构 | continuous | diverge = corr(taker_delta, returns, N)  | 5m, 15m, 1h | ['trend_down', 'vol_squeeze', 'vol_expand'] | candidate |
| `HiddenLiqPressure_v1` | 波动率状态 | continuous | expected_move = ts_std(taker_delta, N) / | 5m, 15m, 1h | ['vol_expand', 'trend_down', 'vol_squeeze'] | candidate |
| `cvd_absorb_duration_v2` | 订单流微观结构 | hybrid | pressure = abs(taker_delta) / (ts_max(hi | 5m, 15m | ['vol_squeeze', 'trend_up', 'trend_down'] | candidate |
| `cvd_absorb_pressure_ratio_v1` | 订单流微观结构 | continuous | absorb = ts_sum(abs(taker_delta), window | 5m, 15m, 1h | ['vol_squeeze', 'trend_up', 'trend_down'] | candidate |
| `cvd_absorb_vol_confirm_v4` | 波动率状态 | continuous | absorb_pressure = abs(ts_sum(taker_delta | 5m, 15m, 1h | ['vol_squeeze'] | candidate |
| `cvd_bid_ask_absorb_asym_v3` | 订单流微观结构 | continuous | bid_absorb = ts_sum(max(0, -taker_delta) | 5m, 15m | ['vol_squeeze', 'trend_down'] | candidate |
| `CascadeFunding_Conviction_v1` | 订单流微观结构 | continuous | cascade_raw = ts_sum(taker_delta, L1) /  | 5m, 15m | ['vol_expand', 'vol_squeeze'] | candidate |
| `FundingReversal_ZScore_v1` | 均值反转 | continuous | fr_z = (funding_rate - ts_mean(funding_r | 5m, 15m, 1h | ['trend_up', 'trend_down', 'vol_squeeze'] | candidate |
| `LiqCascade_TakerPressure_v1` | 订单流微观结构 | continuous | signal = ts_rank(ts_sum(taker_delta, L1) | 5m, 15m | ['vol_expand'] | candidate |
| `LiqVoid_Recovery_v1` | 波动率状态 | hybrid | wick_body_ratio = (high - low - abs(clos | 5m, 15m, 1h | ['vol_expand', 'vol_squeeze'] | candidate |
| `FundingZ_2H_Pulse` | 资金费率状态 | continuous | (fundingRate_2h - ts_mean(fundingRate_2h | 15m, 1h | vol_expand,trend_up,trend_down | candidate |
| `LiquidityCascade_Z` | 清算动量 | hybrid | liq_z = (close_1h - ts_max(high_1h, 24)) | 1h, 15m | vol_expand,trend_up,trend_down | candidate |
| `TakerFlow_2H_Delta` | 订单流微观结构 | discrete | cvd_delta_2h_norm = (taker_buy_vol_2h -  | 5m, 15m | vol_squeeze,trend_up | candidate |
| `OI_Velocity_Taker_Imbalance_Confirm` | 订单流微观结构 | discrete | ts_sign(oi_v) * ts_sign(taker_delta_norm | 5m, 15m, 1h | trend_up, trend_down | candidate |
| `OI_Velocity_Taker_Imbalance_Divergence` | 波动率状态 | continuous | ts_rank(oi_v, 15) * ts_zscore(taker_delt | 5m, 15m, 1h | vol_expand | candidate |
| `OI_Velocity_Taker_Imbalance_Momentum` | 订单流微观结构 | continuous | ts_rank(oi_v, 5) * ts_sign(taker_delta_n | 5m, 15m, 1h | trend_up | candidate |
| `OI_Velocity_Taker_Imbalance_Reversal` | 价量动量 | hybrid | ts_rank(oi_v, 10) * ts_crossover(taker_d | 5m, 15m, 1h | vol_squeeze | candidate |
| `BOOK_RESILIENCE_DECAY_v1` | 波动率状态 | continuous | kfsi_t = ts_cov(dclose, signed_vol, N) / | 5m, 15m | ['vol_expand', 'trend_up', 'trend_down'] | candidate |
| `OFI_KFSI_NL_INTERACT_v1` | 订单流微观结构 | continuous | ofi = Σ_{i=0}^{W-1} (bid_vol_delta_i - a | 5m, 15m | ['vol_expand', 'trend_up', 'trend_down'] | candidate |
| `OFI_MOMR_REGIME_BLEND_v1` | 均值反转 | hybrid | ofi_raw = Σ(bid_vol_delta - ask_vol_delt | 5m, 15m, 1h | ['trend_up', 'trend_down', 'vol_expand', 'vol_squeeze'] | candidate |
| `TAKER_PRESSURE_SURVIVAL_v1` | 订单流微观结构 | hybrid | taker_delta = taker_buy_vol - taker_sell | 5m, 15m, 1h | ['trend_up', 'trend_down', 'vol_expand'] | candidate |
| `MTF_Vol_Convergence_v1` | 订单流微观结构 | hybrid | vol_ratio_5m_1h = ATR(5m, n_atr) / ATR(1 | 5m, 15m, 1h | ['vol_squeeze', 'trend_up', 'trend_down'] | candidate |
| `RSI_Regime_Thaw_v1` | 均值反转 | hybrid | signal = sign(50 - RSI(close, r)) * (1 - | 5m, 15m, 1h | ['vol_squeeze', 'trend_down'] | candidate |
| `Squeeze_Breakout_Vol_v1` | 波动率状态 | discrete | squeeze_dur = count_consecutive(BB_width | 5m, 15m | ['vol_squeeze', 'vol_expand'] | candidate |
| `Squeeze_Zscore_MRV_v1` | 均值反转 | continuous | z = (close - ts_mean(close, n)) / max(ts | 5m, 15m, 1h | ['vol_squeeze'] | candidate |
| `CVD_MOMENTUM_DIVERGENCE_v1` | 订单流微观结构 | continuous | cvd_slope = ts_ols_slope(cvd_norm, t, N) | 5m, 15m, 1h | ['vol_expand', 'trend_up', 'trend_down'] | candidate |
| `EXHAUSTION_REGIME_COMPOSITE_v1` | 均值反转 | hybrid | ato = (close - open) / (open + ε); dir_p | 5m, 15m, 1h | ['trend_up', 'trend_down', 'vol_expand'] | candidate |
| `TAKER_EXHAUST_TF_GATE_v1` | 订单流微观结构 | continuous | score_tf = -ts_corr(cumsum(taker_delta,  | 5m, 15m, 1h | ['vol_squeeze'] | candidate |
| `TAKER_INTENSITY_DECAY_v1` | 波动率状态 | continuous | taker_intensity = abs(taker_delta) / (vo | 5m, 15m, 1h | ['trend_up', 'trend_down'] | candidate |
| `布林带波动率收缩 (Squeeze) 突破` | 突破 | discrete | 当布林带带宽收缩至低位（波动率极低压缩）后，收盘价放量突破上轨顺势做多，跌破中轨 | 5m, 15m, 1h, 4h | 低波动盘整后突破 | active |
| `跨币种相对强弱势轮动对冲` | 轮动 | discrete | 在 BTC、ETH、SOL 之间计算近 N 根 K 线的相对动量 ROC，做多强 | 5m, 15m, 1h, 4h | 全天候 (All-Weather) | active |
| `震荡箱体 RSI 极限超卖回归` | 均值回归 | discrete | 在无趋势震荡市（Range Regime）中，价格触及下轨且 RSI(14)<2 | 5m, 15m, 1h, 4h | 箱体震荡市 (Range) | active |

---

## 2. 因子家族与卡片详情 (Detailed Factor Cards by Family)

### 2.1 RSI 超卖反转
#### 【FactorCard】`RSI 超卖脉冲反转`
- **公式/逻辑**: 快速 RSI(2) 跌入超卖区代表短期动量已经衰竭,但价格可能仍惯性下探,此时做多博弈向均值的脉冲式反弹;持有周期短,以 RSI 回到中性区或固定止盈/止损离场。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `rsi_period`: default=2, low=1, high=6 (float)
  - `oversold_threshold`: default=10, low=5, high=30 (float)
  - `exit_rsi`: default=50, low=40, high=70 (float)
  - `max_hold_bars`: default=5, low=1, high=20 (float)
  - `stop_atr_mult`: default=2.5, low=1.5, high=4.0 (float)
- **适用状态**: `区间震荡市、下跌末段的技术性超跌反弹`
- **失效条件**: `强单边趋势市(连续阴跌、恐慌式下跌)中 RSI 会持续钝化,超卖之后继续超卖,反弹迟迟不来,策略会连续止损;趋势因子(如价格持续位于长均线下方且斜率向下)明确时失效。`
- **注册插件**: `内置/待注册`

### 2.2 Regime检测 + 流动性验证
#### 【FactorCard】`Regime转换陷阱Delta方向确认`
- **公式/逻辑**: 专门捕捉波动率regime切换的假突破陷阱：当波动率从低波急升至高波时（传统上视为突破信号），用delta volume的净方向判断这是否为流动性陷阱——若delta volume显示大单集中在反方向（如价格上涨但delta净卖），则判定为陷阱并反向持仓或不入场，delta volume与价格方向一致时才确认为真突破。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `regime_window`: default=20, low=10, high=40 (float)
  - `switch_trigger_mult`: default=1.5, low=1.2, high=2.0 (float)
  - `delta_confirm_bars`: default=3, low=2, high=6 (float)
  - `delta_net_threshold`: default=0.2, low=0.1, high=0.4 (float)
  - `trap_position_pct`: default=50, low=25, high=75 (float)
  - `confirmation_window`: default=5, low=3, high=10 (float)
- **适用状态**: `波动率regime切换临界点（低波→高波的过渡窗口，通常持续3-10根K线）`
- **失效条件**: `（1）长期稳定高波动环境，regime切换检测不触发，无交易机会；（2）真突破场景中delta volume短期随机波动导致误判为陷阱，完全错过趋势行情；（3）regime切换速度极快（如闪崩后立即恢复），delta volume采样窗口内数据不足以判别。`
- **注册插件**: `内置/待注册`

### 2.3 Regime自适应/元策略
#### 【FactorCard】`ADX状态开关混合`
- **公式/逻辑**: 用ADX（或波动率/趋势过滤器）实时判定市场状态：强趋势时启用均线趋势子策略，震荡时切换到布林带回归子策略，把'换状态就失效'变成显式的状态切换逻辑。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `adx_window`: default=14, low=7, high=30 (float)
  - `adx_threshold`: default=25, low=15, high=40 (float)
  - `trend_fast_ma`: default=20, low=5, high=50 (float)
  - `trend_slow_ma`: default=60, low=30, high=200 (float)
  - `mr_bb_window`: default=20, low=10, high=40 (float)
  - `mr_bb_k`: default=2.0, low=1.5, high=3.0 (float)
- **适用状态**: `全状态通用，但依赖状态指标能及时区分趋势/震荡；最适配牛熊交替、状态缓慢迁移的市况`
- **失效条件**: `状态判定滞后导致子策略切换在错误时点（刚切进攻就转震荡）；ADX钝化期两套子策略同时小亏、双重磨损。`
- **注册插件**: `内置/待注册`

### 2.4 Regime自适应多引擎 / 状态检测+子策略加权
#### 【FactorCard】`状态自适应双引擎轮动`
- **公式/逻辑**: 用长期趋势斜率/均线排列/ADX/相关性等状态指标在线判定当前市场状态，分配资金给对应的子引擎（趋势或均值回归），状态切换时平滑换挡。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `adx_length`: default=14, low=7, high=30 (float)
  - `state_lookback_days`: default=120, low=40, high=250 (float)
  - `state_switch_threshold`: default=0.3, low=0.1, high=0.5 (float)
  - `trend_weight_max`: default=0.8, low=0.5, high=1.0 (float)
  - `meanrev_weight_max`: default=0.6, low=0.3, high=0.9 (float)
  - `corr_filter_days`: default=60, low=20, high=120 (float)
  - `rebalance_days`: default=5, low=1, high=21 (float)
- **适用状态**: `全状态自适应（趋势市/震荡市/高波动市之间切换的市场，状态信号切换频率适中、可辨识）`
- **失效条件**: `状态判定的滞后与振荡：市场在趋势与震荡之间高频抖动时，信号反复翻转导致不断切换子策略并承担双向磨损成本；状态指标本身失效（如ADX横盘）时引擎失去判别力。`
- **注册插件**: `内置/待注册`

### 2.5 Squeeze 突破 / 均值回归反转
#### 【FactorCard】`波动率压缩突破`
- **公式/逻辑**: 当布林带带宽收窄到Keltner通道内部(波动率被压缩)时等待方向选择，放量/宽幅K线突破压缩区间上沿做多、下沿做空，入场后以突破点的ATR倍数作为移动止损。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `bb_period`: default=20, low=10, high=40 (float)
  - `bb_mult`: default=2.0, low=1.5, high=3.0 (float)
  - `kc_period`: default=20, low=10, high=40 (float)
  - `kc_mult`: default=1.5, low=1.0, high=2.5 (float)
  - `squeeze_min_bars`: default=3, low=1, high=10 (float)
  - `atr_stop_mult`: default=1.5, low=1.0, high=3.0 (float)
- **适用状态**: `长期盘整后波动率即将扩张的趋势启动市`
- **失效条件**: `长期低波动横盘(流动性枯竭)导致多次假突破；突破后缩量回落回区间内部时策略失效；crypto极端轧空/闪崩行情中止损被跳空击穿。`
- **注册插件**: `内置/待注册`

### 2.6 WorldQuant 101 改编因子族 (Formulaic Alpha 101)
#### 【FactorCard】`alpha101_001_v1`
- **公式/逻辑**: Alpha 1: 波动率调整动量峰值反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=5, low=2, high=20 (int)
  - `std_win`: default=20, low=5, high=50 (int)
  - `threshold`: default=0.3, low=0.1, high=0.8 (float)
- **适用状态**: `vol_expand, trend_reversal`
- **失效条件**: `超低波动横盘整理无方向`
- **注册插件**: `trading/agent/signals_custom/alpha101_001_v1.py`

#### 【FactorCard】`alpha101_003_v1`
- **公式/逻辑**: Alpha 3: 开盘价与成交量时序排位负相关背离反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=10, low=5, high=30 (int)
  - `rank_win`: default=10, low=5, high=30 (int)
  - `threshold`: default=0.5, low=0.2, high=0.9 (float)
- **适用状态**: `vol_expand, volume_divergence`
- **失效条件**: `量价齐升强单边趋势`
- **注册插件**: `trading/agent/signals_custom/alpha101_003_v1.py`

#### 【FactorCard】`alpha101_004_v1`
- **公式/逻辑**: Alpha 4: 滚动最低价极值均值回归
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=9, low=3, high=30 (int)
  - `threshold`: default=0.35, low=0.1, high=0.48 (float)
- **适用状态**: `range_boundary, oversold_bounce`
- **失效条件**: `下破关键支撑引发恐慌连续抛售`
- **注册插件**: `trading/agent/signals_custom/alpha101_004_v1.py`

#### 【FactorCard】`alpha101_006_v1`
- **公式/逻辑**: Alpha 6: 开盘价与成交量直接相关性负向背离
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=10, low=5, high=30 (int)
  - `threshold`: default=0.5, low=0.2, high=0.8 (float)
- **适用状态**: `vol_expand, trend_reversal`
- **失效条件**: `强单边放量主升浪`
- **注册插件**: `trading/agent/signals_custom/alpha101_006_v1.py`

#### 【FactorCard】`alpha101_009_v1`
- **公式/逻辑**: Alpha 9: 连续价格差分动量跟随与震荡反转自适应切换
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=5, low=2, high=20 (int)
  - `threshold`: default=0.0005, low=0.0001, high=0.005 (float)
- **适用状态**: `trend_up, trend_down, choppy_range`
- **失效条件**: `趋势假突破后快速剧烈洗盘`
- **注册插件**: `trading/agent/signals_custom/alpha101_009_v1.py`

#### 【FactorCard】`alpha101_012_v1`
- **公式/逻辑**: Alpha 12: 成交量变化符号与价格变化逆向脉冲
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `threshold`: default=0.001, low=0.0001, high=0.01 (float)
- **适用状态**: `vol_squeeze, choppy_range`
- **失效条件**: `持续放量单边推进`
- **注册插件**: `trading/agent/signals_custom/alpha101_012_v1.py`

#### 【FactorCard】`alpha101_014_v1`
- **公式/逻辑**: Alpha 14: 收益率加速度时序排位与开盘成交量相关性乘积
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=10, low=5, high=30 (int)
  - `rank_win`: default=15, low=5, high=40 (int)
  - `threshold`: default=0.1, low=0.02, high=0.35 (float)
- **适用状态**: `trend_exhaustion, vol_expand`
- **失效条件**: `超强动量加速不减速`
- **注册插件**: `trading/agent/signals_custom/alpha101_014_v1.py`

#### 【FactorCard】`alpha101_020_v1`
- **公式/逻辑**: Alpha 20: 跨Bar跳空跳跌缺口综合时序排位衰减
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=15, low=5, high=40 (int)
  - `threshold`: default=0.05, low=0.01, high=0.2 (float)
- **适用状态**: `gap_reversal, range_boundary`
- **失效条件**: `跳空高开高走不回补`
- **注册插件**: `trading/agent/signals_custom/alpha101_020_v1.py`

#### 【FactorCard】`alpha101_026_v1`
- **公式/逻辑**: Alpha 26: 峰值成交量与最高价时序相关性极值反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=5, low=3, high=20 (int)
  - `max_win`: default=3, low=2, high=10 (int)
  - `threshold`: default=0.5, low=0.2, high=0.85 (float)
- **适用状态**: `trend_climax, exhaustion`
- **失效条件**: `缩量阴跌无高位量能聚集`
- **注册插件**: `trading/agent/signals_custom/alpha101_026_v1.py`

#### 【FactorCard】`alpha101_028_v1`
- **公式/逻辑**: Alpha 28: 流动性均量与最低价相关性加中轴位移
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `vol_win`: default=20, low=10, high=50 (int)
  - `corr_win`: default=5, low=3, high=15 (int)
  - `threshold`: default=0.4, low=0.1, high=0.8 (float)
- **适用状态**: `range_boundary, liquidity_reversion`
- **失效条件**: `流动性枯竭断崖式下跌`
- **注册插件**: `trading/agent/signals_custom/alpha101_028_v1.py`

#### 【FactorCard】`alpha101_033_v1`
- **公式/逻辑**: Alpha 33: Bar内开收价差收益率时序排位均值回归
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=15, low=5, high=40 (int)
  - `threshold`: default=0.35, low=0.1, high=0.48 (float)
- **适用状态**: `intrabar_reversion, choppy_range`
- **失效条件**: `实体大阴线大阳线突破无回撤`
- **注册插件**: `trading/agent/signals_custom/alpha101_033_v1.py`

#### 【FactorCard】`alpha101_035_v1`
- **公式/逻辑**: Alpha 35: 低波低收益高成交量安静吸筹突破准备
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `vol_win`: default=32, low=10, high=60 (int)
  - `range_win`: default=16, low=5, high=40 (int)
  - `threshold`: default=0.2, low=0.05, high=0.5 (float)
- **适用状态**: `vol_squeeze`
- **失效条件**: `无量阴跌或波动持续收缩不释放`
- **注册插件**: `trading/agent/signals_custom/alpha101_035_v1.py`

#### 【FactorCard】`alpha101_038_v1`
- **公式/逻辑**: Alpha 38: 高位Bar内冲高推升衰竭反向做空
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=10, low=4, high=30 (int)
  - `threshold`: default=0.001, low=0.0001, high=0.01 (float)
- **适用状态**: `high_push_fade, trend_exhaustion`
- **失效条件**: `放量大阳线突破区间上轨`
- **注册插件**: `trading/agent/signals_custom/alpha101_038_v1.py`

#### 【FactorCard】`alpha101_041_v1`
- **公式/逻辑**: Alpha 41: 几何均价与典型均价偏度反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `threshold`: default=0.0005, low=0.0001, high=0.003 (float)
- **适用状态**: `intrabar_skewness, range_reversion`
- **失效条件**: `几何价与典型价偏度持续扩散`
- **注册插件**: `trading/agent/signals_custom/alpha101_041_v1.py`

#### 【FactorCard】`alpha101_049_v1`
- **公式/逻辑**: Alpha 49: 趋势曲率二阶差分加速度状态切换
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `threshold`: default=0.001, low=0.0002, high=0.005 (float)
- **适用状态**: `trend_acceleration, curve_switch`
- **失效条件**: `平缓匀速趋势二阶导为零`
- **注册插件**: `trading/agent/signals_custom/alpha101_049_v1.py`

#### 【FactorCard】`alpha101_053_v1`
- **公式/逻辑**: Alpha 53: 佳庆收盘位置值(CLV)变动率反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=9, low=3, high=25 (int)
  - `threshold`: default=0.3, low=0.05, high=0.7 (float)
- **适用状态**: `trend_climax, wick_rejection`
- **失效条件**: `光头光脚单边大K线`
- **注册插件**: `trading/agent/signals_custom/alpha101_053_v1.py`

### 2.7 cross_market_regime
#### 【FactorCard】`跨市场流动性真空传导策略`
- **公式/逻辑**: 流动性真空常先在关联市场间传导如国债→股市→加密市场，监测先导市场的流动性恢复信号后在滞后市场入场做趋势延续。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lead_lag_hours`: default=12, low=2, high=48 (float)
  - `lead_vol_recovery`: default=0.8, low=0.6, high=1.0 (float)
  - `lag_volume_surge`: default=1.5, low=1.2, high=2.5 (float)
  - `max_entry_delay_hours`: default=24, low=6, high=48 (float)
  - `position_scale`: default=0.5, low=0.25, high=1.0 (float)
- **适用状态**: `先导市场如美国国债期货成交量和波动率先恢复正常后6-24小时内，滞后市场如加密市场开始出现波动率扩张和成交量放大`
- **失效条件**: `市场脱钩或结构性变化导致跨市场传导失效；或两个市场同时进入流动性真空无时间差`
- **注册插件**: `内置/待注册`

### 2.8 hybrid_toxicity_passive
#### 【FactorCard】`毒性流衰减后被动限价入场`
- **公式/逻辑**: 在高毒性(VIN/VPIN高)阶段不入场,等毒性指标回落至低分位且挂单簿spread收窄恢复时,以被动限价单挂入,利用毒性消退后bid-ask spread压缩带来的逆选择成本降低来获利。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `vin_cooldown_percentile`: default=20, low=10, high=40 (float)
  - `spread_recovery_ratio`: default=0.8, low=0.5, high=0.95 (float)
  - `passive_offset_ticks`: default=1, low=0, high=3 (float)
  - `toxicity_lookback`: default=500, low=200, high=1000 (float)
  - `max_wait_bars`: default=30, low=10, high=60 (float)
- **适用状态**: `高波动事件后的冷却期,市场从信息不对称状态回归正常做市状态`
- **失效条件**: `毒性反弹(新一轮知情交易介入);spread重新走阔(做市商撤退);进入长时间低波动低流动性陷阱(无交易机会)`
- **注册插件**: `内置/待注册`

### 2.9 iceberg_order_level_detection
#### 【FactorCard】`冰山偏移跟随`
- **公式/逻辑**: 追踪冰山挂单重心的移动方向——买方冰山上移表明大资金抬高吸筹价位看多，卖方冰山下移表明大资金压低出货看空，跟随偏移方向交易。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback_window`: default=100, low=30, high=300 (float)
  - `iceberg_threshold`: default=0.7, low=0.5, high=0.95 (float)
  - `shift_confirm_periods`: default=5, low=2, high=15 (float)
  - `min_shift_magnitude`: default=0.3, low=0.1, high=1.0 (float)
  - `stop_loss_pct`: default=1.5, low=0.5, high=3.0 (float)
- **适用状态**: `趋势延续市（已有明确方向性走势，偏移与趋势同向）`
- **失效条件**: `震荡市中冰山价位随机漂移无方向性信号；或趋势反转初期冰山偏移方向与价格走势背离但尚未确认反转`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`冰山击穿跟随`
- **公式/逻辑**: 当检测到的冰山订单层被市场力量完全消耗（击穿），跟随突破方向入场，认为隐藏流动性已被清空后价格将加速运动。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback_window`: default=50, low=20, high=200 (float)
  - `iceberg_threshold`: default=0.7, low=0.5, high=0.95 (float)
  - `breakout_volume_mult`: default=2.0, low=1.3, high=4.0 (float)
  - `retest_window`: default=5, low=1, high=15 (float)
  - `stop_loss_pct`: default=1.0, low=0.5, high=2.5 (float)
- **适用状态**: `趋势启动市或关键价位突破市（波动率从低位扩张，成交量放大）`
- **失效条件**: `假突破市或震荡市中频繁出现冰山位短暂击穿后快速回落形成多空双杀；或低流动性时段的滑点放大导致回测失真`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`冰山吸筹做多`
- **公式/逻辑**: 检测到买方冰山挂单在某价位反复吸收卖压而价格不跌破，确认大资金在该区域吸筹后做多。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback_window`: default=50, low=20, high=200 (float)
  - `iceberg_threshold`: default=0.7, low=0.5, high=0.95 (float)
  - `bounce_confirm_bars`: default=3, low=1, high=10 (float)
  - `stop_loss_pct`: default=0.8, low=0.3, high=2.0 (float)
- **适用状态**: `区间震荡市（价格在明确支撑阻力内波动，成交量适中）`
- **失效条件**: `强单边下跌市中冰山买盘被持续击穿，说明大资金放弃防守或被套；或高波动市中价格频繁假突破冰山价位后快速回撤触发止损`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`冰山墙做空`
- **公式/逻辑**: 检测到卖方冰山挂单在阻力位反复成交但价格无法突破，确认该价位存在大量隐藏抛压后做空。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback_window`: default=50, low=20, high=200 (float)
  - `iceberg_threshold`: default=0.7, low=0.5, high=0.95 (float)
  - `resistance_touches`: default=3, low=2, high=6 (float)
  - `stop_loss_pct`: default=0.6, low=0.3, high=1.5 (float)
  - `take_profit_ratio`: default=1.5, low=1.0, high=3.0 (float)
- **适用状态**: `区间震荡市或上涨动能衰减的顶部区域（价格多次触及阻力但量能萎缩）`
- **失效条件**: `强突破市中巨量资金直接吞噬冰山卖盘导致价位被击穿；或重大利好驱动的单边上涨中冰山被连续吃掉`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`冰山撤单流动性预警`
- **公式/逻辑**: 检测到某价位冰山挂单突然大幅减少或完全撤单（流动性空洞），预示该侧防守力量消失，价格可能向撤单方向快速移动，据此提前布局。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback_window`: default=50, low=20, high=200 (float)
  - `iceberg_threshold`: default=0.7, low=0.5, high=0.95 (float)
  - `withdrawal_pct`: default=0.5, low=0.3, high=0.8 (float)
  - `entry_delay_bars`: default=2, low=0, high=5 (float)
  - `stop_loss_pct`: default=1.2, low=0.5, high=2.5 (float)
  - `timeframe`: default=5, low=1, high=15 (float)
- **适用状态**: `高波动市或事件驱动市（价格处于关键位附近，等待催化剂）`
- **失效条件**: `冰山撤单后迅速有新冰山在相近价位补位，流动性空洞被快速填补；或低波动横盘市中撤单仅为常规调仓无方向意义`
- **注册插件**: `内置/待注册`

### 2.10 liquidity_grab
#### 【FactorCard】`假突破回踩猎杀`
- **公式/逻辑**: 价格快速刺穿关键支撑/阻力后迅速回撤，在流动性被扫后反向入场，捕捉机构重新定价的回摆。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback_bars`: default=20, low=10, high=50 (float)
  - `wick_ratio`: default=0.6, low=0.4, high=0.8 (float)
  - `reclaim_bars`: default=3, low=1, high=8 (float)
  - `atr_period`: default=14, low=7, high=28 (float)
  - `stop_atr_mult`: default=1.5, low=0.8, high=3.0 (float)
  - `target_atr_mult`: default=2.5, low=1.0, high=5.0 (float)
  - `max_wick_atr`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `区间震荡市，波动率适中，流动性集中在明显水平位附近`
- **失效条件**: `强单边趋势市中突破后不再回踩直接延续；高波动极端行情中回撤幅度超过正常流动性回收范围导致止损频繁触发`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`分形流动性诱捕`
- **公式/逻辑**: 在高时间框架关键位附近，低时间框架出现多根K线形成'假性突破序列'——连续突破后快速收回，通过多时间框架共振识别高概率流动性诱捕点。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `htf_period`: default=4h, low=1h, high=1d (float)
  - `ltf_period`: default=15m, low=1m, high=1h (float)
  - `htf_lookback`: default=50, low=20, high=100 (float)
  - `ltf_bars_confirm`: default=3, low=2, high=6 (float)
  - `wick_pct_of_body`: default=1.0, low=0.5, high=2.0 (float)
  - `entry_atr_mult`: default=0.5, low=0.2, high=1.0 (float)
  - `sl_atr_mult`: default=1.2, low=0.6, high=2.5 (float)
  - `tp_r_structures`: default=3, low=1.5, high=5.0 (float)
- **适用状态**: `趋势回调市（主趋势向上的回调阶段或反之），高时间框架结构清晰但短期出现混沌`
- **失效条件**: `无明确高时间框架结构的随机波动市；低时间框架信号与高时间框架结构方向完全矛盾时`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`波动率压缩突破诱捕`
- **公式/逻辑**: 在波动率极度压缩后首次突破往往为假突破（流动性诱导），通过BB带宽/ATR百分位识别压缩态，在首次突破失败回撤后反向入场。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `bb_period`: default=20, low=10, high=30 (float)
  - `bb_squeeze_percentile`: default=20, low=10, high=30 (float)
  - `squeeze_lookback`: default=50, low=20, high=100 (float)
  - `breakout_atr_mult`: default=1.0, low=0.5, high=2.0 (float)
  - `failure_reclaim_bars`: default=5, low=2, high=10 (float)
  - `volume_confirm_mult`: default=1.5, low=1.0, high=2.5 (float)
  - `sl_atr_mult`: default=1.5, low=0.8, high=3.0 (float)
  - `tp_range_mult`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `低波动压缩市（即将变盘前夜），市场参与者等待方向，流动性在突破位单侧堆积`
- **失效条件**: `高波动延续市中波动率压缩信号本身失真；突破后伴随放量直接站稳不回撤说明真突破`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`流动性扫盘反转`
- **公式/逻辑**: 识别近期等高/等低点形成的流动性池，当价格以大影线刺穿并快速收回时做反向，本质是捕捉止损猎杀后的供需失衡。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `swing_lookback`: default=5, low=3, high=10 (float)
  - `cluster_tolerance_pct`: default=0.3, low=0.1, high=0.8 (float)
  - `min_touches`: default=2, low=2, high=4 (float)
  - `pierce_atr_mult`: default=0.3, low=0.1, high=0.8 (float)
  - `close_within_pct`: default=0.5, low=0.2, high=0.9 (float)
  - `slippage_atr_mult`: default=1.0, low=0.5, high=2.5 (float)
  - `rr_ratio`: default=2.0, low=1.5, high=4.0 (float)
- **适用状态**: `横盘整理市，价格在明确箱体运行，一侧流动性堆积明显`
- **失效条件**: `趋势启动市中流动性扫盘后价格继续沿原方向运动；低波动沉寂市中流动性池稀薄无明显止损堆积`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`订单块扫盘复位`
- **公式/逻辑**: 定位由大实体K线形成的订单块区域，当价格快速穿越该区域完成流动性获取后立即出现反向吞没，说明机构已完成扫单并在该价位重新建仓。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `ob_min_body_atr`: default=1.5, low=1.0, high=3.0 (float)
  - `ob_validity_bars`: default=30, low=15, high=60 (float)
  - `pierce_depth_atr`: default=0.5, low=0.2, high=1.5 (float)
  - `volume_spike_mult`: default=1.8, low=1.2, high=3.0 (float)
  - `engulf_confirmation`: default=True, low=False, high=True (float)
  - `sl_buffer_atr`: default=0.3, low=0.1, high=0.8 (float)
  - `tp_atr_mult`: default=3.0, low=1.5, high=6.0 (float)
  - `max_trades_per_ob`: default=1, low=1, high=2 (float)
- **适用状态**: `中等趋势市，存在可识别的订单块结构，成交量在扫盘时有明显放大`
- **失效条件**: `订单块被多次测试后已失效的衰竭市；极端高波动行情中价格直接击穿订单块不再返回`
- **注册插件**: `内置/待注册`

### 2.11 liquidity_grab_orderflow_momentum
#### 【FactorCard】`扫盘后缩量整理突破`
- **公式/逻辑**: 流动性扫盘后价格进入低波动缩量整理(已被充分换手)，等待累积delta方向明确后在整理区间突破时入场。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `post_sweep_wait_bars`: default=10, low=5, high=30 (float)
  - `volume_contraction_ratio`: default=0.5, low=0.3, high=0.8 (float)
  - `compression_range_atr_mult`: default=0.6, low=0.3, high=1.0 (float)
  - `delta_direction_threshold`: default=0.6, low=0.5, high=0.8 (float)
  - `breakout_atr_mult`: default=0.5, low=0.3, high=1.0 (float)
- **适用状态**: `状态转换市，从高波动扫盘过渡到低波动整理，即将选择方向`
- **失效条件**: `整理期间若再次出现大幅扫盘或订单流混乱则失效`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`扫盘后顺势动量突破`
- **公式/逻辑**: 价格扫过流动性区域后若未反转，反而以强势订单流(主动买入/卖出持续占优)确认突破方向，顺势跟随动量。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `trend_adx_min`: default=25, low=15, high=40 (float)
  - `sweep_duration_max`: default=5, low=2, high=15 (float)
  - `imbalance_threshold`: default=1.5, low=1.2, high=3.0 (float)
  - `breakout_confirm_volume_mult`: default=1.8, low=1.2, high=3.0 (float)
  - `trailing_stop_atr_mult`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `强趋势市，价格沿单一方向运行，回调后继续原趋势`
- **失效条件**: `区间震荡或趋势衰竭(动量指标背离)时失效，假突破频发`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`止猎后量价背离淡出`
- **公式/逻辑**: 大额止换单被扫出后(订单簿出现大单消失或成交突增)，若成交量激增但价格未能延续该方向，说明流动性已被吸收，反向淡出交易。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `volume_spike_mult`: default=3.0, low=2.0, high=5.0 (float)
  - `price_stall_bars`: default=3, low=1, high=8 (float)
  - `spread_widen_threshold`: default=1.5, low=1.0, high=3.0 (float)
  - `fade_entry_offset_atr`: default=0.3, low=0.1, high=0.8 (float)
  - `hold_period_bars`: default=20, low=5, high=50 (float)
- **适用状态**: `低波动率震荡市，大单冲击后市场快速恢复平衡`
- **失效条件**: `高波动率环境或单边趋势市中，大量吸收后价格仍可继续延伸`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`流动性点火动量追踪`
- **公式/逻辑**: 识别主要流动性池(大量止损单聚集区)被触发后，若订单流呈现持续单向攻击(连续多根K线主动单占优)，追踪动量方向至动能衰竭。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `liquidity_pool_method`: default=cluster, low=None, high=None (float)
  - `cluster_threshold_usd`: default=500000, low=100000, high=5000000 (float)
  - `consecutive_imbalance_min`: default=3, low=2, high=6 (float)
  - `momentum_decay_pct`: default=40, low=20, high=70 (float)
  - `entry_delay_bars`: default=1, low=0, high=3 (float)
- **适用状态**: `高波动率突破市，市场在关键事件或数据驱动下剧烈波动`
- **失效条件**: `低波动率或窄幅整理市中，点火效应弱，频繁假信号`
- **注册插件**: `内置/待注册`

### 2.12 liquidity_regime
#### 【FactorCard】`流动性枯竭监测反转策略`
- **公式/逻辑**: 监控买卖盘深度总和与挂单集中度，当深度降至近期极值时预示流动性真空，市场随后倾向于向流动性更差的一侧快速移动，待流动性恢复后反向操作。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `depth_drop_pct`: default=0.4, low=0.2, high=0.6 (float)
  - `spread_expand`: default=2.0, low=1.5, high=3.0 (float)
  - `sustain_bars`: default=3, low=2, high=6 (float)
  - `liquidity_recovery`: default=0.85, low=0.7, high=0.95 (float)
  - `take_profit_atr`: default=1.5, low=0.8, high=3.0 (float)
- **适用状态**: `订单簿深度降至30日均值的40%以下且bid-ask spread扩大至均值2倍以上，持续至少3根K线后等待流动性恢复信号触发反向入场`
- **失效条件**: `高频做市商在真空期提供流动性使价差迅速收窄无交易机会；或市场进入持续低流动性状态无恢复信号`
- **注册插件**: `内置/待注册`

### 2.13 liquidity_replenishment
#### 【FactorCard】`挂单簿深度耗尽回补顺势`
- **公式/逻辑**: 当limit order book在某一价位被连续吃单导致深度骤降至历史低位,随后观察到新挂单迅速回补(liquidity replenishment),在回补确认后沿回补方向入场,认为流动性提供者认为当前价格合理而主动回补。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `depth_drop_pct`: default=50, low=30, high=70 (float)
  - `depth_lookback_bars`: default=200, low=100, high=500 (float)
  - `replenish_speed_bars`: default=5, low=2, high=15 (float)
  - `replenish_pct_recovery`: default=60, low=40, high=80 (float)
  - `take_profit_range_pct`: default=0.3, low=0.1, high=0.8 (float)
- **适用状态**: `区间震荡市中的局部流动性耗尽事件,整体市场有明确的价格共识区间`
- **失效条件**: `深度耗尽后无回补(流动性提供者撤退,可能预示方向性突破);回补后立即再次被大单击穿(知情交易者持续施压);市场转入强趋势突破状态`
- **注册插件**: `内置/待注册`

### 2.14 liquidity_sweep_reversal
#### 【FactorCard】`伦敦定盘猎杀反转`
- **公式/逻辑**: 外汇/加密在伦敦定盘窗口(15:00-16:00 UTC)前后，价格系统性扫过亚洲时段高低点以触发亚洲交易者止损，随后反转确立当日真实方向。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `asian_range_max_pct`: default=0.004, low=0.002, high=0.008 (float)
  - `asian_range_lookback`: default=8, low=5, high=12 (float)
  - `london_entry_window_min`: default=30, low=15, high=60 (float)
  - `sweep_atr_mult`: default=0.3, low=0.1, high=0.8 (float)
  - `confirmation_body_pct`: default=0.6, low=0.4, high=0.8 (float)
  - `tp_extension`: default=1.5, low=0.8, high=3.0 (float)
- **适用状态**: `亚洲时段窄幅震荡(振幅<日均振幅40%)，伦敦开盘后出现方向性波动`
- **失效条件**: `亚洲时段本身已经形成明确趋势(振幅>日均70%)；伦敦定盘后价格沿扫盘方向持续运行超过2小时无回撤`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`供需区假突破回归`
- **公式/逻辑**: 在4H级别的供给/需求区边界，价格假突破区间后形成吞没/针形K线，回归区间内部时入场；假突破是为猎取区间两侧挂单的流动性。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `zone_lookback_days`: default=10, low=5, high=30 (float)
  - `zone_test_count`: default=3, low=2, high=6 (float)
  - `false_breakout_pct`: default=0.005, low=0.002, high=0.015 (float)
  - `reversal_candle_type`: default=engulfing_or_pinbar, low=any_wick, high=strong_engulfing (float)
  - `volume_spike_multiplier`: default=1.5, low=1.0, high=3.0 (float)
  - `sl_atop_zone_buffer`: default=0.003, low=0.001, high=0.008 (float)
- **适用状态**: `中期区间震荡市，价格在明确的供需区间内运行至少5个交易日`
- **失效条件**: `供需区被实体K线收盘突破且伴随成交量放大超过均量2倍；宏观事件(如FOMC)前1小时内出现的假突破信号不交易`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`扫盘反转策略`
- **公式/逻辑**: 价格刺穿前一小时级别的等高/等低点(猎取止损流动性)后，在微观供需区快速反转，收盘回入前区间即入场反向。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback_bars`: default=60, low=20, high=120 (float)
  - `sweep_wick_ratio`: default=0.3, low=0.15, high=0.5 (float)
  - `reversal_confirm_bars`: default=2, low=1, high=5 (float)
  - `atr_multiplier_sl`: default=1.5, low=0.8, high=3.0 (float)
  - `rr_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `adx_filter`: default=25, low=15, high=35 (float)
- **适用状态**: `区间震荡市，波动率处于近期均值附近，无明确日线趋势方向`
- **失效条件**: `日线ADX>30的强趋势市；扫盘后价格未能在1-3根K线内回入区间，说明流动性被真正吸收而非虚假扫盘`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`流动性真空反转`
- **公式/逻辑**: 在盘口微观供需区(订单簿厚度骤降的区域)，大单扫过薄档后触发级联止损，价格快速到达另一侧厚档后反转；利用order book imbalance识别薄档。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `ob_imbalance_threshold`: default=3.0, low=1.5, high=5.0 (float)
  - `thin_layer_depth_pct`: default=0.002, low=0.001, high=0.005 (float)
  - `sweep_speed_ms`: default=500, low=100, high=2000 (float)
  - `reversal_threshold_pct`: default=0.001, low=0.0005, high=0.003 (float)
  - `hold_time_sec`: default=60, low=15, high=300 (float)
  - `position_size_pct`: default=0.02, low=0.005, high=0.05 (float)
- **适用状态**: `低波动率横盘市，order book呈现明显的非对称厚度，一侧薄一侧厚`
- **失效条件**: `高波动率/事件驱动日，order book厚度快速变化；单边持续大单流入导致一边倒突破`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`缺口回补猎杀`
- **公式/逻辑**: 微观供需区与当日开盘缺口重合时，价格先扫缺口外流动性(触发散户止损)后回补缺口，回补完成后反向做空/做多。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `gap_min_pct`: default=0.003, low=0.001, high=0.006 (float)
  - `gap_max_pct`: default=0.012, low=0.006, high=0.02 (float)
  - `sweep_distance_atr`: default=0.5, low=0.2, high=1.0 (float)
  - `fill_confirm_pct`: default=0.5, low=0.3, high=0.9 (float)
  - `entry_timeout_min`: default=120, low=30, high=360 (float)
  - `sl_buffer_ticks`: default=5, low=2, high=15 (float)
- **适用状态**: `隔夜缺口未被即时回补的震荡市或弱趋势市，缺口宽度在0.3%-1.2%之间`
- **失效条件**: `跳空幅度>2%且伴随高成交量，此时缺口大概率是趋势延续型而非流动性陷阱；开盘后30分钟内已完全回补则无操作意义`
- **注册插件**: `内置/待注册`

### 2.15 mean_reversion
#### 【FactorCard】`真空回补反向策略`
- **公式/逻辑**: 流动性真空期往往伴随订单簿变薄，价格因微量交易产生漂移偏离公允价值，当成交量回归正常时价格回补真空区间的偏移，做反向均值回归。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `volume_threshold`: default=0.5, low=0.3, high=0.7 (float)
  - `vwap_deviation_std`: default=2.0, low=1.0, high=3.0 (float)
  - `volume_recovery`: default=0.8, low=0.6, high=0.95 (float)
  - `reversion_target`: default=0.5, low=0.2, high=1.0 (float)
  - `max_hold_bars`: default=15, low=5, high=40 (float)
- **适用状态**: `成交量萎缩至20日均量50%以下且价格在真空期内偏离VWAP超过2个标准差，随后成交量回归至20日均量80%以上触发入场`
- **失效条件**: `趋势性行情中价格偏离不会回补而是延续，此时均值回归反向交易将持续亏损`
- **注册插件**: `内置/待注册`

### 2.16 order_flow_microstructure
#### 【FactorCard】`Kyle Lambda梯度反转入场`
- **公式/逻辑**: Kyle's lambda(价格冲击系数)衡量每单位成交量的价格影响。当lambda从高位快速下降(市场吸收能力恢复)且价格处于短期超卖/超买时入场,做价格弹性回归。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lambda_lookback`: default=100, low=50, high=300 (float)
  - `lambda_percentile_entry`: default=30, low=10, high=50 (float)
  - `lambda_drop_pct`: default=20, low=10, high=40 (float)
  - `price_deviation_std`: default=2.0, low=1.0, high=3.0 (float)
  - `exit_lambda_pctile`: default=70, low=50, high=85 (float)
- **适用状态**: `流动性从枯竭到恢复的过渡态,此前经历了短暂的流动性真空或闪崩`
- **失效条件**: `lambda持续走高且不回落(市场持续脆弱);lambda下降但伴随趋势性单边运动(非均值回归场景);极端行情中lambda测量失效`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`挂单簿毒素不对称入场`
- **公式/逻辑**: 检测买卖两侧挂单流的毒性不对称:当卖侧被知情交易者持续扫描(consume)而买侧挂单稳定回补时,做多入场,反之做空。核心是利用信息不对称在流动性恢复侧顺势交易。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `toxicity_asym_threshold`: default=1.5, low=1.2, high=2.5 (float)
  - `book_depth_lookback`: default=50, low=20, high=100 (float)
  - `consume_speed_window`: default=10, low=5, high=30 (float)
  - `replenishment_confirm_bars`: default=3, low=1, high=7 (float)
  - `stop_loss_atr_mult`: default=1.5, low=0.8, high=3.0 (float)
- **适用状态**: `方向性震荡市(有微弱趋势倾向),单侧流动性被系统性消耗`
- **失效条件**: `两侧挂单同时被大量撤单(流动性全面撤离,如闪崩前夕);买卖毒性对称(无信息不对称);市场进入完全随机游走无序状态`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`毒性耗散回补入场`
- **公式/逻辑**: 当bid-ask毒性指标(VPIN)飙升后快速回落,且挂单簿在消耗后出现流动性回补(depth recovery),在毒性衰减拐点做顺向入场,押注知情交易压力消退后价格回归均衡。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `vpin_spike_threshold`: default=0.7, low=0.5, high=0.85 (float)
  - `vpin_decay_ratio`: default=0.5, low=0.3, high=0.7 (float)
  - `depth_recovery_pct`: default=0.6, low=0.3, high=0.8 (float)
  - `entry_delay_bars`: default=2, low=0, high=5 (float)
  - `hold_bars_max`: default=20, low=5, high=60 (float)
- **适用状态**: `高波动→波动收敛过渡期,大单冲击后流动性正在恢复的短暂窗口`
- **失效条件**: `持续高VPIN不回落(知情交易未消退);流动性回补速度过慢或不断被新大单击穿;市场进入无方向的持续高波动状态`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`Volume_Delta_Imbalance`
- **公式/逻辑**: delta = taker_buy_vol - taker_sell_vol; cum_delta = ts_cumsum(delta); ema_cum = ema(cum_delta, span); imbalance = (delta - ema_cum) / ts_std(delta, span); signal = ts_rank(imbalance, w)
- **数据依赖**: `['taker_buy_vol', 'taker_sell_vol']`
- **参数范围**:
  - `span`: default=20, low=5, high=50 (int)
  - `w`: default=10, low=3, high=30 (int)
- **适用状态**: `trend_up, trend_down, vol_expand`
- **失效条件**: `Delta stays aligned with price for > 3 periods; no mean reversion in cum_delta versus EMA.`
- **注册插件**: `内置/待注册`

### 2.17 orderflow_imbalance × liquidity_grab
#### 【FactorCard】`区间双向抓取对冲`
- **公式/逻辑**: 在已知震荡区间内，价格会在上下沿分别制造liquidity grab（假突破扫止损），grab方向的订单簿出现极端不平衡——在grab反转后反向开仓，目标为区间对侧。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `range_min_bars`: default=20, low=10, high=40 (float)
  - `box_atr_mult`: default=2.0, low=1.0, high=4.0 (float)
  - `grab_penetration_pct`: default=0.3, low=0.1, high=0.8 (float)
  - `imbalance_spike_mult`: default=2.5, low=1.5, high=5.0 (float)
  - `take_profit_rr`: default=1.5, low=0.8, high=3.0 (float)
- **适用状态**: `区间震荡市（价格在明确箱体内运行至少20根K线，波动率收敛）`
- **失效条件**: `区间被实体突破（连续2根K线收盘价在箱体外）、波动率突然放大（ATR倍数突破阈值）、或出现基本面驱动的单边事件`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`波动爆发前流动性探测`
- **公式/逻辑**: 在低波动率收缩期末，大资金提前在关键价位一侧制造小规模liquidity grab来探测对手方流动性深度，同时订单簿出现显著不平衡分布——识别此信号后在突破方向顺势入场。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `bb_squeeze_percentile`: default=10, low=5, high=25 (float)
  - `squeeze_min_bars`: default=30, low=15, high=60 (float)
  - `grab_confirm_volume_mult`: default=1.8, low=1.2, high=3.0 (float)
  - `imbalance_asymmetry`: default=60, low=55, high=80 (float)
  - `atr_expansion_mult`: default=1.5, low=1.0, high=2.5 (float)
- **适用状态**: `高波动爆发前夜（波动率收缩至历史低位，Bollinger带宽<阈值，成交量萎缩）`
- **失效条件**: `波动率收缩未转为爆发而是转为更长时间的横盘、grab方向判断错误导致双向假突破陷阱、或流动性枯竭导致小资金无法推动突破`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`流动性真空衰竭反转`
- **公式/逻辑**: 在极端行情末期，单边liquidity grab反复出现在同一方向（连续抓取同侧流动性），同时另一侧订单簿出现持续累积的不平衡挂单（潜伏买/卖盘），预示对手方在积累——当grab力度衰竭时反向开仓。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `consecutive_grabs`: default=3, low=2, high=5 (float)
  - `grab_size_decay`: default=0.6, low=0.3, high=0.9 (float)
  - `counter_imbalance_pct`: default=65, low=55, high=85 (float)
  - `funding_rate_extreme`: default=0.05, low=0.01, high=0.1 (float)
  - `position_limit_pct`: default=10, low=5, high=20 (float)
- **适用状态**: `极端单边行情末期（连续涨/跌超过5倍ATR，融资利率极端，持仓量见顶回落）`
- **失效条件**: `极端行情进一步加速（新资金入场延续趋势）、宏观事件驱动趋势延续、或流动性不对称持续恶化导致反转信号被噪声掩盖`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`趋势回踩型吸筹`
- **公式/逻辑**: 在已确认的强趋势中，庄家利用短期流动性真空区制造价格急跌抓取止损盘（liquidity grab），同时订单簿出现单边不平衡挂单（orderflow imbalance），随后价格快速回补——在回补确认点入场做多。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `trend_lookback_bars`: default=50, low=30, high=100 (float)
  - `grab_depth_pct`: default=1.5, low=0.5, high=3.0 (float)
  - `imbalance_ratio`: default=2.0, low=1.3, high=4.0 (float)
  - `reentry_lag_bars`: default=3, low=1, high=8 (float)
  - `stop_distance_atr_mult`: default=1.0, low=0.5, high=2.0 (float)
- **适用状态**: `强趋势市（日线级别趋势明确，ADX>25，资金费率持续正向/负向）`
- **失效条件**: `进入无方向震荡市（ADX<18）、趋势反转初期（连续更高高点失败）、或全局流动性紧缩导致抓取后无回补`
- **注册插件**: `内置/待注册`

### 2.18 price_volume_momentum
#### 【FactorCard】`CVD_Norm_Oversubscribed`
- **公式/逻辑**: cvd = taker_buy_vol - taker_sell_vol; cvd_norm = cvd / ts_sma(volume, n); rsi_cvd = ts_rank(cvd_norm, w); extreme = ifelse(cvd_norm > k, 1, ifelse(cvd_norm < -k, -1, 0))
- **数据依赖**: `['taker_buy_vol', 'taker_sell_vol', 'volume']`
- **参数范围**:
  - `n`: default=20, low=5, high=50 (int)
  - `w`: default=14, low=3, high=30 (int)
  - `k`: default=2.0, low=0.5, high=5.0 (float)
- **适用状态**: `trend_up, trend_down`
- **失效条件**: `Normalized CVD remains extreme for extended period (>3 w) showing sustained imbalance; no mean reversion.`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`VP_POC_Divergence`
- **公式/逻辑**: poc_oi = volume_profile_poc(highs, lows, volumes, bin_n); rsi = ts_rank(poc_oi - ts_delay(poc_oi, n), w); divergence_score = corr(poc_oi, ts_delay(close, n), w)
- **数据依赖**: `['highs', 'lows', 'volumes', 'closes']`
- **参数范围**:
  - `bin_n`: default=50, low=20, high=200 (int)
  - `n`: default=5, low=1, high=20 (int)
  - `w`: default=14, low=5, high=50 (int)
- **适用状态**: `trend_up, trend_down, vol_expand`
- **失效条件**: `POC keeps marching in same direction with no divergence over 2w window; volume dries up below 25th percentile making signal noisy.`
- **注册插件**: `内置/待注册`

### 2.19 trend_following_momentum
#### 【FactorCard】`state_adaptive_ts_mom`
- **公式/逻辑**: direction_prior=1; factor = ts_rank(close - ts_delay(ts_min(low, K) + ts_max(high, K), 1), L) where regime_filter = ts_corr(rsi, close, J)
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes']`
- **参数范围**:
  - `K`: default=5, low=2, high=10 (int)
  - `L`: default=9, low=4, high=16 (int)
  - `J`: default=14, low=7, high=28 (int)
- **适用状态**: `['trend_up', 'trend_down']`
- **失效条件**: `Trend reversal or consolidation that breaks the min/max reference level invalidates the momentum reading; RSI divergence at extremes also invalidates.`
- **注册插件**: `内置/待注册`

### 2.20 volatility_breakout
#### 【FactorCard】`流动性真空突破策略`
- **公式/逻辑**: 当市场经历低波动低成交量的'流动性真空'期后，一旦波动率和成交量同时扩张，顺势入场捕捉突破行情。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback_atr`: default=60, low=30, high=120 (float)
  - `vacuum_threshold`: default=0.7, low=0.5, high=0.85 (float)
  - `expansion_ratio`: default=1.5, low=1.2, high=2.0 (float)
  - `hold_days`: default=10, low=3, high=30 (float)
- **适用状态**: `流动性真空期→突破初期：前20日ATR低于近60日ATR均值的70%，随后单日波动率放大至真空期的1.5倍以上`
- **失效条件**: `市场长期处于区间震荡且无方向性波动放大时，突破信号频繁假突破导致连续亏损；或宏观事件驱动的跳空缺口使滑点远超预期`
- **注册插件**: `内置/待注册`

### 2.21 volatility_regime
#### 【FactorCard】`真空期波动率锥分位策略`
- **公式/逻辑**: 利用波动率锥判断当前波动率处于历史什么分位，在流动性真空期波动率跌至历史低位时买入跨式期权，赌真空期结束后波动率回归中枢。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `vol_percentile`: default=20, low=10, high=35 (float)
  - `volume_pct_below`: default=0.6, low=0.4, high=0.75 (float)
  - `min_sustain_days`: default=5, low=3, high=10 (float)
  - `target_vol_percentile`: default=50, low=40, high=70 (float)
  - `option_dte`: default=30, low=14, high=60 (float)
- **适用状态**: `当前实现波动率处于近90日波动率锥的20分位以下，且成交量连续5日低于均量的60%，预示流动性真空即将打破`
- **失效条件**: `波动率长期处于结构性低位如某些成熟市场ETF，买波动率策略持续亏损；或隐含波动率已充分定价导致期权成本过高`
- **注册插件**: `内置/待注册`

### 2.22 volatility_state
#### 【FactorCard】`ATR_Vol_Squeeze_ZZ`
- **公式/逻辑**: atr = ts_mean(tr, n); vol_ratio = atr / ts_sma(close, n); squeeze = ts_max(highs - lows, n) / ts_min(highs - lows, n); zz_return = zigzag(close, threshold) - ts_delay(zigzag(close, threshold), n); score = vol_ratio * squeeze * sign(zz_return)
- **数据依赖**: `['highs', 'lows', 'closes', 'volumes']`
- **参数范围**:
  - `n`: default=14, low=5, high=30 (int)
  - `threshold`: default=3.0, low=0.5, high=10.0 (float)
- **适用状态**: `vol_squeeze`
- **失效条件**: `Volatility fails to expand after squeeze; ZigZag keeps changing direction without follow-through.`
- **注册插件**: `内置/待注册`

### 2.23 volatility_state_momentum
#### 【FactorCard】`rvol_scaled_roc`
- **公式/逻辑**: direction_prior=1; factor = ts_rank(close / ts_delay(close,1) - 1, R) * (ts_std(log(close/ts_delay(close,1)), S) > ts_quantile(ts_std(log(close/ts_delay(close,1)), S), 0.7))
- **数据依赖**: `['closes', 'volumes']`
- **参数范围**:
  - `R`: default=8, low=4, high=16 (int)
  - `S`: default=14, low=7, high=28 (int)
- **适用状态**: `['vol_expand', 'trend_up']`
- **失效条件**: `High volatility but no directional follow-through (vol dump); or rank reversal within the R-window.`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`squeeze_breakout_vol`
- **公式/逻辑**: direction_prior=0; factor = (close - ts_delay(close,1)) / (ts_std(close, P) * sqrt(P)) * ts_rank(volume, Q)
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes']`
- **参数范围**:
  - `P`: default=20, low=10, high=40 (int)
  - `Q`: default=10, low=5, high=20 (int)
- **适用状态**: `['vol_squeeze']`
- **失效条件**: `False breakouts where volume does not confirm the move; or immediate reversion back into the squeeze range.`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`vol_regime_amp_mom`
- **公式/逻辑**: direction_prior=1; factor = (close - ts_delay(close, N)) / (ts_std(close, N) * sqrt(ts_rank(volume, M)))
- **数据依赖**: `['closes', 'volumes', 'highs', 'lows']`
- **参数范围**:
  - `N`: default=10, low=5, high=30 (int)
  - `M`: default=14, low=7, high=28 (int)
- **适用状态**: `['vol_expand', 'trend_up', 'trend_down']`
- **失效条件**: `Fails when volatility spikes are not followed by directional continuation (mean-reverting bounce after expansion) or when volume is decoupled from price moves.`
- **注册插件**: `内置/待注册`

### 2.24 事件风控/流动性保护
#### 【FactorCard】`单日波动冲击熔断离场`
- **公式/逻辑**: 当单日真实波幅超过近M日ATR分布的高分位数（或其q倍）时判定波动状态发生突变，无条件清仓并冷却若干日，期间ATR回落确认后才允许再入场——本质是『状态失效检测器』而非信号。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `shock_lookback`: default=60, low=20, high=120 (float)
  - `shock_quantile`: default=0.98, low=0.95, high=0.995 (float)
  - `shock_mult`: default=2.5, low=1.8, high=4.0 (float)
  - `cooldown_days`: default=5, low=1, high=15 (float)
  - `reentry_confirm`: default=3, low=1, high=10 (float)
- **适用状态**: `正常流动性的可预测市：单日极端波幅为小概率事件且随后回归`
- **失效条件**: `加密资产长期高波动基线使冲击阈值被常态化触发；或持续性阴跌熊市中无单日尖峰、只有趋势缓慢恶化，该规则完全无法捕捉。`
- **注册插件**: `内置/待注册`

### 2.25 事件驱动 + 波动率突变检测
#### 【FactorCard】`波动率膨胀抢先出场`
- **公式/逻辑**: 检测ATR或实现波动率突然膨胀（当前值突破N期均值的K倍标准差），在波动率regime切换的早期阶段抢先出场，避免从低波动突然跳入高波动时止损滑点放大。本质是将波动率聚类的粘性特征反转为防御性信号。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `atr_period`: default=14, low=10, high=20 (float)
  - `expansion_lookback`: default=20, low=10, high=40 (float)
  - `expansion_std_mult`: default=2.0, low=1.5, high=3.0 (float)
  - `exit_atr_mult`: default=1.0, low=0.5, high=2.0 (float)
  - `cooldown_bars`: default=5, low=3, high=10 (float)
  - `min_vol_percentile`: default=0.3, low=0.2, high=0.5 (float)
- **适用状态**: `低波动平静市向高波动市切换的过渡期（regime transition window）`
- **失效条件**: `波动率持续高位时信号过度敏感导致过早出场错过趋势；震荡市中ATR频繁假突破造成无效出场`
- **注册插件**: `内置/待注册`

### 2.26 事件驱动/盈利动量(PEAD)
#### 【FactorCard】`财报后漂移`
- **公式/逻辑**: 财报超预期(SUE)后，市场对新信息定价不充分，未来20-60个交易日股价沿盈利方向持续漂移；以标准化未预期盈余分档做多/做空组合。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `sue_threshold`: default=1.5, low=0.5, high=3.0 (float)
  - `holding_days`: default=30, low=5, high=90 (float)
  - `lookback_days`: default=60, low=20, high=180 (float)
  - `min_liquidity_usd`: default=20000000, low=5000000, high=100000000 (float)
- **适用状态**: `盈利驱动的高信息披露期、趋势缓慢但方向明确的市场(低换手、无系统性冲击)`
- **失效条件**: `财报季前后出现宏观冲击(加息、CPI、黑天鹅)、市场进入高波动剧烈反转期、或该股财报后立刻被大幅高开一步到位定价`
- **注册插件**: `内置/待注册`

### 2.27 价格动量
#### 【FactorCard】`ROC双阈值动量开关`
- **公式/逻辑**: 用N日ROC的正负及幅度决定持仓：ROC上穿零轴且超过正阈值时开多，跌破负阈值时平仓离场，过滤噪音并捕捉趋势启动。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `roc_period`: default=20, low=5, high=60 (float)
  - `entry_threshold`: default=5.0, low=0.5, high=15.0 (float)
  - `exit_threshold`: default=-3.0, low=-10.0, high=0.0 (float)
  - `lookback_ma`: default=200, low=60, high=250 (float)
- **适用状态**: `加密货币合约（多空双向）`
- **失效条件**: `无明显失效条件`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`动量回撤再入场`
- **公式/逻辑**: 仅做多处于强势动量（ROC为正）的标的，等待其从近期高点回撤一定幅度后作为回调买点入场，用RS线过滤弱势品种，兼顾追涨与低吸。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `roc_period`: default=60, low=20, high=120 (float)
  - `drawdown_pct`: default=5.0, low=2.0, high=15.0 (float)
  - `high_lookback`: default=20, low=10, high=60 (float)
  - `rs_period`: default=120, low=60, high=250 (float)
  - `stop_loss_pct`: default=8.0, low=3.0, high=15.0 (float)
- **适用状态**: `加密货币合约（多空双向）`
- **失效条件**: `无明显失效条件`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`funding_reversal_pressure_v1`
- **公式/逻辑**: funding_pct = (funding_rate - ts_mean(funding_rate, 168)) / ts_std(funding_rate, 168)  oi_change_pct = (open_interest - ts_delay(open_interest, 12)) / ts_delay(open_interest, 12)  price_return_4h = close / ts_delay(close, 48) - 1  funding_extreme = (funding_pct > 2.0) | (funding_pct < -2.0)  funding_price_divergence = sign(funding_pct) * sign(price_return_4h)  # divergent when -1  mean_revert_signal = -1 * sign(funding_pct) * min(abs(funding_pct), 3.0) / 3.0  mean_revert_signal = mean_revert_signal * funding_extreme * (-1 * funding_price_divergence)  max_leverage_stress = ts_max(abs(funding_pct), 6) / (ts_mean(abs(funding_pct), 168) + 1e-8)  mean_revert_signal = mean_revert_signal * min(max_leverage_stress, 3.0) / 3.0
- **数据依赖**: `['closes', 'funding_rate', 'open_interest']`
- **参数范围**:
  - `funding_ma_window`: default=168, low=84, high=336 (int)
  - `funding_extreme_z`: default=2.0, low=1.5, high=3.0 (float)
  - `oi_change_lookback`: default=12, low=6, high=24 (int)
  - `leverage_stress_window`: default=6, low=3, high=12 (int)
  - `return_4h_window`: default=48, low=24, high=72 (int)
- **适用状态**: `['vol_expand', 'trend_up', 'trend_down']`
- **失效条件**: `(1)在强单边趋势中(如牛市持续正费率)，因子可能过早做反向交易导致连续亏损——需叠加ATR或regime_state过滤器判断趋势强度。(2)资金费率在季末/交割日前后会异常波动，需排除该时段数据。(3)若交易所资金费率数据更新频率不足(如4h)则5m级别因子退化为4h因子。(4)funding_rate数据缺失时因子不可用。`
- **注册插件**: `内置/待注册`

### 2.28 价格结构
#### 【FactorCard】`扫荡回收反转（Spring/Upthrust 假突破猎杀）`
- **公式/逻辑**: W 期区间（不含当根）高低点为流动性边界。当根插针刺穿边界但收盘收回区间内（向下穿收回=spring做多；向上突收回=upthrust做空），且当根成交量 > 均量×vol_mult 确认止损猎杀完成，反向入场；目标回到区间中线，跌回边界外即证伪离场。增量单调滑窗 O(n) 实现、纯 OHLCV 五参签名，已以 sweep_reclaim_reversal_v1 过沙箱三道门注册。与单根影线拒绝类(pinbar/wick)的区别：依赖多根区间结构而非单根K线形态，机制是流动性扫荡而非影线解剖
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=48, low=24, high=120 (float)
  - `vol_mult`: default=1.5, low=1.0, high=3.0 (float)
  - `max_hold`: default=24, low=8, high=72 (float)
- **适用状态**: `区间震荡边缘的流动性扫荡（假突破插针回收）`
- **失效条件**: `真突破放量延续（收回失败、连续收于区间外）；极窄波动市信号自然稀疏属正常非缺陷`
- **注册插件**: `内置/待注册`

### 2.29 价格行为/流动性抓取
#### 【FactorCard】`流动性池假突破扫荡与快速收针`
- **公式/逻辑**: liquidity_sweep(high, low, n)
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `swing_lookback`: default=30, low=10, high=100 (float)
  - `wick_body_ratio`: default=2.5, low=1.5, high=5.0 (float)
  - `reclaim_bars`: default=2, low=1, high=4 (float)
  - `sweep_depth_atr`: default=0.8, low=0.2, high=2.0 (float)
  - `tp_rr_ratio`: default=3.5, low=2.0, high=8.0 (float)
- **适用状态**: `箱体震荡、水平通道、显著结构区间边界，或大级别数据发布前后的流动性试探行情`
- **失效条件**: `真突破行情确立（价格在击穿摆动极值后连续 3 根 Bar 实体站稳于区间外侧且成交量与持仓量同步扩张）；突发性不可抗力单边基本面行情`
- **注册插件**: `trading/agent/signals_custom/pinbar_aggression_v1.py`

### 2.30 价格行为·支撑阻力
#### 【FactorCard】`突破回踩策略`
- **公式/逻辑**: 价格突破前高/前低后回踩确认支撑/阻力位不破，再沿突破方向入场，提高突破策略胜率。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `突破回看窗口(根K线)`: default=50, low=20, high=120 (float)
  - `突破幅度阈值`: default=0.0, low=0.0, high=0.03 (float)
  - `回踩深度(ATR倍数)`: default=0.5, low=0.2, high=1.0 (float)
  - `回踩确认(根K线)`: default=2, low=1, high=5 (float)
  - `止损(ATR倍数)`: default=2.0, low=1.0, high=3.0 (float)
  - `止盈(ATR倍数)`: default=4.0, low=2.0, high=6.0 (float)
- **适用状态**: `加密货币合约（多空双向）`
- **失效条件**: `无明显失效条件`
- **注册插件**: `内置/待注册`

### 2.31 价格行为·水平位
#### 【FactorCard】`支撑阻力波段反转`
- **公式/逻辑**: 用分位数/摆动高低点动态构建支撑阻力区间，价格触及区间边界且出现反转K线即反向入场。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `摆动窗口(根K线)`: default=5, low=3, high=15 (float)
  - `区间分位数(高低)`: default=0.05, low=0.0, high=0.1 (float)
  - `反转K线确认长度`: default=2, low=1, high=4 (float)
  - `止损(ATR倍数)`: default=1.5, low=1.0, high=2.5 (float)
  - `止盈(ATR倍数)`: default=2.5, low=1.5, high=4.0 (float)
- **适用状态**: `加密货币合约（多空双向）`
- **失效条件**: `无明显失效条件`
- **注册插件**: `内置/待注册`

### 2.32 价格行为·结构/趋势
#### 【FactorCard】`市场结构突破趋势跟踪`
- **公式/逻辑**: 以上升/下降趋势中的HH/HL(LH/LL)定义市场结构，结构确认后入场跟踪，结构破坏则平仓。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `结构确认摆动高低点窗口`: default=3, low=2, high=8 (float)
  - `结构破坏确认(根K线)`: default=2, low=1, high=None (float)
  - `入场触发(结构突破+收盘)`: default=0.0, low=0.0, high=0.02 (float)
  - `止损(ATR倍数)`: default=2.0, low=1.0, high=3.5 (float)
  - `止盈(ATR倍数)`: default=3.0, low=2.0, high=6.0 (float)
  - `趋势过滤(MA周期)`: default=50, low=20, high=200 (float)
- **适用状态**: `加密货币合约（多空双向）`
- **失效条件**: `无明显失效条件`
- **注册插件**: `内置/待注册`

### 2.33 价格行为·蜡烛图
#### 【FactorCard】`吞噬反转`
- **公式/逻辑**: 看涨吞噬/看跌吞噬确认趋势反转，结合关键支撑阻力位过滤，站上/跌破后反向入场。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `吞噬K线长度倍数`: default=1.2, low=1.0, high=1.8 (float)
  - `前一根K线长度最小倍数`: default=0.8, low=0.5, high=1.2 (float)
  - `入场确认K线(收盘价偏移)`: default=0.0, low=0.0, high=0.02 (float)
  - `止损(ATR倍数)`: default=1.5, low=1.0, high=3.0 (float)
  - `止盈(ATR倍数)`: default=3.0, low=1.5, high=5.0 (float)
  - `回溯窗口(根K线)`: default=60, low=20, high=200 (float)
- **适用状态**: `加密货币合约（多空双向）`
- **失效条件**: `无明显失效条件`
- **注册插件**: `内置/待注册`

### 2.34 价格行为·蜡烛图+支撑
#### 【FactorCard】`锤子线回落买入`
- **公式/逻辑**: 下跌趋势末端出现锤子线(长下影)，在下影线低点设损，收盘价入场做多，利用支撑位反弹动量。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `影线/实体最小倍数`: default=2.0, low=1.5, high=3.0 (float)
  - `实体占K线最大比例`: default=0.3, low=0.2, high=0.5 (float)
  - `前跌幅度阈值`: default=0.05, low=0.02, high=0.15 (float)
  - `止损(ATR倍数)`: default=1.0, low=0.8, high=2.0 (float)
  - `止盈(ATR倍数)`: default=2.0, low=1.5, high=4.0 (float)
  - `回撤过滤(布林带/均线偏离)`: default=0.0, low=0.0, high=0.1 (float)
- **适用状态**: `加密货币合约（多空双向）`
- **失效条件**: `无明显失效条件`
- **注册插件**: `内置/待注册`

### 2.35 价量动量
#### 【FactorCard】`FR_OI_REGIME_004`
- **公式/逻辑**: sign(ΔFR_8h) × sign(ΔOI) × (|ΔFR_8h × ΔOI| / (ts_std(ΔFR_8h, N) × ts_std(ΔOI, N) + ε))^γ
- **数据依赖**: `['funding_rate_8h', 'open_interest', 'close']`
- **参数范围**:
  - `delta_window`: default=6, low=1, high=24 (int)
  - `gamma`: default=1.2, low=0.5, high=3.0 (float)
  - `norm_lookback`: default=120, low=48, high=360 (int)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand', 'vol_squeeze']`
- **失效条件**: `1) 资金费率与OI变化完全由永续-现货基差套利驱动而非方向性投机，此时两者关系解耦；2) 交易所OI数据口径变化（如全市场vs单交易所）导致信号跳变；3) 市场处于极端低波动率状态（vol_squeeze），所有变化均为噪声；4) 费率结算周期边界附近的不连续跳跃产生虚假ΔFR信号。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`FRD_Basis_Zscore_v1`
- **公式/逻辑**: (funding_rate * 3 - log(close / mark_price)) / (ts_std(funding_rate * 3 - log(close / mark_price), 72) + 1e-9)
- **数据依赖**: `['funding_rate', 'close', 'mark_price']`
- **参数范围**:
  - `annualize_factor`: default=3, low=2, high=4 (int)
  - `zscore_window`: default=72, low=48, high=144 (int)
  - `min_vol`: default=1e-09, low=1e-10, high=1e-07 (float)
- **适用状态**: `['trend_up', 'trend_down']`
- **失效条件**: `极端单边牛市中basis与费率同步飙升，偏离可持续不回归；交易所费率机制差异（如Binance vs Bybit）导致信号不一致；监管事件引发的结构性定价断裂。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`OnchainAccumulationDivergence_v1`
- **公式/逻辑**: ts_regression_slope(close, 20) - ts_regression_slope(exchange_netflow_large, 20) * ts_std(close, 20) / ts_std(exchange_netflow_large, 20)
- **数据依赖**: `['closes', 'exchange_netflow_large']`
- **参数范围**:
  - `reg_window`: default=20, low=10, high=40 (int)
- **适用状态**: `['trend_down', 'vol_squeeze']`
- **失效条件**: `链上数据延迟或交易所地址标签错误导致净流入度量失真；极端黑天鹅事件中所有相关性瞬间崩溃。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`cvd_volume_breakout_v1`
- **公式/逻辑**: (cvd_norm - ts_mean(cvd_norm, 50)) / ts_std(cvd_norm, 50) * ts_rank(volumes / ts_mean(volumes, 50), 10)
- **数据依赖**: `['closes', 'volumes', 'cvd_norm']`
- **参数范围**:
  - `cvd_ma_window`: default=50, low=30, high=100 (int)
  - `vol_ratio_window`: default=50, low=20, high=80 (int)
  - `rank_window`: default=10, low=5, high=20 (int)
- **适用状态**: `['trend_up', 'vol_expand']`
- **失效条件**: `成交量回落至均值以下且CVD zscore跌回0以下`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`Alpha101_RankResidual_v1`
- **公式/逻辑**: ts_rank(close - ts_delay(close, 5), 10) / (ts_std(close, 10) + 1e-6)
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes']`
- **参数范围**:
  - `lookback`: default=10, low=5, high=30 (float)
- **适用状态**: `trend_up, vol_expand`
- **失效条件**: `窄幅横盘震荡或均值回归主导阶段`
- **注册插件**: `trading/agent/signals_custom/alpha101_006_v1.py`

#### 【FactorCard】`VolSqRev_RSIExt_v1`
- **公式/逻辑**: up = max(close - ts_delay(close, 1), 0); dn = max(ts_delay(close, 1) - close, 0); rs = (ts_mean(up, rsi_period) + 1e-8) / (ts_mean(dn, rsi_period) + 1e-8); rsi = 100 - 100 / (1 + rs); squeeze = max(0, 1 - ts_std(close, lookback) / (ts_std(close, ref_lookback) * threshold)); factor = -1 * ((rsi - 50) / 50) * squeeze
- **数据依赖**: `['closes']`
- **参数范围**:
  - `rsi_period`: default=14, low=2, high=100 (int)
  - `lookback`: default=20, low=5, high=200 (int)
  - `ref_lookback`: default=80, low=20, high=500 (int)
  - `threshold`: default=1.2, low=0.8, high=2.0 (float)
- **适用状态**: `['vol_squeeze']`
- **失效条件**: `RSI在放量突破后钝化或持续超买/超卖，波动率扩张使squeeze归零；若突破由消息面推动，反向回归信号会失效。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`InvMicroRev_TakerImbalance_v1`
- **公式/逻辑**: -rank(ts_sum(sign(taker_delta) * (1 - close / ts_max(high,10)), 5)) * (ts_min(ema_spread,5) / (ts_max(ema_spread,20) + 1e-9))
- **数据依赖**: `['close', 'high', 'taker_delta', 'ema_spread']`
- **参数范围**:
  - `rank_window`: default=50, low=20, high=100 (int)
  - `signal_len`: default=5, low=3, high=10 (int)
- **适用状态**: `['vol_squeeze']`
- **失效条件**: `spread异常扩大时（如闪崩）成本惩罚不足以覆盖滑点损失；taker_delta数据缺失或延迟`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`Alpha101_006_v1`
- **公式/逻辑**: -1 * ts_corr(open, volume, 10)
- **数据依赖**: `['opens', 'volumes']`
- **参数范围**:
  - `corr_window`: default=10, low=5, high=60 (int)
- **适用状态**: `['trend_up', 'trend_down']`
- **失效条件**: `横盘缩量且成交量无信息时失效；单边趋势末端放量滞涨/止跌时价量关系反转，相关性信号被噪声主导。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`OI_ACCEL_TREND_V4`
- **公式/逻辑**: ts_delta(ts_delta(open_interest, k), k) * sign(ts_ema(close, fast) - ts_ema(close, slow)) * (ts_std(close, w) / ts_std(close, w * 4) + eps)
- **数据依赖**: `['open_interest', 'close']`
- **参数范围**:
  - `k`: default=6, low=2, high=12 (int)
  - `fast`: default=12, low=6, high=24 (int)
  - `slow`: default=48, low=24, high=96 (int)
  - `w`: default=48, low=24, high=96 (int)
  - `eps`: default=1e-08, low=1e-10, high=1e-06 (float)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand']`
- **失效条件**: `OI二阶差分在数据低频更新时产生阶梯状噪音；长期横盘中OI加速度无方向性；当价格因外部事件（如监管公告）跳空时OI加速度滞后严重；vol_squeeze期间波动率比值接近1导致缩放失效`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`ADTM_Trend_V1`
- **公式/逻辑**: (sum(max(0,high-low_prev_close),5)-sum(max(0,low_prev_close-open),5))/sum(high-low_prev_close,5)
- **数据依赖**: `['highs', 'lows', 'closes', 'opens']`
- **参数范围**:
  - `window`: default=5, low=3, high=20 (int)
- **适用状态**: `trend_up`
- **失效条件**: `趋向不明涨跌平行或跳空缺口反转时失效`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`Alpha_FundingOI_RegimeShift_v4`
- **公式/逻辑**: (sign(ts_delta(funding_rate, 1)) * -1) * (open_interest / ts_ema(open_interest, ema_wnd) - 1) * ts_rank(abs(ts_delta(funding_rate, 1)), rank_wnd)
- **数据依赖**: `['funding_rate', 'open_interest', 'mark_price']`
- **参数范围**:
  - `ema_wnd`: default=72, low=24, high=144 (int)
  - `rank_wnd`: default=48, low=12, high=96 (int)
  - `min_oi_ratio`: default=0.95, low=0.85, high=1.0 (float)
- **适用状态**: `['vol_expand', 'trend_up', 'trend_down']`
- **失效条件**: `当OI低于EMA（负偏离）时，说明资金正在流出市场，此时即使FR反转，由于对手方流动性不足，挤压行情可能无法形成，信号大幅减弱；在FR变化幅度极小（排名接近0）时，反转信号不可靠，可能是噪声；在市场极度恐慌（如黑天鹅事件）中，所有相关性结构崩塌，FR可能因清算瀑布出现非单调变化，因子完全失效。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`FR_CVD_DIVERGENCE_REGIME_V1`
- **公式/逻辑**: (ts_rank(cvd_norm, n) - ts_rank(close, n)) * funding_zscore
- **数据依赖**: `['closes', 'cvd_norm', 'funding_rate']`
- **参数范围**:
  - `n`: default=30, low=15, high=60 (int)
  - `fr_lookback`: default=120, low=60, high=240 (int)
- **适用状态**: `['trend_up', 'trend_down']`
- **失效条件**: `CVD与价格同步变化（排名差<0.1），资金费率z-score绝对值<0.5处于中性区间信号失去regime锚定，或市场进入极端波动期两者均剧烈波动导致排名信号失效`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`CVD_Divergence_Z`
- **公式/逻辑**: cvd_norm = ts_standardize(cvd, 21); z_score = ts_corr(cvd_norm, close, 14); div_signal = ts_rank(-z_score, 7)
- **数据依赖**: `['cvd', 'close']`
- **参数范围**:
  - `cvd_window`: default=21, low=10, high=50 (int)
  - `corr_window`: default=14, low=7, high=30 (int)
  - `rank_window`: default=7, low=3, high=15 (int)
- **适用状态**: `['trend_down', 'trend_up']`
- **失效条件**: `趋势未清晰或 CVD 与价格同步上涨/下跌时不发信号；同时大周期 (1h) 走势仍强势则视为假信号`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`LiQuid_Cascade_Fractal_04`
- **公式/逻辑**: ema(ts_max(volume, 5) / ema(volume, 50), 3) * ts_corr(taker_delta, ts_delta(close, 1), 20) * (1 + 0.5 * sign(oi_delta) * (-1))
- **数据依赖**: `['closes', 'volumes', 'open_interest', 'taker_buy_vol', 'taker_sell_vol', 'highs', 'lows']`
- **参数范围**:
  - `vol_spike_lookback`: default=5, low=3, high=10 (int)
  - `vol_base_window`: default=50, low=30, high=100 (int)
  - `corr_window`: default=20, low=10, high=40 (int)
  - `ema_smooth`: default=3, low=1, high=8 (int)
- **适用状态**: `['trend_down', 'trend_up', 'vol_expand']`
- **失效条件**: `在横盘震荡中的假突破型清算（清算后价格回到区间内）信号为噪声；当 taker delta 与价格变化相关性为负时（如大单逆势挂限价单吸收清算流量），因子逻辑反转失效；极端行情下 OI 已经极低时杠杆空间不足无法触发级联。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`RegimeAdapt_MultiTF_MomentumRank_v1`
- **公式/逻辑**: alpha = ts_rank(close / ts_delay(close, 5) - 1, 20) * regime_weight(trend_score) * vol_regime_scalar
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes', 'taker_delta', 'cvd_norm', 'opens']`
- **参数范围**:
  - `momentum_lookback`: default=5, low=3, high=10 (int)
  - `rank_window`: default=20, low=10, high=40 (int)
  - `adx_threshold`: default=20, low=15, high=30 (int)
  - `ema_fast`: default=12, low=8, high=20 (int)
  - `ema_slow`: default=26, low=20, high=50 (int)
  - `squeeze_lookback`: default=8, low=5, high=15 (int)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand']`
- **失效条件**: `当vol_squeeze持续超过8根K线且ADX<20时因子信号衰减至0；当价格处于布林带中轨±0.5倍标准差的窄幅震荡区间超过15根K线时失效；当taker_delta与cvd_norm方向背离超过3根K线时背离警告生效`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`TrendRegime_VolAdj_ReturnBreakout_v1`
- **公式/逻辑**: ret_5 = close / ts_delay(close, 5) - 1; vol_adj_ret = ret_5 / (ts_std(ret_5, 20) + epsilon); bb_width = (ts_upper_bb(close,20,2) - ts_lower_bb(close,20,2)) / ts_ema(close, 20); regime = ts_rank(bb_width, 50); alpha = ts_rank(vol_adj_ret, 10) * (1 + 0.5 * (regime - 0.5)) * sign(ts_ema(close,10) - ts_ema(close,30))
- **数据依赖**: `['closes', 'volumes', 'highs', 'lows', 'opens']`
- **参数范围**:
  - `ret_lookback`: default=5, low=3, high=10 (int)
  - `vol_std_window`: default=20, low=14, high=30 (int)
  - `bb_period`: default=20, low=14, high=30 (int)
  - `bb_std`: default=2.0, low=1.5, high=2.5 (float)
  - `regime_rank_window`: default=50, low=30, high=80 (int)
  - `signal_rank_window`: default=10, low=5, high=20 (int)
  - `ema_fast`: default=10, low=5, high=15 (int)
  - `ema_slow`: default=30, low=20, high=50 (int)
  - `gap_threshold`: default=3.0, low=2.0, high=5.0 (float)
  - `regime_floor`: default=0.1, low=0.05, high=0.2 (float)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand']`
- **失效条件**: `当close出现跳空(与前一根K线的gap>3*ts_std(ret_5,20))时冻结信号1根K线；当regime排名持续低于0.1(极端低波)超过10根K线时因子视为失效进入休眠；当双均线同向但价格与成交量背离(价格新高但成交量递减3根)时触发警告降权`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`COMPLX_003`
- **公式/逻辑**: ts_rank(close / ts_min(close, lookback) - 1, lookback) * (1 - ts_rank(abs(taker_delta) / volumes, lookback)) * ts_rank(ts_std(close_pct, short_win), short_win)
- **数据依赖**: `['closes', 'taker_delta', 'volumes']`
- **参数范围**:
  - `lookback`: default=40, low=20, high=80 (int)
  - `short_win`: default=12, low=6, high=24 (int)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand']`
- **失效条件**: `三重乘积结构在任一维度坍塌时因子值趋零，极端行情中至少一个维度失效导致整体信号沉默；taker数据质量差（如交易所延迟）时中间项噪声大`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`cvd_abs_break_v1`
- **公式/逻辑**: abs_ratio = sign(ts_sum(taker_delta, W_abs)) * (ts_sum(abs(taker_delta), W_abs) / (ts_sum(abs(close - ts_delay(close,1)), W_abs) + eps)); reg_active = sigmoid(k_gate * (abs_ratio - tau_abs)); flow_zscore = taker_delta / (ts_std(taker_delta, W_flow) + eps); cvd_accel = ts_sum(taker_delta, W_accel) - ts_mean(taker_delta, W_accel) * W_accel; break_signal = flow_zscore * cvd_accel / (abs(cvds_accel) + eps) * reg_active * sqrt(abs(cvd_accel))
- **数据依赖**: `['close', 'taker_delta']`
- **参数范围**:
  - `W_abs`: default=12, low=6, high=36 (int)
  - `k_gate`: default=2.5, low=1.0, high=5.0 (float)
  - `tau_abs`: default=1.5, low=0.5, high=4.0 (float)
  - `W_flow`: default=20, low=10, high=48 (int)
  - `W_accel`: default=8, low=4, high=20 (int)
- **适用状态**: `['vol_squeeze', 'vol_expand']`
- **失效条件**: `abs_ratio持续高位不回落（吸收态持续，无突破窗口）；flow_zscore与cvd_accel方向矛盾（市场分歧大）；入场后3根5mK线内吸收态重新激活（假突破回归吸收）；外部流动性事件（如ETF申赎窗口）干扰微观结构`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`OI_Velocity_Taker_Imbalance_Reversal`
- **公式/逻辑**: ts_rank(oi_v, 10) * ts_crossover(taker_delta_norm, 0) * ts_delay(close, 1) / ts_max(abs(close - ts_median(close, 10)), 1)
- **数据依赖**: `['closes', 'oi', 'taker_delta', 'cvd_norm']`
- **参数范围**:
  - `rank_length`: default=10, low=2, high=30 (int)
  - `reversal_threshold`: default=0, low=-1, high=1 (float)
- **适用状态**: `vol_squeeze`
- **失效条件**: `价格突破最近高点/低点且 OI velocity 保持高位，或 taker_delta_norm 再次确认原方向，表明反转失效继续趋势`
- **注册插件**: `内置/待注册`

### 2.36 价量动量 / 微观结构动量
#### 【FactorCard】`VelocityExhaustionFlip_v1`
- **公式/逻辑**: v_t = (close - ts_delay(close,1)) / ts_mean(true_range,14); a_t = v_t - ts_delay(v_t,1); vef = -sign(v_t) * ts_rank(abs(v_t), n_vel) * ts_rank(-a_t * sign(v_t), n_acc)
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes', 'atr14']`
- **参数范围**:
  - `n_vel`: default=20, low=8, high=60 (int)
  - `n_acc`: default=20, low=5, high=40 (int)
  - `atr_len`: default=14, low=7, high=28 (int)
  - `q_hi`: default=0.8, low=0.6, high=0.95 (float)
- **适用状态**: `['vol_expand', 'trend_up', 'trend_down']`
- **失效条件**: `(1) 强趋势加速段中 v 与 a 同号，vef 结构上无法给出信号，若强行使用会在趋势中持续做反；(2) vol_squeeze 下 |v| 本身就极小，ts_rank 分母塌缩，rank 变成纯噪声，信号随机；(3) 宏观事件或大额清算瀑布时 a 的符号滞后一个 bar，反转被后续第二波冲击击穿；(4) 若 close 序列含交易所插针（单 bar 极端影线），v 与 a 均由该 bar 主导，反转常无流动性承接。`
- **注册插件**: `内置/待注册`

### 2.37 价量动量 / 流动性差异
#### 【FactorCard】`LiquidityAdjustedBreakout_v1`
- **公式/逻辑**: ts_mean(close / ts_delay(close, 1) - 1, 4) / (ts_mean(abs(close / ts_delay(close, 1) - 1), 24) + eps) * (1 - ts_rank(volume / (ts_mean(volume, 96) + eps), 96))
- **数据依赖**: `['closes', 'volumes']`
- **参数范围**:
  - `mom_short`: default=4, low=2, high=24 (int)
  - `mom_norm`: default=24, low=8, high=96 (int)
  - `liq_lookback`: default=96, low=24, high=288 (int)
  - `eps`: default=1e-09, low=1e-12, high=1e-06 (float)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand']`
- **失效条件**: `vol_squeeze 震荡市中低量突破多为假突破；成交量极端放大后的高潮反转、资金费率极端拥挤时动量延续失效。`
- **注册插件**: `内置/待注册`

### 2.38 价量动量 / 订单流微观结构
#### 【FactorCard】`Velocity_Exhaustion_Flip_v1`
- **公式/逻辑**: ts_zscore( -((close - ts_delay(close, vlb)) / (ts_std(close, vlb) + 1e-9)) * ts_rank(volume, vlb), zlb ) + ts_zscore( ts_mean(taker_delta, fast) - ts_mean(taker_delta, slow), zlb )
- **数据依赖**: `['closes', 'volumes', 'taker_delta']`
- **参数范围**:
  - `vlb`: default=12, low=5, high=60 (int)
  - `zlb`: default=30, low=10, high=120 (int)
  - `fast`: default=3, low=2, high=10 (int)
  - `slow`: default=12, low=5, high=40 (int)
- **适用状态**: `['trend_down', 'vol_expand']`
- **失效条件**: `若价格续创低点且下行速度 zscore 继续走低、taker_delta 短均线仍低于长均线，则翻转失败，趋势延续。`
- **注册插件**: `内置/待注册`

### 2.39 价量动量/均值反转
#### 【FactorCard】`VolumeSqueezeRangeReversal_v1`
- **公式/逻辑**: vol_ma = sma(volume,N); vr = volume / (vol_ma+eps); rng = (high-low)/close; sq = (1 - ts_rank(rng,M)) * (1 - ts_rank(vr,M)); rp = (close-rolling_min(low,N))/(rolling_max(high,N)-rolling_min(low,N)+eps); factor = (0.5 - rp) * sq
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes']`
- **参数范围**:
  - `N`: default=20, low=5, high=60 (int)
  - `M`: default=100, low=20, high=500 (int)
- **适用状态**: `['vol_squeeze']`
- **失效条件**: `放量突破区间形成有效趋势时失效；低成交量环境下的跳跃式报价（导致滑点）会削弱因子可交易性。`
- **注册插件**: `内置/待注册`

### 2.40 价量动量/状态门控突破
#### 【FactorCard】`TrendUpWeak_BreakoutQuality_v1`
- **公式/逻辑**: gate = (ema(close,12) > ema(close,48)) & (close > ts_max(high,20)) & (volume / ts_mean(volume,20) > 1.2) & (taker_delta / (ts_std(taker_delta,20)+1e-9) > 0.5); raw = (close / (ts_max(high,20)+1e-9) - 1) / (atr(14)/(close+1e-9)+1e-6); factor = tanh(raw) * gate
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes', 'taker_delta']`
- **参数范围**:
  - `ema_fast`: default=12, low=5, high=30 (int)
  - `ema_slow`: default=48, low=20, high=120 (int)
  - `breakout_lookback`: default=20, low=10, high=60 (int)
  - `vol_mult`: default=1.2, low=1.0, high=2.0 (float)
  - `taker_z`: default=0.5, low=0.0, high=2.0 (float)
- **适用状态**: `['trend_up']`
- **失效条件**: `突破后 taker_delta 快速转负、成交量无法维持、趋势门控 ema(close,12) <= ema(close,48)、BTC 宏观事件导致跳空、手续费与滑点超过突破边际。`
- **注册插件**: `内置/待注册`

### 2.41 价量均值反转 / VWAP 偏离
#### 【FactorCard】`Alpha101_041_v1`
- **公式/逻辑**: a41 = ((high * low) ^ 0.5 - rolling_vwap) / atr14, 其中 rolling_vwap = ts_sum(close*volume, n_vwap) / ts_sum(volume, n_vwap); signal = -ts_rank(a41, n_rank)
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes', 'atr14']`
- **参数范围**:
  - `n_vwap`: default=48, low=12, high=288 (int)
  - `n_rank`: default=20, low=10, high=60 (int)
  - `atr_len`: default=14, low=7, high=28 (int)
- **适用状态**: `['vol_squeeze', 'trend_up', 'trend_down']`
- **失效条件**: `(1) vol_expand 且报价单向突破时，hl_mid - vwap 会单调扩张数小时，反转方向被趋势延续碾压，此因子必须叠加趋势过滤或时长上限；(2) 若用滚动 VWAP 而非 session 锚定 VWAP，换日/换窗口处会产生阶跃型伪信号，需在边界 bar 上屏蔽；(3) 低成交量时段 VWAP 锚定不准（几笔大单即可拖动），此时偏离度不可信；(4) 单边资金费率极端环境下，套保盘会持续压低 or 抬升价格，VWAP 回归机制失效。`
- **注册插件**: `内置/待注册`

### 2.42 元策略/状态机
#### 【FactorCard】`状态识别双模切换`
- **公式/逻辑**: 用ADX判趋势强度、波动率历史分位判环境压力，实时把市场标注为'趋势态'或'震荡态'：趋势态运行趋势跟随子策略（进攻），震荡态切换到均值回归子策略（防守），实现同一框架下的牛攻震守。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `adx_period`: default=14, low=7, high=30 (float)
  - `adx_trend_threshold`: default=25, low=15, high=40 (float)
  - `vol_quantile_window`: default=250, low=60, high=500 (float)
  - `vol_stress_quantile`: default=0.8, low=0.6, high=0.95 (float)
  - `switch_cooldown_days`: default=5, low=1, high=20 (float)
- **适用状态**: `全状态自适应（有效性完全取决于状态分类器的准确性与及时性）`
- **失效条件**: `真实状态处于边界附近时分类器来回翻转，两套子策略同时小幅亏损形成双重磨损；状态转换初期分类器滞后，转换段两头挨打。`
- **注册插件**: `内置/待注册`

### 2.43 动态止损/波动率调整
#### 【FactorCard】`波动率状态自适应跟踪止损`
- **公式/逻辑**: 传统固定ATR倍数止损在波动率变化时反应迟钝；本策略根据持仓期内波动率状态（高/中/低）动态调整止损距离——高波动时放宽避免被震出，波动率从高切低时收紧保护利润，波动率从低切高时直接离场（异常信号）。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `entry_ma`: default=20, low=10, high=50 (float)
  - `atr_period`: default=14, low=7, high=21 (float)
  - `vol_regime_lookback`: default=20, low=10, high=40 (float)
  - `high_vol_pct`: default=75, low=60, high=90 (float)
  - `low_vol_pct`: default=25, low=10, high=40 (float)
  - `high_vol_atr_mult`: default=3.0, low=2.0, high=4.5 (float)
  - `mid_vol_atr_mult`: default=2.0, low=1.5, high=3.0 (float)
  - `low_vol_atr_mult`: default=1.2, low=0.8, high=2.0 (float)
  - `vol_spike_exit_mult`: default=1.5, low=1.2, high=2.0 (float)
  - `max_hold_days`: default=25, low=5, high=50 (float)
- **适用状态**: `趋势市中的波动率状态转换——趋势本身仍在但波动率结构发生变化（如从高波动收敛或突然放大）`
- **失效条件**: `纯震荡市——止损频繁触发造成持续小亏损；趋势突然反转（V型）——波动率从高切低后趋势也反转，止损距离已收窄但仍可能来不及`
- **注册插件**: `内置/待注册`

### 2.44 动量/时间因子
#### 【FactorCard】`活跃时段动量`
- **公式/逻辑**: 7x24市场中波动率与成交量呈日内U型聚集，欧美重叠时段（约UTC 12-20）波动最大、趋势延续性最强；亚洲时段（UTC 0-8）流动性薄、动量持续性弱且易反转。仅在活跃时段做动量，非活跃时段空仓回避噪声。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `session_start_utc`: default=12, low=0, high=23 (float)
  - `session_end_utc`: default=20, low=1, high=24 (float)
  - `momentum_lookback_hours`: default=4, low=1, high=24 (float)
  - `momentum_threshold_atr`: default=0.5, low=0.1, high=2.0 (float)
  - `liquidity_filter_pct`: default=0.5, low=0.2, high=0.9 (float)
  - `stop_atr`: default=2.5, low=1.0, high=5.0 (float)
- **适用状态**: `高波动的活跃交易时段`
- **失效条件**: `亚洲时段出现重大事件驱动趋势（监管表态、巨鲸异动、交易所事故）使时段规律失效；整体低波动周期下活跃时段也无动量，策略以小亏磨损为主。`
- **注册插件**: `内置/待注册`

### 2.45 动量磨利 / 分位数自适应出场
#### 【FactorCard】`波动率分位双轨止盈止损`
- **公式/逻辑**: 根据滚动窗口的历史波动率所处的百分位数，将市场划分为低波动、中波动、高波动三个区间，每个区间内独立设定止盈和止损的ATR倍数：低波动时快进快出（窄止损窄止盈），高波动时拉大空间（宽止损宽止盈）。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `vol_lookback`: default=60, low=30, high=120 (float)
  - `low_vol_pctile`: default=25, low=15, high=35 (float)
  - `high_vol_pctile`: default=75, low=65, high=85 (float)
  - `sl_mult_low_vol`: default=1.0, low=0.5, high=1.5 (float)
  - `sl_mult_mid_vol`: default=2.0, low=1.5, high=2.5 (float)
  - `sl_mult_high_vol`: default=3.5, low=2.5, high=5.0 (float)
  - `tp_mult_low_vol`: default=1.5, low=1.0, high=2.5 (float)
  - `tp_mult_mid_vol`: default=3.0, low=2.0, high=4.0 (float)
  - `tp_mult_high_vol`: default=5.0, low=3.0, high=7.0 (float)
- **适用状态**: `中等波动率环境（波动率处于历史25-75分位），趋势和震荡均可适应但需波动率状态稳定不剧变`
- **失效条件**: `波动率发生结构性跳变（如从低波动瞬间跳至极高波动的尾部事件），分位数滞后导致参数严重错配，在极端行情中两头挨打。`
- **注册插件**: `内置/待注册`

### 2.46 动量突破
#### 【FactorCard】`突破ATR目标时间衰减阶梯`
- **公式/逻辑**: 突破N日高点入场，以ATR为单位的盈利目标逐日线性衰减（target_t = max(target_min, t0 − d·t)）并叠加硬性时间止损，描述『趋势动能集中于突破后最初几日』的市场状态。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `breakout_lookback`: default=20, low=10, high=60 (float)
  - `target_t0`: default=5.0, low=3.0, high=8.0 (float)
  - `daily_decay_d`: default=0.3, low=0.1, high=0.8 (float)
  - `target_min`: default=1.0, low=0.5, high=2.0 (float)
  - `time_stop`: default=12, low=5, high=25 (float)
- **适用状态**: `趋势启动初期：低位盘整后放量突破、波动由低向高扩张`
- **失效条件**: `假突破密集的上沿震荡区，或已运行很久的趋势末端——动能不再集中于前几日，时间衰减目标系统性提前离场。`
- **注册插件**: `内置/待注册`

### 2.47 动量轮动
#### 【FactorCard】`动量轮动TopN持仓`
- **公式/逻辑**: 在股票池/币池中按N日收益率与ROC综合评分排序，每期持有排名前N的标的并等权配置，定期再平衡，实现跨品种动量轮动。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `rank_period`: default=120, low=20, high=250 (float)
  - `rebalance_days`: default=20, low=5, high=60 (float)
  - `top_n`: default=5, low=1, high=20 (float)
  - `min_roc`: default=0.0, low=-5.0, high=10.0 (float)
  - `universe_size`: default=50, low=10, high=200 (float)
- **适用状态**: `加密货币合约（多空双向）`
- **失效条件**: `无明显失效条件`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`ROC动量轮动`
- **公式/逻辑**: 用ROC衡量各资产过去N期收益率，每个调仓周期末只持有动量得分前K名的资产，追强弃弱，赚趋势延续的钱。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `roc_lookback`: default=20, low=5, high=60 (float)
  - `hold_period`: default=5, low=1, high=20 (float)
  - `top_k`: default=3, low=1, high=10 (float)
  - `universe_size`: default=10, low=5, high=30 (float)
  - `min_roc`: default=0.0, low=-0.1, high=0.1 (float)
- **适用状态**: `强趋势市：指数方向明确、资产间普遍同涨同跌且趋势延续性强`
- **失效条件**: `高低切换频繁的区间震荡市（轮动即追高被套）；均值回归主导的行情中动量反转，轮入标的立刻回撤。`
- **注册插件**: `内置/待注册`

### 2.48 动量轮动(Momentum Rotation)
#### 【FactorCard】`双动量景气轮动`
- **公式/逻辑**: 用相对强弱(短/中周期收益率排序)在资产池内选择最强标的持有，弱势资产全部清仓、保留现金，在‘结构性牛熊分化’中骑乘景气赛道、回避走弱板块。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `mom_long`: default=126, low=60, high=252 (float)
  - `mom_short`: default=21, low=7, high=42 (float)
  - `rebalance_days`: default=10, low=5, high=30 (float)
  - `top_n`: default=2, low=1, high=5 (float)
  - `cash_below_z`: default=0.0, low=-0.5, high=0.5 (float)
  - `pool_size`: default=10, low=5, high=30 (float)
- **适用状态**: `结构性行情(板块/资产间存在持续相对强弱与产业景气分化)`
- **失效条件**: `全面系统性熊市(所有资产普跌、相关性趋同=1)时轮动失去alpha，只剩beta下行；以及轮动频率过密时的高换手与趋势反转过快。`
- **注册插件**: `内置/待注册`

### 2.49 动量配置与状态切换 (Dual Momentum / Regime Switching)
#### 【FactorCard】`双动量防御轮动`
- **公式/逻辑**: 绝对动量（自身近期回报>0）决定是否在场，相对动量决定持有哪些进攻资产；市场走坏时轮入债券/现金防御。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `abs_mom_lookback`: default=90, low=30, high=250 (float)
  - `rel_mom_lookback`: default=120, low=30, high=250 (float)
  - `rebal_days`: default=20, low=5, high=60 (float)
  - `top_k`: default=2, low=1, high=5 (float)
  - `cash_floor`: default=0.2, low=0.0, high=0.5 (float)
- **适用状态**: `结构性行情与风格切换市（板块/币种分化明显，资金在少数方向集中）`
- **失效条件**: `快速反转市与V型熊转牛：动量指标滞后于拐点，切换慢半拍，两端挨打。`
- **注册插件**: `内置/待注册`

### 2.50 区间交易
#### 【FactorCard】`等距网格交易`
- **公式/逻辑**: 在设定价格区间内等距挂买卖单，下跌低买、上涨高卖，震荡中持续赚取价差。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `grid_num`: default=10, low=4, high=30 (float)
  - `grid_range_pct`: default=10, low=5, high=30 (float)
  - `base_lot`: default=100, low=10, high=1000 (float)
- **适用状态**: `区间震荡市（无明确方向、波动反复）`
- **失效条件**: `单边趋势市（价格在单边中连续扫单，单向敞口不断累积直至爆仓/深套）`
- **注册插件**: `内置/待注册`

### 2.51 区间交易 / 统计均值回归
#### 【FactorCard】`区间高抛低吸均值回归`
- **公式/逻辑**: 在无趋势的震荡区间内，利用布林带/Z-score度量价格偏离均值的程度，超卖买入、超买卖出，赌价格回归历史中枢。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback_days`: default=20, low=10, high=120 (float)
  - `z_entry`: default=2.0, low=1.0, high=3.0 (float)
  - `z_exit`: default=0.0, low=-1.0, high=1.0 (float)
  - `stop_atr_mult`: default=2.0, low=1.0, high=4.0 (float)
  - `band_width_mult`: default=2.0, low=1.5, high=3.0 (float)
  - `max_hold_days`: default=10, low=3, high=30 (float)
- **适用状态**: `区间震荡市（价格围绕均值往复波动、波动率稳定、无显著单边趋势）`
- **失效条件**: `突破型趋势行情中，背离后价格不回归而继续单边走强/走弱，策略不断逆势接刀并被止损击穿；市场波动率骤增使回归半径失效。`
- **注册插件**: `内置/待注册`

### 2.52 区间均值回归（反转）
#### 【FactorCard】`假突破反转`
- **公式/逻辑**: 价格突破前N期极值后，在确认期内收盘回落回通道内视为假突破并反向开仓，赚震荡市箱体回归的钱。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `range_period`: default=40, low=10, high=120 (float)
  - `fail_confirm_bars`: default=3, low=1, high=10 (float)
  - `reentry_atr_mult`: default=1.5, low=0.5, high=3.0 (float)
  - `stop_atr_mult`: default=2.0, low=1.0, high=4.0 (float)
  - `min_range_atr`: default=1.5, low=0.8, high=3.0 (float)
- **适用状态**: `区间震荡市：箱体清晰、波幅稳定、趋势性弱且无重大新闻驱动`
- **失效条件**: `真趋势启动（反转信号在单边市持续亏损）；重大消息引发的跳空高波动市，回归假设失效。`
- **注册插件**: `内置/待注册`

### 2.53 区间震荡逆势
#### 【FactorCard】`区间边界高抛低吸`
- **公式/逻辑**: 用滚动 N 日高低点界定震荡区间(要求边界被多次测试以确认区间有效),价格触及边界且动能衰减(收盘未创新极值、成交量萎缩)时逆势开仓,目标指向区间另一侧。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `range_lookback`: default=60, low=20, high=120 (float)
  - `min_boundary_tests`: default=2, low=1, high=5 (float)
  - `proximity_atr`: default=0.5, low=0.1, high=1.0 (float)
  - `target_range_pos`: default=0.5, low=0.3, high=1.0 (float)
  - `stop_atr`: default=1.0, low=0.5, high=2.0 (float)
- **适用状态**: `可识别的区间震荡市——高点与低点反复被测试且未有效突破`
- **失效条件**: `区间突破(收盘价站稳/跌破边界,或突破伴随放量与带宽扩张)代表市场切换到趋势状态,逆势单会被趋势碾压;突破确认后应立即停止开仓或切换为突破策略。`
- **注册插件**: `内置/待注册`

### 2.54 图表形态
#### 【FactorCard】`双底颈线突破`
- **公式/逻辑**: 识别双底/双顶形态，价格收盘突破颈线后入场，目标按形态高度等距投射，止损置于形态最低点/最高点外侧。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `pattern_lookback`: default=60, low=20, high=150 (float)
  - `min_leg_bars`: default=5, low=2, high=20 (float)
  - `neck_break_pct`: default=1.0, low=0.5, high=3.0 (float)
  - `atr_stop_mult`: default=1.0, low=0.5, high=2.5 (float)
  - `rr_mult`: default=1.5, low=1.0, high=3.5 (float)
- **适用状态**: `加密货币合约（多空双向）`
- **失效条件**: `无明显失效条件`
- **注册插件**: `内置/待注册`

### 2.55 均值反转
#### 【FactorCard】`Funding_Momentum_Extremity_v1`
- **公式/逻辑**: ema_weighted_funding * (-1) * (ts_rank(ts_sum(abs(funding_rate - ts_delay(funding_rate, 1)), lookback), lookback_long) / ts_max(ts_sum(abs(funding_rate - ts_delay(funding_rate, 1)), lookback), lookback_long))
- **数据依赖**: `['funding_rate', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=48, low=24, high=96 (int)
  - `lookback_long`: default=192, low=96, high=384 (int)
  - `extremity_threshold`: default=0.85, low=0.7, high=0.95 (float)
  - `ema_span`: default=24, low=12, high=48 (int)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand']`
- **失效条件**: `极端单边行情（如黑天鹅事件导致清算级联）中费率可持续极端状态远超历史窗口；宏观利率环境剧烈变化（如美联储紧急加息）导致费率结构性移位；BTC进入长期熊市的持续负费率环境。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`FRD_Momentum_Reversal_v1`
- **公式/逻辑**: ts_rank(ts_delta(funding_rate, 8) * ts_delta(close, 8), 24) * (1 - abs(ts_corr(close, volume, 24)))
- **数据依赖**: `['funding_rate', 'close', 'volume']`
- **参数范围**:
  - `fr_delta_window`: default=8, low=4, high=16 (int)
  - `rank_window`: default=24, low=12, high=48 (int)
  - `corr_window`: default=24, low=12, high=48 (int)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand']`
- **失效条件**: `流动性枯竭时volume信号失真导致加权失效；资金费率被操纵（如小型交易所）时信号不可靠；宏观驱动的结构性趋势中均值反转逻辑长期失效。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`NetflowReversionSignal_v1`
- **公式/逻辑**: (-1) * ts_rank(taker_delta, 24) * sign(ts_sum(exchange_netflow_large, 6) - ts_mean(ts_sum(exchange_netflow_large, 6), 48))
- **数据依赖**: `['taker_delta', 'exchange_netflow_large']`
- **参数范围**:
  - `taker_rank_window`: default=24, low=12, high=48 (int)
  - `flow_sum_window`: default=6, low=3, high=12 (int)
  - `flow_mean_window`: default=48, low=24, high=96 (int)
- **适用状态**: `['trend_down', 'vol_expand']`
- **失效条件**: `持续单边下跌趋势中均值回归策略失效；链上大额转入实为交易所间套利搬运而非真实抛压。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`OBI_Reversion_100`
- **公式/逻辑**: -ts_zscore(ts_mean((bids_volume - asks_volume) / (bids_volume + asks_volume), smooth), lookback)
- **数据依赖**: `['bids_volume', 'asks_volume']`
- **参数范围**:
  - `smooth`: default=10, low=1, high=20 (int)
  - `lookback`: default=100, low=20, high=500 (int)
- **适用状态**: `['vol_squeeze']`
- **失效条件**: `若波动率从低位快速突破且趋势方向与失衡方向一致，反向因子失效；应只在vol_squeeze环境使用。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`VolSqRev_ZScore_v1`
- **公式/逻辑**: squeeze = max(0, 1 - ts_std(close, lookback) / (ts_std(close, ref_lookback) * threshold)); factor = -1 * (close - ts_mean(close, lookback)) / (ts_std(close, lookback) + 1e-8) * squeeze
- **数据依赖**: `['closes']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=200 (int)
  - `ref_lookback`: default=80, low=20, high=500 (int)
  - `threshold`: default=1.2, low=0.8, high=2.0 (float)
- **适用状态**: `['vol_squeeze']`
- **失效条件**: `若价格放量突破统计区间并伴随长期std快速抬升，则偏离会延续为趋势，均值回归失效；亦在重大事件/插针行情中失效。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`BollingerSqueezeReversal_v1`
- **公式/逻辑**: mid = sma(close,N); sd = stdev(close,N); bw = 2*sd/mid; sq = 1 - ts_rank(bw,L); z = (close-mid)/(sd+eps); factor = -z * sq
- **数据依赖**: `['closes']`
- **参数范围**:
  - `N`: default=20, low=5, high=60 (int)
  - `L`: default=100, low=20, high=500 (int)
- **适用状态**: `['vol_squeeze']`
- **失效条件**: `若 band 带宽扩张且价格持续沿 z 方向运行（强动量突破），回归逻辑失效；数据含跳空时 z 极值可能不回归。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`AlphaVolSqueezeDiscreteTrigger_v1`
- **公式/逻辑**: pos = (close - ts_min(low, n)) / (ts_max(high, n) - ts_min(low, n))
obi = (bid_vol - ask_vol) / (bid_vol + ask_vol)
obi_z = ts_zscore(obi, m)
bbw = ts_std(close, n) / ts_mean(close, n)
squeeze_flag = bbw < ts_percentile(bbw, n, squeeze_threshold)
pos_low = pos < pos_low_threshold
pos_high = pos > pos_high_threshold
obi_buy = obi_z > obi_z_threshold
obi_sell = obi_z < -obi_z_threshold
signal = if(squeeze_flag & pos_low & obi_buy, 1, if(squeeze_flag & pos_high & obi_sell, -1, 0))
- **数据依赖**: `['closes', 'highs', 'lows', 'bid_vol', 'ask_vol']`
- **参数范围**:
  - `n`: default=20, low=10, high=60 (int)
  - `m`: default=20, low=10, high=60 (int)
  - `squeeze_threshold`: default=0.2, low=0.05, high=0.4 (float)
  - `pos_low_threshold`: default=0.25, low=0.1, high=0.4 (float)
  - `pos_high_threshold`: default=0.75, low=0.6, high=0.9 (float)
  - `obi_z_threshold`: default=1.0, low=0.5, high=2.0 (float)
- **适用状态**: `['vol_squeeze']`
- **失效条件**: `阈值设置不当导致信号过少/过多；波动率突变造成区间失效`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`InvMicroRev_CostAdj_v1`
- **公式/逻辑**: -(close - ts_min(low,20)) / (ts_max(high,20) - ts_min(low,1e-9) + 1e-9) * sign(taker_delta)
- **数据依赖**: `['close', 'high', 'low', 'taker_delta']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=40 (int)
  - `delta_threshold`: default=0.1, low=0.0, high=0.5 (float)
- **适用状态**: `['vol_squeeze', 'trend_down']`
- **失效条件**: `强单边趋势突破前高/前低后失效；高滑点环境下taker_delta噪声放大导致方向信号失真`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`TrendUp_Pullback_Revert_v1`
- **公式/逻辑**: signal = clip(-ts_zscore(close / ts_mean(close, ema_len) - 1, z_len), clip_low, clip_high) * TrendUpGate_MTF_v2
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes']`
- **参数范围**:
  - `ema_len`: default=96, low=48, high=192 (int)
  - `z_len`: default=96, low=48, high=288 (int)
  - `clip_low`: default=-3, low=-5, high=-1 (float)
  - `clip_high`: default=3, low=1, high=5 (float)
- **适用状态**: `['trend_up']`
- **失效条件**: `趋势门控关闭、价格跌破慢均线且斜率转负、CVD持续背离、宏观事件导致趋势结构破坏。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`RangeMeanReversion_v1`
- **公式/逻辑**: -1 * (close - ts_mean(close, 48)) / (ts_std(close, 48) + 1e-9)
- **数据依赖**: `['closes']`
- **参数范围**:
  - `window`: default=48, low=10, high=240 (int)
- **适用状态**: `['vol_squeeze']`
- **失效条件**: `强趋势行情中价格持续偏离均值不回归；波动率扩张且突破关键位时，均值反转逻辑被趋势动量覆盖。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`sqz_obi_breakout_v1`
- **公式/逻辑**: squeeze_flag × (ts_mean(taker_delta, fast) - ts_mean(taker_delta, slow)) / (ts_std(taker_delta, slow) + eps) × ts_rank(close - ts_mean(close, n_mean), n_rank)
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes', 'taker_delta']`
- **参数范围**:
  - `bb_period`: default=20, low=10, high=30 (int)
  - `sqz_width_pct`: default=0.2, low=0.1, high=0.35 (float)
  - `fast_ma`: default=5, low=3, high=10 (int)
  - `slow_ma`: default=20, low=10, high=40 (int)
  - `n_mean`: default=50, low=20, high=100 (int)
  - `n_rank`: default=20, low=10, high=40 (int)
- **适用状态**: `['vol_squeeze', 'trend_up', 'trend_down']`
- **失效条件**: `1) 市场处于强趋势中（close远离ts_mean），squeeze_flag天然为false，因子退化为零——此为预期行为而非失效；2) OBI快慢均线参数在不同市场微观结构下需要重新校准（如Binance vs OKX的taker执行差异）；3) 高频wash trading干扰taker_delta计算时，OBI信号被噪声淹没。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`FundingVol_MeanRevert_v1`
- **公式/逻辑**: ts_mean(funding_rate, fr_lookback) * ts_mean(close / ts_mean(close, mr_lookback) - 1, mr_lookback) * ts_rank(ts_kurtosis(returns, kurt_len), kurt_len)
- **数据依赖**: `['closes', 'funding_rate']`
- **参数范围**:
  - `fr_lookback`: default=12, low=6, high=24 (int)
  - `mr_lookback`: default=20, low=10, high=40 (int)
  - `kurt_len`: default=30, low=15, high=60 (int)
  - `threshold`: default=0.0002, low=0.0001, high=0.0005 (float)
- **适用状态**: `['trend_up', 'trend_down']`
- **失效条件**: `单边强趋势中（连续7+根K线同向突破均值）因子反向操作导致持续亏损；在低流动性时段（如周末UTC 00:00-04:00）资金费率信号滞后于现货价格，因子失效。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`ZigZag_Break_Price_V1`
- **公式/逻辑**: abs(close-prev_turning_point)*direction_prev/(abs(high-low)+0.01)
- **数据依赖**: `['highs', 'lows', 'closes']`
- **参数范围**:
  - `threshold_pct`: default=5.0, low=1.0, high=15.0 (float)
  - `lookback_depth`: default=10, low=3, high=30 (int)
- **适用状态**: `trend_down`
- **失效条件**: `趋势延续性强、未到达 turning point 阈值时失效`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`microstructure_breakout_momo_v1`
- **公式/逻辑**: vwwap = sum(close * volumes, 20) / sum(volumes, 20)  price_vol_corr = ts_corr(close, volumes, 20)  atr_ratio = atr(14) / atr(60)  regime_state = sign(skewness(volumes, 48)) * sign(ts_linreg_slope(atr(14), 12))  breakout = (close > ts_max(highs, 20)) | (close < ts_min(lows, 20))  vol_confirm = volumes > 2.0 * ts_mean(volumes, 60)  momo_signal = sign(close - vwamp) * atr_ratio * (1 + price_vol_corr) * regime_state  momo_signal = momo_signal * breakout * vol_confirm  invalidation_mask = (regime_state == 0) | (abs(price_vol_corr) < 0.3)
- **数据依赖**: `['opens', 'closes', 'highs', 'lows', 'volumes', 'funding_rate']`
- **参数范围**:
  - `bb_window`: default=20, low=10, high=40 (int)
  - `atr_short`: default=14, low=7, high=21 (int)
  - `atr_long`: default=60, low=30, high=120 (int)
  - `vol_confirm_mult`: default=2.0, low=1.5, high=3.0 (float)
  - `skew_window`: default=48, low=24, high=96 (int)
  - `corr_threshold`: default=0.3, low=0.1, high=0.5 (float)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand']`
- **失效条件**: `(1)regime_state=0(三维信号不一致)时因子完全失效，必须跳过。(2)price_vol_corr绝对值<0.3时量价关系弱，breakout不可靠。(3)在vol_squeeze期间价格突破往往是假突破(均值回归占优)，因子会被regime_state自然过滤。(4)高频(5m)下ATR噪声大，建议以15m/1h为主。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`Alpha_FR_Zscore_CrowdFade_v2`
- **公式/逻辑**: -((funding_rate - ts_ewm_mean(funding_rate, halflife)) / ts_ewm_std(funding_rate, halflife)) * sign(ts_delta(open_interest, delta_wnd))
- **数据依赖**: `['funding_rate', 'open_interest', 'mark_price']`
- **参数范围**:
  - `halflife`: default=36, low=12, high=72 (int)
  - `delta_wnd`: default=6, low=2, high=24 (int)
  - `ewm_wnd`: default=96, low=48, high=288 (int)
  - `deadzone_mult`: default=0.25, low=0.1, high=0.5 (float)
- **适用状态**: `['vol_expand', 'trend_up', 'trend_down']`
- **失效条件**: `在强趋势初期（FR尚未极端化但趋势已确立），因子可能过早反转信号导致被趋势碾压；当OI变化接近零（delta_wnd内OI波动<阈值）时，sign函数输出不稳定，需引入dead_zone过滤（|ΔOI| < σ_OI × deadzone_mult时置零）；交易所资金费率上限（通常±0.3%/8h）会截断极端值，使z-score在尾部失效，建议对FR做winsorize处理。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`FR_TAKER_PRESSURE_DECAY_V1`
- **公式/逻辑**: sign(funding_rate) * (ts_ema(taker_buy_ratio, fast_k) - ts_ema(taker_buy_ratio, slow_k)) * ts_rank(abs(funding_rate), fr_lookback)
- **数据依赖**: `['taker_buy_vol', 'taker_sell_vol', 'funding_rate']`
- **参数范围**:
  - `fast_k`: default=5, low=3, high=10 (int)
  - `slow_k`: default=20, low=15, high=40 (int)
  - `fr_lookback`: default=120, low=60, high=240 (int)
- **适用状态**: `['trend_up', 'vol_expand']`
- **失效条件**: `资金费率回归中性区间（z-score绝对值<0.8），taker买入占比快慢EMA差值持续为正且稳定，表明买方攻击仍在扩张；极端单边下跌行情中资金费率可能维持高位但taker买入已非主导力量`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`DislocVwapRecovery_v1`
- **公式/逻辑**: eps=1e-8; vwap_dev=(close-tb_sum(close*volume,vwap_lb)/tb_sum(volume,vwap_lb))/(ts_std(close,std_lb)+eps); vol_ratio=volume/ts_median(volume,vol_med_lb); vol_gate=clip(vol_ratio,0,3)/3; signal=-vwap_dev*vol_gate*(abs(vwap_dev)>disloc_thr).astype(float); factor=ts_mean(signal,5)
- **数据依赖**: `['closes', 'volumes', 'highs', 'lows']`
- **参数范围**:
  - `vwap_lb`: default=20, low=10, high=40 (int)
  - `std_lb`: default=20, low=10, high=40 (int)
  - `vol_med_lb`: default=50, low=30, high=100 (int)
  - `disloc_thr`: default=1.5, low=1.0, high=3.0 (float)
- **适用状态**: `['vol_expand', 'trend_down', 'trend_up']`
- **失效条件**: `趋势性行情中（机构持续建仓/减仓导致VWAP持续偏移），VWAP偏离为趋势特征而非脱陷信号；低成交量环境下VWAP估计不稳定，因子噪声放大；市场出现黑天鹅事件（如交易所暴雷）导致基本面驱动的结构性价格重估时，偏离不回归，因子亏损；1h以上周期VWAP周期内样本量不足导致标准差估计偏误。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`MeanRev_squeeze_revert_v1`
- **公式/逻辑**: -(close - vwap_session) / atr_period * ts_rank(ts_min(low, 5) - low, 10) * ifelse(ts_bb_width(close, 20, 2) < ts_bb_width(close, 20, 2) * 0.7 shifted 10, 1, 0)
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes']`
- **参数范围**:
  - `atr_period`: default=14, low=7, high=25 (int)
  - `bb_period`: default=20, low=14, high=30 (int)
  - `bb_mult`: default=2.0, low=1.5, high=2.5 (float)
  - `lookback_detect`: default=10, low=5, high=20 (int)
- **适用状态**: `['vol_expand']`
- **失效条件**: `强趋势市场中（无论trend_up还是trend_down），均值回归交易被趋势延续持续止损；trend_up阶段做空回归信号方向与趋势对抗，期望值为负；突然的黑天鹅事件导致VWAP锚定失效。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`LiQuid_Rebound_Damp_02`
- **公式/逻辑**: ts_max(close, bars_since_liq) - close) / (ts_max(highs, bars_since_liq) - ts_min(lows, bars_since_liq) + epsilon) * (1 - sigmoid(rebound_count - 2))
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes', 'liquidation_events']`
- **参数范围**:
  - `rebound_detection_window`: default=12, low=4, high=24 (int)
  - `extreme_price_lookback`: default=6, low=2, high=15 (int)
  - `sigmid_midpoint`: default=2, low=1, high=5 (int)
  - `epsilon`: default=0.001, low=0.0001, high=0.01 (float)
- **适用状态**: `['vol_expand', 'trend_down']`
- **失效条件**: `在强趋势市场中（如连续单边下跌无反弹），反弹本身不出现导致因子无信号；若出现新的基本面冲击（如监管消息、ETF 资金大幅流入），反弹结构被打断；在极端流动性枯竭时反弹可能被新的清算取代而非衰减。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`MeanRevert_HighFreq_RSI_VWAP_Deviation_v1`
- **公式/逻辑**: vwap = cumsum(close * volume) / cumsum(volume); dev_vwap = (close - vwap) / atr(14); rsi_short = ts_rsi(close, 7); rsi_long = ts_rsi(close, 21); divergence = rsi_short - rsi_long; alpha = ts_rank(-dev_vwap, 10) * ts_rank(-divergence, 10) * ts_kurtosis(close, 30)
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes', 'opens', 'atr']`
- **参数范围**:
  - `rsi_short_period`: default=7, low=4, high=10 (int)
  - `rsi_long_period`: default=21, low=14, high=30 (int)
  - `vwap_dev_rank_window`: default=10, low=5, high=20 (int)
  - `divergence_rank_window`: default=10, low=5, high=20 (int)
  - `kurtosis_window`: default=30, low=20, high=50 (int)
  - `kurtosis_threshold`: default=1.5, low=1.0, high=2.5 (float)
  - `trend_score_cap`: default=0.7, low=0.5, high=0.85 (float)
- **适用状态**: `['vol_expand', 'vol_squeeze']`
- **失效条件**: `当ts_kurtosis < 1.5(近似正态)时均值回归假设不成立，信号衰减至0；当vwap计算的累计窗口内成交量低于该标的20日均量的50%时VWAP失真；在单边趋势中(trend_score > 0.7)此因子与趋势因子方向对抗，需在融合层中降低权重`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`OI_LIQ_PRESSURE_004_v1`
- **公式/逻辑**: oi_norm = open_interest / ts_ema(open_interest, 96)
price_dev = (close - ts_ema(close, 96)) / ts_ema(close, 96)
funding_z = (funding_rate - ts_ema(funding_rate, 96)) / (ts_std(funding_rate, 96) + 1e-9)
factor = (oi_norm - 1) * sign(price_dev) * (-1) + 0.3 * funding_z * (1 - oi_norm)
- **数据依赖**: `['open_interest', 'close', 'funding_rate']`
- **参数范围**:
  - `oi_ema_span`: default=96, low=48, high=192 (int)
  - `price_ema_span`: default=96, low=48, high=192 (int)
  - `fr_weight`: default=0.3, low=0.1, high=0.6 (float)
- **适用状态**: `['vol_expand', 'vol_squeeze']`
- **失效条件**: `在持续单边牛市中，OI可以长期维持在高位而不触发均值回归（如2024年BTC突破新高期间），此时oi_norm持续>1，因子反复发出反转信号但价格继续上行，造成假信号。失效条件：当100日价格趋势斜率（ts_regression_slope(close, 100)）持续为正且斜率>阈值时，降低因子权重。同样在极端恐慌抛售中（单日跌幅>8%），杠杆快速出清后OI骤降，因子可能滞后。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`CrossTimeframeConsensus_1h_v1`
- **公式/逻辑**: r5m = ts_regression_residual(close, close, 20, 5); r15m = ts_regression_residual(close, close, 20, 15); r1h = (close - ts_ema(close, 48)) / ts_ewm_vol(close, 48); score = ts_rank(r5m + r1.5*r15m + 0.8*r1h, 100); signal = -ts_sign(score) * ts_abs(score)^(1/3)
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes']`
- **参数范围**:
  - `regression_lookback`: default=20, low=10, high=40 (int)
  - `ema_1h`: default=48, low=24, high=96 (int)
  - `rank_window`: default=100, low=50, high=200 (int)
  - `w_15m`: default=1.5, low=0.5, high=2.5 (float)
  - `w_1h`: default=0.8, low=0.3, high=1.5 (float)
- **适用状态**: `['trend_up', 'trend_down', 'vol_squeeze', 'vol_expand']`
- **失效条件**: `任一时间框架的残差<5%分位或>95%分位持续>4根对应K线（结构性break而非噪音）；各周期信号方向不一致时score接近0无信号；资金费率极值（|funding_rate|>0.03%）期间因子方向需翻转`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`CvdExtremumReversal_v1`
- **公式/逻辑**: cvd_z = (cvd_norm - ts_mean(cvd_norm, N)) / (ts_std(cvd_norm, N) + eps); cvd_d1 = ts_delta(cvd_norm, 1); cvd_d2 = ts_delta(cvd_d1, 1); extremum_signal = sign(cvd_z) * (-cvd_d1) * (cvd_z ^ 2) * sigmoid(-cvd_d2 * sign(cvd_z)); volume_confirm = ts_rank(volumes, M) > vol_threshold; signal = extremum_signal * volume_confirm
- **数据依赖**: `['cvd_norm', 'volumes', 'closes', 'taker_delta']`
- **参数范围**:
  - `N`: default=20, low=10, high=40 (int)
  - `M`: default=15, low=8, high=30 (int)
  - `vol_threshold`: default=0.6, low=0.4, high=0.8 (float)
  - `z_extreme`: default=1.5, low=1.0, high=2.5 (float)
- **适用状态**: `['trend_down', 'trend_up', 'vol_squeeze']`
- **失效条件**: `当CVD极值由基本面事件驱动（如ETF获批/监管打击）时失效，此时均值回归逻辑不成立；若连续多周期cvd_d2始终为负（反转持续减速而非加速），信号应被抑制；在极端低波动环境中的CVD噪声可能导致假信号`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`FundingReversal_ZScore_v1`
- **公式/逻辑**: fr_z = (funding_rate - ts_mean(funding_rate, L_long)) / (ts_std(funding_rate, L_long) + ε)
momentum_div = sign(close - ts_delay(close, L_mom)) ≠ sign(funding_rate)
signal = fr_z × (|fr_z| > extreme_thresh) × (1 + momentum_div.astype(float))
- **数据依赖**: `['funding_rate', 'closes', 'highs', 'lows']`
- **参数范围**:
  - `L_long`: default=48, low=24, high=120 (int)
  - `L_mom`: default=12, low=6, high=24 (int)
  - `extreme_thresh`: default=1.8, low=1.2, high=3.0 (float)
- **适用状态**: `['trend_up', 'trend_down', 'vol_squeeze']`
- **失效条件**: `(1) 持续单边牛市/熊市中funding长期极端但不反转；(2) 交易所funding机制变更导致费率失真；(3) 极低波动率环境中超额alpha被交易成本吞噬`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`OFI_MOMR_REGIME_BLEND_v1`
- **公式/逻辑**: ofi_raw = Σ(bid_vol_delta - ask_vol_delta) over W; realized_vol = ts_std(dclose, R); vol_z = (realized_vol - ts_mean(realized_vol, Q)) / (ts_std(realized_vol, Q) + eps); w_trend = σ(vol_z) = 1/(1+exp(-β*vol_z)); w_revert = 1 - w_trend; ofi_mom = ts_rank(ofi_raw, M) * (ofi_raw / (ts_std(ofi_raw, M)+eps)); ofi_revert = -ts_rank(ofi_raw - ts_mean(ofi_raw, H), H); factor = w_trend * ofi_mom + w_revert * ofi_revert; W=5, R=6, Q=36, M=12, H=18, β=1.5
- **数据依赖**: `['close', 'volume', 'best_bid_volume', 'best_ask_volume', 'best_bid_price', 'best_ask_price', 'taker_buy_volume', 'taker_sell_volume']`
- **参数范围**:
  - `W`: default=5, low=3, high=10 (int)
  - `R`: default=6, low=3, high=12 (int)
  - `Q`: default=36, low=18, high=72 (int)
  - `M`: default=12, low=6, high=24 (int)
  - `H`: default=18, low=10, high=36 (int)
  - `beta`: default=1.5, low=0.5, high=3.0 (float)
  - `eps`: default=1e-08, low=1e-10, high=1e-05 (float)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand', 'vol_squeeze']`
- **失效条件**: `波动率 regime 切换点（vol_z ≈ 0 附近 sigmoid 0.5）时两种力量互相抵消，信号最弱；快速 regime 切换（如突然的清算瀑布导致 vol_squeeze → vol_expand 在 2-3 根 K 线内完成）时权重滞后；长时间横盘但逐步积累大仓位的场景中 ofi_mom 和 ofi_revert 均无显著信号`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`RSI_Regime_Thaw_v1`
- **公式/逻辑**: signal = sign(50 - RSI(close, r)) * (1 - sigmoid((squeeze_width_pct - τ) / σ_sqz)) * clamp(norm_deviation, -1, 1), where norm_deviation = (close - VWMA(close, vol, w)) / ATR(high, low, close, atr_n), squeeze_width_pct = percentile_rank(BB_width(close, bb_n, k) / close, lookback_L), sigmoid(x)=1/(1+exp(-x))
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes', 'taker_buys', 'taker_sells', 'vwap']`
- **参数范围**:
  - `r`: default=14, low=7, high=21 (int)
  - `bb_n`: default=20, low=15, high=30 (int)
  - `k`: default=2.0, low=1.5, high=2.5 (float)
  - `atr_n`: default=14, low=10, high=21 (int)
  - `lookback_L`: default=120, low=60, high=240 (int)
  - `τ`: default=30.0, low=20.0, high=50.0 (float)
  - `σ_sqz`: default=15.0, low=8.0, high=25.0 (float)
  - `w`: default=20, low=14, high=30 (int)
  - `ema_trend_n`: default=20, low=10, high=50 (int)
  - `θ_trend`: default=0.002, low=0.001, high=0.005 (float)
- **适用状态**: `['vol_squeeze', 'trend_down']`
- **失效条件**: `(1) BB_width百分位 > 70（高波动环境，信号强制归零）；(2) 价格连续3根5m K线实体长度 > 2*ATR（趋势突破场景，regime判断滞后）；(3) Funding rate绝对值 > 0.05%（极端持仓方向性风险）；(4) 1h级别EMA20斜率绝对值 > 阈值θ_trend（跨周期趋势冲突）`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`Squeeze_Zscore_MRV_v1`
- **公式/逻辑**: z = (close - ts_mean(close, n)) / max(ts_std(close, n), ε), squeeze_state = I(BB_width_pctile < α), expand_state = I(BB_width_pctile > β), amplifier = squeeze_state * λ_s + expand_state * λ_e + (1-squeeze_state)*(1-expand_state)*1.0, signal = -z * amplifier * I(|z| > z_thresh), BB_width = (upper - lower)/mid, upper/lower = BB(close, n, k)
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes', 'index_price']`
- **参数范围**:
  - `n`: default=30, low=15, high=60 (int)
  - `k`: default=2.0, low=1.5, high=3.0 (float)
  - `α`: default=25, low=15, high=40 (int)
  - `β`: default=75, low=60, high=85 (int)
  - `λ_s`: default=1.5, low=1.0, high=2.5 (float)
  - `λ_e`: default=-0.3, low=-1.0, high=0.0 (float)
  - `z_thresh`: default=1.5, low=1.0, high=2.5 (float)
  - `ε`: default=0.0001, low=1e-05, high=0.001 (float)
- **适用状态**: `['vol_squeeze']`
- **失效条件**: `(1) 当前k线成交量 < 0.3 * MA(volume, 50)（流动性枯竭，价格信号不可靠）；(2) 1h级别ADX > 35（强趋势压制均值回归）；(3) 连续5根K线close单调递增/递减（趋势加速，regime判别失效）；(4) 交易所标记价格与指数价格偏差 > 0.1%（价格操纵风险）`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`EXHAUSTION_REGIME_COMPOSITE_v1`
- **公式/逻辑**: ato = (close - open) / (open + ε); dir_persist = ts_mean(sign(taker_delta) * ato, N); regime_amp = ts_std(close,20) / (ts_std(close,60) + ε); exhaustion_raw = -dir_persist * regime_amp; tf_adjusted = Σ(α_tf * ts_rank(exhaustion_raw_tf, R)) for tf ∈ {5m,15m,1h}; signal = tf_adjusted * 𝟙(|regime_amp - 1| > Γ)
- **数据依赖**: `['closes', 'opens', 'highs', 'lows', 'taker_delta', 'volumes']`
- **参数范围**:
  - `N_persist_5m`: default=6, low=3, high=12 (int)
  - `N_persist_15m`: default=4, low=2, high=8 (int)
  - `N_persist_1h`: default=3, low=2, high=6 (int)
  - `R_rank`: default=48, low=12, high=120 (int)
  - `α_5m`: default=0.25, low=0.1, high=0.4 (float)
  - `α_15m`: default=0.4, low=0.2, high=0.6 (float)
  - `α_1h`: default=0.35, low=0.15, high=0.5 (float)
  - `Γ`: default=0.15, low=0.05, high=0.4 (float)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand']`
- **失效条件**: `单边强趋势行情中dir_persist可持续维持在极值区间导致提前反转入场被趋势碾压；低流动性时段（UTC 22-02）K线open-close可能被单笔大单扭曲导致ato失真；硬分叉/政策事件驱动的基本面跳空不受微观结构耗尽信号约束。`
- **注册插件**: `内置/待注册`

### 2.56 均值反转 / 价量
#### 【FactorCard】`MR_VolShock_Reversal_v1`
- **公式/逻辑**: -zscore(close/ts_delay(close,1)-1,48) * ts_rank(volume/ts_mean(volume,48),96)
- **数据依赖**: `['closes', 'volumes']`
- **参数范围**:
  - `return_window`: default=48, low=12, high=96 (int)
  - `volume_window`: default=48, low=12, high=192 (int)
  - `rank_window`: default=96, low=24, high=288 (int)
- **适用状态**: `['vol_expand']`
- **失效条件**: `强趋势延续、结构性突破、资金费率极端、低流动性时段；成交量突增但价格未回补缺口时，反转逻辑失效。`
- **注册插件**: `内置/待注册`

### 2.57 均值反转 / 流动性
#### 【FactorCard】`LiquidityVacuumMeanReversion_v1`
- **公式/逻辑**: -ts_zscore(close / ts_mean(close, 96) - 1, 96) * ts_rank(spread_bps, 96) * (1 - ts_rank(volume, 96))
- **数据依赖**: `['closes', 'volumes', 'spread_bps']`
- **参数范围**:
  - `mean_window`: default=96, low=20, high=500 (int)
  - `z_window`: default=96, low=20, high=500 (int)
  - `spread_rank_window`: default=96, low=20, high=500 (int)
  - `volume_rank_window`: default=96, low=20, high=500 (int)
- **适用状态**: `['vol_squeeze', 'trend_up', 'trend_down']`
- **失效条件**: `强趋势单边行情中价格偏离均线后继续延伸；高成交量突破伴随价差扩大而非流动性真空；资金费率极端时拥挤交易可能延续。`
- **注册插件**: `内置/待注册`

### 2.58 均值反转 / 订单流微观结构
#### 【FactorCard】`C1710_AbsorptionBounceGuard_v1`
- **公式/逻辑**: ext = (close - ts_mean(close, 48)) / (ts_std(close, 48) + 1e-12); down = I(close < ts_mean(close, 96)); oversold = I(ext < -2.0); absorb = I(cvd_norm > 0); factor = down * oversold * absorb * (-ext)
- **数据依赖**: `['closes', 'volumes', 'taker_delta', 'cvd_norm']`
- **参数范围**:
  - `mean_window`: default=48, low=12, high=192 (int)
  - `trend_window`: default=96, low=48, high=192 (int)
  - `ext_threshold`: default=-2.0, low=-4.0, high=-1.0 (float)
  - `cvd_threshold`: default=0.0, low=-0.5, high=0.5 (float)
- **适用状态**: `['trend_down', 'vol_expand']`
- **失效条件**: `若 CVD 转正但价格继续新低，或 oversold 后无成交量配合，吸收失败；趋势加速下跌时均值反转因子失效。`
- **注册插件**: `内置/待注册`

### 2.59 均值反转 / 趋势衰竭
#### 【FactorCard】`BTC_c1400_TrendExhaustion_Reversion_v1`
- **公式/逻辑**: trend = tanh((EMA(close, ema_fast) - EMA(close, ema_slow)) / (ATR(close, atr_win) * sqrt(ema_slow) + eps)); stretch = (close - VWAP(close, volumes, vwap_win)) / (ATR(close, atr_win) + eps); factor = -stretch * (1 - min(1, abs(trend) / trend_cap))
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes', 'cvd_norm']`
- **参数范围**:
  - `ema_fast`: default=24, low=12, high=48 (int)
  - `ema_slow`: default=96, low=48, high=192 (int)
  - `atr_win`: default=14, low=7, high=28 (int)
  - `vwap_win`: default=96, low=48, high=288 (int)
  - `trend_cap`: default=1.5, low=0.8, high=2.5 (float)
- **适用状态**: `['trend_up', 'trend_down', 'vol_squeeze']`
- **失效条件**: `Strong vol_expand breakout with trend_cap exceeded and cvd_slope confirming direction; repeated new highs/lows with rising volume; funding not extreme; factor fails during liquidation cascades and macro trend regimes.`
- **注册插件**: `内置/待注册`

### 2.60 均值反转/波动率状态
#### 【FactorCard】`VolSqueezeMeanReversion_v1`
- **公式/逻辑**: gate_vol_squeeze * ( - zscore( close / (ts_mean(close, ma_n) + eps) - 1, z_n ) ) * (1 - tanh( abs(taker_delta) / (ts_mean(abs(taker_delta), flow_n) + eps) )), where gate_vol_squeeze = 1 if ts_std(returns, vol_n) < ts_quantile(ts_std(returns, vol_n), q_low) else 0
- **数据依赖**: `['closes', 'volumes', 'taker_delta', 'returns']`
- **参数范围**:
  - `ma_n`: default=20, low=5, high=60 (int)
  - `z_n`: default=60, low=20, high=240 (int)
  - `flow_n`: default=12, low=5, high=48 (int)
  - `vol_n`: default=20, low=10, high=60 (int)
  - `q_low`: default=0.3, low=0.1, high=0.5 (float)
- **适用状态**: `['vol_squeeze']`
- **失效条件**: `当波动压缩向上/向下突破、taker_delta 扩张且 CVD 趋势化、宏观或新闻事件注入方向性冲击，或资金费率与基差迫使清算时失效。`
- **注册插件**: `内置/待注册`

### 2.61 均值回归
#### 【FactorCard】`周末回补`
- **公式/逻辑**: 加密货币7x24交易且周末做市商缺席、流动性骤降，少量订单即可推动价格大幅偏离公允值；周一流动性回归后价格向公允价回补。策略在周五尾盘检测过度偏离，周末持有逆势头寸，周一流动性恢复后兑现回归收益。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `entry_hour_friday_utc`: default=14, low=10, high=20 (float)
  - `deviation_zscore`: default=1.5, low=0.5, high=3.0 (float)
  - `lookback_hours`: default=24, low=6, high=168 (float)
  - `max_hold_hours`: default=24, low=6, high=72 (float)
  - `stop_loss_atr`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `低流动性的周末薄市场`
- **失效条件**: `周末出现宏观事件（美联储官员讲话、监管突发、交易所/链上事故）或持续单边行情时，偏离由流动性噪声转为信息驱动，均值回归失效并产生逆势亏损。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`区间均值回归`
- **公式/逻辑**: 在价宽稳定信道内,RSI超买超卖与布林中轨反向作为开仓信号,回归至均线附价时平仓。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `bb_period`: default=20, low=10, high=50 (float)
  - `bb_std`: default=2.0, low=1.0, high=3.0 (float)
  - `rsi_period`: default=14, low=7, high=30 (float)
  - `rsi_overbought`: default=70, low=50, high=90 (float)
  - `rsi_oversold`: default=30, low=10, high=50 (float)
- **适用状态**: `可预测区间震荡市`
- **失效条件**: `强趋势贯穿通道(布林带被扩张至无穷,均值回归永不到位);陷入单边滞跌或滞涨通道。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`布林带均值回归防守`
- **公式/逻辑**: 在无趋势的箱体中，价格触下轨且RSI超卖时买入、回到中轨附近止盈，赚价格围绕均值摆动的修复钱，作为震荡市的防守型收益来源。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `bb_period`: default=20, low=10, high=50 (float)
  - `bb_std`: default=2.0, low=1.0, high=3.0 (float)
  - `rsi_period`: default=14, low=5, high=30 (float)
  - `rsi_oversold`: default=30, low=15, high=40 (float)
  - `exit_band_frac`: default=0.5, low=0.2, high=1.0 (float)
- **适用状态**: `区间震荡市（低趋势性、波动率平稳、支撑阻力有效）`
- **失效条件**: `单边下跌趋势中下轨持续下移形成'接飞刀'连环亏损；突发消息导致波动率骤增、带宽失效时超卖信号失去意义。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`布林带均值回归`
- **公式/逻辑**: 价格触及布林带下轨且RSI超卖时做多，回归中轨附近平仓，赚取震荡回归收益。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `bb_period`: default=20, low=10, high=50 (float)
  - `bb_std`: default=2, low=1, high=3 (float)
  - `rsi_period`: default=14, low=7, high=30 (float)
  - `rsi_oversold`: default=30, low=20, high=40 (float)
- **适用状态**: `区间震荡市（低波动、价格围绕均值往复）`
- **失效条件**: `强趋势市（单边下跌中逆势抄底，反弹幅度不足以覆盖下行，被套）`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`区间震荡回归`
- **公式/逻辑**: 价格触及布林带下轨且RSI超卖时做多，触及上轨且RSI超买时做空，赚取价格回归均值的收益。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `bb_period`: default=20, low=10, high=30 (float)
  - `bb_std`: default=2, low=1.5, high=2.5 (float)
  - `rsi_period`: default=14, low=6, high=20 (float)
  - `rsi_oversold`: default=30, low=20, high=40 (float)
  - `rsi_overbought`: default=70, low=60, high=80 (float)
- **适用状态**: `区间震荡市（布林带宽度稳定或收窄、价格在固定区间内反复波动、无明显单边趋势）`
- **失效条件**: `趋势突破市场中价格持续沿布林带单侧运行导致逆势持仓持续亏损；波动率骤降后突然扩张的变盘前夜`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`布林带区间防守`
- **公式/逻辑**: 价格触及布林带下轨且未创新低时做多、触及上轨时止盈，赚震荡市中价格向均线回归的钱，是趋势策略在震荡状态的镜像互补。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `bb_window`: default=20, low=10, high=50 (float)
  - `bb_k_entry`: default=2.0, low=1.5, high=3.0 (float)
  - `stop_z`: default=3.0, low=2.0, high=4.5 (float)
  - `max_hold_bars`: default=20, low=5, high=60 (float)
- **适用状态**: `区间震荡市（低波动横盘，价格围绕均值波动，ADX低于阈值）`
- **失效条件**: `震荡区间被单边趋势突破时逆势加仓越亏越多；流动性枯竭导致下轨失效直接击穿止损。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`带宽过滤布林均值回归`
- **公式/逻辑**: 先用布林带宽下限确认市场处于压缩的区间状态，再在价格触及下轨且RSI超卖时买入、回到中轨止盈，做震荡市的防守型摆动收益。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `bb_period_days`: default=20, low=10, high=50 (float)
  - `bb_entry_zscore`: default=2.0, low=1.0, high=3.0 (float)
  - `bb_exit_zscore`: default=0.0, low=-0.5, high=1.0 (float)
  - `bandwidth_floor`: default=0.06, low=0.02, high=0.15 (float)
  - `rsi_oversold`: default=30, low=10, high=45 (float)
  - `max_hold_days`: default=10, low=1, high=30 (float)
  - `stop_loss_pct`: default=0.05, low=0.02, high=0.15 (float)
- **适用状态**: `区间震荡市（低趋势性、带宽收窄、价格围绕均值往复）`
- **失效条件**: `震荡区间向下/向上突破进入强趋势时逆势接刀、越亏越买；带宽下限把正在酝酿的趋势起点误判为震荡；极端流动性事件中超卖可以持续远超持仓周期。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`时间衰减均值回归离场`
- **公式/逻辑**: 价格偏离均线z个ATR时反向入场，盈利目标与最大容忍亏损均以ATR为单位并随持仓天数指数衰减（k_t = k0·e^(-λt)），超过max_hold强制平仓，刻画『错价修复概率随时间衰减』的行为假设。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `ma_period`: default=20, low=10, high=60 (float)
  - `entry_z`: default=2.0, low=1.5, high=3.0 (float)
  - `target_k0`: default=2.0, low=1.0, high=3.0 (float)
  - `decay_lambda`: default=0.1, low=0.03, high=0.3 (float)
  - `max_hold`: default=8, low=3, high=20 (float)
- **适用状态**: `区间震荡市：无趋势、波动水平稳定、均值回复有效`
- **失效条件**: `趋势启动后价格沿轨道单侧持续偏离，衰减目标令盈利单过早离场而亏损单扛到max_hold，形成截断盈亏比恶化的典型失效。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`VWAPCostAdaptive_v1`
- **公式/逻辑**: (vwap_intra - close) / atr_dynamic * cost_penalty(cross_count, taker_ratio)
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes', 'taker_buy_vol', 'taker_sell_vol', 'vwap_intra']`
- **参数范围**:
  - `atr_period`: default=14, low=7, high=30 (int)
  - `cross_window`: default=12, low=6, high=24 (int)
  - `cost_alpha`: default=0.15, low=0.05, high=0.4 (float)
  - `taker_ratio_window`: default=12, low=6, high=24 (int)
- **适用状态**: `['vol_squeeze', 'vol_expand']`
- **失效条件**: `(1) 强单边趋势(trend_up/trend_down连续>12根15m K线未回穿VWAP)时均值回归逻辑失效；(2) 重大事件驱动（如CPI/ETF消息）后30min内VWAP的截面信息含量崩塌；(3) taker_ratio > 0.85的极端单边撮合环境下，VWAP被单边流动性扭曲`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`震荡箱体 RSI 极限超卖回归`
- **公式/逻辑**: 在无趋势震荡市（Range Regime）中，价格触及下轨且 RSI(14)<25 时左侧买入，反弹至中位 RSI>55 或固定止盈 2.5% 快速离场，专吃震荡市假突破后的均值回归，避免被单边趋势打脸
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `period`: default=14, low=5, high=25 (float)
  - `oversold`: default=25, low=15, high=35 (float)
  - `exit_level`: default=55, low=45, high=65 (float)
  - `tp`: default=0.025, low=0.015, high=0.05 (float)
- **适用状态**: `箱体震荡市 (Range)`
- **失效条件**: `大级别突破放量形成单边趋势`
- **注册插件**: `内置/待注册`

### 2.62 均值回归 (Mean Reversion)
#### 【FactorCard】`布林带回归网格`
- **公式/逻辑**: 价格偏离布林带上下轨视为超买超卖，做反向回归；带内平均，赚取价格围绕中枢往复的差价。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `bb_period`: default=20, low=10, high=50 (float)
  - `bb_std`: default=2.0, low=1.5, high=3.0 (float)
  - `entry_z`: default=2.0, low=1.5, high=3.0 (float)
  - `exit_z`: default=0.2, low=0.0, high=1.0 (float)
  - `atr_sl_mult`: default=2.0, low=1.0, high=3.5 (float)
- **适用状态**: `区间震荡市（价格在中枢上下反复波动、无明确方向）`
- **失效条件**: `强趋势市与突破市：价格贴着单边轨道持续运行，逆势进场被趋势碾压。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`超跌反弹抄底`
- **公式/逻辑**: 在区间震荡市中，当价格偏离均值超过统计阈值（RSI极端+布林带外）时反向入场，等待价格回归均值后平仓。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `rsi_period`: default=14, low=7, high=21 (float)
  - `rsi_oversold`: default=25, low=15, high=35 (float)
  - `rsi_overbought`: default=75, low=65, high=85 (float)
  - `bb_period`: default=20, low=14, high=30 (float)
  - `hold_bars_max`: default=8, low=3, high=15 (float)
- **适用状态**: `区间震荡市（布林带宽度稳定、价格在固定区间内运行、无单边趋势）`
- **失效条件**: `趋势突破市（价格沿单一方向突破区间后不回头，均值回归变成逆势接刀）、波动率骤降（信号触发后价格继续横盘无法回归）`
- **注册插件**: `内置/待注册`

### 2.63 均值回归 + 时段自适应
#### 【FactorCard】`VWAP日内回归区间策略`
- **公式/逻辑**: 日内价格偏离VWAP超过一定标准差时入场回归，但回归出场的距离根据当日波动率状态动态调整：低波动日收紧目标快速兑现，高波动日放宽目标等待充分回归。结合U型日内波动率特征在不同时段调整参数。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `entry_zscore`: default=1.5, low=1.0, high=2.5 (float)
  - `exit_zscore_low_vol`: default=0.3, low=0.1, high=0.5 (float)
  - `exit_zscore_high_vol`: default=0.7, low=0.4, high=1.0 (float)
  - `vol_regime_lookback`: default=20, low=10, high=40 (float)
  - `high_vol_percentile`: default=0.7, low=0.6, high=0.8 (float)
  - `session_start_hour`: default=10, low=9, high=11 (float)
  - `session_end_hour`: default=15, low=14, high=16 (float)
- **适用状态**: `区间震荡市，日内价格围绕VWAP上下波动但无明确趋势方向`
- **失效条件**: `单边趋势市中价格持续偏离VWAP不回归，策略被反复止损；VIX事件驱动日VWAP本身剧烈波动失去锚定意义`
- **注册插件**: `内置/待注册`

### 2.64 均值回归 + 流动性耗竭退出
#### 【FactorCard】`低波区间Delta耗竭反向退出`
- **公式/逻辑**: 在低波动率区间震荡市中做均值回归交易（价格触及布林带边界反向入场），当delta volume在边界区域出现单边耗竭信号（如做多时买单delta急剧萎缩转负）时立即平仓，防止区间市向趋势市的regime切换导致突破性亏损。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `bb_period`: default=20, low=15, high=30 (float)
  - `bb_std_mult`: default=2.0, low=1.5, high=2.5 (float)
  - `low_vol_percentile`: default=30, low=15, high=45 (float)
  - `delta_exhaustion_threshold`: default=0.1, low=0.05, high=0.25 (float)
  - `vol_expansion_exit_mult`: default=1.3, low=1.1, high=1.6 (float)
- **适用状态**: `低波动率区间震荡市，价格在固定通道内反复运行`
- **失效条件**: `（1）市场已处于趋势状态，无有效区间震荡信号，策略不产生交易；（2）delta volume在区间边界耗竭但价格并未突破（假耗竭），提前退出错失回归利润；（3）delta volume在加密资产中因交易所数据延迟或洗量失真，耗竭信号不可靠。`
- **注册插件**: `内置/待注册`

### 2.65 均值回归 / 波动率标度出场
#### 【FactorCard】`均值回归自适应边界`
- **公式/逻辑**: 在区间震荡市中于均值附近开仓，以自适应标准差通道的上下沿为止盈目标；止损根据当前波动率分位数动态调整——低波动期用窄止损快速认赔，高波动期放宽止损以容忍均值回归前的正常偏移。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback_period`: default=50, low=30, high=100 (float)
  - `band_std_mult`: default=2.0, low=1.5, high=3.0 (float)
  - `sl_atr_mult_low_vol`: default=1.0, low=0.5, high=1.5 (float)
  - `sl_atr_mult_high_vol`: default=2.5, low=1.5, high=3.5 (float)
  - `vol_percentile_split`: default=50, low=30, high=70 (float)
  - `target_entry_band_fraction`: default=0.7, low=0.5, high=0.9 (float)
- **适用状态**: `区间震荡市（价格在相对稳定区间内来回运动，无明显趋势方向，Hurst指数<0.5或接近0.5）`
- **失效条件**: `趋势性突破打破区间结构时，均值回归假设失效，持仓方向与新趋势相反导致大亏损。`
- **注册插件**: `内置/待注册`

### 2.66 均值回归(Mean Reversion)
#### 【FactorCard】`布林带区间反转`
- **公式/逻辑**: 用ATR归一化的波动带和Z-score衡量短期超买超卖，在‘无趋势的箱体震荡’中做价格向中轨回归的逆势交易，震荡越规范、回归收益越稳定。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `bb_period`: default=20, low=10, high=40 (float)
  - `bb_std`: default=2.0, low=1.5, high=3.0 (float)
  - `entry_z`: default=2.0, low=1.5, high=3.0 (float)
  - `exit_z`: default=0.0, low=-0.5, high=0.5 (float)
  - `adx_range_cap`: default=20, low=10, high=30 (float)
  - `atr_max_entry`: default=0.03, low=0.015, high=0.05 (float)
- **适用状态**: `区间震荡市(价格长期在某箱体内、ADX<20、波动率中等且稳定)`
- **失效条件**: `趋势启动(突破箱体单边走强)时逆势扛单被碾压；高波动断裂或消息面跳空时Z-score失真，回归假设不成立。`
- **注册插件**: `内置/待注册`

### 2.67 均值回归/区间交易
#### 【FactorCard】`波动挤压区间分位数回归`
- **公式/逻辑**: 用布林带宽处于历史低分位且ADX低迷识别波动挤压后的区间态，在区间边缘逆势入场，目标取向中线回归的比例位置，止损设于边界外k×ATR并随分位数收紧。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `bb_period`: default=20, low=10, high=40 (float)
  - `bw_quantile`: default=0.25, low=0.05, high=0.5 (float)
  - `adx_max`: default=20, low=12, high=30 (float)
  - `target_retrace_frac`: default=0.5, low=0.3, high=1.0 (float)
  - `stop_k_atr`: default=1.5, low=0.8, high=3.0 (float)
  - `max_hold_bars`: default=20, low=5, high=60 (float)
- **适用状态**: `低波动区间震荡市（带宽低分位+方向指标钝化）`
- **失效条件**: `挤压释放演变为单边趋势（band walk）时逆势头寸被连续打穿；区间边界因基本面事件整体位移导致统计边缘失效`
- **注册插件**: `内置/待注册`

### 2.68 均值回归/缺口回补
#### 【FactorCard】`隔夜跳空回补`
- **公式/逻辑**: 开盘跳空幅度超过历史常态(如ATR倍数)时，缺口多为流动性不足与情绪过度反应造成，日内向开盘价回补的概率高；回补后平仓或反手。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `gap_atr_mult`: default=1.5, low=0.5, high=3.0 (float)
  - `fill_atr_mult`: default=0.5, low=0.1, high=1.5 (float)
  - `max_holding_min`: default=240, low=30, high=390 (float)
  - `trend_filter_atr`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `区间震荡市、盘前流动性薄、无连续趋势的横盘环境`
- **失效条件**: `强趋势市或财报/宏观事件驱动的真突破，跳空后继续单边运行不回头，缺口成为趋势起点`
- **注册插件**: `内置/待注册`

### 2.69 均值回归与状态切换
#### 【FactorCard】`FundOIMom_004_v1`
- **公式/逻辑**: clip(ts_delta(funding_rate, 1) / ts_std(funding_rate, window_f), -cap, cap) * (1 - ts_rank(ts_delta(open_interest, 1) / (open_interest + eps), window_oi)) * ts_regression_residual(close, open_interest, reg_window)
- **数据依赖**: `['funding_rate', 'open_interest', 'closes']`
- **参数范围**:
  - `window_f`: default=48, low=12, high=96 (int)
  - `window_oi`: default=48, low=12, high=96 (int)
  - `reg_window`: default=72, low=24, high=144 (int)
  - `cap`: default=3.0, low=1.5, high=5.0 (float)
  - `eps`: default=1e-08, low=1e-10, high=1e-06 (float)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand', 'vol_squeeze']`
- **失效条件**: `结构性牛市中OI持续增加+价格持续上涨的长尾阶段，散度信号可能过早发出反转警报导致过早做空；交易所FIAX/funding操纵导致费率信号失真`
- **注册插件**: `内置/待注册`

### 2.70 复合入场 / 订单流微观结构
#### 【FactorCard】`CVD_Velocity_Exhaustion_Composite_v10`
- **公式/逻辑**: w1 * ts_zscore( ((cvd_norm - ts_min(cvd_norm, lb)) / (ts_max(cvd_norm, lb) - ts_min(cvd_norm, lb) + 1e-9)) - ((close - ts_min(close, lb)) / (ts_max(close, lb) - ts_min(close, lb) + 1e-9)), zlb ) + w2 * ts_zscore( -((close - ts_delay(close, vlb)) / (ts_std(close, vlb) + 1e-9)) * ts_rank(volume, vlb), zlb ) + w3 * ts_zscore( ts_mean(taker_delta, fast) - ts_mean(taker_delta, slow), zlb )
- **数据依赖**: `['closes', 'volumes', 'taker_delta', 'cvd_norm']`
- **参数范围**:
  - `lb`: default=30, low=10, high=120 (int)
  - `vlb`: default=12, low=5, high=60 (int)
  - `zlb`: default=30, low=10, high=120 (int)
  - `fast`: default=3, low=2, high=10 (int)
  - `slow`: default=12, low=5, high=40 (int)
  - `w1`: default=0.4, low=0.0, high=1.0 (float)
  - `w2`: default=0.3, low=0.0, high=1.0 (float)
  - `w3`: default=0.3, low=0.0, high=1.0 (float)
- **适用状态**: `['trend_down', 'vol_expand', 'vol_squeeze']`
- **失效条件**: `三组件中至少两个转负且价格跌破前低，或 CVD 与价格同步新低；此时复合信号失效，应按趋势延续处理。`
- **注册插件**: `内置/待注册`

### 2.71 复合门控 / 动量-反转交叉确认
#### 【FactorCard】`VEF_A041_Confluence_v1`
- **公式/逻辑**: vef_z = zscore(vef, 96); rev_z = zscore(-ts_rank(a41, n_rank), 96); agree = I(sign(vef_z) == sign(rev_z)); energy = I(ts_rank(abs(v_t), n_vel) >= q_hi) * I(ts_rank(-a_t*sign(v_t), n_acc) >= q_hi); score = sign(vef_z) * min(abs(vef_z), abs(rev_z)) * agree * energy
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes', 'taker_delta', 'atr14']`
- **参数范围**:
  - `n_vel`: default=20, low=8, high=60 (int)
  - `n_acc`: default=20, low=5, high=40 (int)
  - `n_rank`: default=20, low=10, high=60 (int)
  - `n_vwap`: default=48, low=12, high=288 (int)
  - `z_win`: default=96, low=48, high=480 (int)
  - `q_hi`: default=0.75, low=0.55, high=0.95 (float)
- **适用状态**: `['vol_expand', 'trend_up', 'trend_down']`
- **失效条件**: `(1) 两因子同向但共同源于同一根插针 bar（vef 与 a41 均由该 bar 的 high/low/close 决定），乘积/共现放大了噪声而非信息，需检查信号 bar 的影线占比；(2) 信号 bar 之后一根成交量若萎缩超过 60%，说明衰竭判断为假（无承接即为无反转），应视为失效；(3) 当 alpha101_041 的 VWAP 窗口刚发生滚动边界重置时，rev_z 存在跳变，agree 条件被虚假满足；(4) 相关性上两因子在 strong trend 中可能同时为常数值，agree 恒真，门控退化。`
- **注册插件**: `内置/待注册`

### 2.72 多周期共振
#### 【FactorCard】`双时间框架波动率共振`
- **公式/逻辑**: 在低周期(如4H)用ATR分位数确定入场精度，在高周期(如日线)用ATR分位数确定持仓容量：高周期高波动+低周期波动率刚从低位扩张时入场，双层ATR分位共同决定止盈止损宽度。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `htf_atr_period`: default=14, low=10, high=21 (float)
  - `ltf_atr_period`: default=14, low=7, high=21 (float)
  - `htf_quantile_lookback`: default=120, low=60, high=200 (float)
  - `ltf_quantile_lookback`: default=40, low=20, high=60 (float)
  - `htf_high_q`: default=0.6, low=0.4, high=0.8 (float)
  - `ltf_low_to_high_trigger`: default=0.5, low=0.3, high=0.7 (float)
  - `tp_mult`: default=3.0, low=1.5, high=5.0 (float)
  - `sl_mult`: default=1.5, low=0.8, high=2.5 (float)
  - `adx_filter`: default=20, low=15, high=30 (float)
- **适用状态**: `大周期趋势+小周期波动率聚类转换点(波动率从低聚类向高聚类跃迁，方向与大周期一致)`
- **失效条件**: `大周期趋势反转、小周期波动率聚类失效(如监管事件导致价格跳空)、两个时间框架的波动率信号矛盾`
- **注册插件**: `内置/待注册`

### 2.73 套利/持仓成本(Carry)
#### 【FactorCard】`资金费收割`
- **公式/逻辑**: 永续合约资金费率反映多空拥挤度。当资金费率进入极端高/低分位时，构建现货与永续的Delta中性组合收割资金费；7x24交易使持仓可自然跨过多个资金费结算时点，无隔夜/周末中断风险。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `funding_percentile`: default=0.95, low=0.8, high=0.99 (float)
  - `min_annual_rate`: default=0.1, low=0.05, high=0.5 (float)
  - `hold_hours`: default=8, low=1, high=48 (float)
  - `spread_limit`: default=0.005, low=0.001, high=0.02 (float)
  - `exit_funding_pct`: default=0.5, low=0.3, high=0.7 (float)
- **适用状态**: `单边行情末端的极端情绪期（杠杆拥挤）`
- **失效条件**: `行情剧烈反转导致基差骤变、现货与永续价差扩大吞噬资金费收益；插针与清算瀑布下组合出现瞬时Delta暴露；深度熊市资金费长期贴水时，高费方向判断逻辑失效。`
- **注册插件**: `内置/待注册`

### 2.74 市场状态自适应
#### 【FactorCard】`条件优势门（Conditional Edge Gate）`
- **公式/逻辑**: 不要追求单一参数在所有行情通用——同一策略在不同市场状态下期望差异巨大，全量回测会把条件优势平均洗掉。应为策略叠加一个可事前观测的「条件门」（condition gate）：只有当条件成立时才允许开仓。候选条件：波动率状态分位（挤压/爆发期）、趋势强度（效率比/ADX类）、时段（UTC亚盘/欧盘/美盘）。已实证：EMA 18/69+tp0.98%/sl1.5% 全量5年BTC/ETH均为负期望，但按状态切片后各时段净收益差异显著（BTC 15m：震荡切片+75% vs 趋势切片-36%，切分标签需谨慎选择）；说明策略有可挖掘的条件优势，但「什么条件有效」必须由样本外检验决定，不能拍脑袋。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `vol_lookback`: default=96, low=24, high=672 (float)
  - `vol_quantile`: default=0.3, low=0.05, high=0.9 (float)
  - `efficiency_lookback`: default=48, low=12, high=288 (float)
  - `efficiency_min`: default=0.2, low=0.05, high=0.8 (float)
- **适用状态**: `趋势与震荡交替的非平稳市场（重点：15m/5m 高频期）`
- **失效条件**: `条件门本身的优势无法通过 OOS 与置换检验（条件内 vs 条件外分层不显著）；条件变量使用了未来数据或事后统计（如按已发生行情切片回填）；条件只在单一标的上成立而无法跨标的泛化。`
- **注册插件**: `内置/待注册`

### 2.75 市场结构
#### 【FactorCard】`结构突破`
- **公式/逻辑**: 识别有效摆动高/低点确立市场结构，价格以收盘价突破该结构位后顺势入场；止损置于结构位外侧，止盈按结构测量幅度或风险回报比设定。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `swing_lookback`: default=20, low=5, high=60 (float)
  - `trend_filter_ma`: default=200, low=50, high=500 (float)
  - `atr_stop_mult`: default=1.5, low=0.5, high=3.0 (float)
  - `rr_mult`: default=2.0, low=1.0, high=4.0 (float)
  - `confirm_bars`: default=1, low=1, high=3 (float)
- **适用状态**: `加密货币合约（多空双向）`
- **失效条件**: `无明显失效条件`
- **注册插件**: `内置/待注册`

### 2.76 布林带均值回归
#### 【FactorCard】`布林带极值回归`
- **公式/逻辑**: 价格跌破布林带下轨(%B<0)且带宽未出现扩张开口,视为暂时性超卖而非趋势启动,做多回归至中轨;以中轨为目标,带宽开始扩张则视为状态转换并离场。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `bb_period`: default=20, low=10, high=60 (float)
  - `bb_std`: default=2.0, low=1.5, high=3.0 (float)
  - `pctb_entry`: default=0.0, low=-1.0, high=0.3 (float)
  - `exit_pctb`: default=0.5, low=0.3, high=1.0 (float)
  - `max_hold_bars`: default=10, low=2, high=30 (float)
- **适用状态**: `宽幅震荡市、波动率稳定且无明显方向的市场`
- **失效条件**: `波动率扩张的趋势突破市中,带宽开口放大、价格沿下轨运行,极值会延续(超卖后更超卖)而非回归;波动率尖峰环境失效。`
- **注册插件**: `内置/待注册`

### 2.77 微观流动性
#### 【FactorCard】`流动性定价套利`
- **公式/逻辑**: 在高成交量价区域形成后,将支撑阻力关映射到近期交易清单中,当价格回触历史大宗交易价位附近并反转时进场。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `volume_lookback_days`: default=5, low=1, high=20 (float)
  - `price_level_tolerance_pct`: default=0.005, low=0.001, high=0.02 (float)
  - `min_trade_volume_threshold`: default=100, low=10, high=1000 (float)
  - `intraday_max_hold_minutes`: default=240, low=30, high=390 (float)
- **适用状态**: `具一致性日内流动性分布的正常交易市`
- **失效条件**: `做市商撤退或大户洗盘(流动性突然枯竭);黑天鹅消息扰动价位结构(历史支阻失效非均值回归)。`
- **注册插件**: `内置/待注册`

### 2.78 微观结构+等高/等低+CVD衰竭
#### 【FactorCard】`等位扫荡衰竭`
- **公式/逻辑**: 价格扫荡等高点或等低点（锁仓止盈/止损聚集区）后，CVD显示主动方力量急剧衰竭（CVD斜率放缓或反转），在价格无法维持扫荡方向时做反向入场。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `equal_level_tolerance`: default=0.3, low=0.1, high=0.8 (float)
  - `min_equal_touches`: default=2, low=2, high=4 (float)
  - `cvd_slope_lookback`: default=5, low=3, high=15 (float)
  - `cvd_slope_drop_pct`: default=40, low=20, high=70 (float)
  - `entry_candle_confirm`: default=1, low=1, high=3 (float)
  - `profit_target_rr`: default=2.0, low=1.0, high=4.0 (float)
  - `session_filter`: default=asian, low=all, high=us (float)
- **适用状态**: `盘整/吸筹末期，市场在关键等位附近反复测试，流动性池即将耗尽`
- **失效条件**: `突破市中等位被扫荡后演变为趋势延续，CVD持续朝突破方向加速`
- **注册插件**: `内置/待注册`

### 2.79 微观结构-事件驱动
#### 【FactorCard】`挂单防御博弈`
- **公式/逻辑**: 某价位被动挂单被大单击穿后，同一方向迅速出现新的大额被动挂单（防御性补充），表明有机构在该价位防守，跟随防守方向做多/空。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `replenish_time_sec`: default=5, low=1, high=15 (float)
  - `replenish_size_ratio`: default=0.8, low=0.3, high=1.5 (float)
  - `level_touch_count`: default=2, low=1, high=5 (float)
  - `entry_offset_ticks`: default=2, low=1, high=5 (float)
  - `stop_atr_mult`: default=0.8, low=0.3, high=2.0 (float)
- **适用状态**: `震荡市或宽幅波动中的关键支撑/阻力位，有大资金在此价位附近做市或建仓`
- **失效条件**: `趋势破位行情中被动挂单被击穿后不再补充（防御方放弃），此时跟随防御做多/空等于逆势接刀；另在纯算法做市环境中挂单频繁撤补但无真实方向性，信号退化为噪音`
- **注册插件**: `内置/待注册`

### 2.80 微观结构-动量
#### 【FactorCard】`深度偏移漂移追踪`
- **公式/逻辑**: 订单簿双向被动挂单的深度比（bid depth / ask depth）发生持续性漂移，表明一侧被动流动性正在被定向撤除或补充，追踪漂移方向做动量交易。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `depth_imbalance_threshold`: default=1.8, low=1.3, high=3.0 (float)
  - `drift_persistence_sec`: default=120, low=30, high=300 (float)
  - `depth_snapshot_interval_sec`: default=5, low=1, high=15 (float)
  - `entry_size_usd`: default=1000, low=200, high=10000 (float)
  - `hold_max_sec`: default=300, low=60, high=600 (float)
- **适用状态**: `趋势酝酿期或状态转换期（从震荡转趋势），市场参与者正在单侧重新布防`
- **失效条件**: `高频做市商在两侧同时调整挂单导致深度比频繁跳变但无真实方向意图；另在消息面前后深度比剧烈波动后快速回归中性，漂移为虚假信号`
- **注册插件**: `内置/待注册`

### 2.81 微观结构-反转
#### 【FactorCard】`消耗者力竭反转`
- **公式/逻辑**: 主动吃单方（市价单发起者）持续消耗被动挂单，但自身单笔量和频率开始递减（力竭），说明推动者后续乏力，反向开仓。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `aggressor_decay_window`: default=60, low=20, high=180 (float)
  - `decay_slope_threshold`: default=-0.15, low=-0.4, high=-0.05 (float)
  - `min_events_in_window`: default=5, low=3, high=15 (float)
  - `entry_price_dist_ticks`: default=3, low=1, high=10 (float)
  - `hold_max_sec`: default=30, low=10, high=120 (float)
- **适用状态**: `趋势末期或脉冲行情尾段，市场已出现单边被动流动性消耗但消耗方动能衰减`
- **失效条件**: `强趋势中消耗方短暂减速后立即恢复（高频做市商算法重置挂单后再次被扫），此时力竭判断为假信号；另在低流动性小币种上单量波动本身极大，信噪比差`
- **注册插件**: `内置/待注册`

### 2.82 微观结构-均值回归
#### 【FactorCard】`流动性抽空均值回归`
- **公式/逻辑**: 当某价位被动挂单被市价单快速扫光（深度瞬间归零），若随后无跟风买/卖盘，价格倾向于向原挂单集中区域回弹，做反向均值回归。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `depth_drop_pct`: default=70, low=50, high=90 (float)
  - `lookback_sec`: default=30, low=10, high=120 (float)
  - `revert_hold_sec`: default=15, low=5, high=60 (float)
  - `volume_spike_ratio`: default=3.0, low=1.5, high=6.0 (float)
  - `min_book_depth_usd`: default=50000, low=10000, high=200000 (float)
- **适用状态**: `区间震荡市，波动率中低，订单簿双向有深度但单侧被突发大单击穿`
- **失效条件**: `强单边趋势市中被动流动性被持续定向消耗属于趋势延续信号，此时反向做均值回归会被持续止损；另在极端波动期（如闪崩）所有价位深度同时抽空，信号无区分度`
- **注册插件**: `内置/待注册`

### 2.83 微观结构-趋势突破
#### 【FactorCard】`流动性真空突破跟踪`
- **公式/逻辑**: 当单侧被动流动性被持续消耗后迅速撤单重组（订单簿出现深度真空带），价格在真空中加速穿越，顺势跟踪做突破方向交易。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `vacuum_depth_usd`: default=20000, low=5000, high=100000 (float)
  - `vacuum_range_ticks`: default=5, low=2, high=15 (float)
  - `entry_delay_sec`: default=2, low=0, high=10 (float)
  - `take_profit_atr_mult`: default=2.0, low=1.0, high=4.0 (float)
  - `stop_loss_atr_mult`: default=1.0, low=0.5, high=2.0 (float)
- **适用状态**: `趋势启动初期或盘整后突破，一侧被动流动性被定向清除且未补充，形成单侧真空`
- **失效条件**: `双向流动性同时充裕时真空不存在，信号不触发；震荡市中真空后价格来回穿越导致假突破频繁止损`
- **注册插件**: `内置/待注册`

### 2.84 微观结构衰减
#### 【FactorCard】`日内波动集中度衰减退出`
- **公式/逻辑**: 强势趋势市中，成交量和价格波动集中在特定时段（如开盘首小时）；当日内波动在各时段趋于均匀化（集中度下降），说明驱动行情的边际力量已消散，趋势将进入整理，应提前出场。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `price_lookback`: default=20, low=10, high=40 (float)
  - `vol_mult`: default=1.5, low=1.2, high=2.5 (float)
  - `intraday_focus_window`: default=60, low=30, high=120 (float)
  - `concentration_ma_window`: default=3, low=1, high=5 (float)
  - `concentration_drop`: default=0.25, low=0.1, high=0.4 (float)
  - `max_hold_days`: default=10, low=3, high=20 (float)
- **适用状态**: `动量加速市——行情由集中性买/卖盘推动，时段内波动率呈现明显聚集特征`
- **失效条件**: `慢牛渐进市——波动本就均匀分布在全天，集中度指标始终偏低，无法区分趋势与震荡；事件驱动单日行情——集中度极高但次日反转，信号滞后`
- **注册插件**: `内置/待注册`

### 2.85 成本后动量质量
#### 【FactorCard】`CostAware_TrendUp_MomentumQuality_v1`
- **公式/逻辑**: ret1 = close / ts_delay(close,1) - 1; atr_pct = atr(14)/(close+1e-9); edge = ts_mean(ret1,12) - (fee_bps + slippage_bps)/10000; trend_up = ema(close,12) > ema(close,48); liq = (volume > ts_mean(volume,20)) & (atr_pct < ts_quantile(atr_pct,50,0.8)); factor = (edge / (atr_pct+1e-6)) * trend_up * liq
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes']`
- **参数范围**:
  - `mom_window`: default=12, low=3, high=60 (int)
  - `ema_fast`: default=12, low=5, high=30 (int)
  - `ema_slow`: default=48, low=20, high=120 (int)
  - `atr_window`: default=14, low=7, high=30 (int)
  - `fee_bps`: default=2.0, low=0.0, high=20.0 (float)
  - `slippage_bps`: default=2.0, low=0.0, high=20.0 (float)
  - `vol_quantile`: default=0.8, low=0.5, high=0.95 (float)
- **适用状态**: `['trend_up']`
- **失效条件**: `成本后边际转负、滑点因流动性下降而放大、ATR 进入极端扩张导致动量反复、趋势门控转弱、成交量低于均值导致冲击成本上升。`
- **注册插件**: `内置/待注册`

### 2.86 截面动量/轮动
#### 【FactorCard】`截面动量轮动`
- **公式/逻辑**: 定期按过去N日收益率给一篮子标的排序，只持有排名前K的强者并辅以绝对动量现金开关（全体收益为负时空仓），牛市中强者恒强的资金集中效应是收益来源。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `momentum_lookback_days`: default=60, low=20, high=250 (float)
  - `hold_top_k`: default=3, low=1, high=10 (float)
  - `rebalance_interval_days`: default=20, low=5, high=60 (float)
  - `abs_mom_cash_threshold`: default=0.0, low=-0.2, high=0.1 (float)
- **适用状态**: `结构性牛市/板块分化市（存在清晰且持续的领涨主线）`
- **失效条件**: `风格快速高低切换期追入的'旧强者'集体补跌；系统性熊市普跌时即使有绝对动量过滤也会在阈值边缘反复进出造成损耗。`
- **注册插件**: `内置/待注册`

### 2.87 截面动量/风格轮动
#### 【FactorCard】`横截面动量轮动`
- **公式/逻辑**: 定期按过去N日收益率对标的排序，持有排名靠前的Top-N等权组合，押注强弱分化的结构性行情延续而非单一标的方向。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback_days`: default=120, low=20, high=250 (float)
  - `skip_recent_days`: default=1, low=0, high=10 (float)
  - `top_n`: default=5, low=1, high=15 (float)
  - `rebalance_days`: default=20, low=5, high=60 (float)
- **适用状态**: `结构分化市（板块/币种间动量延续性强，资金集中流向强势资产）`
- **失效条件**: `动量崩溃期（市场急速反转、强弱快速互换）；普涨普跌的同质化行情中截面信息量为零，只剩beta。`
- **注册插件**: `内置/待注册`

### 2.88 持仓量动量背离
#### 【FactorCard】`OI_MOM_DIVERGE_001_v1`
- **公式/逻辑**: factor = ts_corr(change(open_interest, k) / ts_mean(open_interest, k), change(close, k) / close, lookback_n) * -1
- **数据依赖**: `['open_interest', 'close', 'funding_rate']`
- **参数范围**:
  - `k`: default=6, low=3, high=12 (int)
  - `lookback_n`: default=30, low=12, high=60 (int)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand']`
- **失效条件**: `当市场处于纯波动率收缩的窄幅震荡阶段（Bollinger带宽低于历史20分位），OI变动主要由合约到期交割驱动而非方向性建仓，此时背离信号失去信息量。此外在重大宏观事件前2小时内，OI变动可能由对冲需求主导而非方向性押注，因子失效。`
- **注册插件**: `内置/待注册`

### 2.89 指标算法/动量
#### 【FactorCard】`CCI 顺势指标算法（统计偏离）`
- **公式/逻辑**: 纯 Python 实现要点：典型价 TP = (H+L+C)/3；CCI_t = (TP_t - SMA_n(TP)) / (0.015 * MAD)，MAD = 平均绝对偏差 Σ|TP_i - SMA_n(TP)|/n。分母 0.015 使 CCI 在多数行情中落于 ±100 内，偏离 ±100 即统计显著。用法：CCI 上穿 +100 = 强多头启动（顺势做多，持有至回落 +100 离场）；下穿 -100 = 空头启动；+100 上方回踩不破 = 趋势延续加仓位。与 RSI 的差别：RSI 度量内部强度、CCI 度量统计偏离，两者共振可过滤单指标噪声。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `cci_period`: default=20, low=5, high=60 (float)
  - `threshold`: default=100, low=50, high=200 (float)
  - `exit_level`: default=0, low=-100, high=100 (float)
- **适用状态**: `趋势启动与延续段最有效（±100 突破信号）；震荡市 CCI 在 ±100 内往返，突破信号即假信号`
- **失效条件**: `横盘区间 CCI 反复穿越 ±100 产生连续假突破；极端行情 MAD 快速膨胀使 CCI 钝化失去区分度；0.015 常数在波动率结构不同的品种上可微调，不可无脑套用`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`MACD 指标算法（EMA 差离 + 信号线）`
- **公式/逻辑**: 纯 Python 实现要点：EMA 递推式 ema_t = ema_prev + alpha*(price - ema_prev)，alpha = 2/(n+1)，种子取前 n 根 SMA 避免冷启动漂移（对齐 Wilder RMA 种子规范）。MACD = EMA12 - EMA26；信号线 = MACD 的 EMA9；柱状图 = MACD - 信号线。用法：柱状图由负转正且金叉零轴上方 = 多头动能确认；柱状图收缩但价格创新高 = 动量背离预警；配合 D-001 敏捷日内（5m/15m）捕捉柱状图扩张段。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `fast_ema`: default=12, low=5, high=30 (float)
  - `slow_ema`: default=26, low=15, high=60 (float)
  - `signal_ema`: default=9, low=5, high=20 (float)
  - `hist_confirm`: default=2, low=1, high=5 (float)
- **适用状态**: `单边趋势市（Bull/Bear）中柱状图扩张信号最有效；震荡市柱状图频繁归零引发抖动`
- **失效条件**: `窄幅震荡市（Range）MACD 在零轴附近反复交叉产生噪声；强单边末段柱状图收缩可能仅表示动量衰减而非反转，需结合 ADX 过滤趋势强度`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`Williams %R 动量算法`
- **公式/逻辑**: 纯 Python 实现要点：%R_t = (HH_n - C_t) / (HH_n - LL_n) * -100，其中 HH_n/LL_n 为过去 n 根最高最高价/最低最低价，取值范围 [-100, 0]。与随机指标 %K 互为镜像（%K = 100 + %R），实现可复用同一 HH/LL 窗口。用法：%R > -20 超买、%R < -80 超卖；动量反转策略用 %R 首次脱离超卖区（由 -80 上穿）做多、脱离超买区做空，比在超卖区直接抄底更稳（等反转确认）；%R 与价格背离过滤假反转。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `wr_period`: default=14, low=5, high=30 (float)
  - `oversold`: default=-80, low=-90, high=-60 (float)
  - `overbought`: default=-20, low=-40, high=-10 (float)
  - `confirm_bars`: default=1, low=1, high=5 (float)
- **适用状态**: `区间震荡市与极端超买超卖区最有效；趋势市钝化（强单边 %R 长期贴 -100/0）`
- **失效条件**: `强趋势中 %R 持续钝化导致逆势抄底连续止损，必须叠加 ADX/趋势斜率过滤；n 过小噪声大、过大滞后；加密 7x24 高波动时段 %R 频繁触及极端区，需成交量/动量二次确认`
- **注册插件**: `内置/待注册`

### 2.90 指标算法/均值回归
#### 【FactorCard】`随机指标 Stochastic Oscillator 算法（%K/%D）`
- **公式/逻辑**: 纯 Python 实现要点：%K_t = (C_t - LL_n)/(HH_n - LL_n) * 100，其中 LL_n/HH_n 为过去 n 根最低最低价/最高最高价；%D = %K 的 3 周期 SMA（或平滑随机 SMA3(%K)）。超卖区（%K<20）配合价格与指标底背离可博弈反弹，超买区（>80）配合顶背离警惕回落；D-001 均值反转家族（rsi_reversion 生态位）可用 %K 与 RSI 双指标共振降低误触发。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `k_period`: default=14, low=5, high=30 (float)
  - `d_period`: default=3, low=1, high=10 (float)
  - `oversold`: default=20, low=5, high=35 (float)
  - `overbought`: default=80, low=65, high=95 (float)
- **适用状态**: `区间震荡市（Range）与超卖/超买极端区最有效；趋势市钝化（强单边下 %K 长期贴 0/100 不回归）`
- **失效条件**: `强趋势市中超卖后继续超卖（与 RSI 同样的钝化问题），必须用 ADX 或趋势斜率过滤；参数敏感，n 过小信号噪声大、n 过大信号滞后`
- **注册插件**: `内置/待注册`

### 2.91 指标算法/基础
#### 【FactorCard】`EMA/WMA 基础递推算法（种子规范）`
- **公式/逻辑**: 纯 Python 实现要点（全系统指标地基，必须与 backtest_lib.py 现有实现同构）：EMA 递推 ema_t = ema_{t-1} + alpha*(price_t - ema_{t-1})，alpha = 2/(n+1)，种子 = 前 n 根 SMA（而非首根价格），杜绝冷启动漂移——这正是 DEF-PARITY-004 修复后的规范（RSI 曾因种子取单点增益产生 11.2 点偏差）。WMA 线性加权：wma_t = Σ(i*x_i)/Σi（近期权重最大）。所有衍生指标（MACD/HMA/随机指标信号线）必须复用同一套种子规范，保证 Python 回测与 TradingView Pine 输出一致（对齐 DEF-PARITY 系列）。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `ema_period`: default=20, low=3, high=200 (float)
  - `seed_sma`: default=1, low=0, high=1 (float)
- **适用状态**: `全状态通用地基；EMA 权重集中近期（快速响应），WMA 线性衰减（平滑过渡），SMA 等权（抗噪）`
- **失效条件**: `无失效场景，但需注意：EMA 在 n 极小时对噪声过度响应；任何基于均线的交叉信号在窄幅震荡市都会频繁抖动，必须配合带宽/ATR 过滤器`
- **注册插件**: `内置/待注册`

### 2.92 指标算法/波动率
#### 【FactorCard】`ATR 真实波幅算法（Wilder 平滑）`
- **公式/逻辑**: 纯 Python 实现要点：TR_t = max(H_t - L_t, |H_t - C_{t-1}|, |L_t - C_{t-1}|)；ATR 采用 Wilder 递推 atr_t = (atr_{t-1}*(n-1) + TR_t)/n，种子用前 n 根 TR 的 SMA（与 RSI RMA 同构，避免冷启动漂移）。用途：自适应止损（窄止损 = 1.5~2 ATR，截断亏损保留大赔率，契合 D-001）、突破确认幅度（价格穿越带宽超 1 ATR 才算有效突破，防假突破）、Keltner 通道带宽、波动率挤压（ATR 分位极低预示扩张）。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `atr_period`: default=14, low=7, high=30 (float)
  - `stop_atr_mult`: default=2.0, low=1.0, high=4.0 (float)
  - `breakout_atr_mult`: default=1.0, low=0.5, high=3.0 (float)
  - `squeeze_percentile`: default=0.1, low=0.02, high=0.3 (float)
- **适用状态**: `所有市场状态；低波动挤压末期 ATR 分位数是爆发前兆，高波动期 ATR 直接放大止损距离`
- **失效条件**: `剧烈单边市 ATR 快速膨胀导致止损距离过大、单笔亏损超限；ATR 是滞后波动率度量，挤压后的首次扩张方向由其他因子决定，ATR 本身无方向信息`
- **注册插件**: `内置/待注册`

### 2.93 指标算法/趋势跟随
#### 【FactorCard】`HMA 赫尔移动平均算法（低滞后）`
- **公式/逻辑**: 纯 Python 实现要点：WMA 为线性加权均（权重 = 周期内位置），HMA_n = WMA( 2*WMA(n/2) - WMA(n), sqrt(n) )。即先求快慢 WMA 的差值翻倍，再对结果做 sqrt(n) 周期 WMA，使均线滞后大幅低于 SMA/EMA 且保持平滑。用法：HMA 斜率方向 + 快慢 HMA 交叉作为敏捷趋势信号（D-001 敏捷均线跟随生态位）；HMA 相比 EMA 提前 2~4 根 Bar 转折，适合 5m/15m 高频翻仓场景——但高频即高换手，必须按 2x 换手费口径核算。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `hma_fast`: default=9, low=3, high=30 (float)
  - `hma_slow`: default=21, low=10, high=60 (float)
  - `slope_bars`: default=3, low=1, high=10 (float)
- **适用状态**: `趋势市斜率信号清晰；震荡市 HMA 转折频繁但幅度小，交叉信号噪声与 SMA 相当`
- **失效条件**: `窄幅震荡频繁交叉产生连续止损；WMA 计算需线性权重累积，超大窗口下数值精度注意用累加器避免浮点误差；HMA 是趋势滤波而非反转信号，背离用法不成立`
- **注册插件**: `内置/待注册`

### 2.94 指标算法/趋势过滤
#### 【FactorCard】`ADX/DMI 趋势强度算法`
- **公式/逻辑**: 纯 Python 实现要点：+DM = H_t-H_{t-1}（当且仅当大于 L_{t-1}-L_t 且为正，否则 0）；-DM = L_{t-1}-L_t（同理）；TR 同 ATR。对 +DM/-DM/TR 做 Wilder RMA 平滑得到 +DI = 100*RMA(+DM)/RMA(TR)，-DI 同理；DX = 100*|+DI - (-DI)| / (+DI + (-DI))；ADX = Wilder RMA(DX)。用法：ADX > 20~25 = 存在有效趋势（趋势策略可开仓，震荡策略禁用）；ADX 上升 = 趋势增强；+DI 上穿 -DI = 多头主导。作为 Regime 过滤器与 D-004 分段度量联动：ADX 低位区间直接判定为 Range 防守态。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `adx_period`: default=14, low=7, high=30 (float)
  - `trend_threshold`: default=22, low=15, high=35 (float)
  - `regime_check`: default=1, low=0, high=1 (float)
- **适用状态**: `所有状态均可用作过滤：趋势市 ADX 高企、震荡市 ADX 低位盘桓；ADX 本身不指示方向，只给强度`
- **失效条件**: `ADX 是滞后指标，转折点信号延迟明显；剧烈行情中 TR 与 DM 同时放大导致 DX 失真；ADX 高位钝化（>50）后趋势随时可能衰竭，不能作为追高理由`
- **注册插件**: `内置/待注册`

### 2.95 指标算法/趋势通道
#### 【FactorCard】`Keltner 通道算法（EMA + ATR）`
- **公式/逻辑**: 纯 Python 实现要点：中轨 = EMA_n(close)；上/下轨 = 中轨 ± k * ATR_m。与布林带（标准差）互补：布林带反映波动分布（震荡市回归有效），Keltner 用 ATR 反映真实波幅（趋势市顺带沿更稳）。用法：通道挤压（带宽进入历史低分位）后突破 = 波动率扩张启动；趋势市沿上/下轨顺势持有，回落中轨自适应离场（呼应 D-004 震荡市防守与中轨平空）；带宽分位可作为市场状态 Regime 判别输入。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `kc_ema`: default=20, low=10, high=60 (float)
  - `kc_atr`: default=14, low=7, high=30 (float)
  - `kc_mult`: default=2.0, low=1.0, high=3.5 (float)
  - `squeeze_pct`: default=0.1, low=0.02, high=0.3 (float)
- **适用状态**: `趋势市（Bull/Bear）中价格沿轨道运行；挤压-扩张转换期信号最强`
- **失效条件**: `无方向震荡市假突破频繁（突破上轨即回落）；通道带宽本身是滞后度量，挤压后扩张方向需成交量或动量因子确认`
- **注册插件**: `内置/待注册`

### 2.96 指标算法/量价
#### 【FactorCard】`OBV 能量潮算法（量价背离）`
- **公式/逻辑**: 纯 Python 实现要点：OBV_0 = 0；OBV_t = OBV_{t-1} + (C_t > C_{t-1} ? V_t : (C_t < C_{t-1} ? -V_t : 0))。即上涨日累积成交量、下跌日递减，形成量能单行流。用法：OBV 与价格背离 = 动能预警——价格创新高而 OBV 未创新高（顶背离）= 买盘衰竭，做多止盈/反转警惕；价格新低而 OBV 不新低（底背离）= 卖盘枯竭。配合动量脉冲（D-001 放量动量脉冲生态位）：突破日 OBV 同步刷新高点 = 放量有效突破；OBV 平走而价格破位 = 无量假突破，防 D-004 假突破。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `obv_window`: default=100, low=20, high=500 (float)
  - `divergence_bars`: default=10, low=3, high=40 (float)
  - `obv_slope`: default=0.001, low=0.0001, high=0.01 (float)
- **适用状态**: `趋势末端背离信号最有效（衰竭预警）；突破时刻量能确认有效`
- **失效条件**: `OBV 是累计量且无归一化，长周期后数值巨大，需按周期切片使用（如滚动 1000 根）；7x24 市场不同时段量能结构差异大，跨时段比较失真；低流动性山寨币量能噪声大`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`VWAP 成交量加权均价算法`
- **公式/逻辑**: 纯 Python 实现要点：以每日 0 点（UTC）为周期起点，累计 VWAP_t = Σ(C_i*V_i) / ΣV_i（当日累积成交额/成交量）。加密永续 7x24 市场需定义固定重算边界（建议 UTC 0 点或交易所结算时刻，与资金费率结算对齐）。用法：VWAP 是日内机构成本基准线——价格显著偏离 VWAP（>2 ATR 距离）后向均值收敛的概率高，可做偏离回归；价格在 VWAP 上方运行 = 多头主导，回落 VWAP 不破 = 顺势入场点；配合时段过滤（亚洲/欧美盘活跃段）效果更稳。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `vwap_reset_hour`: default=0, low=0, high=23 (float)
  - `dev_atr_mult`: default=2.0, low=1.0, high=4.0 (float)
  - `regression_window`: default=48, low=12, high=200 (float)
- **适用状态**: `日内波动均衡的震荡段回归最有效；趋势段 VWAP 跟随上行/下行，偏离后惯性延续而非回归`
- **失效条件**: `强单边趋势中价格沿 VWAP 延伸偏离不回归（顺势死拿 VWAP 回归 = 逆势接刀）；7x24 市场中跨日重算边界处理不当会产生跳变伪信号；低流动性时段 VWAP 波动噪声大`
- **注册插件**: `内置/待注册`

### 2.97 支撑阻力
#### 【FactorCard】`突破回踩`
- **公式/逻辑**: 价格以收盘价突破关键水平位后，等待回踩该位且未重新收回区间内时顺势入场；止损置于区间内侧，目标为测量波幅的下一结构位。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `level_lookback`: default=60, low=20, high=200 (float)
  - `retest_max_bars`: default=5, low=1, high=20 (float)
  - `reclaim_atr`: default=0.5, low=0.2, high=2.0 (float)
  - `atr_stop_mult`: default=1.0, low=0.5, high=2.5 (float)
  - `rr_mult`: default=2.5, low=1.0, high=5.0 (float)
- **适用状态**: `加密货币合约（多空双向）`
- **失效条件**: `无明显失效条件`
- **注册插件**: `内置/待注册`

### 2.98 日内/隔夜周期套利
#### 【FactorCard】`隔夜强势日内反转`
- **公式/逻辑**: 加密货币存在隔夜与日内收益的结构性分化：隔夜涨幅过大的币种，开盘后动量耗尽、日内倾向于均值回归；反之隔夜大跌币种日内易修复。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `overnight_return_z`: default=1.5, low=0.5, high=3.0 (float)
  - `intraday_hold_min`: default=60, low=5, high=360 (float)
  - `mean_revert_z`: default=0.3, low=0.0, high=1.0 (float)
  - `stop_atr_mult`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `高波动震荡市、日内流动性充裕而隔夜定价不足的市场`
- **失效条件**: `连续强趋势市或财报/重大消息持续驱动，隔夜强势延续为日内继续拉升；或极端行情下日内跌幅不可控`
- **注册插件**: `内置/待注册`

### 2.99 日内时段+流动性扫荡+CVD归零
#### 【FactorCard】`盘中流动性重置`
- **公式/逻辑**: 日内价格扫荡隔夜高/低或亚盘高/低后，CVD从极端值回归至零轴附近，表明主动卖压耗尽，均值回归入场做反向。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `session_lookback`: default=prev_session, low=prev_session, high=prev_2_sessions (float)
  - `sweep_min_wick_pct`: default=50, low=30, high=70 (float)
  - `cvd_neutral_band`: default=0.02, low=0.005, high=0.05 (float)
  - `regime_atr_mult`: default=0.8, low=0.5, high=1.2 (float)
  - `entry_window_minutes`: default=30, low=10, high=90 (float)
  - `target_midpoint`: default=True, low=False, high=True (float)
- **适用状态**: `日内震荡市，无重大催化剂，波动率处于正常水平，时段间存在流动性转移`
- **失效条件**: `趋势日或重大数据发布日，CVD归零后继续单向加速，扫荡演变为趋势起点`
- **注册插件**: `内置/待注册`

### 2.100 时效性出场/动量确认
#### 【FactorCard】`动量时限证明止损`
- **公式/逻辑**: 入场后若T根内浮动盈利未达到g×ATR即判定动量证伪离场；允许的时间窗T按ATR分位数伸缩——高波动给更多耐心、低波动要求更快证明，把时间维度纳入波动率自适应出场。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `gain_confirm_atr`: default=1.0, low=0.3, high=2.5 (float)
  - `t_base_bars`: default=4, low=2, high=10 (float)
  - `t_scaled_bars`: default=16, low=8, high=32 (float)
  - `rank_window`: default=100, low=40, high=250 (float)
  - `cooldown_bars`: default=5, low=0, high=20 (float)
- **适用状态**: `动量启动初期有效性高的市场阶段（信息扩散快、热点轮动或事件驱动后延续段）`
- **失效条件**: `缓慢爬升型趋势因短期未达标被误杀；深跌后二次启动的V型行情会在确认窗内过早离场踏空主段`
- **注册插件**: `内置/待注册`

### 2.101 横截面动量轮动
#### 【FactorCard】`绝对动量资产轮动`
- **公式/逻辑**: 按过去数月风险调整涨幅对资产池排序并持有前N名，叠加绝对动量闸门：若最强资产的动量为负则整体转入现金，牛市吃主线、熊前先下车。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `mom_lookback_days`: default=126, low=63, high=252 (float)
  - `skip_recent_days`: default=5, low=0, high=21 (float)
  - `top_n`: default=3, low=1, high=10 (float)
  - `abs_mom_gate`: default=0.0, low=-0.05, high=0.05 (float)
  - `rebalance_days`: default=21, low=5, high=63 (float)
- **适用状态**: `宽基牛市或板块显著分化且有持续领涨主线的市况（动量延续性强）`
- **失效条件**: `高波动震荡市与风格急速切换期的动量崩溃，排名换手剧烈两头挨打；熊市反弹诱多时绝对动量阈值失灵导致满仓接跌；资产池过小时分散失效。`
- **注册插件**: `内置/待注册`

### 2.102 波动状态切换风控
#### 【FactorCard】`快慢ATR状态切换止损`
- **公式/逻辑**: 用ATR_fast/ATR_slow比值划分高/低波动子状态：比值越过阈值并带迟滞带宽时切换到紧止损模式，回落则恢复宽松模式，让出场节奏跟随波动的聚集结构而非固定倍数。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `atr_fast`: default=5, low=3, high=10 (float)
  - `atr_slow`: default=50, low=20, high=100 (float)
  - `regime_ratio`: default=1.4, low=1.1, high=2.0 (float)
  - `hysteresis`: default=0.15, low=0.05, high=0.4 (float)
  - `tight_mult`: default=1.5, low=1.0, high=2.5 (float)
  - `loose_mult`: default=3.5, low=2.5, high=5.0 (float)
- **适用状态**: `波动聚集市：GARCH式高/低波动交替出现，趋势段与震荡段均可`
- **失效条件**: `波动近似同方差、或快慢线缠绕使比值在阈值附近高频抖动时，产生大量假切换与双向摩擦损耗。`
- **注册插件**: `内置/待注册`

### 2.103 波动率动力学/挤压突破
#### 【FactorCard】`高波山寨双轨波动率挤压定向爆发`
- **公式/逻辑**: Formula[高波山寨双轨波动率挤压定向爆发]: 针对高 Beta 山寨合约（1000PEPE/DOGE/SOL 等）波动率聚集与极端脉冲特征：结合布林带（基于标准差）与
- **数据依赖**: `['open', 'high', 'low', 'close']`
- **参数范围**:
  - `bb_length`: default=20, low=10, high=40 (float)
  - `bb_mult`: default=2.0, low=1.5, high=3.0 (float)
  - `kc_length`: default=20, low=10, high=40 (float)
  - `kc_mult`: default=1.5, low=1.0, high=2.5 (float)
  - `squeeze_min_bars`: default=5, low=2, high=15 (float)
  - `momentum_threshold`: default=0.02, low=0.005, high=0.08 (float)
- **适用状态**: `高 Beta 山寨币在经历长时间低波动横盘、缩量沉寂后的波动率临界释放期`
- **失效条件**: `假突破磨损（突破后成交量无法放大，价格在 2 根 Bar 内重回通道内部且带宽重新收缩）；无流动性的死币或做市商恶意双向插针`
- **注册插件**: `trading/agent/signals_custom/squeeze_breakout_trigger_v1.py`

### 2.104 波动率扩张+扫荡+CVD方向性确认
#### 【FactorCard】`脉冲扫荡方向确认`
- **公式/逻辑**: 低波动压缩后出现单根放量扫荡K线突破近期区间，CVD在扫荡后3~5根K线内持续朝突破方向发散，确认方向性突破有效，顺势入场。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `compression_atr_pctile`: default=20, low=10, high=30 (float)
  - `compression_bars`: default=20, low=10, high=40 (float)
  - `breakout_volume_mult`: default=2.5, low=1.5, high=5.0 (float)
  - `cvd_persistence_bars`: default=3, low=2, high=6 (float)
  - `cvd_momentum_threshold`: default=0.05, low=0.01, high=0.15 (float)
  - `stop_at_opposite_level`: default=True, low=False, high=True (float)
  - `max_entry_delay_bars`: default=5, low=1, high=10 (float)
- **适用状态**: `低波动压缩末期向高波动扩张过渡，市场积蓄能量待释放，扫荡打开方向`
- **失效条件**: `假突破型扫荡，CVD在入场后快速反转回中性区域，典型震荡市的区间假突破`
- **注册插件**: `内置/待注册`

### 2.105 波动率择时突破 / 挤压突破
#### 【FactorCard】`波动率压缩爆发跟踪`
- **公式/逻辑**: 监测波动率挤压（布林带宽度或ATR处于历史低位），在压缩末端配合价格突破入场，赌市场重新扩张出趋势性行情；命中后顺势持有。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `squeeze_lookback_days`: default=20, low=10, high=60 (float)
  - `bb_width_lookback_days`: default=20, low=10, high=100 (float)
  - `squeeze_percentile_thr`: default=0.1, low=0.05, high=0.3 (float)
  - `breakout_atr_mult`: default=1.5, low=1.0, high=3.0 (float)
  - `vol_expand_min_ratio`: default=1.2, low=1.05, high=2.0 (float)
  - `trend_filter_days`: default=50, low=20, high=100 (float)
- **适用状态**: `高波动启动前期（波动率由低位快速扩张、伴随方向突破，典型为盘整后的放量突破段）`
- **失效条件**: `波动率持续压缩且不突破（低波动长期钝化）时反复止损；或假突破频发、扩张后迅速回到震荡的状态下产生连串无效交易。`
- **注册插件**: `内置/待注册`

### 2.106 波动率状态
#### 【FactorCard】`VRC_001_BBW_Squeeze_Breakout_v1`
- **公式/逻辑**: mw = ts_mean(close, bb_period); sw = ts_std(close, bb_period); bw = 4 * sw / mw; squeeze = (bw < ts_quantile(bw, bw_lookback, bw_pct)); recent_squeeze = ts_max(squeeze, squeeze_win); breakout_up = (close > mw + bb_mult * sw); breakout_dn = (close < mw - bb_mult * sw); vol_surge = (volume > vol_mult * ts_mean(volume, vol_ma)); direction = sign(close - mw); factor = direction * recent_squeeze * (breakout_up | breakout_dn) * vol_surge
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes']`
- **参数范围**:
  - `bb_period`: default=20, low=15, high=30 (int)
  - `bb_mult`: default=2.0, low=1.5, high=2.5 (float)
  - `bw_lookback`: default=120, low=60, high=240 (int)
  - `bw_pct`: default=0.2, low=0.1, high=0.3 (float)
  - `squeeze_win`: default=10, low=5, high=20 (int)
  - `vol_mult`: default=1.5, low=1.2, high=2.0 (float)
  - `vol_ma`: default=20, low=10, high=30 (int)
- **适用状态**: `['vol_squeeze', 'vol_expand']`
- **失效条件**: `1) squeeze持续超过30根K线后的'衰竭型squeeze'（价格在均值附近反复穿越但无定向突破，此时BW已无法进一步压缩）；2) UTC 20:00-00:00 低流动性时段的假突破（成交量虽相对放大但绝对量不足）；3) 宏观事件驱动的瞬时波动率跳升（如FOMC/CPI公告前2小时内出现的伪squeeze信号）；4) 价格在squeeze后快速回撤超过突破幅度的50%（即假突破后的均值回归）`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`VRC_002_KC_BB_Squeeze_Momentum_v1`
- **公式/逻辑**: kc_mid = ts_ema(close, kc_period); atr14 = ts_atr(14); kc_u = kc_mid + kc_mult * atr14; kc_l = kc_mid - kc_mult * atr14; bb_u = kc_mid + bb_mult * ts_std(close, kc_period); bb_l = kc_mid - bb_mult * ts_std(close, kc_period); squeeze_on = (bb_l > kc_l) AND (bb_u < kc_u); release = squeeze_on.shift(1) AND NOT(squeeze_on); mom_raw = close - close.shift(mom_period); mom_osc = mom_raw / (atr14 + 1e-10); cumulative = ts_sum(mom_osc * release.cumsum(), accumulation_window); factor = ts_zscore(cumulative, zscore_lookback)
- **数据依赖**: `['closes', 'highs', 'lows']`
- **参数范围**:
  - `kc_period`: default=20, low=15, high=30 (int)
  - `kc_mult`: default=1.5, low=1.0, high=2.0 (float)
  - `bb_mult`: default=2.0, low=1.5, high=2.5 (float)
  - `mom_period`: default=12, low=6, high=20 (int)
  - `accumulation_window`: default=12, low=6, high=24 (int)
  - `zscore_lookback`: default=60, low=30, high=120 (int)
- **适用状态**: `['vol_squeeze', 'vol_expand']`
- **失效条件**: `1) squeeze_on持续超过50根K线后的'僵尸squeeze'（价格在极窄区间内横盘，BB和KC均退化，信号丧失统计显著性）；2) 释放方向动量振荡器绝对值 < 0.5*ATR（弱释放，缺乏方向性力量）；3) 反向squeeze释放（前一根为squeeze_off，当前重新进入squeeze = 假释放）；4) 1h级别与5m/15m级别squeeze方向矛盾时（多周期共振缺失）`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`VRC_003_Parkinson_ContractionRatio_v1`
- **公式/逻辑**: park_vol = sqrt((1/(4*ln2)) * ts_mean(ln(highs/lows)^2, park_period)); ratio_short = ts_mean(park_vol, short_win); ratio_long = ts_mean(park_vol, long_win); contraction = ratio_short / (ratio_long + 1e-10); contraction_rank = ts_rank(contraction, rank_lookback); expansion_trigger = (contraction_rank < low_thresh) AND (contraction_rank.shift(1) < contraction_rank); close_pos = (close - ts_min(lows, pos_period)) / (ts_max(highs, pos_period) - ts_min(lows, pos_period) + 1e-10); direction = sign(close_pos - 0.5); factor = direction * (1 - contraction_rank) * expansion_trigger
- **数据依赖**: `['closes', 'highs', 'lows']`
- **参数范围**:
  - `park_period`: default=20, low=10, high=40 (int)
  - `short_win`: default=8, low=4, high=15 (int)
  - `long_win`: default=60, low=30, high=120 (int)
  - `rank_lookback`: default=120, low=60, high=240 (int)
  - `low_thresh`: default=0.25, low=0.1, high=0.4 (float)
  - `pos_period`: default=30, low=15, high=60 (int)
- **适用状态**: `['vol_squeeze', 'vol_expand', 'trend_up', 'trend_down']`
- **失效条件**: `1) 波动率收缩比触及低位后未反弹而持续走低（contraction_rank连续3根新低 = '波动率坍缩'，常见于极端横盘后的方向选择前夕，此时方向信号不可靠）；2) contraction > 0.95（波动率未经历有效收缩，short ≈ long，信号无区分度）；3) close_pos在0.4~0.6区间内震荡（方向模糊区，close_pos未提供明确方向偏好）；4) 日内首次出现的信号（需等待至少park_period根K线的warm-up）`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`VRC_004_FractalEfficiency_Regime_v1`
- **公式/逻辑**: path_sum = ts_sum(abs(close - close.shift(1)), fractal_period); net_dist = abs(close - close.shift(fractal_period)); fer = net_dist / (path_sum + 1e-10); park_vol = sqrt((1/(4*ln2)) * ts_mean(ln(highs/lows)^2, fractal_period)); vol_rank = ts_rank(park_vol, rank_lookback); regime_ranging = (fer < fer_thresh) AND (vol_rank < vol_thresh); regime_break = (fer > fer_break) AND (vol_rank > vol_expand_thresh); regime_transition = regime_ranging.shift(1) AND regime_break; direction = sign(ts_sum(close - close.shift(1), mom_len)); factor = direction * regime_transition * vol_rank
- **数据依赖**: `['closes', 'highs', 'lows']`
- **参数范围**:
  - `fractal_period`: default=20, low=10, high=40 (int)
  - `fer_thresh`: default=0.4, low=0.3, high=0.5 (float)
  - `fer_break`: default=0.6, low=0.5, high=0.75 (float)
  - `vol_thresh`: default=0.3, low=0.15, high=0.45 (float)
  - `vol_expand_thresh`: default=0.6, low=0.45, high=0.8 (float)
  - `rank_lookback`: default=120, low=60, high=240 (int)
  - `mom_len`: default=5, low=3, high=10 (int)
- **适用状态**: `['vol_squeeze', 'vol_expand']`
- **失效条件**: `1) FER在0.45-0.55区间内反复穿越阈值（'混沌态'，分形维度不明确，状态分类器失效）；2) regime_transition触发后第3根K线FER回落至fer_thresh以下（'假突破回归'）；3) park_vol持续处于极高分位(vol_rank > 0.9)超过20根K线（波动率过载状态，所有squeeze/breakout信号的先决条件不满足）；4) close位于最近N根K线的绝对极值附近（close_pos > 0.95或 < 0.05，价格已充分反映突破信息）`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`Funding_OI_RegimeSwitch_v1`
- **公式/逻辑**: ifelse(ts_rank(ts_var(funding_rate, lookback), 60) > regime_threshold, sign(ts_corr(delta(close, 1), oi_delta, lookback)) * ts_rank(ts_abs(funding_rate - ts_mean(funding_rate, lookback_long)), lookback), 0)
- **数据依赖**: `['funding_rate', 'open_interest', 'close', 'volume', 'oi_delta']`
- **参数范围**:
  - `lookback`: default=48, low=24, high=96 (int)
  - `lookback_long`: default=192, low=96, high=384 (int)
  - `regime_threshold`: default=0.7, low=0.5, high=0.9 (float)
  - `activation_threshold`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `['vol_expand']`
- **失效条件**: `波动率regime阈值在结构性牛市/熊市切换时需要重新校准；永续合约与现货基差收敛期（套利交易主导）导致费率波动率虚高但无方向性含义；交易所临时调高资金费率上限的异常事件窗口。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`FR_ZSCORE_OI_003`
- **公式/逻辑**: sign(FR_8h) × |FR_zscore|^α × (1 - exp(-β × |ΔOI_pct|))
- **数据依赖**: `['funding_rate_8h', 'open_interest']`
- **参数范围**:
  - `zscore_lookback`: default=72, low=24, high=216 (int)
  - `alpha`: default=1.5, low=1.0, high=3.0 (float)
  - `beta`: default=10.0, low=2.0, high=50.0 (float)
  - `epsilon`: default=0.0001, low=1e-05, high=0.001 (float)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand']`
- **失效条件**: `1) 资金费率在零值附近长期震荡，Z-score的std趋近0导致数值不稳定；2) OI数据在部分时段更新频率低（如周末），ΔOI_pct不可靠；3) 极端行情中费率插针（如瞬时到±0.3%后回归）产生虚假Z-score尖峰；4) 多标的比较时BTC自身费率波动较小，可能低于因子激活阈值。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`FRD_OI_Divergence_v1`
- **公式/逻辑**: zscore(ts_delta(open_interest, 6) - ts_delta(close, 6) / (ts_std(close, 48) + 1e-9), 48) * sign(ts_delta(funding_rate, 1))
- **数据依赖**: `['open_interest', 'close', 'funding_rate']`
- **参数范围**:
  - `oi_delta_window`: default=6, low=3, high=12 (int)
  - `zscore_window`: default=48, low=24, high=96 (int)
  - `vol_ref_window`: default=48, low=24, high=96 (int)
- **适用状态**: `['vol_expand', 'vol_squeeze']`
- **失效条件**: `OI剧烈波动（如交割日前后）导致信号失真；资金费率长期为零或接近零时信号无意义；极端行情下OI变化由强制平仓驱动而非主动建仓。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`WhaleInflowMomentum_v1`
- **公式/逻辑**: ts_rank(ts_sum(exchange_netflow_large, 8), 48) * (1 - ts_corr(highs, lows, 20) / ts_corr(highs, lows, 200))
- **数据依赖**: `['highs', 'lows', 'exchange_netflow_large']`
- **参数范围**:
  - `short_window`: default=8, low=4, high=16 (int)
  - `rank_window`: default=48, low=24, high=96 (int)
  - `corr_short`: default=20, low=10, high=40 (int)
  - `corr_long`: default=200, low=100, high=400 (int)
- **适用状态**: `['vol_squeeze', 'vol_expand']`
- **失效条件**: `高波动率期间相关性差异信号不稳定；交易所托管地址变动导致净流入数据跳跃性变化。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`microstructure_regime_shift_v1`
- **公式/逻辑**: if(ts_std(taker_delta, 10) > 2 * ts_std(taker_delta, 50), ts_rank(taker_delta, 5) * ts_kurtosis(highs - lows, 20), 0)
- **数据依赖**: `['highs', 'lows', 'taker_delta']`
- **参数范围**:
  - `vol_short`: default=10, low=5, high=15 (int)
  - `vol_long`: default=50, low=30, high=80 (int)
  - `kurtosis_window`: default=20, low=10, high=30 (int)
  - `threshold`: default=2.0, low=1.5, high=3.0 (float)
- **适用状态**: `['vol_expand']`
- **失效条件**: `taker_delta波动率回落至长期均值1.5倍以下`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`Vol_Squeeze_Breakout_Factor_v1`
- **公式/逻辑**: (close - ts_mean(close, 20)) / (ts_std(close, 20) + 1e-6) * (ts_std(close, 20) / ts_mean(close, 20) < 0.015)
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes']`
- **参数范围**:
  - `window`: default=20, low=10, high=50 (float)
- **适用状态**: `vol_squeeze`
- **失效条件**: `持续高波动拉锯`
- **注册插件**: `trading/agent/signals_custom/squeeze_breakout_trigger_v1.py`

#### 【FactorCard】`VolSqRev_RangePos_v1`
- **公式/逻辑**: tr = max(high - low, abs(high - ts_delay(close, 1)), abs(low - ts_delay(close, 1))); upper = ts_max(high, lookback); lower = ts_min(low, lookback); range_pos = (close - lower) / (upper - lower + 1e-8); atr_ratio = ts_mean(tr, lookback) / (ts_mean(tr, ref_lookback) + 1e-8); squeeze = max(0, 1 - atr_ratio / threshold); factor = -(range_pos - 0.5) * squeeze
- **数据依赖**: `['highs', 'lows', 'closes']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=200 (int)
  - `ref_lookback`: default=80, low=20, high=500 (int)
  - `threshold`: default=1.1, low=0.8, high=2.0 (float)
- **适用状态**: `['vol_squeeze']`
- **失效条件**: `突破型行情中，价格以连续大实体K线沿同一方向远离区间中枢，range_pos持续停在极端位置，ATR扩大后squeeze归零；若将因子用于趋势跟随会失效。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`InvMicroRev_WickReclaim_v1`
- **公式/逻辑**: -(high - close) / (high - low + 1e-9) * ts_rank(volume,10) * (1 - ts_corr(taker_delta, close, 10))
- **数据依赖**: `['close', 'high', 'low', 'volume', 'taker_delta']`
- **参数范围**:
  - `wick_threshold`: default=0.3, low=0.15, high=0.6 (float)
  - `vol_rank_window`: default=10, low=5, high=20 (int)
- **适用状态**: `['vol_expand', 'trend_up']`
- **失效条件**: `长上影线伴随巨量且taker_delta强正相关时，为真实顶部信号而非反转机会；低流动性标的中volume rank失真`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`VolSqueeze_Breakout_5m_v1`
- **公式/逻辑**: bbw = ts_std(close, bb_len) / ts_mean(close, bb_len); squeeze = 1 if bbw < ts_quantile(bbw, squeeze_q, lookback) else 0; breakout = max(close - ts_delay(ts_max(high, bb_len), 1), 0) / close; signal = breakout * squeeze * (1 + ts_zscore(volume, vol_z_len)) * max(sign(taker_delta), 0) * TrendUpGate_MTF_v2
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes', 'taker_delta']`
- **参数范围**:
  - `bb_len`: default=48, low=24, high=192 (int)
  - `squeeze_q`: default=0.2, low=0.05, high=0.4 (float)
  - `lookback`: default=288, low=96, high=864 (int)
  - `vol_z_len`: default=96, low=48, high=288 (int)
- **适用状态**: `['trend_up', 'vol_squeeze', 'vol_expand']`
- **失效条件**: `假突破后快速收回、taker_delta转负、趋势门控关闭、流动性不足导致滑点吞噬、宏观事件引发反向波动扩张。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`VolSqueeze_Breakout_v1`
- **公式/逻辑**: ((close - ts_mean(close, 20)) / (ts_std(close, 20) + 1e-9)) * (ts_std(close, 10) / (ts_std(close, 50) + 1e-9))
- **数据依赖**: `['closes']`
- **参数范围**:
  - `z_window`: default=20, low=10, high=100 (int)
  - `vol_fast`: default=10, low=5, high=30 (int)
  - `vol_slow`: default=50, low=20, high=200 (int)
- **适用状态**: `['vol_expand', 'trend_up', 'trend_down']`
- **失效条件**: `假突破：波动率放大但收盘未有效突破前高/前低，随后价格回归均值；低流动性插针或宏观事件导致波动率急升后快速反转。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`C1710_SqueezeBreakdownRisk_v1`
- **公式/逻辑**: ret = close / ts_delay(close, 1) - 1; vol = ts_std(ret, 24); squeeze = I(vol < ts_quantile(vol, 96, 0.3)); down = I(close < ts_mean(close, 96)); flow = I(cvd_norm < 0); factor = squeeze * down * flow * (-zscore(ret, 48))
- **数据依赖**: `['closes', 'volumes', 'taker_delta', 'cvd_norm']`
- **参数范围**:
  - `vol_window`: default=24, low=12, high=96 (int)
  - `base_window`: default=96, low=48, high=288 (int)
  - `quantile`: default=0.3, low=0.1, high=0.5 (float)
  - `trend_window`: default=96, low=48, high=192 (int)
  - `ret_z_window`: default=48, low=12, high=192 (int)
- **适用状态**: `['trend_down', 'vol_squeeze']`
- **失效条件**: `若压缩后向上突破、CVD 转正或成交量放大但价格不跌，说明空头陷阱；极端低流动性时 ts_quantile 不稳定。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`sqz_cvd_slope_div_v1`
- **公式/逻辑**: squeeze_flag × ts_slope(cvd_norm, n_slope) × (1 - ts_rank(ts_atr(close, atr_period), 20))
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes', 'taker_delta', 'cvd_norm']`
- **参数范围**:
  - `bb_period`: default=20, low=14, high=30 (int)
  - `sqz_width_pct`: default=0.2, low=0.1, high=0.35 (float)
  - `atr_period`: default=14, low=7, high=21 (int)
  - `n_slope`: default=20, low=10, high=40 (int)
  - `rank_window`: default=100, low=50, high=200 (int)
- **适用状态**: `['vol_squeeze', 'vol_expand']`
- **失效条件**: `1) CVD数据源不连续或缺失tick级taker数据时（部分CEX的WebSocket断流），cvd_norm计算失真；2) ATR计算周期与squeeze检测周期错配导致假squeeze状态（如ATR快于BB_width响应）；3) BTC出现持续单边阴跌/阴涨（无成交量支撑的漂移行情），CVD斜率持续但价格不follow，信号产生虚假方向。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`SqueezeBreak_Funding_v2`
- **公式/逻辑**: zscore(close - ts_min(close, squeeze_len)) * (1 + abs(funding_z)) * ts_rank(cvd_norm, squeeze_len)
- **数据依赖**: `['closes', 'highs', 'lows', 'funding_rate', 'cvd_norm']`
- **参数范围**:
  - `squeeze_len`: default=20, low=10, high=30 (int)
  - `squeeze_band_mult`: default=0.5, low=0.3, high=1.0 (float)
  - `funding_z_window`: default=30, low=15, high=50 (int)
  - `breakout_confirm_bars`: default=2, low=1, high=4 (int)
- **适用状态**: `['vol_squeeze', 'vol_expand']`
- **失效条件**: `震荡市（vol_sustain低且无明确方向）中因子产生大量假突破信号；当funding_rate连续5周期以上处于极端值但价格未响应时，说明市场已进入结构性脱钩状态，因子失效。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`VolFunding_Divergence_v1`
- **公式/逻辑**: sign(taker_delta) * ts_rank(close, vol_lookback) * funding_regime_signal
- **数据依赖**: `['closes', 'taker_delta', 'funding_rate', 'realized_vol_1h']`
- **参数范围**:
  - `vol_lookback`: default=20, low=10, high=40 (int)
  - `funding_threshold`: default=0.0001, low=5e-05, high=0.0003 (float)
  - `vol_expand_ratio`: default=1.5, low=1.2, high=2.5 (float)
- **适用状态**: `['vol_expand']`
- **失效条件**: `当funding_rate处于中性区间（-0.005%~0.005%）时因子信号衰减；在持续高波动状态下（vol_sustain > 3周期）因子失效，因市场已充分定价波动。趋势反转初期（trend_down首2根K线）产生误信号。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`VLRC_001_vol_liq_cascade_momentum`
- **公式/逻辑**: sign(taker_delta) * ts_zscore(atr(close,14)/atr(close,14),20) * ts_rank(abs(taker_delta),20)
- **数据依赖**: `['closes', 'highs', 'lows', 'taker_delta']`
- **参数范围**:
  - `atr_lookback`: default=14, low=7, high=30 (int)
  - `zscore_window`: default=20, low=10, high=40 (int)
  - `liq_rank_window`: default=20, low=10, high=50 (int)
- **适用状态**: `['vol_expand', 'trend_up', 'trend_down']`
- **失效条件**: `vol_squeeze阶段信号反转——低波动环境下清算聚类冲击被做市商流动性吸收，级联不成立；横盘区间内taker_delta噪声放大导致假信号`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`VLRC_004_liquidation_vol_regime_switch`
- **公式/逻辑**: (ts_max(taker_delta,20) - ts_min(taker_delta,20)) * sign(ts_rank(close,5) - ts_rank(close,20)) * ts_std(returns,20) / ts_std(returns,100)
- **数据依赖**: `['closes', 'highs', 'lows', 'taker_delta']`
- **参数范围**:
  - `liq_range_window`: default=20, low=10, high=40 (int)
  - `trend_fast_rank`: default=5, low=3, high=10 (int)
  - `trend_slow_rank`: default=20, low=10, high=50 (int)
  - `vol_short`: default=20, low=10, high=30 (int)
  - `vol_long`: default=100, low=50, high=200 (int)
- **适用状态**: `['vol_expand', 'trend_up', 'trend_down']`
- **失效条件**: `均值回归行情中(多空双向清算振幅扩大但无方向)，trend确认失效；长期波动率与短期波动率趋同(比值≈1)时regime切换信号消失；极端低波动期间清算振幅可能是单笔大单噪声而非聚类`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`OI_MOM_REGIME_V3`
- **公式/逻辑**: ts_delta(open_interest, k_oi) / ts_delay(open_interest, k_oi) * ts_rank(close / ts_delay(close, 1) - 1, w) / (ts_std(close / ts_delay(close, 1) - 1, w) + eps)
- **数据依赖**: `['open_interest', 'close']`
- **参数范围**:
  - `k_oi`: default=12, low=3, high=36 (int)
  - `w`: default=24, low=6, high=48 (int)
  - `eps`: default=1e-08, low=1e-10, high=1e-06 (float)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand']`
- **失效条件**: `低波动率挤压期(vol_squeeze)中OI变化率极小导致数值不稳定；事件驱动跳空后因子无前瞻信号；若OI数据存在延迟或缺失导致z-score偏移`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`Keltner_VolSqueeze_V1`
- **公式/逻辑**: (close-ts_max(high,20))/(1.5*ts_avg(true_range,20))
- **数据依赖**: `['highs', 'lows', 'closes']`
- **参数范围**:
  - `kc_mult`: default=1.5, low=0.5, high=3.0 (float)
  - `dc_window`: default=20, low=10, high=50 (int)
- **适用状态**: `vol_squeeze`
- **失效条件**: `收缩后未放量突破或被逆转为震盒时失效`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`vol_skew_atr_funding_regime_v1`
- **公式/逻辑**: state = sign(vol_skew) * sign(atr_slope) * sign(funding_rate)  where  vol_skew = skewness(volume_profile[bins=50], window=24)  atr_slope = ts_linreg_slope(atr(14), window=12)  atr(14) = ts_mean(true_range, 14)  true_range = max(high-low, abs(high-ts_delay(close,1)), abs(low-ts_delay(close,1)))
- **数据依赖**: `['opens', 'closes', 'highs', 'lows', 'volumes', 'funding_rate']`
- **参数范围**:
  - `atr_period`: default=14, low=7, high=21 (int)
  - `atr_slope_window`: default=12, low=6, high=24 (int)
  - `volume_bins`: default=50, low=20, high=100 (int)
  - `skew_window`: default=24, low=12, high=48 (int)
- **适用状态**: `['vol_expand', 'vol_squeeze', 'trend_up', 'trend_down']`
- **失效条件**: `(1)当三者符号不一致(如+*-或-*+)时状态模糊，应标记为regime_unknown并跳过该bar。(2)资金费率在极端行情中可能因交易所插针而失真，需对abs(funding_rate)<0.0001的区间做中性化处理。(3)5分钟级别ATR斜率噪声极大，建议至少15分钟以上使用。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`FundOIMom_002_v1`
- **公式/逻辑**: ts_rank(ts_delta(open_interest, k) / ts_std(open_interest, window), window2) * tanh(funding_rate * funding_scale) * ts_delta(volatility, k2) / (ts_std(volatility, window) + eps)
- **数据依赖**: `['funding_rate', 'open_interest', 'closes', 'highs', 'lows']`
- **参数范围**:
  - `k`: default=4, low=1, high=12 (int)
  - `k2`: default=4, low=1, high=12 (int)
  - `window`: default=48, low=12, high=96 (int)
  - `window2`: default=48, low=12, high=96 (int)
  - `funding_scale`: default=15000, low=5000, high=50000 (int)
  - `eps`: default=1e-08, low=1e-10, high=1e-06 (float)
- **适用状态**: `['vol_expand', 'trend_up', 'trend_down']`
- **失效条件**: `波动率压缩(vol_squeeze)环境下信号被压制失效；极端费率水平(>0.1%年化)下tanh饱和但市场可能出现均值回归，方向判断失真；OI操纵事件(如大户诱导性建仓后快速平仓)导致假信号`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`Alpha_CumFR_OI_Corr_v3`
- **公式/逻辑**: -ts_corr(ts_sum(funding_rate, cum_wnd), open_interest, corr_wnd) * ts_std(funding_rate, std_wnd)
- **数据依赖**: `['funding_rate', 'open_interest', 'mark_price', 'index_price']`
- **参数范围**:
  - `cum_wnd`: default=48, low=12, high=96 (int)
  - `corr_wnd`: default=36, low=12, high=72 (int)
  - `std_wnd`: default=48, low=12, high=96 (int)
- **适用状态**: `['vol_expand', 'vol_squeeze']`
- **失效条件**: `在低波动率横盘期，FR和OI都可能呈现随机游走，产生虚假相关性，需对corr_wnd设置最小有效长度；当OI呈现结构性变化（如合约升级、保证金规则调整导致OI跳变）时，相关性计算被污染；在极端行情中价格剧烈波动导致mark price与指数价格脱钩，资金费率可能出现非经济性跳跃，破坏累计FR的连续性。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`OFI_SQUEEZE_BREAKOUT_v1`
- **公式/逻辑**: squeeze_flag = (ts_bbw(close, bb_period) < ts_percentile(ts_bbw(close, bb_period), squeeze_pctl_lb, pctl_period)) * 1; ofi_agg = ts_sum(taker_buy_vol - taker_sell_vol, ofi_window) / (ts_sum(volumes, ofi_window) + eps); regime_transition = squeeze_flag * (1 - ts_delay(squeeze_flag, 1)); alpha = ofi_agg * regime_transition * ofi_sign_filter
- **数据依赖**: `['closes', 'taker_buy_vol', 'taker_sell_vol', 'volumes', 'highs', 'lows']`
- **参数范围**:
  - `bb_period`: default=20, low=10, high=40 (int)
  - `squeeze_pctl_lb`: default=60, low=20, high=100 (int)
  - `pctl_period`: default=120, low=48, high=240 (int)
  - `ofi_window`: default=6, low=2, high=18 (int)
  - `ofi_sign_filter`: default=1.0, low=0.0, high=1.0 (float)
- **适用状态**: `['vol_squeeze', 'vol_expand']`
- **失效条件**: `当 BB 收窄后继续横盘（假 squeeze）时反复触发 regime_transition 导致连续小亏损；在极端趋势行情中 BB 持续扩张，squeeze_flag 永远为 0，因子完全失效；当 OFI 存在做市商镜像效应（buy vol ≈ sell vol）时信号接近零。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`VOL_REGIME_OFI_v1`
- **公式/逻辑**: ofi_raw = (taker_buy_vol - taker_sell_vol) / (taker_buy_vol + taker_sell_vol + eps); vol_regime = sign(ts_zscore(atr_pct, lookback_atr) - vol_thresh) * (1 if ts_zscore(atr_pct, lookback_atr) > squeeze_thresh else 0); alpha = ofi_raw * (1 + vol_adapt_w * vol_regime)
- **数据依赖**: `['taker_buy_vol', 'taker_sell_vol', 'highs', 'lows', 'closes', 'volumes']`
- **参数范围**:
  - `lookback_atr`: default=36, low=12, high=72 (int)
  - `vol_thresh`: default=0.5, low=0.0, high=2.0 (float)
  - `squeeze_thresh`: default=-0.8, low=-1.5, high=0.0 (float)
  - `vol_adapt_w`: default=1.5, low=0.5, high=3.0 (float)
- **适用状态**: `['vol_expand', 'vol_squeeze']`
- **失效条件**: `当市场处于极端闪崩/闪涨（atr_pct 突变且无持续性）时，vol_regime 切换滞后导致信号过度放大；当 taker 数据存在系统性偏差（如做市商冰山单）时 OFI 原始值失真。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`Volatility_Regime_Shift`
- **公式/逻辑**: vol_5m = ts_std(return, 5); vol_15m = ts_std(return, 15); regime_z = ts_standardize(vol_5m/vol_15m, 30)
- **数据依赖**: `['close']`
- **参数范围**:
  - `std_short`: default=5, low=3, high=10 (int)
  - `std_long`: default=15, low=10, high=30 (int)
  - `regime_window`: default=30, low=20, high=60 (int)
- **适用状态**: `['vol_squeeze']`
- **失效条件**: `若市场开启持续单边趋势且波幅扩大，则 regime_z 可能持续高位运行不反转；同时大周期波动性同步放大亦为失效条件`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`CascadeClusterMagnitude_v1`
- **公式/逻辑**: eps=1e-8; wick_long=(close-low)/(high-low+eps); wick_short=(high-close)/(high-low+eps); vol_ratio=volume/ts_median(volume,vol_med_lb); sweep_long=((wick_long>wick_thr)&(vol_ratio>vol_mul)&(low<ts_delay(low,1))).astype(float); sweep_short=((wick_short>wick_thr)&(vol_ratio>vol_mul)&(high>ts_delay(high,1))).astype(float); liq_event=sweep_long+sweep_short; cluster_count=ts_sum(liq_event,cluster_lb); signed_bias=ts_sum(sweep_long-sweep_short,cluster_lb); avg_wick=(ts_sum(wick_long*sweep_long+wick_short*sweep_short,cluster_lb)+eps)/(cluster_count+eps); factor=signed_bias*log(1+cluster_count)*avg_wick
- **数据依赖**: `['opens', 'closes', 'highs', 'lows', 'volumes']`
- **参数范围**:
  - `wick_thr`: default=0.6, low=0.4, high=0.8 (float)
  - `vol_mul`: default=1.8, low=1.2, high=3.0 (float)
  - `cluster_lb`: default=10, low=5, high=20 (int)
  - `vol_med_lb`: default=50, low=30, high=100 (int)
- **适用状态**: `['vol_expand']`
- **失效条件**: `低波动率环境下聚类计数为零或极低，因子无信号输出；市场出现持续单边流动性迁移（如大户持续减持）时，清算事件为同向累积而非级联反转，因子方向错误；交易所引入自动减仓(ADL)机制后，极端清算事件的K线表现形式改变（不再呈现标准影线形态）；参数cluster_lb对不同市场微观结构敏感，需按币种重新标定。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`AlphaVol_breakout_v1`
- **公式/逻辑**: (close - ts_max(high, lookback)) / ts_std(close, lookback) * (ts_sum(volume, short_win) / ts_sum(volume, long_win)) * sigmoid(close - ema(close, ema_len))
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=40 (int)
  - `short_win`: default=5, low=3, high=12 (int)
  - `long_win`: default=20, low=12, high=40 (int)
  - `ema_len`: default=50, low=20, high=120 (int)
- **适用状态**: `['trend_up', 'vol_expand']`
- **失效条件**: `trend_down阶段该因子产生大量假突破信号，因为空头主导下突破后的回撤率显著高于均值；vol_squeeze阶段成交量放大不具持续性，突破信号衰减快。均值回归市场中突破交易为负期望。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`LiQuid_Vol_Regime_03`
- **公式/逻辑**: if(oi_delta_pct > oi_threshold AND taker_delta_z > liq_z_threshold, ts_realized_vol(close, 20) / ts_realized_vol(close, 100) * sign(taker_delta), 0) * ts_rank(volume, 20)
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes', 'open_interest', 'taker_buy_vol', 'taker_sell_vol']`
- **参数范围**:
  - `rv_short_window`: default=20, low=10, high=40 (int)
  - `rv_long_window`: default=100, low=50, high=200 (int)
  - `oi_threshold`: default=0.03, low=0.01, high=0.08 (float)
  - `liq_z_threshold`: default=2.0, low=1.5, high=3.5 (float)
- **适用状态**: `['vol_expand', 'vol_squeeze']`
- **失效条件**: `当清算后波动率迅速回归（<3 根 K 线）说明市场深度充足、清算冲击不充分；在已处于高波动状态时清算事件的边际增量有限；若 OI 下降由正常交割/到期引起而非强制清算，信号为噪声。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`VolRegime_KeltnerATR_ChannelBreak_v1`
- **公式/逻辑**: atr = ts_mean(max(high - low, max(abs(high - ts_delay(close,1)), abs(low - ts_delay(close,1)))), 14); mid = ts_ema(close, 20); upper = mid + 2.0 * atr; lower = mid - 2.0 * atr; squeeze_on = (ts_upper_bb(close,20,2.0) - ts_lower_bb(close,20,2.0)) < (upper - lower); expansion_speed = atr / ts_delay(atr, 1) - 1; alpha = if(squeeze_on, 0, ts_rank(close - mid, 14) * min(expansion_speed / 0.1, 3.0) * sign(close - ts_delay(close, 1)))
- **数据依赖**: `['closes', 'highs', 'lows', 'opens']`
- **参数范围**:
  - `atr_period`: default=14, low=10, high=20 (int)
  - `ema_period`: default=20, low=14, high=30 (int)
  - `kc_multiplier`: default=2.0, low=1.5, high=3.0 (float)
  - `bb_period`: default=20, low=14, high=30 (int)
  - `bb_std`: default=2.0, low=1.5, high=2.5 (float)
  - `expansion_cap`: default=3.0, low=2.0, high=5.0 (float)
  - `squeeze_timeout`: default=20, low=10, high=30 (int)
- **适用状态**: `['vol_expand', 'vol_squeeze']`
- **失效条件**: `当squeeze_on持续超过20根K线时视为假挤压，切换为均值回归模式；当expansion_speed绝对值>1.0(即ATR翻倍)时信号截断至阈值上限以防黑天鹅过曝；当收盘价连续3根K线反向穿越通道中轨时触发趋势翻转警告`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`ofi_volregime_adaptive_v1`
- **公式/逻辑**: (ts_ema(abs(taker_delta), ema_fast) / ts_ema(abs(taker_delta), ema_slow)) * (ts_mean(taker_delta, lookback) / (ts_std(taker_delta, lookback) + eps))
- **数据依赖**: `['taker_delta']`
- **参数范围**:
  - `ema_fast`: default=6, low=3, high=12 (int)
  - `ema_slow`: default=24, low=12, high=48 (int)
  - `lookback`: default=12, low=6, high=36 (int)
  - `eps`: default=1e-08, low=1e-10, high=1e-06 (float)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand']`
- **失效条件**: `1) 波动率从压缩到扩张的瞬间（regime切换边界），快慢EMA比值剧烈波动导致信号不稳定；2) 持续高波横盘（vol_expand但无trend）中方向信号随机性高；3) 极端行情中abs(taker_delta)饱和，regime项失去区分能力。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`VOLREGIME_004`
- **公式/逻辑**: tanh(ts_zscore(ts_atr(highs, lows, closes, atr_window) / ts_atr(highs, lows, closes, long_atr_window), zscore_window)) * sign(ts_delta(close, delta_window)) * (1 - ts_corr(taker_delta, close, corr_window))
- **数据依赖**: `['highs', 'lows', 'closes', 'taker_delta']`
- **参数范围**:
  - `atr_window`: default=14, low=7, high=28 (int)
  - `long_atr_window`: default=60, low=40, high=120 (int)
  - `zscore_window`: default=20, low=10, high=40 (int)
  - `delta_window`: default=5, low=1, high=15 (int)
  - `corr_window`: default=30, low=15, high=60 (int)
- **适用状态**: `['vol_expand', 'vol_squeeze']`
- **失效条件**: `高波动震荡市场中ATR比值持续高位导致zscore饱和，tanh函数进入线性区后信号失去区分度；突发黑天鹅事件中ATR指标严重滞后`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`SQZ_DEPTH_001`
- **公式/逻辑**: squeeze_ratio = (bb_upper - bb_lower) / (kc_upper - kc_lower); bb_upper = ts_mean(close, bb_n) + bb_k * ts_std(close, bb_n); bb_lower = ts_mean(close, bb_n) - bb_k * ts_std(close, bb_n); kc_upper = ts_ema(close, kc_n) + kc_mult * ts_atr(highs, lows, closes, kc_n); kc_lower = ts_ema(close, kc_n) - kc_mult * ts_atr(highs, lows, closes, kc_n); signal = 1.0 - clamp(squeeze_ratio, 0, 2)
- **数据依赖**: `['closes', 'highs', 'lows']`
- **参数范围**:
  - `bb_n`: default=20, low=10, high=40 (int)
  - `bb_k`: default=2.0, low=1.5, high=3.0 (float)
  - `kc_n`: default=20, low=10, high=40 (int)
  - `kc_mult`: default=1.5, low=1.0, high=2.5 (float)
- **适用状态**: `['vol_squeeze']`
- **失效条件**: `长时间低波动阴跌/阴涨（macro regime drift），无扩张触发；结构性断裂（监管黑天鹅直接跳过expand进入新regime）；流动性枯竭导致BB/KC指标钝化；参数过拟合于特定波动率区间`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`SQZ_RELEASE_002`
- **公式/逻辑**: squeeze_state = (bb_upper < kc_upper) AND (bb_lower > kc_lower); release = (ts_delay(squeeze_state, 1) == 1) AND (squeeze_state == 0); direction = sign(close - ts_ema(close, kc_n)); magnitude = ts_rank(ts_abs(close - ts_ema(close, kc_n)) / ts_atr(highs, lows, closes, atr_n), rank_lookback); signal = release * direction * magnitude
- **数据依赖**: `['closes', 'highs', 'lows']`
- **参数范围**:
  - `bb_n`: default=20, low=10, high=40 (int)
  - `bb_k`: default=2.0, low=1.5, high=3.0 (float)
  - `kc_n`: default=20, low=10, high=40 (int)
  - `kc_mult`: default=1.5, low=1.0, high=2.5 (float)
  - `atr_n`: default=14, low=7, high=21 (int)
  - `rank_lookback`: default=50, low=20, high=100 (int)
- **适用状态**: `['vol_squeeze', 'vol_expand']`
- **失效条件**: `假突破后迅速回撤进入re-squeeze（震荡市反复假释放）；宏观事件驱动的瞬态扩张后回归压缩（catastrophic squeeze failure）；BB/KC参数不适配当前BTC波动率中枢（如牛市vs熊市波动率中枢差异大时）；极端行情下K线wicks导致指标计算失真`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`VOL_JERK_004`
- **公式/逻辑**: vol_fast = ts_atr(highs, lows, closes, fast_n); vol_slow = ts_atr(highs, lows, closes, slow_n); vol_ratio = vol_fast / (vol_slow + 1e-9); vol_accel = vol_ratio - ts_delay(vol_ratio, 1); vol_jerk = vol_accel - ts_delay(vol_accel, 1); price_slope = ts_regression_slope(close, reg_n); signal = ts_rank(vol_jerk, rank_n) * sign(price_slope)
- **数据依赖**: `['closes', 'highs', 'lows']`
- **参数范围**:
  - `fast_n`: default=5, low=3, high=10 (int)
  - `slow_n`: default=20, low=10, high=40 (int)
  - `reg_n`: default=12, low=5, high=24 (int)
  - `rank_n`: default=50, low=20, high=100 (int)
- **适用状态**: `['vol_squeeze', 'vol_expand']`
- **失效条件**: `5分钟级别的jerk指标对噪声极敏感，低活跃时段（UTC 0:00-4:00）信号质量下降；tick采样不均匀导致ATR计算偏差；极端单边行情中vol_jerk可能持续正值但价格已过度延伸（尾部风险）；jerk信号的滞后性可能错过快速扩张的初始阶段`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`VolRegimeCarry_v1`
- **公式/逻辑**: (ts_std(returns, short_w) / ts_std(returns, long_w) - 1) * sign(ts_sum(returns * taker_delta_norm, medium_w))
- **数据依赖**: `['closes', 'taker_buy_vol', 'taker_sell_vol', 'taker_delta_norm']`
- **参数范围**:
  - `short_w`: default=12, low=6, high=24 (int)
  - `long_w`: default=72, low=48, high=168 (int)
  - `medium_w`: default=24, low=12, high=48 (int)
  - `eps_signal`: default=0.02, low=0.005, high=0.1 (float)
- **适用状态**: `['vol_expand', 'vol_squeeze']`
- **失效条件**: `(1) vol carry ratio在[0.9, 1.1]区间（vol中性态）时信号信噪比不足；(2) sign()内sum值绝对值小于阈值eps_signal时信号不确定；(3) 黑天鹅事件后vol regime跳变（ratio从0.5瞬间跳至3+），滞后窗口内的估计失效`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`VolumePressureVolSqueeze_v1`
- **公式/逻辑**: ts_std(returns, squeeze_lb) / ts_std(returns, expand_lb) * sign(ts_sum(taker_delta, flow_lb))
- **数据依赖**: `['closes', 'returns', 'taker_buy_volume', 'taker_sell_volume', 'volume', 'highs', 'lows']`
- **参数范围**:
  - `squeeze_lb`: default=12, low=6, high=24 (int)
  - `expand_lb`: default=48, low=24, high=96 (int)
  - `flow_lb`: default=10, low=4, high=24 (int)
- **适用状态**: `['vol_squeeze', 'vol_expand']`
- **失效条件**: `1) 趋势市中波动率本身偏高，压缩比信号可能长期处于 >1 状态失去区分度；2) 做市商在波动率低时主动撤单（防御性策略）导致簿层实际弹性低于表面；3) 重大宏观事件前的隐含波动率扩张被 skip 掉，因子会对已发生的 vol_expand 给出过低评价。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`vacuum_depth_5m_v1`
- **公式/逻辑**: vol_range = ts_max(high, W_outer) - ts_min(low, W_outer) + eps; density = ts_sum(volume, W_inner) / vol_range; vacuum_depth = 1 - sigmoid(k_vac * (log(density) - median(log(density), W_calib))); recent_cv = ts_std(close, W_inner) / (ts_mean(close, W_inner) + eps); vacuum_score = vacuum_depth * (1 - recent_cv / (ts_std(close, W_outer) + eps))
- **数据依赖**: `['high', 'low', 'close', 'volume']`
- **参数范围**:
  - `W_inner`: default=6, low=3, high=12 (int)
  - `W_outer`: default=48, low=24, high=96 (int)
  - `W_calib`: default=120, low=48, high=288 (int)
  - `k_vac`: default=3.0, low=1.5, high=6.0 (float)
- **适用状态**: `['vol_squeeze']`
- **失效条件**: `volume突然放大（订单簿回填）导致密度急剧上升；宏观事件驱动的流动性撤退（此时不是真真空而是流动性枯竭，价格可能跳空但方向不可预测）；长周期趋势强烈时vacuum_depth信号可能被趋势掩盖`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`VolRegimeAdaptiveMomentum_15m_v1`
- **公式/逻辑**: vol_regime = ts_ewm_vol(close, 60) / ts_ewm_vol(close, 240); mom_raw = (close - ts_delay(close, 12)) / ts_delay(close, 12); signal = mom_raw * ts_sigmoid(-(vol_regime - vol_regime.ema(500)), 1)
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes']`
- **参数范围**:
  - `fast_vol_window`: default=60, low=30, high=120 (int)
  - `slow_vol_window`: default=240, low=120, high=480 (int)
  - `mom_lookback`: default=12, low=6, high=24 (int)
  - `sigmoid_k`: default=1.0, low=0.3, high=3.0 (float)
- **适用状态**: `['trend_up', 'trend_down', 'vol_squeeze']`
- **失效条件**: `vol_regime > 3.0（极端波动事件，如闪崩/插针）；momentum连续翻转（过去6根K线内>3次反转）；市场处于overnight gap后首根K线`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`HiddenLiqPressure_v1`
- **公式/逻辑**: expected_move = ts_std(taker_delta, N) / (ts_std(returns, N) * ts_adv(N) + eps); realized_move = abs(returns); missing_move = expected_move * realized_move; absorption_index = ts_ema(missing_move, M) / (ts_ema(realized_move, M) + eps); direction = sign(-cvd_delta_N); signal = direction * ts_rank(absorption_index, K)
- **数据依赖**: `['taker_delta', 'returns', 'cvd_norm', 'volumes', 'closes', 'atr']`
- **参数范围**:
  - `N`: default=10, low=5, high=20 (int)
  - `M`: default=15, low=8, high=30 (int)
  - `K`: default=40, low=20, high=80 (int)
  - `kyle_lambda_clip`: default=3.0, low=1.5, high=5.0 (float)
- **适用状态**: `['vol_expand', 'trend_down', 'vol_squeeze']`
- **失效条件**: `当市场处于高波动低流动性状态时（如深夜亚盘），Kyle Lambda假设失效；若absorption_index高但CVD未反转，说明吸收方仍在建仓尚未完成，过早介入会承压；在极端单边行情中，预期移动量本身可能被低估，导致absorption_index虚高`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`cvd_absorb_vol_confirm_v4`
- **公式/逻辑**: absorb_pressure = abs(ts_sum(taker_delta, w1)) / (ts_max(highs, w1) - ts_min(lows, w1) + 1e-9); vol_regime = ts_std(closes / ts_delay(closes, 1) - 1, w2); vol_compress = ts_rank(-vol_regime, w3); cvd_cum = ts_sum(taker_delta, w1); cvd_direction = sign(cvd_cum) * abs(cvd_cum) / (ts_sum(abs(taker_delta), w1) + 1e-9); absorption_signal = ts_rank(absorb_pressure, w1) * vol_compress; signal = absorption_signal * cvd_direction; breakout_bias = cvd_direction * (ts_max(highs, w1) - closes) / (closes - ts_min(lows, w1) + 1e-9)
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes', 'taker_delta']`
- **参数范围**:
  - `w1`: default=12, low=6, high=24 (int)
  - `w2`: default=30, low=12, high=60 (int)
  - `w3`: default=48, low=24, high=96 (int)
- **适用状态**: `['vol_squeeze']`
- **失效条件**: `在 vol_expand 状态下因子完全不适用，因为吸收的前提高波动率压缩不成立；若 taker_delta 方向与实际大单流向背离（如大户使用TWAP将大单拆分伪装成散户单），则吸收信号产生方向性错误；在窄幅震荡但即将突破的临界点，信号可能过早触发。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`LiqVoid_Recovery_v1`
- **公式/逻辑**: wick_body_ratio = (high - low - abs(close - open)) / (abs(close - open) + ε)
recovery_frac = (close - low) / (high - low + ε)  # 0=收在最低, 1=收在最高
vol_regime = ts_std(close, L_short) / (ts_std(close, L_long) + ε)
cascade_complete = (ts_pct_change(oi, L_oi) < -OI_drop) × (wick_body_ratio > wick_thresh)
signal = cascade_complete × (recovery_frac - 0.5) × vol_regime × ts_rank(volume / ts_ema(volume, L_vol), L_rank)
- **数据依赖**: `['closes', 'highs', 'lows', 'open', 'oi', 'volumes']`
- **参数范围**:
  - `L_short`: default=12, low=6, high=24 (int)
  - `L_long`: default=60, low=36, high=120 (int)
  - `L_oi`: default=6, low=3, high=12 (int)
  - `L_vol`: default=20, low=12, high=40 (int)
  - `L_rank`: default=30, low=15, high=60 (int)
  - `OI_drop`: default=0.06, low=0.02, high=0.12 (float)
  - `wick_thresh`: default=2.5, low=1.5, high=5.0 (float)
- **适用状态**: `['vol_expand', 'vol_squeeze']`
- **失效条件**: `(1) 影线非清算造成而是宏观事件冲击（需结合OI验证）；(2) 低流动性时段的虚假影线（wash trading）；(3) 趋势性行情中影线被后续K线吞没，恢复信号失效`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`OI_Velocity_Taker_Imbalance_Divergence`
- **公式/逻辑**: ts_rank(oi_v, 15) * ts_zscore(taker_delta_norm, 20) * ts_std(close, 20) / ts_max(bb_width, 1)
- **数据依赖**: `['closes', 'oi', 'taker_delta', 'cvd_norm']`
- **参数范围**:
  - `rank_length`: default=15, low=5, high=50 (int)
  - `zscore_length`: default=20, low=10, high=60 (int)
- **适用状态**: `vol_expand`
- **失效条件**: `波动率突收缩（bb_width 快速收窄）且 OI velocity 信号保持，可能是假突破；或 taker_delta_norm 符号突变表明主力资金流向逆转`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`BOOK_RESILIENCE_DECAY_v1`
- **公式/逻辑**: kfsi_t = ts_cov(dclose, signed_vol, N) / (ts_var(signed_vol, N) + eps); event_idx = I(|taker_delta_t| > α * ts_std(taker_delta, N)); decay_speed = (kfsi_{t+L} - kfsi_t) / (kfsi_t + eps); resilience_score = -decay_speed * I(event_idx); factor = ts_ema(resilience_score, P) * sign(kfsi_t); N=6, L=3, P=6, α=2.0
- **数据依赖**: `['close', 'volume', 'taker_buy_volume', 'taker_sell_volume', 'best_bid_volume', 'best_ask_volume', 'best_bid_price', 'best_ask_price']`
- **参数范围**:
  - `N`: default=6, low=3, high=12 (int)
  - `L`: default=3, low=1, high=6 (int)
  - `P`: default=6, low=3, high=12 (int)
  - `alpha`: default=2.0, low=1.0, high=3.5 (float)
  - `eps`: default=1e-08, low=1e-10, high=1e-05 (float)
- **适用状态**: `['vol_expand', 'trend_up', 'trend_down']`
- **失效条件**: `vol_squeeze 期间 kfsi 本身接近零，decay_speed 为噪声比值；连续多个事件触发时信号自相关导致伪放大；FOMC/大型事件公告瞬间冲击模式改变（非均值回归式冲击），衰减模型不适用`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`Squeeze_Breakout_Vol_v1`
- **公式/逻辑**: squeeze_dur = count_consecutive(BB_width_pctile < α, lookback_M), breakout_trigger = I(squeeze_dur ≥ D_min AND delta_vol_ratio > γ), delta_vol_ratio = volume / ts_mean(volume, n_vol), signal = breakout_trigger * sign(close - ts_mean(close, n_base)) * ts_rank(atr_pctile, lookback_R), atr_pctile = percentile_rank(ATR(high,low,close,atr_n)/close, lookback_R)
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes', 'funding_rate', 'taker_buys', 'taker_sells']`
- **参数范围**:
  - `α`: default=25, low=15, high=35 (int)
  - `D_min`: default=12, low=6, high=24 (int)
  - `γ`: default=1.8, low=1.3, high=2.5 (float)
  - `n_vol`: default=50, low=20, high=100 (int)
  - `n_base`: default=30, low=15, high=60 (int)
  - `atr_n`: default=14, low=7, high=21 (int)
  - `lookback_R`: default=100, low=50, high=200 (int)
  - `lookback_M`: default=100, low=50, high=200 (int)
- **适用状态**: `['vol_squeeze', 'vol_expand']`
- **失效条件**: `(1) 突破后第2-3根K线收盘价回撤 > 50%突破幅度（假突破确认）；(2) funding_rate在突破前已极度偏斜（> 0.1%绝对值，拥挤交易）；(3) 大额链上转账 > 阈值（可能是交易所充提导致的假波动）；(4) 1h级别RSI已处于极端区域（> 80或< 20），突破空间不足`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`TAKER_INTENSITY_DECAY_v1`
- **公式/逻辑**: taker_intensity = abs(taker_delta) / (volume + ε); I_bar = ts_mean(taker_intensity, M); decay = ts_ols_slope(taker_intensity, t, K) / (I_bar + ε); exhaustion_signal = decay * sign(ts_sum(taker_delta, N)); signal = -exhaustion_signal * 𝟙(I_bar > I_thresh)
- **数据依赖**: `['taker_delta', 'volumes', 'closes']`
- **参数范围**:
  - `M`: default=12, low=6, high=30 (int)
  - `K`: default=8, low=4, high=16 (int)
  - `N`: default=12, low=6, high=24 (int)
  - `I_thresh`: default=0.35, low=0.2, high=0.6 (float)
  - `eps`: default=1e-08, low=1e-10, high=1e-06 (float)
- **适用状态**: `['trend_up', 'trend_down']`
- **失效条件**: `纯算法市做市商持续小单taker扫描会产生低强度高频率的intensity波动但无实际信息；波动率骤降后的intensity衰减可能是正常回归而非exhaustion；闪崩行情中intensity spike后立即归零但价格不反转。`
- **注册插件**: `内置/待注册`

### 2.107 波动率状态 / 均值反转
#### 【FactorCard】`VolSqueezeMeanRev_v1`
- **公式/逻辑**: zscore(close, 96) * (1 - ts_rank(ts_std(close / ts_delay(close, 1) - 1, 24) / (ts_std(close / ts_delay(close, 1) - 1, 96) + eps), 96))
- **数据依赖**: `['closes']`
- **参数范围**:
  - `z_lookback`: default=96, low=24, high=288 (int)
  - `vol_short`: default=24, low=4, high=96 (int)
  - `vol_long`: default=96, low=24, high=288 (int)
  - `rank_window`: default=96, low=24, high=288 (int)
  - `eps`: default=1e-09, low=1e-12, high=1e-06 (float)
- **适用状态**: `['vol_squeeze']`
- **失效条件**: `vol_expand 或趋势突破阶段，短期波动率抬升且价格偏离转为有效趋势信号；资金费率与订单流同向确认时均值回归失效。`
- **注册插件**: `内置/待注册`

### 2.108 波动率状态 / 突破
#### 【FactorCard】`BTC_c1400_VolSqueeze_Breakout_v1`
- **公式/逻辑**: sq = ts_rank(ts_std(returns, vol_win), rank_win); br = (close - ts_mean(close, br_win)) / (ts_std(close, br_win) + eps); factor = br * (1 - sq)
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes', 'taker_delta', 'cvd_norm']`
- **参数范围**:
  - `vol_win`: default=12, low=6, high=24 (int)
  - `rank_win`: default=96, low=48, high=288 (int)
  - `br_win`: default=24, low=12, high=96 (int)
- **适用状态**: `['vol_squeeze', 'vol_expand']`
- **失效条件**: `False breakout if factor positive but volume z-score < 0.5 or cvd_slope opposes sign(br); immediate re-entry inside band within 3 bars; ATR ratio falls after breakout; trend_up/trend_down exhaustion with funding extreme.`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`VolSqueeze_Expansion_v1`
- **公式/逻辑**: (close-ts_mean(close,48))/ts_std(close,48) * (1-ts_rank(ts_std(close/ts_delay(close,1)-1,24),96))
- **数据依赖**: `['closes']`
- **参数范围**:
  - `mean_window`: default=48, low=24, high=192 (int)
  - `short_vol_window`: default=24, low=6, high=96 (int)
  - `rank_window`: default=96, low=24, high=288 (int)
- **适用状态**: `['vol_squeeze', 'vol_expand']`
- **失效条件**: `压缩持续且无方向、宏观事件跳空、手续费和滑点侵蚀小波动突破。`
- **注册插件**: `内置/待注册`

### 2.109 波动率状态 / 订单流微观结构
#### 【FactorCard】`VolSqueeze_CVD_Fade_Filter_v1`
- **公式/逻辑**: ts_zscore( ((cvd_norm - ts_min(cvd_norm, lb)) / (ts_max(cvd_norm, lb) - ts_min(cvd_norm, lb) + 1e-9)) - ((close - ts_min(close, lb)) / (ts_max(close, lb) - ts_min(close, lb) + 1e-9)), zlb ) * (1 - ts_rank(ts_std(close, lb), lb))
- **数据依赖**: `['closes', 'taker_delta', 'cvd_norm']`
- **参数范围**:
  - `lb`: default=30, low=10, high=120 (int)
  - `zlb`: default=30, low=10, high=120 (int)
- **适用状态**: `['trend_down', 'vol_squeeze']`
- **失效条件**: `若 ts_std(close, lb) 的 rank 快速升高并伴随 cvd_norm 创新低，则波动压缩逻辑失效，逆势 fade 应关闭。`
- **注册插件**: `内置/待注册`

### 2.110 波动率状态 / 趋势突破
#### 【FactorCard】`VolCompressionBreakout_v1`
- **公式/逻辑**: sign(close - ts_mean(close, 48)) * (1 - ts_rank(ts_std(log(close / ts_delay(close, 1)), 12), 192)) * ts_zscore(close - ts_mean(close, 48), 48)
- **数据依赖**: `['closes', 'highs', 'lows']`
- **参数范围**:
  - `vol_window`: default=12, low=4, high=96 (int)
  - `rank_window`: default=192, low=48, high=1000 (int)
  - `ma_window`: default=48, low=10, high=200 (int)
- **适用状态**: `['vol_squeeze', 'trend_up', 'trend_down']`
- **失效条件**: `波动率压缩后假突破、宏观事件导致瞬时波动扩张、低流动性时段收盘价噪声大；已发生 vol_expand 后追单失效。`
- **注册插件**: `内置/待注册`

### 2.111 波动率状态 / 非对称风险
#### 【FactorCard】`C1710_DownsideAsymBeta_v1`
- **公式/逻辑**: ret = close / ts_delay(close, 1) - 1; dn = ts_mean(pow(min(ret, 0), 2), 48); up = ts_mean(pow(max(ret, 0), 2), 48); asym = dn / (up + 1e-12); gate = I(close < ts_mean(close, 96)) * I(cvd_norm < 0); factor = gate * zscore(asym, 96)
- **数据依赖**: `['closes', 'taker_delta', 'cvd_norm']`
- **参数范围**:
  - `asym_window`: default=48, low=12, high=192 (int)
  - `trend_window`: default=96, low=48, high=192 (int)
  - `z_window`: default=96, low=48, high=288 (int)
  - `eps`: default=1e-12, low=1e-15, high=1e-09 (float)
- **适用状态**: `['trend_down', 'vol_expand']`
- **失效条件**: `当下行半方差高但价格止跌、CVD 底背离，或波动率均值回归导致 asym 快速收敛，因子失效。`
- **注册插件**: `内置/待注册`

### 2.112 波动率状态/压缩突破
#### 【FactorCard】`VolSqueeze_TrendUp_Expansion_v1`
- **公式/逻辑**: atr_pct = atr(14)/(close+1e-9); squeeze = ts_rank(atr_pct,50) < 0.2; trend_up = ema(close,20) > ema(close,80); expansion = ts_zscore(close - ema(close,20),20); factor = expansion * squeeze * trend_up * tanh(taker_delta / (ts_std(taker_delta,20)+1e-9))
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes', 'taker_delta']`
- **参数范围**:
  - `atr_window`: default=14, low=7, high=30 (int)
  - `rank_window`: default=50, low=20, high=120 (int)
  - `squeeze_th`: default=0.2, low=0.05, high=0.4 (float)
  - `ema_fast`: default=20, low=8, high=50 (int)
  - `ema_slow`: default=80, low=30, high=200 (int)
  - `z_window`: default=20, low=10, high=60 (int)
  - `taker_window`: default=20, low=10, high=60 (int)
- **适用状态**: `['trend_up', 'vol_squeeze']`
- **失效条件**: `压缩后未扩张或扩张后迅速回撤至均线下方、taker_delta 未同步转正、趋势结构被破坏、低流动性时段滑点放大、宏观事件引发双向剧烈波动。`
- **注册插件**: `内置/待注册`

### 2.113 波动率状态/均值反转
#### 【FactorCard】`VolSqueezeRangeReversal_v1`
- **公式/逻辑**: range_width = (rolling_max(high,N)-rolling_min(low,N))/close; squeeze = 1 - ts_rank(range_width, M); range_pos = (close-rolling_min(low,N))/(rolling_max(high,N)-rolling_min(low,N)+eps); factor = (0.5 - range_pos) * squeeze
- **数据依赖**: `['closes', 'highs', 'lows']`
- **参数范围**:
  - `N`: default=20, low=5, high=60 (int)
  - `M`: default=100, low=20, high=500 (int)
- **适用状态**: `['vol_squeeze']`
- **失效条件**: `若波动率压缩后出现放量突破（价格始终收在新极值之外），则区间反转失效；在趋势单边行情中连续逆向将产生错误信号。`
- **注册插件**: `内置/待注册`

### 2.114 波动率状态/突破
#### 【FactorCard】`RangeCompressionBreakoutGate_v1`
- **公式/逻辑**: breakout = +1 if close > ts_max(high, range_n)[1] else -1 if close < ts_min(low, range_n)[1] else 0; factor = gate_vol_expand * breakout * ts_rank(volumes / (ts_mean(volumes, vol_ma_n) + eps), rank_n), where gate_vol_expand = 1 if ts_std(returns, vol_n) > ts_quantile(ts_std(returns, vol_n), q) else 0
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes', 'returns']`
- **参数范围**:
  - `range_n`: default=20, low=10, high=60 (int)
  - `vol_ma_n`: default=20, low=10, high=60 (int)
  - `rank_n`: default=60, low=20, high=240 (int)
  - `vol_n`: default=20, low=10, high=60 (int)
  - `q`: default=0.7, low=0.5, high=0.9 (float)
- **适用状态**: `['vol_expand', 'trend_up', 'trend_down']`
- **失效条件**: `当突破仅为插针且收盘回到区间内、低量假突破、vol_expand 由清算级联驱动后立即反转，或点差过大/流动性不足时失效。`
- **注册插件**: `内置/待注册`

### 2.115 波动率状态/资金费率/流动性复合
#### 【FactorCard】`SqueezeBreakoutLowFundingLiquidityGate_BTC_15m_v1`
- **公式/逻辑**: atr_14 = ts_mean(true_range, 14); bbw = ts_std(close, 20) / (ts_mean(close, 20) + eps); squeeze = I(ts_rank(bbw, 96) < 0.3); breakout = (close - ts_delay(close, 4)) / (atr_14 + eps); funding_crowding = abs(ts_zscore(funding_rate, 96)); neutral_funding = I(funding_crowding < 1.0); spread_z = ts_zscore(bid_ask_spread, 96); liq_gate = I(spread_z < 1.0) / (1 + max(0, spread_z)); score = squeeze * breakout * neutral_funding * liq_gate;
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes', 'funding_rate', 'bid_ask_spread']`
- **参数范围**:
  - `bb_lookback`: default=20, low=10, high=50 (int)
  - `squeeze_rank_window`: default=96, low=48, high=288 (int)
  - `squeeze_rank_threshold`: default=0.3, low=0.1, high=0.5 (float)
  - `breakout_lag`: default=4, low=1, high=12 (int)
  - `funding_z_window`: default=96, low=48, high=288 (int)
  - `funding_crowding_threshold`: default=1.0, low=0.5, high=2.0 (float)
  - `spread_z_threshold`: default=1.0, low=0.5, high=2.0 (float)
- **适用状态**: `['vol_squeeze', 'vol_expand', 'trend_up', 'trend_down']`
- **失效条件**: `宏观事件驱动下资金费率中性但价格单边脉冲；流动性瞬间枯竭使价差门控失效；压缩突破缺乏成交量确认或迅速反向吞没。`
- **注册插件**: `内置/待注册`

### 2.116 波动率状态/趋势突破
#### 【FactorCard】`BTC_15m_VolSqueezeBreakoutGate_v1`
- **公式/逻辑**: atr_14 = ts_mean(true_range, 14); bbw = ts_std(close, 20) / (ts_mean(close, 20) + eps); squeeze = I(ts_rank(bbw, 96) < 0.25); up_break = max(0, close - ts_delay(ts_max(high, 20), 1)) / (atr_14 + eps); dn_break = max(0, ts_delay(ts_min(low, 20), 1) - close) / (atr_14 + eps); vol_confirm = I(volume / (ts_mean(volume, 20) + eps) > 1.5); score = squeeze * vol_confirm * (up_break - dn_break);
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes']`
- **参数范围**:
  - `bb_lookback`: default=20, low=10, high=50 (int)
  - `squeeze_rank_window`: default=96, low=48, high=288 (int)
  - `squeeze_rank_threshold`: default=0.25, low=0.1, high=0.4 (float)
  - `volume_mult`: default=1.5, low=1.0, high=3.0 (float)
  - `breakout_lookback`: default=20, low=10, high=50 (int)
  - `atr_lookback`: default=14, low=7, high=28 (int)
- **适用状态**: `['vol_squeeze', 'vol_expand', 'trend_up', 'trend_down']`
- **失效条件**: `宏观新闻或交易所故障导致流动性真空的单根脉冲；压缩期过长但无成交量确认的假突破；资金费率极端时反向挤仓。`
- **注册插件**: `内置/待注册`

### 2.117 波动率状态切换
#### 【FactorCard】`波动率锥分位穿越退出`
- **公式/逻辑**: 利用历史波动率锥定义不同时间窗口的分位区间；持仓期内若实现波动率从高分位区间跌穿至低分位区间，说明市场从高波动状态切换至低波动状态，趋势策略在低波动环境下性价比骤降，提前离场。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `bb_period`: default=20, low=10, high=40 (float)
  - `bb_std`: default=2.0, low=1.5, high=3.0 (float)
  - `vol_percentile_lookback`: default=120, low=60, high=252 (float)
  - `entry_vol_pct_min`: default=70, low=50, high=90 (float)
  - `cross_gap`: default=20, low=10, high=35 (float)
  - `exit_vol_pct_max`: default=50, low=30, high=60 (float)
  - `max_hold_days`: default=12, low=3, high=25 (float)
- **适用状态**: `波动率收缩转换期——市场经历一段高波动后正在向低波动过渡，趋势可能在此过程中消亡`
- **失效条件**: `波动率持续高位——锥体上沿以上运行，信号不触发但行情仍在延续（需要配合止盈保护）；波动率持续极低——锥体下沿以下运行，入场本身就不成立`
- **注册插件**: `内置/待注册`

### 2.118 波动率目标 / 风险平价
#### 【FactorCard】`波动率目标仓位`
- **公式/逻辑**: 把组合仓位反比于实时波动率(目标波动率/当前ATR)，行情安静时加大杠杆、剧烈时自动减仓，用波动率目标将风险敞口控制在恒定水平，避免单一波动率事件击穿净值。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `atr_period`: default=14, low=7, high=30 (float)
  - `target_vol_annual`: default=0.2, low=0.1, high=0.4 (float)
  - `vol_lookback`: default=60, low=20, high=120 (float)
  - `max_leverage`: default=1.5, low=1.0, high=3.0 (float)
  - `min_leverage`: default=0.1, low=0.0, high=0.5 (float)
  - `rebalance_freq_bars`: default=20, low=1, high=60 (float)
- **适用状态**: `波动率中枢稳定的常态市，适合中长期持仓`
- **失效条件**: `波动率长期偏离目标区间(持续低波动泡沫或持续高波动危机)时仓位持续过重或过低；相关性共振(全市场同跌)时反比仓位无法对冲系统性风险。`
- **注册插件**: `内置/待注册`

### 2.119 波动率目标 / 风险平价防御
#### 【FactorCard】`波动率目标防御仓`
- **公式/逻辑**: 按目标波动率反推组合仓位（仓位=目标波动率/已实现波动率），并叠加低波资产（如短久期、逆相关性资产）作为底仓，波动率超限时自动降杠杆防守。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `target_vol_annual`: default=0.15, low=0.05, high=0.3 (float)
  - `vol_lookback_days`: default=21, low=5, high=90 (float)
  - `vol_rebalance_days`: default=1, low=1, high=10 (float)
  - `leverage_max`: default=2.0, low=1.0, high=4.0 (float)
  - `safe_asset_weight_min`: default=0.3, low=0.0, high=0.7 (float)
  - `drawdown_circuit_breaker`: default=0.15, low=0.05, high=0.3 (float)
- **适用状态**: `中低波动、流动性充裕的常态市（波动率稳定、可借贷与执行成本低，风险预算可被精确控制）`
- **失效条件**: `波动率瞬间跳升（跳空/闪崩）时调仓远滞后于实际风险；流动性枯竭使降仓在恐慌中以滑点实现，反而压低对冲价格；相关性趋同（风险资产与避险资产同跌）使低波底仓失效。`
- **注册插件**: `内置/待注册`

### 2.120 波动率目标(Volatility Targeting)
#### 【FactorCard】`波动率预算仓位巡航`
- **公式/逻辑**: 以历史已实现波动率估计未来波动，反比设定目标头寸使组合波动恒定，在波动率交替切换的状态下用‘仓位’而非‘方向’取胜，牛市高波自动减仓、震荡低波加回仓位。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `vol_target`: default=0.2, low=0.1, high=0.4 (float)
  - `vol_est_period`: default=20, low=10, high=60 (float)
  - `max_position`: default=1.0, low=0.5, high=2.0 (float)
  - `rebalance_days`: default=5, low=1, high=20 (float)
  - `vol_cap_ratio`: default=2.0, low=1.5, high=3.0 (float)
- **适用状态**: `波动率切换期与高波动市(VIX抬升、波动聚集、暴涨暴跌交替)`
- **失效条件**: `波动率聚集模型失效的流动性枯竭场景(如闪崩)中估计滞后导致实际波动超预算；以及低波动阴跌单边市中‘加仓’放大回撤。`
- **注册插件**: `内置/待注册`

### 2.121 波动率突破
#### 【FactorCard】`波动率分层区间突破`
- **公式/逻辑**: 将ATR归一化到滚动分位数后分层(低/中/高)，仅在ATR突破中→高分位时做突破单(预期波动率扩张推动价格延续)，用突破时的ATR动态设止盈止损。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `atr_period`: default=14, low=10, high=20 (float)
  - `quantile_lookback`: default=90, low=40, high=150 (float)
  - `breakout_low_q`: default=0.5, low=0.3, high=0.7 (float)
  - `breakout_high_q`: default=0.7, low=0.6, high=0.85 (float)
  - `tp_atr_mult`: default=2.5, low=1.5, high=4.0 (float)
  - `sl_atr_mult`: default=1.0, low=0.5, high=1.5 (float)
  - `bb_period`: default=20, low=15, high=30 (float)
  - `bb_squeeze_thresh`: default=0.02, low=0.01, high=0.05 (float)
- **适用状态**: `波动率从压缩转向扩张(如布林带收窄后ATR分位突破0.7)，属于爆发前的蓄力阶段`
- **失效条件**: `假突破(波动率扩张但方向错误)、已处于高波动尾声(ATR已极高后入场)、流动性不足导致滑点吞没利润`
- **注册插件**: `内置/待注册`

### 2.122 波动率突破 / 自适应扩张出场
#### 【FactorCard】`波动率压缩突破出场`
- **公式/逻辑**: 在布林带宽度持续收窄（波动率压缩）后，等价格突破带边界入场；入场后初始止损紧设于突破点附近，止盈目标随后续波动率扩张动态外推，若波动率未如期放大则提前止盈离场。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `bb_period`: default=20, low=15, high=30 (float)
  - `bb_width_squeeze_pctile`: default=20, low=10, high=30 (float)
  - `initial_stop_atr_mult`: default=1.0, low=0.5, high=2.0 (float)
  - `tp_atr_mult`: default=3.0, low=2.0, high=5.0 (float)
  - `vol_expansion_confirm_period`: default=3, low=1, high=6 (float)
- **适用状态**: `波动率压缩→扩张过渡期（BB带宽降至历史低分位，价格即将选择方向突破）`
- **失效条件**: `假突破：价格突破后迅速回撤至布林带内，波动率未扩张；波动率扩张但方向反转（突破方向与后续趋势相反）。`
- **注册插件**: `内置/待注册`

### 2.123 波动率策略
#### 【FactorCard】`波动率收敛开仓`
- **公式/逻辑**: 当过去20日已实现波动率跌至历史第20百分位数以下时,在价格突破指定百分比时建立方向性头寸。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `vol_lookback_days`: default=20, low=10, high=60 (float)
  - `vol_low_quantile`: default=0.2, low=0.05, high=0.5 (float)
  - `breakout_pct`: default=0.02, low=0.005, high=0.05 (float)
  - `holding_days`: default=10, low=3, high=30 (float)
- **适用状态**: `低波动率收缩蓄势市`
- **失效条件**: `高波动趋势延续(隐含波动率陡升造成权益曲线下压);突发事件导致的非平稳放量(不是正常突破)。`
- **注册插件**: `内置/待注册`

### 2.124 波动率自适应风险出场
#### 【FactorCard】`ATR分位数自适应初始止损`
- **公式/逻辑**: 把当前ATR在过去N根K线中的分位数排名线性映射为止损宽度乘数：高波动区自动放宽以避开噪声扫损，低波动区收紧以提高盈亏比；入场用简单唐奇安突破，以隔离出场变量单独研究。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `entry_breakout_len`: default=20, low=10, high=60 (float)
  - `atr_period`: default=14, low=7, high=28 (float)
  - `rank_window`: default=120, low=40, high=252 (float)
  - `mult_at_rank_low`: default=1.0, low=0.5, high=2.0 (float)
  - `mult_at_rank_high`: default=3.0, low=1.5, high=5.0 (float)
- **适用状态**: `波动率均值回复、无结构性跳变的常态市`
- **失效条件**: `黑天鹅或政策冲击导致波动率中枢整体跳变时分位数锚定滞后失真；缓慢阴跌的单边磨损行情会连续触发收紧后的止损形成钝刀亏损`
- **注册插件**: `内置/待注册`

### 2.125 波动率自适应风险控制
#### 【FactorCard】`波动率分位数动态止损`
- **公式/逻辑**: 计算滚动ATR在历史分位数中的位置，高分位（波动率高于历史75%分位）时扩大止损容忍波动，低分位（低于25%分位）时收紧止损捕捉突破。本质是用波动率统计分布校准每笔交易的风险预算。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `atr_lookback`: default=60, low=20, high=120 (float)
  - `percentile_high`: default=0.75, low=0.65, high=0.85 (float)
  - `percentile_low`: default=0.25, low=0.15, high=0.35 (float)
  - `stop_mult_high_vol`: default=3.0, low=2.0, high=5.0 (float)
  - `stop_mult_low_vol`: default=1.5, low=1.0, high=2.5 (float)
  - `atr_period`: default=14, low=10, high=20 (float)
- **适用状态**: `任何趋势方向，但波动率分布具有明显的regime特征（低→高→低的聚类周期）`
- **失效条件**: `波动率分布平坦无regime特征时（如某些低波动小盘股），分位数调整无意义；regime切换过快导致止损调整滞后`
- **注册插件**: `内置/待注册`

### 2.126 波动率衰减检测
#### 【FactorCard】`波动率脉冲衰减退出`
- **公式/逻辑**: 突破入场后跟踪滚动实现波动率，当当前波动率降至入场日波动率的某一比例以下时，说明驱动行情的能量已衰减，提前离场而非等到固定止损/止盈。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `breakout_window`: default=20, low=10, high=40 (float)
  - `atr_lookback`: default=14, low=7, high=21 (float)
  - `vol_expansion_mult`: default=1.3, low=1.0, high=2.0 (float)
  - `rolling_vol_window`: default=5, low=3, high=10 (float)
  - `decay_ratio`: default=0.4, low=0.2, high=0.7 (float)
  - `max_hold_days`: default=15, low=5, high=30 (float)
- **适用状态**: `高波动突破延续市——价格因事件或动量突破后，波动率脉冲逐步收敛，行情在脉冲余温中延续`
- **失效条件**: `假突破市（突破当日波动率极高但次日即回落，信号滞后导致亏损）；低波动假窄幅突破（入场波动率本身偏低，衰减阈值不触发）`
- **注册插件**: `内置/待注册`

### 2.127 波动率过滤 / 区间回归
#### 【FactorCard】`ATR带过滤反转`
- **公式/逻辑**: 仅在ATR低于其长期中位数(波动率收缩)时做均值回归：价格触及布林带外轨且ATR偏低则逆势入场，目标位为中轨，波动率放大时全部空仓。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `atr_period`: default=14, low=7, high=30 (float)
  - `atr_filter_lookback`: default=100, low=50, high=200 (float)
  - `atr_filter_quantile`: default=0.5, low=0.3, high=0.8 (float)
  - `bb_period`: default=20, low=10, high=40 (float)
  - `bb_entry_mult`: default=2.0, low=1.5, high=3.0 (float)
  - `take_profit_atr`: default=1.0, low=0.5, high=2.0 (float)
  - `stop_atr`: default=1.5, low=1.0, high=3.0 (float)
- **适用状态**: `高流动性、低波动、有清晰上下边界的区间震荡市`
- **失效条件**: `波动率突然放大进入单边行情时逆势做单会持续亏损；趋势市中被突破后反转单被套；ATR过滤失效(结构性波动上升)时信号频次骤减甚至空仓错过行情。`
- **注册插件**: `内置/待注册`

### 2.128 波动率过滤趋势跟踪
#### 【FactorCard】`ATR波动率扩张突破`
- **公式/逻辑**: 仅当波动率处于扩张状态（ATR站上N期均值一定倍数）时才允许执行突破开仓，过滤低波动骗线；持仓中以ATR移动止损跟随。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `atr_period`: default=14, low=5, high=30 (float)
  - `vol_expand_period`: default=20, low=10, high=60 (float)
  - `vol_expand_mult`: default=1.2, low=1.0, high=2.0 (float)
  - `entry_high_period`: default=20, low=10, high=60 (float)
  - `trail_atr_mult`: default=2.5, low=1.0, high=5.0 (float)
- **适用状态**: `高波动扩张市：波动率放大驱动趋势启动，走出放量主升/主跌段`
- **失效条件**: `低波慢牛或波动率长期收敛市，过滤器导致长期空仓踏空；波动率见顶后的剧烈反转市，追高即接盘。`
- **注册插件**: `内置/待注册`

### 2.129 流动性 / 订单流微观结构
#### 【FactorCard】`LiqDepthImbalance_v1`
- **公式/逻辑**: ts_zscore((depth_bid_5 - depth_ask_5) / (depth_bid_5 + depth_ask_5 + 1e-9), 96) * (1 - ts_rank(spread_bps, 96))
- **数据依赖**: `['depth_bid_5', 'depth_ask_5', 'spread_bps', 'closes']`
- **参数范围**:
  - `z_window`: default=96, low=20, high=500 (int)
  - `spread_rank_window`: default=96, low=20, high=500 (int)
  - `eps`: default=1e-09, low=1e-12, high=0.001 (float)
- **适用状态**: `['trend_up', 'trend_down', 'vol_squeeze']`
- **失效条件**: `盘口 spoofing、价差骤扩、深度数据延迟或撮合稀疏；趋势加速后深度失衡可能被大单反向吸收。`
- **注册插件**: `内置/待注册`

### 2.130 流动性/资金流 (Liquidity / Flow Defense)
#### 【FactorCard】`资金流防守减仓`
- **公式/逻辑**: 监控ETF资金净流出和市场宽度（下跌家数比）判断流动性压力，当资金持续外流且市场宽度恶化时主动减仓或对冲，仅在资金回流时恢复仓位。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `outflow_days`: default=5, low=3, high=10 (float)
  - `outflow_pct_threshold`: default=-0.02, low=-0.05, high=-0.01 (float)
  - `breadth_threshold`: default=0.35, low=0.25, high=0.45 (float)
  - `hedge_ratio`: default=0.5, low=0.3, high=0.8 (float)
  - `recovery_days`: default=3, low=1, high=7 (float)
- **适用状态**: `流动性收紧/资金外流期（ETF连续净流出、VIX上升、市场宽度收缩、信用利差走阔）`
- **失效条件**: `流动性宽松但趋势反转（资金回流信号滞后导致踏空反弹）、高波动但无流动性危机（VIX上升但非系统性风险，减仓错过波动收益）`
- **注册插件**: `内置/待注册`

### 2.131 流动性动量
#### 【FactorCard】`流动性动量衰减`
- **公式/逻辑**: 在成交量放大且价格动量为正时入场做多，当量能萎缩或价量背离时减仓或退出，利用资金流向判断趋势可持续性。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `volume_ma_period`: default=20, low=10, high=40 (float)
  - `volume_ratio_entry`: default=1.5, low=1.2, high=2.0 (float)
  - `momentum_period`: default=10, low=5, high=20 (float)
  - `divergence_lookback`: default=5, low=3, high=10 (float)
  - `trailing_stop_atr_mult`: default=2.5, low=1.5, high=4 (float)
- **适用状态**: `放量趋势市（上涨伴随成交量递增、资金持续流入、市场参与度高且情绪偏乐观）`
- **失效条件**: `无量阴跌或放量暴跌的极端行情中价量关系失效；操纵市场中量能信号被人为制造而失真`
- **注册插件**: `内置/待注册`

### 2.132 流动性差异 / 订单流微观结构
#### 【FactorCard】`LiqDivergenceReversion_v1`
- **公式/逻辑**: zscore(taker_delta / (volume + eps), 24) - zscore(cvd_norm, 96)
- **数据依赖**: `['taker_delta', 'cvd_norm', 'volumes']`
- **参数范围**:
  - `lookback_short`: default=24, low=4, high=96 (int)
  - `lookback_long`: default=96, low=24, high=288 (int)
  - `eps`: default=1e-09, low=1e-12, high=1e-06 (float)
- **适用状态**: `['vol_squeeze']`
- **失效条件**: `强趋势中 CVD 与 taker_delta 同步扩张，订单流持续单向；高成交量突破导致均值回归失效。`
- **注册插件**: `内置/待注册`

### 2.133 流动性扫荡+CVD背离
#### 【FactorCard】`扫荡背离反转`
- **公式/逻辑**: 价格扫荡关键支撑/阻力区域后，CVD与价格形成背离（价格创新低但CVD未创新低），确认反转方向入场做均值回归。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=50, low=20, high=100 (float)
  - `sweep_wick_ratio`: default=0.6, low=0.4, high=0.8 (float)
  - `cvd_divergence_pct`: default=0.3, low=0.1, high=0.5 (float)
  - `confirmation_bars`: default=3, low=1, high=8 (float)
  - `hold_bars`: default=15, low=5, high=40 (float)
  - `stop_at_sweep_extreme`: default=True, low=False, high=True (float)
- **适用状态**: `区间震荡市，价格在明确的水平支撑阻力区间内运行，流动性集中在区间两端`
- **失效条件**: `强趋势突破市或高波动新闻驱动行情，扫荡后价格不回归而是沿突破方向单边运行`
- **注册插件**: `内置/待注册`

### 2.134 流动性清扫与吸收
#### 【FactorCard】`双侧清扫反转`
- **公式/逻辑**: 识别价格同时扫过近期高点和低点形成的双侧流动性猎杀（震仓），在双侧清扫完成且价格回到区间中部后，朝清扫前的方向入场。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `sides`: default=2, low=1, high=2 (float)
  - `max_sweep_interval`: default=5, low=3, high=15 (float)
  - `sweep_threshold`: default=0.002, low=0.001, high=0.005 (float)
  - `absorption_window`: default=3, low=2, high=7 (float)
  - `atr_filter_mult`: default=1.5, low=1.0, high=2.5 (float)
- **适用状态**: `窄幅盘整市，价格在小范围内波动，上下两侧均有密集止损单分布`
- **失效条件**: `波动率突然放大突破盘整区间，双侧清扫演变为单侧突破，策略在假突破行情中连续亏损`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`吸收突破确认入场`
- **公式/逻辑**: 在关键水平位反复清扫流动性后，观察最后一次清扫是否伴随价格吸收（长影线/内包K线），确认吸收后顺方向突破入场，捕捉清扫后的真正趋势启动。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `sweep_count_min`: default=3, low=2, high=5 (float)
  - `absorption_candle_ratio`: default=0.3, low=0.15, high=0.5 (float)
  - `breakout_atr_mult`: default=0.5, low=0.3, high=1.0 (float)
  - `consolidation_max_bars`: default=30, low=15, high=60 (float)
  - `volume_confirm_mult`: default=1.5, low=1.0, high=2.5 (float)
- **适用状态**: `趋势启动前的蓄力阶段，主力反复清扫散户止损后完成吸筹/派发，即将选择方向`
- **失效条件**: `反复清扫后市场进入长时间横盘，吸收信号无法转化为突破，资金占用成本过高`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`流动性缺口吸收入场`
- **公式/逻辑**: 当价格快速清扫流动性后在某价位出现成交量骤降但价格不再推进，表明卖方/买方力量被吸收，在吸收区域设置限价单入场。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `volume_drop_pct`: default=0.4, low=0.2, high=0.6 (float)
  - `price_stall_bars`: default=3, low=2, high=8 (float)
  - `trend_ma_period`: default=50, low=20, high=100 (float)
  - `sweep_min_range_mult`: default=0.5, low=0.3, high=1.0 (float)
  - `stop_atr_mult`: default=1.0, low=0.5, high=2.0 (float)
- **适用状态**: `趋势中的回调或反弹阶段，大趋势方向明确但短期出现流动性清扫回调`
- **失效条件**: `回调演变为趋势反转，吸收区被有效跌破且伴随放量，说明吸收失败`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`清扫回缩入场`
- **公式/逻辑**: 价格快速扫过关键流动性区域（前高/前低/订单簿密集区）后迅速回缩，在回缩确认后反向入场，捕捉流动性猎杀后的均值回归。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `sweep_ratio`: default=0.003, low=0.001, high=0.008 (float)
  - `retract_pct`: default=0.5, low=0.3, high=0.75 (float)
  - `lookback_bars`: default=20, low=10, high=50 (float)
  - `entry_confirm_bars`: default=2, low=1, high=5 (float)
  - `rr_ratio`: default=2.0, low=1.5, high=4.0 (float)
- **适用状态**: `区间震荡市/盘整末期，价格在已知支撑阻力间运行，存在大量止损单堆积的明显水平位`
- **失效条件**: `当市场转入单边趋势或波动率持续扩大时，清扫后不再回缩而是直接突破，策略频繁止损失效`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`级联清扫过滤入场`
- **公式/逻辑**: 在多个时间框架上等待流动性清扫同时发生（高时间框架扫大级别流动性+低时间框架扫小级别流动性），双重确认后入场，提高胜率。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `htf_sweep_confirm`: default=True, low=0, high=1 (float)
  - `htf_lookback`: default=100, low=50, high=200 (float)
  - `ltf_lookback`: default=20, low=10, high=40 (float)
  - `time_sync_bars`: default=10, low=5, high=20 (float)
  - `min_liquidity_pool`: default=3, low=2, high=6 (float)
- **适用状态**: `关键价位附近的高波动等待期，市场等待方向选择，各周期流动性位对齐`
- **失效条件**: `不同时间框架给出矛盾信号（高周期看多但低周期持续扫多头流动性），多TF失效`
- **注册插件**: `内置/待注册`

### 2.135 流动性状态策略(Liquidity Regime)
#### 【FactorCard】`成交量能趋同确认`
- **公式/逻辑**: 以成交量能(相对均量倍率)与价格发散度共同刻画流动性水位，量能放大且价差收敛时判定流动性充裕并放大敞口，量能萎缩时降杠杆避险，本质是‘流动性状态决定可承受风险大小’。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `vol_ma_period`: default=20, low=10, high=60 (float)
  - `vol_surge_mult`: default=1.5, low=1.2, high=3.0 (float)
  - `liquidity_scale`: default=0.1, low=0.05, high=0.2 (float)
  - `open_interest_lookback`: default=5, low=2, high=15 (float)
  - `size_scale_max`: default=1.5, low=1.0, high=3.0 (float)
- **适用状态**: `流动性充裕且参与者活跃的普涨/主升浪状态(放量上攻、买卖盘深度佳)`
- **失效条件**: `量能虚增的操纵或对倒、流动性‘虚假充裕’；以及极端缩量阴跌与流动性踩踏中成交量信号滞后，敞口来不及收缩导致尖峰回撤。`
- **注册插件**: `内置/待注册`

### 2.136 流动性耗尽回补
#### 【FactorCard】`墙后深度不对称反转`
- **公式/逻辑**: 被动挂单墙被消耗后，买卖两侧的挂单深度出现显著不对称(一侧被掏空而另一侧完整)，利用这种不对称度量作为入场信号，在深度薄侧的反向交易等待回补。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `asymmetry_ratio`: default=3.0, low=1.5, high=8.0 (float)
  - `post_wall_window_sec`: default=30, low=5, high=120 (float)
  - `min_wall_history_count`: default=5, low=2, high=20 (float)
  - `fade_entry_displacement_bps`: default=12, low=3, high=50 (float)
  - `reversion_partial_take_pct`: default=50, low=20, high=80 (float)
- **适用状态**: `均值回归市场，存在大资金反复在固定价位设置被动墙进行吸筹或出货`
- **失效条件**: `突发新闻驱动的单边行情中，深度不对称会持续加剧而非回归`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`大单墙耗尽反转`
- **公式/逻辑**: 检测某一价位的被动大单(冰山单/限价墙)被完全吃穿后，价格因流动性真空产生瞬时单向偏移，在偏移幅度超过阈值时反向入场，等待流动性回补使价格回归。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `wall_min_size`: default=50, low=10, high=500 (float)
  - `exhaustion_confirm_pct`: default=95, low=80, high=100 (float)
  - `vacuum_entry_offset_bps`: default=15, low=3, high=50 (float)
  - `reversion_target_bps`: default=25, low=5, high=80 (float)
  - `reversion_timeout_sec`: default=120, low=10, high=600 (float)
- **适用状态**: `区间震荡市，价格在明确的支撑/阻力位附近反复运行，存在大量被动挂单`
- **失效条件**: `强趋势市中被动大单耗尽仅是趋势延续的一步，反向交易会被持续击穿`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`挂单密度衰减预警`
- **公式/逻辑**: 持续监控盘口两侧被动挂单密度，当一侧密度衰减至近期均值的低比例时，预判该侧即将出现流动性真空，提前在真空方向反向布局。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `density_lookback_sec`: default=300, low=60, high=1800 (float)
  - `decay_threshold`: default=0.4, low=0.15, high=0.7 (float)
  - `entry_side`: default=opposite, low=opposite, high=opposite (float)
  - `position_hold_sec`: default=60, low=5, high=300 (float)
  - `min_book_depth_usd`: default=100000, low=10000, high=1000000 (float)
- **适用状态**: `低波动整理市，做市商和机构限价单稳定存在，盘口密度有周期性特征`
- **失效条件**: `高波动事件(如爆仓潮、宏观消息)导致全市场做市商同时撤单，密度信号失真`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`流动性真空深度扫描`
- **公式/逻辑**: 在大单耗尽事件触发后，立即扫描耗尽方向后方的订单簿深度；若深度低于正常水平的特定比例，确认流动性真空已形成，反向交易获取真空回补利润。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `post_exhaustion_depth_ratio`: default=0.3, low=0.05, high=0.6 (float)
  - `normal_depth_window_sec`: default=600, low=120, high=3600 (float)
  - `entry_price_displacement_bps`: default=10, low=2, high=40 (float)
  - `take_profit_bps`: default=30, low=5, high=100 (float)
  - `max_hold_sec`: default=300, low=30, high=1800 (float)
- **适用状态**: `常规流动性市场，偶尔出现单侧被动大单集群被集中消耗的事件`
- **失效条件**: `结构性流动性撤退(如交易所维护、做市商集体离场)期间真空不会回补`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`耗尽后价差跳变回补`
- **公式/逻辑**: 大单被动耗尽瞬间导致做市商撤退、bid-ask价差急剧扩大，检测价差从正常水平跳变至异常水平后的回归过程，在价差最宽时入场做多波动率并在价差收窄时获利。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `spread_normal_percentile`: default=50, low=20, high=80 (float)
  - `spread_spike_percentile`: default=95, low=85, high=99 (float)
  - `spread_squeeze_target_pctile`: default=40, low=10, high=60 (float)
  - `spread_lookback_trades`: default=500, low=100, high=2000 (float)
  - `min_trade_intensity`: default=50, low=10, high=200 (float)
- **适用状态**: `正常做市环境，做市商活跃，价差通常稳定在窄幅区间`
- **失效条件**: `做市商长期离场或交易所流动性规则变更导致价差中枢永久性抬升`
- **注册插件**: `内置/待注册`

### 2.137 流动性风控 / 危机自适应出场
#### 【FactorCard】`流动性冲击紧急缩损`
- **公式/逻辑**: 实时监控买卖价差和成交深度作为流动性代理指标，当价差异常扩大或深度骤降时（流动性冲击信号触发），立即将止损从正常水位大幅收缩至近场，以牺牲胜率换取极端行情下的本金保护。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `spread_zscore_threshold`: default=3.0, low=2.0, high=5.0 (float)
  - `volume_depth_drop_pct`: default=50, low=30, high=70 (float)
  - `normal_sl_atr_mult`: default=2.0, low=1.5, high=3.0 (float)
  - `emergency_sl_atr_mult`: default=0.5, low=0.3, high=1.0 (float)
  - `monitor_window_seconds`: default=60, low=30, high=120 (float)
- **适用状态**: `正常交易环境伴随偶发流动性事件（市场整体可交易，但盘中可能出现突发的流动性枯竭）`
- **失效条件**: `流动性持续恶化的极端市场（如全市场熔断前夕），止损收缩后在极端滑点下仍无法按预期价格成交，止损形同虚设。`
- **注册插件**: `内置/待注册`

### 2.138 清算动量
#### 【FactorCard】`LiquidityCascade_Z`
- **公式/逻辑**: liq_z = (close_1h - ts_max(high_1h, 24)) / ts_std(ts_returns(close_1h, 24), 24); trigger = (liq_z >= 1.5 or fundingRate_2h >= 0.02) and (liq_z >= 0 or close_1h >= ts_ma(close_1h, 24))
- **数据依赖**: `['closes_1h', 'highs_1h', 'fundingRate_2h']`
- **参数范围**:
  - `lookbacks`: default=24, low=12, high=48 (int)
  - `z_threshold`: default=1.5, low=0.5, high=3.0 (float)
- **适用状态**: `vol_expand,trend_up,trend_down`
- **失效条件**: `突发消息或灰盘导致流动性枯竭，Z分数放大但无法延续。`
- **注册插件**: `内置/待注册`

### 2.139 清算特征/非理性脉冲
#### 【FactorCard】`清算瀑布放量耗竭与V型反转`
- **公式/逻辑**: wick_ratio > thr && volume > SMA(volume, n)*mult
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `vol_climax_mult`: default=3.5, low=2.0, high=6.0 (float)
  - `range_atr_mult`: default=3.0, low=1.8, high=5.5 (float)
  - `rebound_lookback`: default=12, low=4, high=36 (float)
  - `v_reclaim_ratio`: default=0.5, low=0.3, high=0.8 (float)
  - `max_hold_bars`: default=8, low=3, high=24 (float)
- **适用状态**: `恐慌恐慌踩踏底、极端宏观事件冲击后的流动性断崖清算，或高杠杆合约的瞬时插针洗盘`
- **失效条件**: `系统性不可逆崩溃（协议破产、稳定币脱锚、交易所停止提现等导致买盘彻底消失的死循环）；清算第二波再度放量击穿耗竭 K 线极值`
- **注册插件**: `trading/agent/signals_custom/liquidation_spike_rejection_v1.py`

### 2.140 状态切换/元出场架构
#### 【FactorCard】`快慢ATR比率状态门控双模出场`
- **公式/逻辑**: 以r=ATR(短)/ATR(长)作即时波动状态探针并加滞回带防抖：r超阈切入快速离场模式（紧trailing+短时限持仓），r低位切入宽松追踪模式，让出场模块本身随状态切换而非单参数硬扛全状态。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `atr_fast`: default=5, low=3, high=10 (float)
  - `atr_slow`: default=48, low=20, high=96 (float)
  - `ratio_switch`: default=1.35, low=1.1, high=1.8 (float)
  - `hysteresis`: default=0.1, low=0.02, high=0.3 (float)
  - `tight_trail_mult`: default=1.2, low=0.6, high=2.0 (float)
  - `loose_trail_mult`: default=3.0, low=2.0, high=4.5 (float)
  - `fast_time_stop_bars`: default=10, low=3, high=24 (float)
- **适用状态**: `波动率聚集显著、快慢比率可清晰分离状态的持续性行情`
- **失效条件**: `比率在切换带附近高频抖动引发模式乒乓、成本吞噬；数据缺口或异常插值使比率尖峰导致错误切换（故限24小时连续交易的crypto）`
- **注册插件**: `内置/待注册`

### 2.141 状态识别
#### 【FactorCard】`波动率聚类状态切换`
- **公式/逻辑**: 用ATR的自相关系数检测波动率聚类状态，聚类强时持仓跟踪趋势，聚类弱(波动率无记忆)时缩短持仓并收紧出场。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `atr_period`: default=14, low=7, high=21 (float)
  - `autocorr_lookback`: default=40, low=20, high=80 (float)
  - `autocorr_threshold`: default=0.3, low=0.1, high=0.5 (float)
  - `strong_regime_tp`: default=3.0, low=1.5, high=5.0 (float)
  - `strong_regime_sl`: default=1.5, low=0.8, high=2.5 (float)
  - `weak_regime_tp`: default=1.0, low=0.5, high=2.0 (float)
  - `weak_regime_sl`: default=0.5, low=0.3, high=1.0 (float)
  - `min_hold_bars`: default=3, low=1, high=8 (float)
- **适用状态**: `聚类强态(高自相关)→趋势可延续；聚类弱态(低自相关)→市场方向不明，需快进快出`
- **失效条件**: `自相关系数估计样本不足导致误判、regime切换频繁产生whipsaw、尾部风险事件绕过状态检测`
- **注册插件**: `内置/待注册`

### 2.142 相对强弱
#### 【FactorCard】`相对强弱RS加权组合`
- **公式/逻辑**: 以标的相对基准指数的RS(相对强弱)比值及其趋势为权重依据，RS高于阈值且上行的标的获得更高配置权重，基准弱势时降仓，实现动态风险预算。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `rs_period`: default=90, low=20, high=250 (float)
  - `rs_entry_threshold`: default=1.0, low=0.8, high=1.5 (float)
  - `rs_slope_period`: default=20, low=5, high=60 (float)
  - `max_weight`: default=0.4, low=0.2, high=1.0 (float)
  - `rebalance_days`: default=20, low=5, high=60 (float)
- **适用状态**: `加密货币合约（多空双向）`
- **失效条件**: `无明显失效条件`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`RS比率突破确认`
- **公式/逻辑**: 计算标的相对基准的RS比率，只有RS比率突破自身通道且价格同时创阶段新高时才做多，确认真正的赢家而非超跌反弹。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `rs_period`: default=20, low=10, high=60 (float)
  - `rs_break_period`: default=20, low=10, high=60 (float)
  - `price_high_period`: default=55, low=20, high=120 (float)
  - `min_rs_threshold`: default=1.0, low=0.9, high=1.5 (float)
  - `rebalance_period`: default=10, low=5, high=40 (float)
- **适用状态**: `结构性分化市：指数横盘或慢牛，板块/币种间强弱分化明显但呈持续格局`
- **失效条件**: `普涨普跌的齐涨齐跌市，RS比率失真丧失区分度；风格剧烈切换期强弱反转，突破立刻被证伪。`
- **注册插件**: `内置/待注册`

### 2.143 突破
#### 【FactorCard】`布林带上轨突破`
- **公式/逻辑**: 收盘突破布林上轨顺势做多，跌回中轨离场
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `n`: default=20, low=10, high=100 (float)
  - `k`: default=2.0, low=1.0, high=3.0 (float)
- **适用状态**: `加密货币合约（多空双向）`
- **失效条件**: `无明显失效条件`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`布林带波动率收缩 (Squeeze) 突破`
- **公式/逻辑**: 当布林带带宽收缩至低位（波动率极低压缩）后，收盘价放量突破上轨顺势做多，跌破中轨立即止损离场，规避高位宽幅震荡期的频繁假突破磨损
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `n`: default=30, low=15, high=60 (float)
  - `k`: default=2.2, low=1.5, high=3.0 (float)
  - `tp`: default=0.04, low=0.02, high=0.08 (float)
- **适用状态**: `低波动盘整后突破`
- **失效条件**: `带宽未压缩时的无序毛刺`
- **注册插件**: `内置/待注册`

### 2.144 突破/波动率收缩(VCP)
#### 【FactorCard】`财报前波动收缩突破`
- **公式/逻辑**: 财报临近时历史波动率收敛至极窄区间(布林带宽压缩)，一旦放量突破窄带上沿，视为被压抑能量释放，顺势追入。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `bandwidth_pct`: default=0.1, low=0.04, high=0.2 (float)
  - `breakout_atr_mult`: default=2.0, low=1.0, high=3.5 (float)
  - `volume_mult`: default=1.5, low=1.0, high=3.0 (float)
  - `days_before_earnings`: default=10, low=3, high=30 (float)
- **适用状态**: `财报季前低波动蓄势、突破后进入高波动趋势启动期的市场`
- **失效条件**: `财报结果不及预期导致向下假突破、或整体市场高波动无序状态使突破信号噪音化(突破后立即反向)`
- **注册插件**: `内置/待注册`

### 2.145 突破确认
#### 【FactorCard】`唐奇安通道突破确认`
- **公式/逻辑**: 收盘价突破N日最高价且成交量放大至M日均量的倍数时入场，跌破K日最低价离场，用量能确认突破有效性，过滤假突破。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `entry_period`: default=20, low=10, high=60 (float)
  - `exit_period`: default=10, low=5, high=40 (float)
  - `volume_mult`: default=1.5, low=1.0, high=3.0 (float)
  - `vol_ma_period`: default=20, low=5, high=60 (float)
  - `atr_stop_mult`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `加密货币合约（多空双向）`
- **失效条件**: `无明显失效条件`
- **注册插件**: `内置/待注册`

### 2.146 突破策略
#### 【FactorCard】`ATR波动率突破`
- **公式/逻辑**: 当价格突破N日ATR通道上沿且成交量/波动率放大时入场，捕捉行情启动的动量。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `channel_period`: default=20, low=10, high=50 (float)
  - `atr_period`: default=14, low=7, high=30 (float)
  - `atr_mult`: default=2, low=1, high=4 (float)
  - `vol_filter_pct`: default=80, low=50, high=95 (float)
- **适用状态**: `高波动/趋势启动市（波动率扩张、突破有效性高）`
- **失效条件**: `低波动窄幅震荡市（突破后迅速回落形成假突破，止损频繁触发）`
- **注册插件**: `内置/待注册`

### 2.147 突破趋势跟踪
#### 【FactorCard】`唐奇安通道突破`
- **公式/逻辑**: 收盘价突破前N期最高价开多、跌破前N期最低价开空，以ATR倍数设初始止损与加仓点，捕捉趋势启动后的主升段。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `entry_period`: default=20, low=10, high=60 (float)
  - `exit_period`: default=10, low=5, high=40 (float)
  - `atr_period`: default=14, low=5, high=30 (float)
  - `atr_stop_mult`: default=2.0, low=1.0, high=4.0 (float)
  - `atr_add_mult`: default=1.0, low=0.5, high=2.5 (float)
  - `vol_expand_mult`: default=1.2, low=0.8, high=2.0 (float)
- **适用状态**: `趋势初期及单边强趋势市：突破后动能持续、回调温和`
- **失效条件**: `区间震荡市高频假突破，止损被反复扫掉；低波动收敛行情中突破中途熄火，连续小亏损累积。`
- **注册插件**: `内置/待注册`

### 2.148 结构判定/出场纪律
#### 【FactorCard】`二探收盘守位纪律`
- **公式/逻辑**: 关键位有效性只认收盘确认：盘中破位但收盘收回=猎杀止损型无效破位（洗盘）；同一价位区间两次测试且收盘守住=支撑/阻力确认（二探定势）。【用途限定】状态转换判定与持仓出场约束（防被猎杀洗出正确仓位）——它本身不是触发器，入场触发交给事件类信号，本规则作为 gate 与其配对（影线进、收盘守）。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `retest_window`: default=30, low=10, high=96 (float)
  - `zone_atr`: default=0.5, low=0.2, high=1.5 (float)
  - `confirm_bars`: default=2, low=1, high=4 (float)
- **适用状态**: `震荡区间、关键水平结构位；单边急行情中确认滞后是其代价而非缺陷`
- **失效条件**: `对高噪声低流动性标的的盘中决策不适用；'两次测试'的时间窗与区间宽度必须参数化否则语义含糊；不构成普适教条——收盘突破本身也是合法触发方式，只是归状态层管辖`
- **注册插件**: `内置/待注册`

### 2.149 统计均值回归(乖离率)
#### 【FactorCard】`Z分数乖离回归`
- **公式/逻辑**: 计算价格相对均线的 Z 分数,当 |Z| 超过阈值且 ATR 波动率处于中低分位(波动是噪声而非信号)时,认定偏离为情绪超调,做回归至均线的交易。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `ma_period`: default=20, low=10, high=60 (float)
  - `z_entry`: default=2.0, low=1.5, high=3.5 (float)
  - `z_exit`: default=0.5, low=0.0, high=1.0 (float)
  - `vol_percentile_max`: default=80, low=50, high=95 (float)
  - `vol_lookback`: default=120, low=40, high=250 (float)
  - `max_hold_bars`: default=15, low=3, high=40 (float)
- **适用状态**: `高波动但无方向性的市场、事件驱动后的情绪超调阶段`
- **失效条件**: `基本面/叙事驱动的持续性行情中,偏离是增量信息而非噪声,Z 分数长期钝化、回归不出现;波动率处于高分位且与趋势同向时失效。`
- **注册插件**: `内置/待注册`

### 2.150 自适应元策略 (Regime-Adaptive Meta)
#### 【FactorCard】`双模自适应切换`
- **公式/逻辑**: 用ADX判断当前市场是否处于趋势状态：趋势期自动切换为趋势跟踪模式，震荡期切换为均值回归模式，实现攻守切换。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `adx_period`: default=14, low=10, high=21 (float)
  - `adx_trend_threshold`: default=25, low=20, high=30 (float)
  - `trend_ema_fast`: default=20, low=10, high=30 (float)
  - `trend_ema_slow`: default=60, low=40, high=100 (float)
  - `revert_rsi_period`: default=14, low=7, high=21 (float)
  - `revert_rsi_trigger`: default=30, low=20, high=40 (float)
- **适用状态**: `自适应：趋势市（ADX>阈值→趋势跟踪模式，进攻）与震荡市（ADX<阈值→均值回归模式，防守）自动切换`
- **失效条件**: `regime震荡期（ADX反复穿越阈值导致模式频繁切换，产生大量切换成本和假信号）、极端黑天鹅（两种模式同时失效，如闪崩跳空）`
- **注册插件**: `内置/待注册`

### 2.151 自适应混合
#### 【FactorCard】`波动率状态切换`
- **公式/逻辑**: 用近期波动率相对于长期波动率的比值判断市场状态：低波动时做趋势跟随，高波动时做均值回归，实现攻守切换。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `vol_lookback_short`: default=10, low=5, high=20 (float)
  - `vol_lookback_long`: default=60, low=40, high=120 (float)
  - `vol_ratio_threshold`: default=1, low=0.7, high=1.5 (float)
  - `trend_ma_period`: default=50, low=20, high=100 (float)
  - `mean_revert_bb_std`: default=2, low=1.5, high=2.5 (float)
- **适用状态**: `复合状态（低波动时的趋势市执行进攻逻辑，高波动时的震荡市执行防守逻辑，状态边界需要平滑过渡）`
- **失效条件**: `波动率信号滞后导致状态切换时点过晚；长期处于单一极端状态（持续高波动或持续低波动）使得切换逻辑空转`
- **注册插件**: `内置/待注册`

### 2.152 自适应趋势
#### 【FactorCard】`自适应均线趋势`
- **公式/逻辑**: 用ATR动态调整移动平均线周期：趋势明确时缩短周期紧跟趋势，震荡时拉长周期过滤噪音，只在方向明确时入场。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `base_ma_period`: default=30, low=15, high=60 (float)
  - `atr_period`: default=14, low=7, high=25 (float)
  - `atr_multiplier`: default=0.5, low=0.2, high=1.0 (float)
  - `min_ma_period`: default=10, low=5, high=20 (float)
  - `max_ma_period`: default=80, low=50, high=150 (float)
  - `entry_atr_stop_mult`: default=2, low=1, high=3 (float)
- **适用状态**: `中等趋势市至强趋势市（趋势存在但并非一帆风顺，中间有正常回调和洗盘，需要过滤假信号）`
- **失效条件**: `急速V型反转中ATR滞后导致均线调整过慢错过反转；长期窄幅横盘中ATR极小导致均线过度敏感产生大量假信号`
- **注册插件**: `内置/待注册`

### 2.153 蜡烛图形态
#### 【FactorCard】`关键位吞噬反转`
- **公式/逻辑**: 在经回溯确认的支撑/阻力区附近出现看涨/看跌吞没形态时反向入场；止损放形态极值外侧，止盈按风险回报比设置。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `level_lookback`: default=50, low=20, high=200 (float)
  - `zone_atr`: default=1.0, low=0.5, high=3.0 (float)
  - `min_body_ratio`: default=0.6, low=0.3, high=1.0 (float)
  - `atr_stop_mult`: default=1.5, low=0.5, high=3.0 (float)
  - `rr_mult`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `加密货币合约（多空双向）`
- **失效条件**: `无明显失效条件`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`内包线突破`
- **公式/逻辑**: 波动收敛期出现内包线(inside bar)后，价格突破其高低区间时沿突破方向入场；止损置于内包线另一侧，止盈按ATR测量波动。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `max_inside_len`: default=3, low=1, high=10 (float)
  - `min_range_atr`: default=0.3, low=0.1, high=1.0 (float)
  - `atr_stop_mult`: default=1.5, low=0.5, high=3.0 (float)
  - `rr_mult`: default=2.0, low=1.0, high=4.0 (float)
  - `filter_ema`: default=0, low=0, high=200 (float)
- **适用状态**: `加密货币合约（多空双向）`
- **失效条件**: `无明显失效条件`
- **注册插件**: `内置/待注册`

### 2.154 衍生品特征/持仓与费率
#### 【FactorCard】`持仓量激增与极端负费率轧空模型`
- **公式/逻辑**: funding_rate > thr && delta_OI > OI_thr
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'funding_rate', 'open_interest']`
- **参数范围**:
  - `oi_surge_pct`: default=0.15, low=0.05, high=0.5 (float)
  - `funding_threshold`: default=-0.0005, low=-0.002, high=-0.0001 (float)
  - `oi_window`: default=24, low=6, high=72 (float)
  - `squeeze_confirm_roc`: default=0.015, low=0.005, high=0.05 (float)
  - `sl_range_pct`: default=0.02, low=0.008, high=0.06 (float)
- **适用状态**: `长期阴跌后的盘整筑底期、横盘箱体底部，或高拥挤度做空情绪爆发的加密衍生品市场`
- **失效条件**: `标的发生实质性现货结构崩塌与代币抛售（现货无溢价且持续大单砸盘，负费率代表真实对冲而非投机过热）；资金费率在价格未启动前平稳修复至中性`
- **注册插件**: `trading/agent/signals_custom/funding_rate_extreme_reversal_v1.py`

### 2.155 订单流/微观结构
#### 【FactorCard】`CVD累积成交量差吸收与背离反转`
- **公式/逻辑**: ts_sum(taker_delta, w) / ts_sum(volume, w)
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `cvd_window`: default=24, low=6, high=96 (float)
  - `div_threshold`: default=0.35, low=0.15, high=0.8 (float)
  - `absorption_ratio`: default=2.0, low=1.2, high=5.0 (float)
  - `confirm_bars`: default=2, low=1, high=5 (float)
  - `sl_atr_mult`: default=1.2, low=0.6, high=2.5 (float)
- **适用状态**: `高流动性主流永续合约（BTC/ETH/SOL）在区间边缘、关键水平位或波段末期的吸收滞胀阶段；震荡箱体边界或趋势衰竭点`
- **失效条件**: `市场进入机构级单边强动量突破（Aggressive Momentum Regime），主动市价流以极高密度直接击穿被动深度挂单簿且 CVD 与价格同向加速；或低流动性山寨标的现货与合约基差剧烈脱节导致 Taker 数据噪声失真`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_reversal_v1.py`

### 2.156 订单流/派发识别
#### 【FactorCard】`缩量二次冲顶诱多识别`
- **公式/逻辑**: 因果安全模板：比较'过去N根最高close'与其'前M根最高close'，若前者更高而对应量能<后者×vol_ratio → 缩量二次冲顶（诱多结构），输出减仓/离场倾向。全程增量可算，无未来函数。【用途限定为减仓/离场，不开空仓】——当前插件签名无资金费率列，空头收益回测失真；funding 第八参立项后再议开空版。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `peak_n`: default=20, low=10, high=60 (float)
  - `prior_m`: default=40, low=20, high=120 (float)
  - `vol_ratio`: default=0.6, low=0.4, high=0.8 (float)
  - `min_gap_bars`: default=12, low=4, high=48 (float)
- **适用状态**: `派发期/上涨末端；逼空驱动（价涨OI不增）时置信度更高（待OI数据累积后启用该判据）`
- **失效条件**: `强趋势主升段会频繁误报，需趋势过滤或最小间隔控制换手；vol_ratio 经验值源自 BTC 案例、必须参数化跨标的搜索；与'插针测底'同源（同一作者同一批案例），通过率解读打折`
- **注册插件**: `内置/待注册`

### 2.157 订单流/流动性事件
#### 【FactorCard】`插针清算耗竭测底`
- **公式/逻辑**: 长下影+影线段放量+快速收回=杠杆清算事件的探测记录（爆仓→订单簿真空→回弹）。三种成因靠量能与收回程度判别：影线段放量且实体收回区间上沿→事件后动量做多；缩量阴针→回避不接。上影线对称版（顶部射箭）同样成立、方向相反。定位是【入场触发器】（影线管扣扳机）；市场状态判定交给收盘确认系规则（各管一段，均非绝对教条）。执行边界：引擎 t+1 开盘成交，赚的是事件后动量延续，不是影线极值价差——评估预期时勿按'抓底部'叙事设定。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `wick_body_ratio`: default=2.0, low=1.2, high=3.5 (float)
  - `vol_mult`: default=2.0, low=1.3, high=4.0 (float)
  - `reclaim_pct`: default=0.5, low=0.3, high=0.8 (float)
  - `min_gap_bars`: default=6, low=2, high=24 (float)
- **适用状态**: `长期下跌末段+波动率压缩后的恐慌插针；或关键支撑/阻力位的流动性扫荡`
- **失效条件**: `来源实证 n=6 且为事后挑选案例，仅作假设来源不作证据，一切以本引擎5年数据+置换检验为准；死市场/低流动性标的插针滑移放大数倍；连续多根同向影线说明是趋势推进而非清算，规则失效；同源框架信号间不独立，解读通过率需打折`
- **注册插件**: `内置/待注册`

### 2.158 订单流与微观结构量能族 (Order Flow & Microstructure)
#### 【FactorCard】`absorb_hold_taker_v1`
- **公式/逻辑**: 放量但实体未推进(吸收)+主动买卖流与价格反向=力竭反转，窄止损截断
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=20, high=120 (int)
  - `vol_mult`: default=2.5, low=1.5, high=5.0 (float)
  - `hold_ratio`: default=0.4, low=0.2, high=0.6 (float)
- **适用状态**: `极端脉冲行情尾段的消耗力竭`
- **失效条件**: `强趋势中消耗方短暂减速后恢复`
- **注册插件**: `trading/agent/signals_custom/absorb_hold_taker_v1.py`

#### 【FactorCard】`absorption_break_v1`
- **公式/逻辑**: 高量极小波幅=冰山吸收，吸收区被主动流方向突破时顺势入场，抓清扫后真正趋势启动
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `abs_mult`: default=2.0, low=1.3, high=4.0 (float)
- **适用状态**: `隐性冰山大单吸收后的突破启动`
- **失效条件**: `无量真实突破（无吸收铺垫）`
- **注册插件**: `trading/agent/signals_custom/absorption_break_v1.py`

#### 【FactorCard】`absorption_cvd_follow_v1`
- **公式/逻辑**: 放量但实体极小=大资金吸收对手盘，taker与CVD同向确认后跟随机构承接方向
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=80 (int)
  - `vol_mult`: default=2.0, low=1.2, high=4.0 (float)
  - `cvd_thr`: default=0.02, low=0.01, high=0.06 (float)
- **适用状态**: `趋势中回调伴随大单吸收`
- **失效条件**: `趋势衰竭期吸收后继续崩`
- **注册插件**: `trading/agent/signals_custom/absorption_cvd_follow_v1.py`

#### 【FactorCard】`absorption_fade_v1_v1`
- **公式/逻辑**: 主动流猛烈但价格反向不动=cvd背离的流动性吸收，逆向fade吃回归
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
  - `delta_mult`: default=1.5, low=0.5, high=4.0 (float)
- **适用状态**: `区间上沿派发/下沿吸筹`
- **失效条件**: `强趋势延续(主动流与价格同向)`
- **注册插件**: `trading/agent/signals_custom/absorption_fade_v1_v1.py`

#### 【FactorCard】`absorption_reversal_v1`
- **公式/逻辑**: 价格守住支撑且主动卖量大(cvd_norm负)=大户吸筹承接抛压，反转做多；对称做空
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=15, high=60 (int)
- **适用状态**: `关键支撑/阻力区吸筹派发`
- **失效条件**: `无量横盘无分歧`
- **注册插件**: `trading/agent/signals_custom/absorption_reversal_v1.py`

#### 【FactorCard】`absorption_squeeze_breakout_v1`
- **公式/逻辑**: 波动挤压+放量吸收+主动流同向=真突破，压掉假信号抓干净波段
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `compress`: default=0.5, low=0.3, high=0.7 (float)
  - `vol_mult`: default=1.8, low=1.2, high=3.0 (float)
  - `body_thr`: default=0.004, low=0.001, high=0.01 (float)
- **适用状态**: `波动挤压后放量突破`
- **失效条件**: `带宽未压缩的无序毛刺`
- **注册插件**: `trading/agent/signals_custom/absorption_squeeze_breakout_v1.py`

#### 【FactorCard】`absorption_trend_pullback_v1`
- **公式/逻辑**: 趋势中放量但实体收窄=大单吸收抛压，主动流翻正即顺势回补，吃趋势延续波段而非抄底摸顶
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `trend_win`: default=60, low=20, high=200 (int)
  - `flow`: default=12, low=5, high=40 (int)
  - `absorb_ratio`: default=0.4, low=0.2, high=0.6 (float)
- **适用状态**: `强趋势中的健康回撤(trend_up/trend_down)`
- **失效条件**: `趋势衰竭/震荡反转期`
- **注册插件**: `trading/agent/signals_custom/absorption_trend_pullback_v1.py`

#### 【FactorCard】`adaptive_pullback_entry_v1`
- **公式/逻辑**: ATR 自适应回调入场，在移动趋势中捉回撤机会
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `atr_lb`: default=14, low=7, high=28 (int)
  - `pullback_mult`: default=0.5, low=0.3, high=1.0 (float)
- **适用状态**: `趋势回调结构`
- **失效条件**: `趋势无回调直接向上/下运行时失效`
- **注册插件**: `trading/agent/signals_custom/adaptive_pullback_entry_v1.py`

#### 【FactorCard】`atr_pinbar_reject_v1`
- **公式/逻辑**: 长影线用ATR缩放而非固定比例，解决零触发并只在趋势同向共振时进，吃爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=1.5, low=0.5, high=4.0 (float)
  - `atr_n`: default=14, low=5, high=50 (int)
- **适用状态**: `恐慌插针后方向拒绝`
- **失效条件**: `窄幅无方向横盘`
- **注册插件**: `trading/agent/signals_custom/atr_pinbar_reject_v1.py`

#### 【FactorCard】`bar_count_momentum_thrust_v1`
- **公式/逻辑**: 连续同向收盘+放量=动量爆发，窄止损截断、放开止盈奔跑
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `min_bars`: default=3, low=2, high=8 (int)
  - `vol_mult`: default=1.3, low=1.0, high=3.0 (float)
- **适用状态**: `动量脉冲启动段`
- **失效条件**: `无序震荡无连续方向`
- **注册插件**: `trading/agent/signals_custom/bar_count_momentum_thrust_v1.py`

#### 【FactorCard】`bar_range_expand_flow_v1`
- **公式/逻辑**: 单根波幅显著扩张且主动流同向=突破启动，放量确认方向捕捉爆发主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=80 (int)
  - `expand`: default=1.8, low=1.3, high=3.5 (float)
- **适用状态**: `波动率由压缩向扩张过渡`
- **失效条件**: `低波动无放量毛刺行情`
- **注册插件**: `trading/agent/signals_custom/bar_range_expand_flow_v1.py`

#### 【FactorCard】`basis_divergence_fade_v1_v1`
- **公式/逻辑**: 价格新高/低但 CVD 背离 = 趋势弱化迹象，顺势退出或逆势入场
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=50, low=30, high=100 (int)
  - `dev`: default=1.5, low=1.0, high=3.0 (float)
  - `cvd_thr`: default=0.02, low=0.01, high=0.04 (float)
- **适用状态**: `vol_expand`
- **失效条件**: `价格与 CVD 同步创新高/低时失效`
- **注册插件**: `trading/agent/signals_custom/basis_divergence_fade_v1_v1.py`

#### 【FactorCard】`basis_extreme_convergence_v1`
- **公式/逻辑**: 动量z分位超限+量能确认=拥挤度极值反转；纯OHLCV合成代理basis(签名无现货列)
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `basis_lb`: default=30, low=15, high=60 (int)
  - `basis_std`: default=2.0, low=1.5, high=3.0 (float)
- **适用状态**: `现货-合约价差极端偏离`
- **失效条件**: `价差正常波动无极端值`
- **注册插件**: `trading/agent/signals_custom/basis_extreme_convergence_v1.py`

#### 【FactorCard】`basis_funding_confluence_v1_v1`
- **公式/逻辑**: 基差+资金费率同向发力+主动买卖确认=资金推动真突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `basis`: default=0.0, low=-1.0, high=1.0 (float)
  - `fund`: default=0.0, low=-0.1, high=0.1 (float)
- **适用状态**: `资金成本异向共振`
- **失效条件**: `跨所价差收敛或费率归零`
- **注册插件**: `trading/agent/signals_custom/basis_funding_confluence_v1_v1.py`

#### 【FactorCard】`basis_funding_confluence_v1_v2`
- **公式/逻辑**: 基差极值与主动买卖流同向确认跨市场套利爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=15, low=8, high=20 (int)
  - `bz`: default=120, low=80, high=200 (float)
  - `fr`: default=0.01, low=0.005, high=0.02 (float)
- **适用状态**: `溢价收敛爆发`
- **失效条件**: `跨所套利机制消失`
- **注册插件**: `trading/agent/signals_custom/basis_funding_confluence_v1_v2.py`

#### 【FactorCard】`basis_oi_crowd_v1_v1`
- **公式/逻辑**: 价格+CVD同向极端=拥挤反向,做空做多反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=15, high=60 (int)
  - `crowd_thr`: default=2.0, low=1.0, high=5.0 (float)
  - `div_lookback`: default=15, low=5, high=30 (int)
- **适用状态**: `极端拥挤/单边末段`
- **失效条件**: `趋势加速延续`
- **注册插件**: `trading/agent/signals_custom/basis_oi_crowd_v1_v1.py`

#### 【FactorCard】`basis_spread_impulse_v1`
- **公式/逻辑**: 基差/放量/主动买卖三因子共振识别真突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=20, low=10, high=60 (int)
  - `impulse`: default=0.03, low=0.005, high=0.1 (float)
- **适用状态**: `资金流冲击波`
- **失效条件**: `缺乏放量共振`
- **注册插件**: `trading/agent/signals_custom/basis_spread_impulse_v1.py`

#### 【FactorCard】`breakout_failure_reversal_v1`
- **公式/逻辑**: 假突破反向入场止损极窄目标回归区间中线高盈亏比
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=8, high=60 (int)
  - `wick_ratio`: default=0.6, low=0.3, high=1.5 (float)
- **适用状态**: `震荡区间边缘/假突破频发期`
- **失效条件**: `真突破放量延续`
- **注册插件**: `trading/agent/signals_custom/breakout_failure_reversal_v1.py`

#### 【FactorCard】`causal_test_plugin_v1`
- **公式/逻辑**: 
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `w`: default=5, low=2, high=20 (int)
- **适用状态**: `未标注`
- **失效条件**: `未标注`
- **注册插件**: `trading/agent/signals_custom/causal_test_plugin_v1.py`

#### 【FactorCard】`causal_test_plugin_v2`
- **公式/逻辑**: 
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `w`: default=5, low=2, high=20 (int)
- **适用状态**: `未标注`
- **失效条件**: `未标注`
- **注册插件**: `trading/agent/signals_custom/causal_test_plugin_v2.py`

#### 【FactorCard】`causal_test_plugin_v3`
- **公式/逻辑**: 
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `w`: default=5, low=2, high=20 (int)
- **适用状态**: `未标注`
- **失效条件**: `未标注`
- **注册插件**: `trading/agent/signals_custom/causal_test_plugin_v3.py`

#### 【FactorCard】`causal_test_plugin_v4`
- **公式/逻辑**: 
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `w`: default=5, low=2, high=20 (int)
- **适用状态**: `未标注`
- **失效条件**: `未标注`
- **注册插件**: `trading/agent/signals_custom/causal_test_plugin_v4.py`

#### 【FactorCard】`causal_test_plugin_v5`
- **公式/逻辑**: 
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `w`: default=5, low=2, high=20 (int)
- **适用状态**: `未标注`
- **失效条件**: `未标注`
- **注册插件**: `trading/agent/signals_custom/causal_test_plugin_v5.py`

#### 【FactorCard】`causal_test_plugin_v6`
- **公式/逻辑**: 
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `w`: default=5, low=2, high=20 (int)
- **适用状态**: `未标注`
- **失效条件**: `未标注`
- **注册插件**: `trading/agent/signals_custom/causal_test_plugin_v6.py`

#### 【FactorCard】`causal_test_plugin_v7`
- **公式/逻辑**: 
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `w`: default=5, low=2, high=20 (int)
- **适用状态**: `未标注`
- **失效条件**: `未标注`
- **注册插件**: `trading/agent/signals_custom/causal_test_plugin_v7.py`

#### 【FactorCard】`causal_test_plugin_v8`
- **公式/逻辑**: 
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `w`: default=5, low=2, high=20 (int)
- **适用状态**: `未标注`
- **失效条件**: `未标注`
- **注册插件**: `trading/agent/signals_custom/causal_test_plugin_v8.py`

#### 【FactorCard】`climactic_volume_exhaustion_v1`
- **公式/逻辑**: 连续方向+放量+长影=多空力竭后反转，单根止损于影线外，赔率来自恐慌/贪婪极端后的均值回归幅度
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=60 (int)
  - `vol_ratio`: default=2.0, low=1.5, high=3.0 (float)
  - `wick_lookback`: default=3, low=2, high=5 (int)
- **适用状态**: `恐慌性抛售末段或贪婪性追涨末段`
- **失效条件**: `趋势中继正常回调/反弹（无放量长影）`
- **注册插件**: `trading/agent/signals_custom/climactic_volume_exhaustion_v1.py`

#### 【FactorCard】`close_rejection_volume_confirm_v1`
- **公式/逻辑**: 影线拒绝突破区+反向放量确认=假突破反转做反向动量
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=60 (int)
  - `wick_ratio`: default=1.5, low=1.0, high=3.0 (float)
  - `min_ratio`: default=1.3, low=1.1, high=2.5 (float)
- **适用状态**: `震荡区间边缘的假突破反转`
- **失效条件**: `强趋势中沿轨道运行的突破(非假突破)`
- **注册插件**: `trading/agent/signals_custom/close_rejection_volume_confirm_v1.py`

#### 【FactorCard】`cluster_breakout_flow_v1`
- **公式/逻辑**: 识别盘整收窄区间+方向成交量共识突破；止损窄在区间边缘，趋势延续赚大波
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=10, high=80 (int)
  - `break_ratio`: default=0.02, low=0.01, high=0.05 (float)
  - `vol_ratio`: default=1.5, low=1.0, high=2.5 (float)
  - `cvd_min`: default=0.15, low=0.05, high=0.4 (float)
- **适用状态**: `横盘蓄力后方向选择`
- **失效条件**: `假突破后回落(cvd反转+量缩)`
- **注册插件**: `trading/agent/signals_custom/cluster_breakout_flow_v1.py`

#### 【FactorCard】`cvd_absorption_diverge_v1`
- **公式/逻辑**: CVD单向积累+价格横盘=主力暗中建仓，taker反向确认吸收完成，入场吃均值回归
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `abs_len`: default=20, low=8, high=40 (int)
  - `cvd_thresh`: default=0.025, low=0.01, high=0.06 (float)
  - `flat_bars`: default=6, low=3, high=12 (int)
- **适用状态**: `盘整吸筹/出货末期`
- **失效条件**: `价格已脱离盘整区间启动趋势`
- **注册插件**: `trading/agent/signals_custom/cvd_absorption_diverge_v1.py`

#### 【FactorCard】`cvd_absorption_pattern_v1`
- **公式/逻辑**: 高成交量但taker_delta萎缩=主动方力竭/被动方吸收，CVD中性偏多/空确认方向
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=15, high=60 (int)
  - `absorb_th`: default=0.4, low=0.2, high=0.6 (float)
  - `vol_th`: default=1.3, low=1.1, high=2.0 (float)
- **适用状态**: `关键位缩量吸筹/派发，大单被动吃单而价格不再创新极`
- **失效条件**: `后续根K线taker_delta放大反向`
- **注册插件**: `trading/agent/signals_custom/cvd_absorption_pattern_v1.py`

#### 【FactorCard】`cvd_absorption_reclaim_v1`
- **公式/逻辑**: 长下影+主动买盘激增+cvd拐头=杠杆清算耗竭后做多，专吃恐慌反弹大赔率
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `delta_frac`: default=0.3, low=0.05, high=0.8 (float)
- **适用状态**: `恐慌插针耗竭/下影线多头拒绝`
- **失效条件**: `缩量阴针或cvd继续走低(真抛压)`
- **注册插件**: `trading/agent/signals_custom/cvd_absorption_reclaim_v1.py`

#### 【FactorCard】`cvd_absorption_reversal_v1`
- **公式/逻辑**: 价格创新低但CVD正=机构吸筹，长影拒绝=空头耗竭，抄底吃反转大肉
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=8, high=60 (int)
  - `div_threshold`: default=0.05, low=0.01, high=0.2 (float)
- **适用状态**: `趋势末端/恐慌插针后`
- **失效条件**: `单边加速主升浪`
- **注册插件**: `trading/agent/signals_custom/cvd_absorption_reversal_v1.py`

#### 【FactorCard】`cvd_absorption_reversal_v2`
- **公式/逻辑**: CVD与主动买卖量背离即异常吸纳，是假突破反转的高概率信号
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=50, low=20, high=120 (int)
  - `cvd_thr`: default=0.05, low=0.01, high=0.2 (float)
- **适用状态**: `波动挤压爆发初期`
- **失效条件**: `强趋势持续放量推进`
- **注册插件**: `trading/agent/signals_custom/cvd_absorption_reversal_v2.py`

#### 【FactorCard】`cvd_acceleration_pullback_v1`
- **公式/逻辑**: 强趋势中CVD持续单向加速，回调至ATR支撑/阻力且价格企稳=高胜率顺势加仓点
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `adx_min`: default=18, low=10, high=30 (int)
  - `atr_mult`: default=1.2, low=0.8, high=2.0 (float)
- **适用状态**: `趋势回调末端，CVD加速确认趋势延续`
- **失效条件**: `CVD斜率反向或ADX跌破阈值`
- **注册插件**: `trading/agent/signals_custom/cvd_acceleration_pullback_v1.py`

#### 【FactorCard】`cvd_accum_break_v1`
- **公式/逻辑**: CVD持续攀升(积累)+突破确认=真实需求突破，止损紧贴突破前低，止盈打开至2~3倍止损距离让趋势利润奔跑
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `accum_lb`: default=12, low=4, high=30 (int)
  - `cvd_slope_thr`: default=0.02, low=0.005, high=0.1 (float)
- **适用状态**: `趋势启动前蓄力/低位积累末期`
- **失效条件**: `缩量盘整无积累结构`
- **注册插件**: `trading/agent/signals_custom/cvd_accum_break_v1.py`

#### 【FactorCard】`cvd_accumulation_breakout_v1`
- **公式/逻辑**: N根净主动买盘占比高而价未动=吸筹，突破区间上沿为真启动，窄止损于区间下沿、放开吃主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `n`: default=20, low=10, high=60 (int)
  - `acc_th`: default=0.3, low=0.1, high=0.6 (float)
- **适用状态**: `震荡蓄势后放量突破（聪明钱吸筹）`
- **失效条件**: `无量假突破与单边派发段`
- **注册插件**: `trading/agent/signals_custom/cvd_accumulation_breakout_v1.py`

#### 【FactorCard】`cvd_break_confirm_v1`
- **公式/逻辑**: 价格突破前高且主动净流入同向确认=真突破，过滤假突破毛刺
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
- **适用状态**: `波动率扩张突破初期`
- **失效条件**: `窄幅横盘、cvd无方向（横盘失血）`
- **注册插件**: `trading/agent/signals_custom/cvd_break_confirm_v1.py`

#### 【FactorCard】`cvd_break_confirm_v1_v1`
- **公式/逻辑**: 放量突破且cvd_norm同向飙升=真突破确认，作为趋势gate让利润奔跑，赔率源于持仓空间
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
- **适用状态**: `波动扩张初期真突破`
- **失效条件**: `突破但cvd未同向激增（假突破，交给fade处理）`
- **注册插件**: `trading/agent/signals_custom/cvd_break_confirm_v1_v1.py`

#### 【FactorCard】`cvd_break_confirm_v2`
- **公式/逻辑**: CVD确认真突破：价格破位+成交量放大+CVD同向=三重共振，过滤假突破抓干净波段
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `vol_mult`: default=1.8, low=1.2, high=3.0 (float)
  - `cooldown`: default=6, low=2, high=15 (int)
- **适用状态**: `波动率压缩后放量突破初期`
- **失效条件**: `无量假突破或cvd背离（价涨cvd跌=假突破）`
- **注册插件**: `trading/agent/signals_custom/cvd_break_confirm_v2.py`

#### 【FactorCard】`cvd_breakout_coil_v1`
- **公式/逻辑**: 放量突破前高+主动买卖流同向激增=真突破确认，吃主升浪爆发段
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=80 (int)
  - `vol_mult`: default=1.5, low=1.0, high=4.0 (float)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `波动率扩张初期(vol_expand,PF=6.72)`
- **失效条件**: `缩量假突破或cvd未同向激增的毛刺`
- **注册插件**: `trading/agent/signals_custom/cvd_breakout_coil_v1.py`

#### 【FactorCard】`cvd_breakout_confirm_v1`
- **公式/逻辑**: 价格破N高且cvd_norm同向激增=主动买盘真突破确认，只吃干净的趋势启动段
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `cvd_thr`: default=0.05, low=0.01, high=0.8 (float)
- **适用状态**: `波动扩张初期/放量真突破`
- **失效条件**: `缩量假突破、cvd背离的毛刺`
- **注册插件**: `trading/agent/signals_custom/cvd_breakout_confirm_v1.py`

#### 【FactorCard】`cvd_breakout_confirm_v10`
- **公式/逻辑**: 价格突破+N根CVD同向确认过滤假突破，捕捉真突破主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=120 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `波动率扩张/突破初期`
- **失效条件**: `窄幅横盘无量无方向`
- **注册插件**: `trading/agent/signals_custom/cvd_breakout_confirm_v10.py`

#### 【FactorCard】`cvd_breakout_confirm_v11`
- **公式/逻辑**: 突破前高且CVD同向激增+主动买盘确认，过滤假突破吃真主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=60 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `波动扩张初期/真突破`
- **失效条件**: `震荡无方向、CVD背离`
- **注册插件**: `trading/agent/signals_custom/cvd_breakout_confirm_v11.py`

#### 【FactorCard】`cvd_breakout_confirm_v1_v1`
- **公式/逻辑**: 波动率压缩后突破且CVD净流入激增=真突破确认，窄止损吃主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
  - `compress_ratio`: default=0.4, low=0.2, high=0.7 (float)
  - `cvd_thr`: default=0.05, low=0.01, high=0.5 (float)
- **适用状态**: `波动挤压后放量突破初期`
- **失效条件**: `无方向窄幅横盘且无CVD同向配合`
- **注册插件**: `trading/agent/signals_custom/cvd_breakout_confirm_v1_v1.py`

#### 【FactorCard】`cvd_breakout_confirm_v2`
- **公式/逻辑**: 价格突破N根区间高低点且滚动CVD净流入同向激增=真突破确认，过滤无量毛刺，抓干净波段
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=120 (int)
  - `cvd_thr`: default=0.05, low=0.01, high=0.6 (float)
- **适用状态**: `放量真突破主升/主跌段`
- **失效条件**: `假突破密集区(价破而CVD背离)`
- **注册插件**: `trading/agent/signals_custom/cvd_breakout_confirm_v2.py`

#### 【FactorCard】`cvd_breakout_confirm_v2_v1`
- **公式/逻辑**: 价格放量突破区间且CVD同向激增=真突破，过滤假突破噪音，吃vol_expand主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
  - `vol_mult`: default=1.5, low=1.0, high=3.0 (float)
- **适用状态**: `vol_expand 真突破确认`
- **失效条件**: `假突破震荡（价格破位但CVD不跟随）`
- **注册插件**: `trading/agent/signals_custom/cvd_breakout_confirm_v2_v1.py`

#### 【FactorCard】`cvd_breakout_confirm_v3`
- **公式/逻辑**: 突破前高/前低且CVD净流入同向确认=真突破，极窄初始止损+trailing放开止盈吃主升浪，滤掉无资金配合的假突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=120 (int)
  - `cvd_thr`: default=0.05, low=0.01, high=0.5 (float)
- **适用状态**: `波动扩张初期/真突破`
- **失效条件**: `窄幅横盘无方向（CVD无信号）`
- **注册插件**: `trading/agent/signals_custom/cvd_breakout_confirm_v3.py`

#### 【FactorCard】`cvd_breakout_confirm_v4`
- **公式/逻辑**: 价格突破前高且主动买流CVD同向激增=真突破确认，吃主升浪而非影线毛刺
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=10, high=120 (int)
  - `cvd_thresh`: default=0.05, low=0.01, high=0.4 (float)
- **适用状态**: `波动扩张/动量突破初期（放量真突破）`
- **失效条件**: `震荡无方向、价格创新高而cvd反向背离的假突破`
- **注册插件**: `trading/agent/signals_custom/cvd_breakout_confirm_v4.py`

#### 【FactorCard】`cvd_breakout_confirm_v5`
- **公式/逻辑**: 价格突破N期高低点且CVD同向激增=真突破确认，过滤假突破杂音
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=20, high=120 (int)
  - `cvd_thresh`: default=0.05, low=0.01, high=0.4 (float)
- **适用状态**: `波动扩张初期/突破确认`
- **失效条件**: `震荡无方向且CVD不配合`
- **注册插件**: `trading/agent/signals_custom/cvd_breakout_confirm_v5.py`

#### 【FactorCard】`cvd_breakout_confirm_v6`
- **公式/逻辑**: 价破N期高低点+CVD同向激增+主动买/卖确认=真突破，过滤假突破；gate=结构突破,filter=资金流确认的多指标组合
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `波动扩张/趋势突破初段`
- **失效条件**: `横盘无量无方向`
- **注册插件**: `trading/agent/signals_custom/cvd_breakout_confirm_v6.py`

#### 【FactorCard】`cvd_breakout_confirm_v7`
- **公式/逻辑**: 价格突破N期极值且CVD同向激增=真突破确认，过滤假突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `波动扩张/趋势启动初期`
- **失效条件**: `窄幅横盘无量能配合`
- **注册插件**: `trading/agent/signals_custom/cvd_breakout_confirm_v7.py`

#### 【FactorCard】`cvd_breakout_confirm_v8`
- **公式/逻辑**: 放量突破且CVD同向激增=真突破确认，避开价格创新高而CVD走低的假突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `window`: default=50, low=20, high=120 (int)
  - `k`: default=2.0, low=1.0, high=4.0 (float)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `波动率扩张初期(vol_expand)真突破`
- **失效条件**: `窄幅无方向横盘、假突破`
- **注册插件**: `trading/agent/signals_custom/cvd_breakout_confirm_v8.py`

#### 【FactorCard】`cvd_breakout_confirm_v9`
- **公式/逻辑**: 价格创新高/新低且 cvd_norm 同向激增 + 主动买盘确认=真突破，杜绝假突破裸冲
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `vol_expand 突破初期（PF=7.03）`
- **失效条件**: `窄幅横盘无方向、cvd_norm 无同向确认`
- **注册插件**: `trading/agent/signals_custom/cvd_breakout_confirm_v9.py`

#### 【FactorCard】`cvd_breakout_confirmation_v1_v1`
- **公式/逻辑**: 用CVD确认突破真实性，假突破反向交易，真突破顺势跟进，实现高盈亏比的不对称博弈
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `div_threshold`: default=0.15, low=0.05, high=0.3 (float)
- **适用状态**: `趋势突破与假突破识别`
- **失效条件**: `无明确趋势的震荡市`
- **注册插件**: `trading/agent/signals_custom/cvd_breakout_confirmation_v1_v1.py`

#### 【FactorCard】`cvd_breakout_thrust_v1`
- **公式/逻辑**: 价格突破近窗高低点且cvd_norm同向激增=真突破确认，避免无量假突破，放开止盈吃趋势
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `方向突破初期（放量突破确认）`
- **失效条件**: `假突破：价格破位但cvd未同向（背离）`
- **注册插件**: `trading/agent/signals_custom/cvd_breakout_thrust_v1.py`

#### 【FactorCard】`cvd_coil_break_cvd_v1`
- **公式/逻辑**: 波动率挤压后突破+CVD同向确认=真突破，顺势吃主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `coil_ratio`: default=0.5, low=0.3, high=0.8 (float)
  - `cvd_thr`: default=0.04, low=0.02, high=0.06 (float)
- **适用状态**: `波动率压缩末期(低波→扩张)`
- **失效条件**: `假突破波动率未扩张`
- **注册插件**: `trading/agent/signals_custom/cvd_coil_break_cvd_v1.py`

#### 【FactorCard】`cvd_confirmed_breakout_v1`
- **公式/逻辑**: 价格突破前高且CVD同步放量涌入=真突破确认，过滤无流配合的假突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `cvd_thresh`: default=0.05, low=0.01, high=0.5 (float)
- **适用状态**: `波动扩张初期/放量突破`
- **失效条件**: `窄幅横盘无方向`
- **注册插件**: `trading/agent/signals_custom/cvd_confirmed_breakout_v1.py`

#### 【FactorCard】`cvd_confirmed_breakout_v2`
- **公式/逻辑**: 价格突破结构且cvd_norm同向激增=真突破确认，过滤假突破保护盈亏比
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
  - `cvd_thresh`: default=0.05, low=0.01, high=0.5 (float)
- **适用状态**: `波动扩张/真突破初期`
- **失效条件**: `横盘无量确认（假突破毛刺）`
- **注册插件**: `trading/agent/signals_custom/cvd_confirmed_breakout_v2.py`

#### 【FactorCard】`cvd_confirmed_breakout_v3`
- **公式/逻辑**: 价格突破区间高点+资金净流同向激增=真突破确认，过滤无流假突破，吃主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `cvd_thresh`: default=0.05, low=0.01, high=0.5 (float)
- **适用状态**: `波动扩张初期（真突破）`
- **失效条件**: `窄幅横盘无资金流动能`
- **注册插件**: `trading/agent/signals_custom/cvd_confirmed_breakout_v3.py`

#### 【FactorCard】`cvd_confirmed_breakout_v4`
- **公式/逻辑**: 真突破=价格破N期高低点且cvd_norm同向激增确认,过滤无量毛刺,吃vol_expand主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=120 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `波动扩张初期(vol_expand,PF=9.53)`
- **失效条件**: `横盘无主动买流确认/缩量假突破`
- **注册插件**: `trading/agent/signals_custom/cvd_confirmed_breakout_v4.py`

#### 【FactorCard】`cvd_confirmed_squeeze_breakout_v1`
- **公式/逻辑**: 压缩期波动率极低,放量+CVD同向突破确认真突破,捕捉爆发主升浪(高赔率非对称)
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=10, high=120 (int)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
  - `squeeze_ratio`: default=0.7, low=0.4, high=0.9 (float)
- **适用状态**: `波动率压缩→扩张过渡(vol_squeeze→vol_expand)`
- **失效条件**: `假突破:突破后波动率未扩张或CVD反转回中性`
- **注册插件**: `trading/agent/signals_custom/cvd_confirmed_squeeze_breakout_v1.py`

#### 【FactorCard】`cvd_delta_scissors_fade_v1`
- **公式/逻辑**: 价格创新高但CVD与taker_delta双双大幅走低(剪刀差背离)=无成交量支撑的诱多假突破，反向做空/做多捕捉快速回吐
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=12, low=6, high=30 (int)
  - `div_thresh`: default=0.35, low=0.15, high=0.7 (float)
- **适用状态**: `价量背离/假突破`
- **失效条件**: `强趋势单边加速`
- **注册插件**: `trading/agent/signals_custom/cvd_delta_scissors_fade_v1.py`

#### 【FactorCard】`cvd_div_reclaim_v1`
- **公式/逻辑**: 价格创新高而CVD未跟随=资金不认突破，回落 reclaim 后反向吃背离修复，极窄止损截断假信号
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=120 (int)
  - `cvd_thr`: default=0.02, low=0.01, high=0.06 (float)
- **适用状态**: `假突破型诱多/诱空（价格创新高/低但CVD背离）`
- **失效条件**: `真突破：CVD与价格同步创新高/低延续`
- **注册插件**: `trading/agent/signals_custom/cvd_div_reclaim_v1.py`

#### 【FactorCard】`cvd_diverge_exhaust_v1_v1`
- **公式/逻辑**: 价格创新极值+CVD背离+长影线确认流动性陷阱，精准捕捉单边市末端的恐慌性反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
- **适用状态**: `趋势末期极值区/量价背离`
- **失效条件**: `强趋势延续无背离`
- **注册插件**: `trading/agent/signals_custom/cvd_diverge_exhaust_v1_v1.py`

#### 【FactorCard】`cvd_divergence_absorption_v1`
- **公式/逻辑**: 价格创新低而CVD未创新低=卖压耗竭，taker_delta转正确认吸收，捕捉恐慌底部反转大波段
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
  - `div_threshold`: default=0.08, low=0.02, high=0.2 (float)
- **适用状态**: `下跌末端恐慌出清或上涨末端派发`
- **失效条件**: `趋势中段无背离结构`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_absorption_v1.py`

#### 【FactorCard】`cvd_divergence_adaptive_fade_v1`
- **公式/逻辑**: 用cvd相对变化量自适应阈值替代绝对阈值，修复旧版零触发，逆向吃背离修复
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `win`: default=50, low=20, high=120 (int)
  - `div`: default=0.05, low=0.01, high=0.3 (float)
- **适用状态**: `价创新高/新低但主动流背离的派发/吸筹末端`
- **失效条件**: `强趋势主升中频繁误报(需最小间隔或趋势过滤)`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_adaptive_fade_v1.py`

#### 【FactorCard】`cvd_divergence_breakout_filter_v1`
- **公式/逻辑**: 价格创新高/新低而CVD背离=主动买卖流不跟随，是机构派发/吸筹陷阱，做反向捕捉回踩
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `div_thresh`: default=0.15, low=0.05, high=0.4 (float)
  - `confirm_bars`: default=3, low=1, high=8 (int)
- **适用状态**: `突破后假突破过滤/震荡区间边缘`
- **失效条件**: `单边强趋势且CVD持续同向放大`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_breakout_filter_v1.py`

#### 【FactorCard】`cvd_divergence_breakout_v1_v1`
- **公式/逻辑**: 价格创新高/新低而CVD净流入背离=主动买卖力枯竭,捕捉假突破反转吃高赔率回撤波段
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `div_lb`: default=10, low=5, high=30 (int)
  - `thr`: default=0.15, low=0.05, high=0.4 (float)
- **适用状态**: `趋势延续末端/假突破区间上沿`
- **失效条件**: `单边强趋势无分歧(CVD与价格同向加速)`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_breakout_v1_v1.py`

#### 【FactorCard】`cvd_divergence_burst_v1_v1`
- **公式/逻辑**: 价格突破近期高低但CVD同向放量确认真突破，过滤霓闪假突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=20, low=10, high=60 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `vol_expand`
- **失效条件**: `震荡市CVD背离无法持续`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_burst_v1_v1.py`

#### 【FactorCard】`cvd_divergence_capture_v1`
- **公式/逻辑**: 价格创新高但CVD持续走低=买盘衰竭假突破，做空捕捉派发；价格创新低但CVD不恶化=卖压枯竭，做多捕捉反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `div_threshold`: default=-0.15, low=-0.4, high=0.0 (float)
- **适用状态**: `趋势末端/派发期`
- **失效条件**: `强单边趋势无背离`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_capture_v1.py`

#### 【FactorCard】`cvd_divergence_confirm_v1`
- **公式/逻辑**: 价格突破近期极值但CVD反向=假突破背离；放量+同向CVD=真突破确认。同时捕捉流动性猎取后的CVD确认反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `趋势突破或区间边界`
- **失效条件**: `窄幅漂移无方向性动量`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_confirm_v1.py`

#### 【FactorCard】`cvd_divergence_exhaustion_v1_v1`
- **公式/逻辑**: 价格创新高/新低而CVD净流入背离=主动买卖力竭，EMA过滤方向只做顺大趋势回调或逆弱趋势反转，捕捉高赔率拐点
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `div_thresh`: default=0.3, low=0.15, high=0.6 (float)
  - `ema_len`: default=50, low=20, high=200 (int)
- **适用状态**: `趋势末端衰竭/派发吸筹区`
- **失效条件**: `强趋势无背离延续、CVD单边不回头`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_exhaustion_v1_v1.py`

#### 【FactorCard】`cvd_divergence_exhaustion_v2`
- **公式/逻辑**: 价格创新高而CVD走低=假突破背离,主动买卖流枯竭预示反转,七参追加真实资金流验证假突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
- **适用状态**: `趋势末端动量衰竭期`
- **失效条件**: `单边强趋势中CVD与价格同向无背离`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_exhaustion_v2.py`

#### 【FactorCard】`cvd_divergence_exhaustion_v3`
- **公式/逻辑**: cvd_norm 暴跌同时 taker_delta 极度负背离，价格创新低但买盘枯竭→恐慌性清算后反弹
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `div_threshold`: default=0.3, low=0.1, high=0.5 (float)
- **适用状态**: `波动率挤压爆发 + CVD exhaustion`
- **失效条件**: `cvd_norm 与 taker_delta 同向一致背离时失效`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_exhaustion_v3.py`

#### 【FactorCard】`cvd_divergence_fade_v1`
- **公式/逻辑**: 价创新高而cvd背离走低=假突破做空;价新低cvd走高=诱空反弹,压掉假突破磨损
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=60, low=20, high=120 (int)
- **适用状态**: `震荡/假突破密集区`
- **失效条件**: `真突破放量且cvd同向激增`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_fade_v1.py`

#### 【FactorCard】`cvd_divergence_fade_v10`
- **公式/逻辑**: 价格破位但CVD未确认=扫流动性假突破，反向吃均值回归高赔率
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=10, high=120 (int)
- **适用状态**: `区间震荡/假突破回摆`
- **失效条件**: `强趋势突破市CVD同步创新`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_fade_v10.py`

#### 【FactorCard】`cvd_divergence_fade_v1_v1`
- **公式/逻辑**: 价创新高而CVD走低=假突破背离，反向吃回吐式大赔率反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
  - `thr`: default=0.2, low=0.05, high=0.5 (float)
- **适用状态**: `假突破诱多/诱空末端`
- **失效条件**: `真突破放量延续（无背离）`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_fade_v1_v1.py`

#### 【FactorCard】`cvd_divergence_fade_v1_v2`
- **公式/逻辑**: 价格穿区间而CVD反向=无真实买盘支撑的假突破，逆势fade抓回归
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=5, high=120 (int)
  - `cvd_thr`: default=0.05, low=0.01, high=0.5 (float)
- **适用状态**: `假突破频发的震荡/突破混合市（价格创新高但CVD背离）`
- **失效条件**: `低波动无背离、单边真突破（CVD同向）市`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_fade_v1_v2.py`

#### 【FactorCard】`cvd_divergence_fade_v2`
- **公式/逻辑**: 价创新高而cvd_norm走低=假突破背离,反向fade抓回撤
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `div_thresh`: default=0.15, low=0.01, high=0.6 (float)
- **适用状态**: `价格新高而CVD背离的派发/吸筹段`
- **失效条件**: `CVD与价格同向上行真趋势`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_fade_v2.py`

#### 【FactorCard】`cvd_divergence_fade_v2_v1`
- **公式/逻辑**: 价格创新低但累积taker_delta转正+cvd_norm回升=大单悄然吸筹，下跌动能耗竭的强反转前兆
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
  - `div_threshold`: default=0.02, low=0.005, high=0.1 (float)
  - `win_len`: default=60, low=20, high=150 (int)
  - `cooldown`: default=4, low=1, high=12 (int)
- **适用状态**: `恐慌插针/超卖派发后的均值回归段`
- **失效条件**: `放量单边趋势确立(非背离)`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_fade_v2_v1.py`

#### 【FactorCard】`cvd_divergence_fade_v3`
- **公式/逻辑**: 价创新高而滚动CVD反向=假突破预警，反向吃均值回归，压掉噪声假突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
  - `div_thresh`: default=0.15, low=0.05, high=0.4 (float)
- **适用状态**: `趋势末端价格与资金流背离/区间`
- **失效条件**: `强单边趋势CVD同向加速（背离失效）`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_fade_v3.py`

#### 【FactorCard】`cvd_divergence_fade_v4`
- **公式/逻辑**: 价格创新高但CVD净流走弱=主动买盘枯竭的诱多，反向抓假突破回吐
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=120 (int)
  - `div_thresh`: default=0.12, low=0.05, high=0.4 (float)
- **适用状态**: `假突破/派发区（价升量(流)不续）`
- **失效条件**: `真突破放量延续、CVD与价格同步走强`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_fade_v4.py`

#### 【FactorCard】`cvd_divergence_fade_v4_v1`
- **公式/逻辑**: 价创新高而CVD走低=主力派发假突破，反向fade吃回撤，专杀牛市Beta陷阱
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
  - `div_thresh`: default=0.15, low=0.02, high=0.5 (float)
- **适用状态**: `价格创新高/新低但资金净流入反向（假突破派发区）`
- **失效条件**: `真实单边趋势（CVD与价格同向持续）`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_fade_v4_v1.py`

#### 【FactorCard】`cvd_divergence_fade_v5`
- **公式/逻辑**: 价格创新高而CVD走低=主动买盘背离，反向做空抓回落
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=50, low=20, high=120 (int)
  - `cvd_thr`: default=0.05, low=0.01, high=0.4 (float)
- **适用状态**: `假突破背离/派发`
- **失效条件**: `真突破CVD持续同向`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_fade_v5.py`

#### 【FactorCard】`cvd_divergence_fade_v6`
- **公式/逻辑**: 价创新高而CVD走低=虚假突破背离，反向fade捕捉猎杀回收
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=50, low=20, high=120 (int)
  - `div_thr`: default=0.15, low=0.05, high=0.5 (float)
- **适用状态**: `假突破/派发区(价创新高量能背离)`
- **失效条件**: `真实突破CVD同向跟随`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_fade_v6.py`

#### 【FactorCard】`cvd_divergence_fade_v7`
- **公式/逻辑**: 价创新高而CVD走弱=主动买流未确认假突破，反向极窄损吃回撤反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
  - `div_thr`: default=0.02, low=0.005, high=0.06 (float)
- **适用状态**: `波动扩张/背离区(价量流背离)`
- **失效条件**: `强势单边无背离`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_fade_v7.py`

#### 【FactorCard】`cvd_divergence_fade_v8`
- **公式/逻辑**: 结构门=价格创新高/低，过滤门=cvd_norm反向(资金未跟随)判定假突破背离，fade吃回归；震荡市压次回撤
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
- **适用状态**: `假突破震荡顶/底(量价背离)`
- **失效条件**: `真突破放量延续、cvd同步走强`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_fade_v8.py`

#### 【FactorCard】`cvd_divergence_fade_v9`
- **公式/逻辑**: 价格创新高/新低但CVD未确认=CVD背离,反向fade吃衰竭回摆,窄止损放利润
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=10, high=120 (int)
  - `cvd_thr`: default=0.01, low=0.005, high=0.05 (float)
- **适用状态**: `波动扩张末期/区间假突破衰竭`
- **失效条件**: `强趋势持续发散(价格与CVD同向加速)`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_fade_v9.py`

#### 【FactorCard】`cvd_divergence_pulse_v1_v1`
- **公式/逻辑**: 价格与CVD背离形成爆发性反转信号捕捉趋势转换
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=15, low=5, high=60 (int)
  - `div_window`: default=5, low=3, high=15 (int)
  - `div_thr`: default=0.0008, low=0.0001, high=0.005 (float)
- **适用状态**: `vol_squeeze → vol_expand transition`
- **失效条件**: `sustained trending market with consistent momentum`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_pulse_v1_v1.py`

#### 【FactorCard】`cvd_divergence_reclaim_v2_v1`
- **公式/逻辑**: 价格创新低而CVD未创新低=假突破背离，反向吃回归；捕捉分歧而非追逐加速
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
- **适用状态**: `震荡/趋势末端价格-CVD分歧段`
- **失效条件**: `强单边趋势价格与CVD同向无分歧`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_reclaim_v2_v1.py`

#### 【FactorCard】`cvd_divergence_regime_v1_v1`
- **公式/逻辑**: 价新高但cvd_norm走低=虚破背离，做反向吸附尾行情
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
- **适用状态**: `资金情绪背离极值`
- **失效条件**: `强趋势持续吸纳资金背离延续`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_regime_v1_v1.py`

#### 【FactorCard】`cvd_divergence_reversal_v1`
- **公式/逻辑**: 价格新高/新低而CVD背离=假突破信号，捕捉聪明钱撤退后的反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
- **适用状态**: `趋势末端或派发期`
- **失效条件**: `趋势加速期CVD与价格同向`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_reversal_v1.py`

#### 【FactorCard】`cvd_divergence_reversal_v10`
- **公式/逻辑**: 价格破位而cvd_norm反向走弱=假突破背离，逆向抓力竭反转，专治无脑追突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=50, low=20, high=150 (int)
- **适用状态**: `价格创新高(低)但资金流背离的力竭点`
- **失效条件**: `强趋势中背离被持续放量吞没`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_reversal_v10.py`

#### 【FactorCard】`cvd_divergence_reversal_v11`
- **公式/逻辑**: 价创新高而CVD走低=假突破背离，反向吃回调，极窄止损控风险
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
  - `div_thr`: default=0.02, low=0.005, high=0.05 (float)
- **适用状态**: `价格新高但资金流背离`
- **失效条件**: `单边强趋势无背离`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_reversal_v11.py`

#### 【FactorCard】`cvd_divergence_reversal_v1_v1`
- **公式/逻辑**: 价创新高/低而滚动CVD反向=订单流背离，逆势反转抓拐点
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=10, high=120 (int)
- **适用状态**: `动能衰减顶部/底部背离`
- **失效条件**: `趋势加速(价格与cvd同向扩张)`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_reversal_v1_v1.py`

#### 【FactorCard】`cvd_divergence_reversal_v1_v2`
- **公式/逻辑**: 价格创新高而cvd_norm走低=假突破背离(警惕)，反之亦然，逆向fade抓更干净的波段反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=50, low=20, high=120 (int)
  - `div_thresh`: default=0.15, low=0.05, high=0.4 (float)
- **适用状态**: `价格创新高/新低但资金流背离的派发/吸筹末端`
- **失效条件**: `真实单边趋势中背离频繁证伪`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_reversal_v1_v2.py`

#### 【FactorCard】`cvd_divergence_reversal_v2`
- **公式/逻辑**: 价格新低但CVD抬升+主动买量转正=卖盘被吸收，抓恐慌底反弹的非对称赔率
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=15, high=120 (int)
- **适用状态**: `恐慌插针末端/抛压耗竭`
- **失效条件**: `单边下跌且CVD持续净流出（真杀跌非假破）`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_reversal_v2.py`

#### 【FactorCard】`cvd_divergence_reversal_v2_v1`
- **公式/逻辑**: 价格创新低而CVD未创新低=下跌动能耗竭的隐藏买盘，背离反转抓恐慌插针反弹，窄止损截断假信号
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
- **适用状态**: `趋势末端衰竭/底背离`
- **失效条件**: `单边上冲无量同步新高（真突破无背离）`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_reversal_v2_v1.py`

#### 【FactorCard】`cvd_divergence_reversal_v2_v2`
- **公式/逻辑**: 价格创新高/新低而cvd_norm反向背离=主动流不确认，假突破猎杀反转，窄止损截断、反向空间放开吃反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
  - `thr`: default=0.15, low=0.05, high=0.4 (float)
- **适用状态**: `震荡/假突破诱多诱空窗口`
- **失效条件**: `单边强趋势中价格与CVD同向持续推进`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_reversal_v2_v2.py`

#### 【FactorCard】`cvd_divergence_reversal_v2_v3`
- **公式/逻辑**: 价格创新高(低)而CVD净流向反向=假突破背离,反向吃回归,专抓猎杀与派发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=15, high=100 (int)
  - `eps`: default=0.01, low=0.005, high=0.03 (float)
- **适用状态**: `趋势末端/波动扩张初期的价量背离`
- **失效条件**: `强单边流畅行情无背离`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_reversal_v2_v3.py`

#### 【FactorCard】`cvd_divergence_reversal_v2_v4`
- **公式/逻辑**: 价格创区间极值但cvd_norm反向走弱=假突破扫流动性,反向抓回收,窄损宽盈非对称
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
  - `thr`: default=0.02, low=0.005, high=0.06 (float)
- **适用状态**: `区间/压缩态的假突破(vol_squeeze失效假动作)`
- **失效条件**: `强趋势单边扩张(背离被趋势淹没)`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_reversal_v2_v4.py`

#### 【FactorCard】`cvd_divergence_reversal_v3`
- **公式/逻辑**: 价格创新低但CVD净流入占比抬升=隐形买盘吸收，订单流背离反转抓干净波段
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=120 (int)
- **适用状态**: `震荡背离筑底/筑顶（价创新低而净流入占比走高）`
- **失效条件**: `趋势中 CVD 与价格同向共振（非背离）`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_reversal_v3.py`

#### 【FactorCard】`cvd_divergence_reversal_v4`
- **公式/逻辑**: 价创新低但CVD净流入抬升=抛压耗竭假破底，逆向下破位抄反转吃爆发，靠窄损控风险
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
  - `pivot_tol`: default=0.005, low=0.001, high=0.02 (float)
  - `div_thr`: default=0.05, low=0.01, high=0.2 (float)
- **适用状态**: `价格新低/新高而CVD背离的转折点（动能枯竭反转）`
- **失效条件**: `趋势流畅单边推进、CVD与价格同向持续（无背离）`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_reversal_v4.py`

#### 【FactorCard】`cvd_divergence_reversal_v5`
- **公式/逻辑**: 价格创新高而CVD未同步=假突破背离，反向入场捕捉均值回归；用归一化百分位比绝对值更稳健
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `div_threshold`: default=0.7, low=0.5, high=0.9 (float)
- **适用状态**: `趋势末段/动量衰竭`
- **失效条件**: `趋势中段量价同向无背离`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_reversal_v5.py`

#### 【FactorCard】`cvd_divergence_reversal_v6`
- **公式/逻辑**: 价创新高而cvd走低=假突破背离，taker转负确认，反向吃回落；反之做多
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
  - `div_thr`: default=0.02, low=0.01, high=0.05 (float)
- **适用状态**: `价格创新高/新低但资金流背离的耗竭点`
- **失效条件**: `趋势中 cvd 与价格同向持续发散`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_reversal_v6.py`

#### 【FactorCard】`cvd_divergence_reversal_v7`
- **公式/逻辑**: 价格创新高而CVD未确认=主动买力衰竭,反向做空
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.08 (float)
- **适用状态**: `震荡市 or 趋势尾部`
- **失效条件**: `强趋势持续放量突破`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_reversal_v7.py`

#### 【FactorCard】`cvd_divergence_reversal_v8`
- **公式/逻辑**: 价格创新高而CVD走低=假突破背离，反向捕获机构猎杀回摆，窄止损放止盈吃反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `cvd_drop`: default=0.01, low=0.002, high=0.05 (float)
- **适用状态**: `突破后波动扩张初期`
- **失效条件**: `强趋势市无背离，价格与CVD同向发散时失效`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_reversal_v8.py`

#### 【FactorCard】`cvd_divergence_reversal_v9`
- **公式/逻辑**: 价格创新低而CVD抬升=主动买盘暗中吸筹背离，反转抓干净波段；配合trend_up顺向过滤可放大PF
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `区间震荡/趋势末端 exhaustion`
- **失效条件**: `强趋势中价格与CVD同步延续时失效`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_reversal_v9.py`

#### 【FactorCard】`cvd_divergence_revert_v1`
- **公式/逻辑**: 价新低而CVD走高=抛压枯竭抄底，价新高而CVD走低=派发做空
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=120 (int)
  - `div_thresh`: default=0.15, low=0.05, high=0.4 (float)
- **适用状态**: `假突破派发末端`
- **失效条件**: `趋势流畅CVD同向`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_revert_v1.py`

#### 【FactorCard】`cvd_divergence_revert_v2`
- **公式/逻辑**: 价格创新低/高而CVD未同向创新=主动流背离反转，抓干净波段避假突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=120 (int)
- **适用状态**: `震荡市量价背离`
- **失效条件**: `趋势加速CVD与价格同向发散`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_revert_v2.py`

#### 【FactorCard】`cvd_divergence_revert_v3`
- **公式/逻辑**: 价创新高而CVD走低=假突破背离，反向抓反转，压掉牛市Beta陷阱
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `背离顶/底部`
- **失效条件**: `趋势一致无背离`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_revert_v3.py`

#### 【FactorCard】`cvd_divergence_squeeze_breakout_v1`
- **公式/逻辑**: 布林挤压释放+主动买卖流同向激增=真突破确认，吃爆发主升浪，避免假突破扫损
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `bb_len`: default=20, low=10, high=60 (int)
  - `k`: default=2.0, low=1.5, high=3.0 (float)
  - `squeeze`: default=0.04, low=0.02, high=0.1 (float)
  - `cvd_th`: default=0.05, low=0.01, high=0.4 (float)
- **适用状态**: `波动率压缩后的扩张突破初期`
- **失效条件**: `窄幅横盘无方向或cvd背离假突破`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_squeeze_breakout_v1.py`

#### 【FactorCard】`cvd_divergence_sweep_v1`
- **公式/逻辑**: 价格创新高但CVD走弱=假突破背离，捕捉流动性诱捕后的反向爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
  - `div_threshold`: default=0.6, low=0.3, high=0.9 (float)
- **适用状态**: `波动扩张初期`
- **失效条件**: `无趋势横盘假信号多`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_sweep_v1.py`

#### 【FactorCard】`cvd_divergence_sweep_v2`
- **公式/逻辑**: 价格创新高/低但CVD反向=假突破背离，扫荡后反向截断小亏吃回摆
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `假突破/扫荡衰竭市(CVD背离)`
- **失效条件**: `强趋势延续突破(价格与CVD同向发散)`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_sweep_v2.py`

#### 【FactorCard】`cvd_divergence_trap_entry_v1_v1`
- **公式/逻辑**: 捕捉价格钝化(cvd_norm移动时价格基本不动)后的反转机会,这种是典型的institutional吸筹/出货信号
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=8, low=5, high=15 (int)
  - `div`: default=3, low=2, high=10 (int)
- **适用状态**: `range_or_vol_squeeze`
- **失效条件**: `clear directional momentum with consistent price-cvd alignment`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_trap_entry_v1_v1.py`

#### 【FactorCard】`cvd_divergence_trap_fade_v1`
- **公式/逻辑**: 价格创新高/新低而CVD净流背离=主动资金不跟随，结合EMA趋势过滤只做顺大趋势的陷阱反向，初始止损极窄(0.5%/ATR)捕捉非对称回撤
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `div_thresh`: default=0.25, low=0.1, high=0.5 (float)
  - `ema_len`: default=50, low=20, high=200 (int)
- **适用状态**: `趋势末端背离/派发吸筹区`
- **失效条件**: `CVD与价格同向共振强趋势中`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_trap_fade_v1.py`

#### 【FactorCard】`cvd_divergence_trap_loose_v1`
- **公式/逻辑**: 价创新高而CVD走低=假突破背离,反向抓均值回归
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `区间震荡/顶底背离`
- **失效条件**: `强趋势中背离反复失效`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_trap_loose_v1.py`

#### 【FactorCard】`cvd_divergence_trap_v1`
- **公式/逻辑**: 价格创新高/新低而CVD背离=主动买卖力枯竭，捕捉高赔率反转入场
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `div_thresh`: default=0.3, low=0.15, high=0.6 (float)
- **适用状态**: `趋势末端背离/假突破区`
- **失效条件**: `CVD与价格同向强势共振`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_trap_v1.py`

#### 【FactorCard】`cvd_divergence_trap_v1_v1`
- **公式/逻辑**: 价格突破关键高低点但主动买卖流背离且放量，揭示被动成交吸纳主动单、大单对敲或止损单被猎杀，属高胜率反转触发器
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `div_thresh`: default=0.25, low=0.1, high=0.5 (float)
  - `vol_mult`: default=1.5, low=1.0, high=3.0 (float)
- **适用状态**: `趋势末端/派发吸筹区（价格创新高低但CVD背离+放量确认陷阱）`
- **失效条件**: `强趋势单边延续无背离、缩量突破`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_trap_v1_v1.py`

#### 【FactorCard】`cvd_divergence_trap_v2`
- **公式/逻辑**: 价格创新高/新低但CVD归一化净流入背离=主动买卖力枯竭，结合价格极值区域反向入场捕捉陷阱反转，七参原生无需代理
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=15, high=80 (int)
  - `cvd_threshold`: default=0.3, low=0.15, high=0.5 (float)
  - `price_threshold`: default=0.002, low=0.001, high=0.005 (float)
- **适用状态**: `趋势末端派发/吸筹、波动扩张后背离`
- **失效条件**: `单边强趋势中CVD与价格同向持续创新高`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_trap_v2.py`

#### 【FactorCard】`cvd_divergence_trap_v3`
- **公式/逻辑**: 价格创新高/新低但CVD背离+主动单反向=流动性陷阱/诱多诱空，反向捕捉失败突破后的急跌/急涨，盈亏比天然>2.5
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `delta_thr`: default=0.15, low=0.05, high=0.4 (float)
  - `cvd_thr`: default=0.05, low=0.01, high=0.25 (float)
- **适用状态**: `波动扩张初期·假突破陷阱`
- **失效条件**: `单边强趋势无背离、CVD与价格同向共振`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_trap_v3.py`

#### 【FactorCard】`cvd_divergence_trap_v4`
- **公式/逻辑**: CVD背离+主动卖压反转=假突破识别，窄止损(突破失败即撤)截断亏损，真突破由止损后重仓吃爆发主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=60 (int)
  - `div_thr`: default=0.15, low=0.05, high=0.5 (float)
- **适用状态**: `分布派发顶部/假突破陷阱`
- **失效条件**: `趋势中段无分布结构`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_trap_v4.py`

#### 【FactorCard】`cvd_divergence_v1`
- **公式/逻辑**: 价格创新低/高但cvd反向=扫荡背离，反转方向入场做均值回归
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=60, low=20, high=200 (int)
- **适用状态**: `区间震荡末端扫荡`
- **失效条件**: `强趋势突破市（背离失效）`
- **注册插件**: `trading/agent/signals_custom/cvd_divergence_v1.py`

#### 【FactorCard】`cvd_exhaustion_fade_v1`
- **公式/逻辑**: CVD极端但价格无法新高=买卖力耗尽，反向fade抓反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=120 (int)
  - `extreme`: default=0.6, low=0.3, high=0.95 (float)
- **适用状态**: `派发/动能耗竭末端`
- **失效条件**: `强趋势持续放量`
- **注册插件**: `trading/agent/signals_custom/cvd_exhaustion_fade_v1.py`

#### 【FactorCard】`cvd_exhaustion_reversal_v1_v1`
- **公式/逻辑**: CVD滚动窗口极值(>0.7或<-0.7)代表多空单边拥挤，随后CVD回撤+价格反向确认资金流向逆转，属高盈亏比的趋势终点/中继反转捕捉器
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=48, low=24, high=120 (int)
  - `ext_thresh`: default=0.7, low=0.5, high=0.9 (float)
  - `revert_thresh`: default=0.15, low=0.05, high=0.3 (float)
- **适用状态**: `CVD达到极值区间后掉头、价格同步反向确认的耗竭反转`
- **失效条件**: `CVD持续单边不回落、价格不配合反向`
- **注册插件**: `trading/agent/signals_custom/cvd_exhaustion_reversal_v1_v1.py`

#### 【FactorCard】`cvd_extreme_reversal_v1`
- **公式/逻辑**: cvd_norm处于滚动区间极端值时反向交易，taker确认反转启动
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=15, high=100 (int)
  - `extreme_threshold`: default=0.15, low=0.05, high=0.3 (float)
- **适用状态**: `资金流向极端后的均值回归`
- **失效条件**: `趋势加速期`
- **注册插件**: `trading/agent/signals_custom/cvd_extreme_reversal_v1.py`

#### 【FactorCard】`cvd_extreme_revert_v1`
- **公式/逻辑**: cvd_norm达极端但价格出现反向长影线拒绝=主动流与价格背离，反向吃回归，窄损控回撤
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `cvd_thr`: default=0.04, low=0.02, high=0.06 (float)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `资金流极端后的均值回归窗`
- **失效条件**: `趋势性强单边无背离`
- **注册插件**: `trading/agent/signals_custom/cvd_extreme_revert_v1.py`

#### 【FactorCard】`cvd_fail_fade_v1`
- **公式/逻辑**: 价格创新高(低)而CVD净流出(入)=假突破背离，反向fade抓震荡回归，专治无脑突破扫损
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=120 (int)
  - `cvd_thr`: default=0.05, low=0.01, high=0.6 (float)
- **适用状态**: `派发/诱多诱空震荡`
- **失效条件**: `强趋势同向突破`
- **注册插件**: `trading/agent/signals_custom/cvd_fail_fade_v1.py`

#### 【FactorCard】`cvd_fail_fade_v1_v1`
- **公式/逻辑**: 价格创新高而cvd_norm走低=主动买盘背离的假突破，逆向fade吃回归，天然窄止损高赔率
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
  - `thr`: default=0.1, low=0.02, high=0.4 (float)
- **适用状态**: `波动率扩张/假突破密集区`
- **失效条件**: `强趋势中cvd与价格同向共振（真突破）`
- **注册插件**: `trading/agent/signals_custom/cvd_fail_fade_v1_v1.py`

#### 【FactorCard】`cvd_fail_fade_v2`
- **公式/逻辑**: 价创新高而cvd走低=主动买盘枯竭的假突破，逆向fade
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
- **适用状态**: `假突破诱多/诱空派发`
- **失效条件**: `真突破延续（cvd同向）→失效反向`
- **注册插件**: `trading/agent/signals_custom/cvd_fail_fade_v2.py`

#### 【FactorCard】`cvd_fail_fade_v2_v1`
- **公式/逻辑**: 价格破位新高但CVD反而创新低=空头回补推价的派发假突破，反向fade吃回落，剥牛市Beta陷阱
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=10, high=120 (int)
- **适用状态**: `假突破派发区`
- **失效条件**: `真突破CVD同步新高（不背离）`
- **注册插件**: `trading/agent/signals_custom/cvd_fail_fade_v2_v1.py`

#### 【FactorCard】`cvd_flow_accel_trend_v1`
- **公式/逻辑**: 滚动窗口内主动买卖流与CVD累计同向发散=趋势加速，沿资金方向进场让利润奔跑
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=120 (int)
  - `cvd_sum`: default=0.15, low=0.02, high=0.6 (float)
- **适用状态**: `趋势延续期资金持续净流入`
- **失效条件**: `震荡市资金流在零轴反复`
- **注册插件**: `trading/agent/signals_custom/cvd_flow_accel_trend_v1.py`

#### 【FactorCard】`cvd_flow_breakout_v1`
- **公式/逻辑**: 突破gate定方向+cvd净流入filter同向确认(组合门)过滤假突破,持仓随cvd持续让利润奔跑
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
  - `cvd_thr`: default=0.05, low=0.0, high=0.6 (float)
- **适用状态**: `波动扩张/趋势启动初期`
- **失效条件**: `窄幅横盘cvd无方向来回扫`
- **注册插件**: `trading/agent/signals_custom/cvd_flow_breakout_v1.py`

#### 【FactorCard】`cvd_flow_divergence_fade_v1`
- **公式/逻辑**: 价格创新高而CVD净流入不跟(背离)=买盘枯竭假突破，反向fade；仅背离且flow反向确认时开仓压假信号
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=50, low=20, high=200 (int)
  - `div_thr`: default=0.1, low=0.02, high=0.5 (float)
- **适用状态**: `趋势末端动能衰竭`
- **失效条件**: `强趋势主升/主跌无背离`
- **注册插件**: `trading/agent/signals_custom/cvd_flow_divergence_fade_v1.py`

#### 【FactorCard】`cvd_flow_gate_v1`
- **公式/逻辑**: 主动买卖量+累积CVD同向确认=真实资金流驱动方向，非噪音
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `cvd_lookback`: default=12, low=3, high=30 (int)
  - `cvd_threshold`: default=0.02, low=0.005, high=0.06 (float)
- **适用状态**: `资金流方向确认态`
- **失效条件**: `taker与cvd方向不一致时无信号`
- **注册插件**: `trading/agent/signals_custom/cvd_flow_gate_v1.py`

#### 【FactorCard】`cvd_funding_divergence_break_v1`
- **公式/逻辑**: CVD牛背离+资金费率极值共振确认真突破，放量后主动买卖平衡撑价
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=48, low=24, high=120 (int)
  - `cvd_thr`: default=0.05, low=0.01, high=0.5 (float)
  - `fund_thr`: default=0.02, low=0.005, high=0.05 (float)
- **适用状态**: `资金费率极值交织波动率放量突破`
- **失效条件**: `资金费率归中且CVD背离延续`
- **注册插件**: `trading/agent/signals_custom/cvd_funding_divergence_break_v1.py`

#### 【FactorCard】`cvd_funding_divergence_sweep_v1_v1`
- **公式/逻辑**: cvd_norm extreme divergence under funding flip = liquidity sweep exhaustion
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=10, low=5, high=20 (int)
  - `fp`: default=0.03, low=0.015, high=0.06 (float)
- **适用状态**: `range_regime`
- **失效条件**: `strong trend continuation`
- **注册插件**: `trading/agent/signals_custom/cvd_funding_divergence_sweep_v1_v1.py`

#### 【FactorCard】`cvd_funding_divergence_trap_v1`
- **公式/逻辑**: 价格突破新高/低但CVD/funding反向为陷阱信号
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=15, low=8, high=40 (int)
  - `cv_thr`: default=0.025, low=0.01, high=0.06 (float)
- **适用状态**: `突破假打脸`
- **失效条件**: `方向一致无背离`
- **注册插件**: `trading/agent/signals_custom/cvd_funding_divergence_trap_v1.py`

#### 【FactorCard】`cvd_lag_divergence_v1`
- **公式/逻辑**: 价格创新低但CVD未创新低=主动买盘已介入，扫流动性后均值回归吃反弹
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lag`: default=30, low=10, high=100 (int)
  - `cvd_thr`: default=0.02, low=0.005, high=0.06 (float)
- **适用状态**: `区间震荡扫荡后反转`
- **失效条件**: `强趋势中背离失效（价格持续新低CVD同步新低）`
- **注册插件**: `trading/agent/signals_custom/cvd_lag_divergence_v1.py`

#### 【FactorCard】`cvd_momentum_acceleration_v1`
- **公式/逻辑**: CVD加速度>阈值+价格动量正+放量=真实突破确认，假突破时CVD加速度不足
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `accel_thresh`: default=0.15, low=0.05, high=0.3 (float)
  - `vol_mult`: default=1.5, low=1.0, high=3.0 (float)
- **适用状态**: `趋势启动初期，CVD流加速涌入`
- **失效条件**: `CVD流钝化或反转，价格动量衰减`
- **注册插件**: `trading/agent/signals_custom/cvd_momentum_acceleration_v1.py`

#### 【FactorCard】`cvd_momentum_acceleration_v2`
- **公式/逻辑**: CVD加速度急释+价格同步上涨，确认真实突破而非获利了结陷阱
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=15, low=5, high=50 (int)
  - `acceleration`: default=0.15, low=0.05, high=0.3 (float)
- **适用状态**: `动量脉冲初期的快速放大`
- **失效条件**: `市场进入 plateau 或动量持续耗散`
- **注册插件**: `trading/agent/signals_custom/cvd_momentum_acceleration_v2.py`

#### 【FactorCard】`cvd_momentum_break_v1`
- **公式/逻辑**: 放量突破区间且CVD同向激增=真突破确认，顺势切入让利润奔跑
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `vol_mult`: default=2.0, low=1.0, high=5.0 (float)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `波动率扩张初期/放量突破`
- **失效条件**: `缩量假突破（cvd未同向放大）`
- **注册插件**: `trading/agent/signals_custom/cvd_momentum_break_v1.py`

#### 【FactorCard】`cvd_momentum_breakout_v1`
- **公式/逻辑**: CVD正向流入确认真实买盘推动突破，排除假突破噪音
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `cvd_threshold`: default=0.15, low=0.05, high=0.4 (float)
  - `volume_mult`: default=1.5, low=1.2, high=3.0 (float)
- **适用状态**: `放量突破+资金流确认趋势启动`
- **失效条件**: `缩量假突破/背离`
- **注册插件**: `trading/agent/signals_custom/cvd_momentum_breakout_v1.py`

#### 【FactorCard】`cvd_momentum_conf_v1`
- **公式/逻辑**: 组合gate(价格方向)+filter(滚动CVD同向净流入)双确认真动量，过滤假信号
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
  - `cvd_thresh`: default=0.05, low=0.01, high=2.0 (float)
- **适用状态**: `趋势加速段`
- **失效条件**: `震荡市CVD零均值无方向`
- **注册插件**: `trading/agent/signals_custom/cvd_momentum_conf_v1.py`

#### 【FactorCard】`cvd_momentum_continuation_v1`
- **公式/逻辑**: gate=价格突破 + filter=CVD连续k根同向递增的订单流动量，捕捉趋势中段资金持续流入的干净波段
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
  - `k`: default=4, low=2, high=8 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `趋势加速段（CVD持续同向累积 + 价格创新高/低）`
- **失效条件**: `CVD斜率走平/背离（动量衰竭），价格不再创新`
- **注册插件**: `trading/agent/signals_custom/cvd_momentum_continuation_v1.py`

#### 【FactorCard】`cvd_momentum_ignition_v1_v1`
- **公式/逻辑**: CVD连续加速+放量确认=真动量爆发，追趋势主升浪不吃假突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `cvd_accel_lb`: default=8, low=3, high=20 (int)
  - `accel_thr`: default=0.12, low=0.05, high=0.25 (float)
- **适用状态**: `动量加速启动期`
- **失效条件**: `cvd_norm震荡无方向`
- **注册插件**: `trading/agent/signals_custom/cvd_momentum_ignition_v1_v1.py`

#### 【FactorCard】`cvd_momentum_thrust_v1`
- **公式/逻辑**: 成交量动量趋势+价格动量方向同向确认=CVD归一替代（用成交量变化方向代理CVD），突破挤压区间追爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=40 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.08 (float)
  - `warmup`: default=12, low=5, high=25 (int)
- **适用状态**: `波动扩张初期/动量爆发`
- **失效条件**: `低波动窄幅横盘`
- **注册插件**: `trading/agent/signals_custom/cvd_momentum_thrust_v1.py`

#### 【FactorCard】`cvd_norm_divergence_trap_v1_v1`
- **公式/逻辑**: 价格创新高/新低而归一化CVD背离=主动资金不跟随/悄悄对手盘接单，结合taker_delta确认可抓头肩/双顶颈线破位前的派发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=15, high=60 (int)
  - `div_thresh`: default=0.15, low=0.08, high=0.35 (float)
  - `slope_lb`: default=5, low=3, high=12 (int)
- **适用状态**: `趋势末端/关键位派发吸筹`
- **失效条件**: `趋势启动初期CVD与价格共振`
- **注册插件**: `trading/agent/signals_custom/cvd_norm_divergence_trap_v1_v1.py`

#### 【FactorCard】`cvd_norm_sweep_v1_v1`
- **公式/逻辑**: 扫描流动性后cvd_norm快速反转 = 真实突破 or 假突破陷阱
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=12, low=5, high=20 (int)
  - `ext`: default=0.25, low=0.1, high=0.4 (float)
- **适用状态**: `震荡区间`
- **失效条件**: `单边趋势`
- **注册插件**: `trading/agent/signals_custom/cvd_norm_sweep_v1_v1.py`

#### 【FactorCard】`cvd_pivot_divergence_v1`
- **公式/逻辑**: 价格创新低而CVD未创新低=主动卖压耗尽,扫盘背离反转吃均值回归爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `cvd_thr`: default=0.025, low=0.02, high=0.05 (float)
- **适用状态**: `区间震荡/假突破扫盘后反转`
- **失效条件**: `强趋势无回调持续突破(扫盘后不回)`
- **注册插件**: `trading/agent/signals_custom/cvd_pivot_divergence_v1.py`

#### 【FactorCard】`cvd_price_divergence_v1`
- **公式/逻辑**: 价格创新高而CVD走低=假突破背离(主动买盘枯竭)，放量确认后反向入场，捕捉主力诱多/诱空后的真反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=10, low=5, high=30 (int)
  - `cvd_thr`: default=0.015, low=0.005, high=0.05 (float)
  - `vol_mult`: default=1.5, low=1.2, high=3.0 (float)
- **适用状态**: `趋势末端量价背离/假突破识别`
- **失效条件**: `CVD与价格同步创新高/低(无背离)、极低流动性假信号`
- **注册插件**: `trading/agent/signals_custom/cvd_price_divergence_v1.py`

#### 【FactorCard】`cvd_price_divergence_v2`
- **公式/逻辑**: 价格与CVD背离表明主动买卖力量与价格方向不一致，预示反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=50 (int)
  - `div_threshold`: default=0.02, low=0.01, high=0.05 (float)
- **适用状态**: `趋势反转初期`
- **失效条件**: `强单边趋势延续`
- **注册插件**: `trading/agent/signals_custom/cvd_price_divergence_v2.py`

#### 【FactorCard】`cvd_pullback_continuation_v1`
- **公式/逻辑**: 用滚动均价定趋势方向，回踩中cvd_norm重新同向发散即顺趋势续攻，贴合trend_up高PF状态做让利润奔跑
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=100, low=40, high=250 (int)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `trend_up强趋势中的健康回踩(trend_up状态PF偏高)`
- **失效条件**: `趋势衰竭/震荡市中回踩变反转`
- **注册插件**: `trading/agent/signals_custom/cvd_pullback_continuation_v1.py`

#### 【FactorCard】`cvd_pullback_resume_v1_v1`
- **公式/逻辑**: 趋势向上+回踩被主动买盘(cvd_norm)接住=健康回踩续涨，流确认过滤假摔，窄止损放开止盈抓主升
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `cvd_thr`: default=0.05, low=0.01, high=0.5 (float)
- **适用状态**: `上升趋势中的缩量回踩段`
- **失效条件**: `无趋势宽幅震荡、cvd长期中性`
- **注册插件**: `trading/agent/signals_custom/cvd_pullback_resume_v1_v1.py`

#### 【FactorCard】`cvd_pulse_surge_v1_v1`
- **公式/逻辑**: CVD归一化快速上升配合价格突破确认做多
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `sz`: default=12, low=5, high=30 (int)
  - `cvd_hi`: default=0.04, low=0.01, high=0.08 (float)
- **适用状态**: `CVD脉冲激增`
- **失效条件**: `低波动收敛`
- **注册插件**: `trading/agent/signals_custom/cvd_pulse_surge_v1_v1.py`

#### 【FactorCard】`cvd_range_break_confirm_v1`
- **公式/逻辑**: 突破N根区间边界且放量与cvd_norm同向激增=真实突破动能确认，过滤无资金流配合的假突破噪音，抓干净波段
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
  - `vol_mult`: default=1.8, low=1.2, high=3.0 (float)
- **适用状态**: `区间突破确认(放量+CVD同向)`
- **失效条件**: `假突破(突破后CVD背离、量能不足)`
- **注册插件**: `trading/agent/signals_custom/cvd_range_break_confirm_v1.py`

#### 【FactorCard】`cvd_reclaim_range_v1`
- **公式/逻辑**: 影线扫过近期流动性池后收回归位且CVD转向=扫止损后重新定价,反向吃回摆
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=60 (int)
- **适用状态**: `区间震荡/蓄力期流动性扫荡(liquidity_grab场景)`
- **失效条件**: `扫荡后不回缩直接单边突破`
- **注册插件**: `trading/agent/signals_custom/cvd_reclaim_range_v1.py`

#### 【FactorCard】`cvd_regime_switch_v1`
- **公式/逻辑**: CVD标准化分位穿越±1.8σ且价格动量同向=资金流极端拥挤，等待均值回归捕捉高赔率回调
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=48, low=24, high=120 (int)
  - `high_thresh`: default=1.8, low=1.2, high=3.0 (float)
  - `low_thresh`: default=-1.8, low=-3.0, high=-1.2 (float)
- **适用状态**: `CVD极端分位反转/趋势耗竭`
- **失效条件**: `CVD持续单边极端无回归`
- **注册插件**: `trading/agent/signals_custom/cvd_regime_switch_v1.py`

#### 【FactorCard】`cvd_reset_thrust_v1`
- **公式/逻辑**: CVD从极值回归零轴=主动卖压耗尽，扫低点后反转做多
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=20, high=100 (int)
  - `cvd_thr`: default=0.04, low=0.02, high=0.06 (float)
- **适用状态**: `日内震荡/CVD极值回归零轴`
- **失效条件**: `趋势日CVD不回归继续单向加速`
- **注册插件**: `trading/agent/signals_custom/cvd_reset_thrust_v1.py`

#### 【FactorCard】`cvd_rolling_divergence_v1`
- **公式/逻辑**: 价跌而CVD走高=隐藏买盘背离，前瞻底部反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=48, low=12, high=200 (int)
- **适用状态**: `底背离蓄力`
- **失效条件**: `趋势同步无背离`
- **注册插件**: `trading/agent/signals_custom/cvd_rolling_divergence_v1.py`

#### 【FactorCard】`cvd_slope_breakout_v1`
- **公式/逻辑**: cvd_norm斜率持续走强且价格创新高=资金驱动主升，放开止盈跑趋势
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=10, high=120 (int)
  - `cvd_slope`: default=0.2, low=0.05, high=0.6 (float)
- **适用状态**: `资金流加速推动的趋势段`
- **失效条件**: `cvd走平无动能`
- **注册插件**: `trading/agent/signals_custom/cvd_slope_breakout_v1.py`

#### 【FactorCard】`cvd_slope_divergence_v1`
- **公式/逻辑**: 价格创新高但CVD未确认=假突破背离，反向收割吃回撤
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=5, high=100 (int)
- **适用状态**: `震荡区间假突破`
- **失效条件**: `强趋势中价格与CV同步`
- **注册插件**: `trading/agent/signals_custom/cvd_slope_divergence_v1.py`

#### 【FactorCard】`cvd_slope_trend_v1`
- **公式/逻辑**: cvd_norm斜率持续为正且价在均线上=真实资金推动趋势,顺势持仓吃主升
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=120 (int)
  - `cvd_thresh`: default=0.05, low=0.0, high=0.6 (float)
- **适用状态**: `资金持续净流入的动量趋势段`
- **失效条件**: `CVD横盘震荡无方向`
- **注册插件**: `trading/agent/signals_custom/cvd_slope_trend_v1.py`

#### 【FactorCard】`cvd_squeeze_breakout_v1_v1`
- **公式/逻辑**: 布林带宽度处于历史低位识别波动率挤压，突破时要求CVD同向偏离均值确认主动流介入，过滤无量假突破，专吃主升浪起涨段
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `bb_len`: default=20, low=15, high=50 (int)
  - `bb_mult`: default=2.0, low=1.5, high=2.5 (float)
  - `width_pctl`: default=0.04, low=0.02, high=0.08 (float)
  - `cvd_thresh`: default=0.05, low=0.01, high=0.4 (float)
- **适用状态**: `波动率极度压缩（带宽历史低分位）后的CVD确认放量突破`
- **失效条件**: `带宽未压缩、突破缩量、CVD不确认方向`
- **注册插件**: `trading/agent/signals_custom/cvd_squeeze_breakout_v1_v1.py`

#### 【FactorCard】`cvd_squeeze_breakout_v1_v2`
- **公式/逻辑**: 布林带宽压缩到低分位=波动率挤压蓄能，放量突破且cvd_norm同向激增确认真突破，放开止盈吃主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=20, high=100 (int)
  - `bw`: default=0.035, low=0.015, high=0.08 (float)
  - `cvd`: default=0.25, low=0.05, high=0.5 (float)
- **适用状态**: `波动压缩后扩张初期`
- **失效条件**: `带宽未压缩时的无序毛刺突破`
- **注册插件**: `trading/agent/signals_custom/cvd_squeeze_breakout_v1_v2.py`

#### 【FactorCard】`cvd_squeeze_breakout_v2`
- **公式/逻辑**: 挤压后突破仅当主动流cvd同向确认才进场，过滤无买盘支撑的假突破扫损
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `win`: default=50, low=20, high=120 (int)
  - `squeeze`: default=0.4, low=0.2, high=0.8 (float)
  - `cvd_thr`: default=0.05, low=0.01, high=0.5 (float)
- **适用状态**: `波动挤压释放初期(低带宽后放量突破)`
- **失效条件**: `窄幅横盘无释放或假突破(价破轨但cvd未同向)`
- **注册插件**: `trading/agent/signals_custom/cvd_squeeze_breakout_v2.py`

#### 【FactorCard】`cvd_squeeze_breakout_v3`
- **公式/逻辑**: 内层区间压缩+外层带宽突破，CVD同向激增确认真突破而非猎杀
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=20, high=100 (int)
  - `compress`: default=0.5, low=0.2, high=0.8 (float)
  - `cvd_thr`: default=0.05, low=0.0, high=0.4 (float)
- **适用状态**: `波动率挤压后放量突破`
- **失效条件**: `带宽未压缩的无序毛刺`
- **注册插件**: `trading/agent/signals_custom/cvd_squeeze_breakout_v3.py`

#### 【FactorCard】`cvd_squeeze_breakout_v4`
- **公式/逻辑**: 区间压缩+收盘突破+滚动CVD同向激增=真突破确认，只吃带订单流背书的爆发段，杜绝无量毛刺
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
  - `range_thr`: default=0.6, low=0.3, high=1.0 (float)
  - `cvd_thr`: default=0.05, low=0.01, high=0.5 (float)
- **适用状态**: `波动率压缩后真突破（区间收敛末端放量选择方向）`
- **失效条件**: `收敛后继续横盘无方向、假突破cvd反向`
- **注册插件**: `trading/agent/signals_custom/cvd_squeeze_breakout_v4.py`

#### 【FactorCard】`cvd_squeeze_breakout_v5`
- **公式/逻辑**: 区间波动率压缩后放量扩张突破,且cvd_norm同向确认=真突破,放开止盈吃主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=5, high=120 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
  - `expand_ratio`: default=1.8, low=1.1, high=3.0 (float)
- **适用状态**: `vol_expand(波动率扩张突破)`
- **失效条件**: `窄幅横盘无方向/cvd背离`
- **注册插件**: `trading/agent/signals_custom/cvd_squeeze_breakout_v5.py`

#### 【FactorCard】`cvd_squeeze_breakout_v6`
- **公式/逻辑**: 布林带压缩蓄能后放量突破，叠加cvd_norm同向激增确认真突破，放开止盈吃主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `window`: default=20, low=5, high=100 (int)
  - `mult`: default=2.0, low=1.0, high=3.0 (float)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
  - `squeeze`: default=0.04, low=0.01, high=0.1 (float)
- **适用状态**: `波动率压缩→扩张（vol_squeeze→vol_expand）`
- **失效条件**: `带宽未压缩时的无序毛刺、假突破无CVD配合`
- **注册插件**: `trading/agent/signals_custom/cvd_squeeze_breakout_v6.py`

#### 【FactorCard】`cvd_squeeze_burst_v1`
- **公式/逻辑**: 布林挤压(区间相对均幅收窄)后突破,须cvd_norm同向爆发+主动流同向确认=真挤压突破,初始极窄止损截断假突破,放开吃主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=15, high=80 (int)
  - `cvd_thr`: default=0.04, low=0.02, high=0.06 (float)
  - `squeeze_ratio`: default=0.6, low=0.3, high=1.0 (float)
- **适用状态**: `波动率压缩后扩张过渡期(vol_squeeze→vol_expand)`
- **失效条件**: `已处于高波动无压缩态`
- **注册插件**: `trading/agent/signals_custom/cvd_squeeze_burst_v1.py`

#### 【FactorCard】`cvd_squeeze_ignition_v1`
- **公式/逻辑**: 短窗波动被长窗压制=挤压成型，价破长窗带且CVD同向=真突破点火，吃主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `short`: default=20, low=5, high=60 (int)
  - `long`: default=80, low=30, high=200 (int)
  - `comp`: default=0.6, low=0.3, high=0.9 (float)
- **适用状态**: `波动率压缩后爆发（Squeeze Release）`
- **失效条件**: `带宽未压缩的无序毛刺、CVD不确认`
- **注册插件**: `trading/agent/signals_custom/cvd_squeeze_ignition_v1.py`

#### 【FactorCard】`cvd_sweep_confirm_v1_v1`
- **公式/逻辑**: 价格扫荡关键位后CVD确认反转方向，七参追加订单流过滤假突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.08 (float)
- **适用状态**: `区间震荡+流动性扫荡`
- **失效条件**: `单边趋势突破无回撤`
- **注册插件**: `trading/agent/signals_custom/cvd_sweep_confirm_v1_v1.py`

#### 【FactorCard】`cvd_sweep_divergence_v1`
- **公式/逻辑**: 价格创新低而CVD未创新低=空头力竭背离，扫荡猎杀后反转吃反弹
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `sweep`: default=0.003, low=0.001, high=0.01 (float)
- **适用状态**: `区间震荡/均值回归，流动性扫荡后`
- **失效条件**: `强趋势突破市，扫荡后价格不回归`
- **注册插件**: `trading/agent/signals_custom/cvd_sweep_divergence_v1.py`

#### 【FactorCard】`cvd_swing_divergence_v1`
- **公式/逻辑**: 价格创新高而资金流净流出=假突破 CvD背离极窄止损高赔率
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=8, high=60 (int)
  - `cvd_threshold`: default=0.03, low=0.01, high=0.08 (float)
- **适用状态**: `趋势末端/资金流背离期`
- **失效条件**: `CVD同向确认趋势延续`
- **注册插件**: `trading/agent/signals_custom/cvd_swing_divergence_v1.py`

#### 【FactorCard】`cvd_taker_breakout_thrust_v1`
- **公式/逻辑**: 放量突破+cvd同向激增+taker同向=真突破确认,过滤假突破吃主升
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `波动扩张初期/真突破`
- **失效条件**: `窄幅横盘无量,cvd不配合`
- **注册插件**: `trading/agent/signals_custom/cvd_taker_breakout_thrust_v1.py`

#### 【FactorCard】`cvd_taker_divergence_fade_v1`
- **公式/逻辑**: 价格创新高/低而主动买卖流背离,捕捉脉冲衰竭后的均值回归高赔率插针
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
  - `ktaker`: default=10, low=3, high=40 (int)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `极端恐慌/狂热尖峰后衰竭(vol_expand尾部)`
- **失效条件**: `强趋势延续(taker持续同向确认价格)`
- **注册插件**: `trading/agent/signals_custom/cvd_taker_divergence_fade_v1.py`

#### 【FactorCard】`cvd_taker_divergence_trap_v1_v1`
- **公式/逻辑**: 价格创新高/新低而主动买卖流(taker_delta)与累积净流入(cvd_norm)双双背离=聪明钱反向操作，放量确认陷阱有效，捕捉高赔率反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `div_thresh`: default=0.15, low=0.05, high=0.4 (float)
  - `vol_mult`: default=1.5, low=1.0, high=3.0 (float)
- **适用状态**: `趋势末端派发/吸筹完成、波动扩张初期`
- **失效条件**: `强单边趋势中无背离、或低量横盘`
- **注册插件**: `trading/agent/signals_custom/cvd_taker_divergence_trap_v1_v1.py`

#### 【FactorCard】`cvd_trap_breakout_v1_v1`
- **公式/逻辑**: 价格突破区间但CVD反向=空头回补/多头回补推价非真实买/卖盘=流动性陷阱，反向做吃猎杀止损后的回归
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=36, low=12, high=80 (int)
  - `trap_thr`: default=0.025, low=0.01, high=0.08 (float)
- **适用状态**: `突破假突破猎杀`
- **失效条件**: `真突破伴随flow同向确认`
- **注册插件**: `trading/agent/signals_custom/cvd_trap_breakout_v1_v1.py`

#### 【FactorCard】`cvd_trend_confirm_v1`
- **公式/逻辑**: 价格突破近期边界且CVD同向净流入确认=真突破，避免无量假突破被洗
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `波动率扩张初期/趋势启动`
- **失效条件**: `横盘无方向、cvd背离失效`
- **注册插件**: `trading/agent/signals_custom/cvd_trend_confirm_v1.py`

#### 【FactorCard】`cvd_trend_continuation_v1`
- **公式/逻辑**: 价格突破区间且CVD均线同向累积=真实趋势延续，规避量价背离陷阱
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=10, high=120 (int)
- **适用状态**: `趋势延续确认段`
- **失效条件**: `价格新高但CVD背离(假突破)`
- **注册插件**: `trading/agent/signals_custom/cvd_trend_continuation_v1.py`

#### 【FactorCard】`cvd_trend_exhaustion_reversal_v1`
- **公式/逻辑**: 价格延续趋势但CVD已达极值且主动买卖流衰减=趋势动能耗尽，捕捉高赔率反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `extreme_threshold`: default=0.7, low=0.5, high=0.9 (float)
  - `reversion_strength`: default=0.6, low=0.3, high=0.8 (float)
- **适用状态**: `趋势末端CVD极值背离+动量衰减`
- **失效条件**: `CVD持续单向扩张无衰减`
- **注册插件**: `trading/agent/signals_custom/cvd_trend_exhaustion_reversal_v1.py`

#### 【FactorCard】`cvd_trend_exhaustion_v1_v1`
- **公式/逻辑**: 价格与CVD同向趋势但CVD斜率急剧反转=主动资金撤退先于价格,捕捉趋势耗竭反转的高盈亏比左侧机会
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `trend_lb`: default=30, low=15, high=60 (int)
  - `exh_lb`: default=8, low=4, high=20 (int)
  - `div_thr`: default=0.08, low=0.03, high=0.2 (float)
- **适用状态**: `单边趋势加速末段(主升/主跌后半程)`
- **失效条件**: `趋势早期或中继调整期(CVD仍同向加速)`
- **注册插件**: `trading/agent/signals_custom/cvd_trend_exhaustion_v1_v1.py`

#### 【FactorCard】`cvd_trend_pullback_entry_v1`
- **公式/逻辑**: CVD持续单向确认主动资金单边流入/流出趋势，回调时CVD暂时回撤但未破坏趋势结构，顺趋势加仓博取主升浪延续，止损设于回调低点/ATR
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `trend_len`: default=50, low=20, high=100 (int)
  - `pullback_len`: default=5, low=3, high=15 (int)
  - `cvd_trend_thresh`: default=0.15, low=0.08, high=0.3 (float)
  - `entry_thresh`: default=0.05, low=0.02, high=0.15 (float)
- **适用状态**: `CVD确认的持续趋势中回调入场`
- **失效条件**: `CVD震荡穿零/趋势反转初期`
- **注册插件**: `trading/agent/signals_custom/cvd_trend_pullback_entry_v1.py`

#### 【FactorCard】`cvd_trend_pullback_entry_v1_v1`
- **公式/逻辑**: 双EMA定趋势方向，回调至快慢均线之间黄金区域时，CVD同向+主动买卖确认=趋势延续而非反转，精准入场吃趋势第二/三浪，止损设于慢均线外极窄
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `ema_fast`: default=9, low=5, high=20 (int)
  - `ema_slow`: default=21, low=15, high=50 (int)
  - `cvd_thresh`: default=0.05, low=0.01, high=0.4 (float)
- **适用状态**: `趋势回调至均线区域的CVD确认入场`
- **失效条件**: `无趋势EMA缠绕、回调破坏结构、CVD反向`
- **注册插件**: `trading/agent/signals_custom/cvd_trend_pullback_entry_v1_v1.py`

#### 【FactorCard】`cvd_trend_pullback_entry_v1_v2`
- **公式/逻辑**: CVD norm确立趋势方向+回调期CVD回撤+主动流反向确认=趋势中高胜率加仓点，避免追高/抄底，利于让利润奔跑
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `trend_len`: default=50, low=30, high=100 (int)
  - `pullback_len`: default=10, low=5, high=25 (int)
  - `cvd_dip`: default=0.2, low=0.1, high=0.4 (float)
- **适用状态**: `主流单边趋势中的健康回调、资金流回补后的二次启动`
- **失效条件**: `无明确趋势(CVD平坦)、回调过深破坏结构、或无主动流反向确认`
- **注册插件**: `trading/agent/signals_custom/cvd_trend_pullback_entry_v1_v2.py`

#### 【FactorCard】`cvd_trend_pullback_entry_v2`
- **公式/逻辑**: CVD确立明确趋势方向，回调期taker_delta反向极大(恐慌性获利了结/止损)且CVD重新转向=回调结束，趋势方向低风险加仓
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `trend_lb`: default=48, low=24, high=120 (int)
  - `pull_lb`: default=6, low=3, high=20 (int)
  - `cv_thresh`: default=0.25, low=0.1, high=0.5 (float)
  - `td_thresh`: default=1.0, low=0.3, high=3.0 (float)
- **适用状态**: `强趋势回调中继`
- **失效条件**: `趋势模糊/横盘`
- **注册插件**: `trading/agent/signals_custom/cvd_trend_pullback_entry_v2.py`

#### 【FactorCard】`cvd_trend_pullback_resume_v1`
- **公式/逻辑**: 趋势回撤触及均线后CVD翻正+taker回归确认买方,顺势续涨吃整段主升
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `ma`: default=50, low=20, high=120 (int)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `已确立趋势中的健康回撤(趋势吸收跟单)`
- **失效条件**: `趋势衰竭/震荡市,回撤演变为反转且CVD持续为负`
- **注册插件**: `trading/agent/signals_custom/cvd_trend_pullback_resume_v1.py`

#### 【FactorCard】`cvd_trend_pullback_v1`
- **公式/逻辑**: 趋势方向门(均线斜率)+cvd_filter(回踩时净流入仍正)双确认，只在干净回调介入压假信号
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `len`: default=30, low=10, high=80 (int)
  - `cvd_th`: default=0.05, low=0.01, high=0.4 (float)
- **适用状态**: `趋势中段的资金净流入回踩`
- **失效条件**: `震荡无趋势或cvd背离`
- **注册插件**: `trading/agent/signals_custom/cvd_trend_pullback_v1.py`

#### 【FactorCard】`cvd_trend_pullback_v2`
- **公式/逻辑**: combo: gate=cvd_norm方向判定趋势态 + filter=价格回踩EMA且taker_delta同向确认才进场，顺资金流吃回踩延续，压掉无趋势假信号
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=60 (int)
  - `cvd_thr`: default=0.05, low=0.0, high=0.5 (float)
- **适用状态**: `资金流主导的持续性趋势（CVD单向堆积）中的回踩`
- **失效条件**: `CVD横盘无趋势或频繁翻转的震荡市`
- **注册插件**: `trading/agent/signals_custom/cvd_trend_pullback_v2.py`

#### 【FactorCard】`cvd_vol_breakout_v1`
- **公式/逻辑**: 放量突破且CVD同向激增=主动买盘确认真突破，过滤假突破降低磨损
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `vol_ratio`: default=1.5, low=1.0, high=4.0 (float)
  - `cvd_thr`: default=0.05, low=0.01, high=0.5 (float)
- **适用状态**: `放量真突破初期`
- **失效条件**: `缩量假突破/震荡`
- **注册插件**: `trading/agent/signals_custom/cvd_vol_breakout_v1.py`

#### 【FactorCard】`cvd_vol_expand_break_v1`
- **公式/逻辑**: 波动扩张K线+cvd同向=真突破确认，顺势吃主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=20, high=80 (int)
  - `range_mult`: default=2.5, low=1.5, high=4.0 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `vol_expand状态(PF=1.48)`
- **失效条件**: `窄幅横盘无波动扩张`
- **注册插件**: `trading/agent/signals_custom/cvd_vol_expand_break_v1.py`

#### 【FactorCard】`cvd_volume_momentum_confirm_v1`
- **公式/逻辑**: 价格+资金流+成交量三维共振过滤假突破，提高信号纯净度
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `cvd_threshold`: default=0.02, low=0.01, high=0.06 (float)
  - `vol_mult`: default=1.8, low=1.3, high=2.5 (float)
- **适用状态**: `放量突破确认期`
- **失效条件**: `缩量横盘无方向性资金流`
- **注册插件**: `trading/agent/signals_custom/cvd_volume_momentum_confirm_v1.py`

#### 【FactorCard】`cvd_wick_revert_v1`
- **公式/逻辑**: CVD极端值+反向长影线+taker反转=失衡回归
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `cvd_thr`: default=0.04, low=0.02, high=0.06 (float)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `CVD极值后的均值回归`
- **失效条件**: `趋势持续加速CVD同向`
- **注册插件**: `trading/agent/signals_custom/cvd_wick_revert_v1.py`

#### 【FactorCard】`cvd_zero_reclaim_reversion_v1`
- **公式/逻辑**: CVD从极值回归零轴=主动压耗尽,微观供需重置反向入场
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `日内震荡CVD极值回归`
- **失效条件**: `趋势日CVD归零后继续单向加速`
- **注册插件**: `trading/agent/signals_custom/cvd_zero_reclaim_reversion_v1.py`

#### 【FactorCard】`cvd_zscore_expansion_v1_v1`
- **公式/逻辑**: cvd_norm偏离其滚动z分位=主动买卖流异常放大，与价格突破同向=真突破确认，杜绝无量假突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=48, low=10, high=200 (int)
  - `zscore`: default=1.5, low=0.5, high=3.0 (float)
- **适用状态**: `波动率扩张/资金流突变的突破初段`
- **失效条件**: `cvd长期贴近0、无流状态分化`
- **注册插件**: `trading/agent/signals_custom/cvd_zscore_expansion_v1_v1.py`

#### 【FactorCard】`cvd_zscore_reversion_v1`
- **公式/逻辑**: cvd_norm滚动z-score极端值回归=聪明钱流向超买超卖修复，逆极端流吃回归赔率
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=60, low=20, high=200 (int)
  - `z`: default=2.5, low=1.5, high=4.0 (float)
- **适用状态**: `资金流极端偏离后的回归`
- **失效条件**: `趋势市中cvd持续单向漂移、不回归`
- **注册插件**: `trading/agent/signals_custom/cvd_zscore_reversion_v1.py`

#### 【FactorCard】`cvgd_breakout_confirm_v1_v1`
- **公式/逻辑**: 价格突破近N高/低但cvd_norm未同向确认视为假突破滞空；cvd归因突破方向时才释放真突破吃动量
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=20, low=5, high=100 (int)
  - `cvd_gate`: default=0.1, low=0.0, high=0.5 (float)
- **适用状态**: `趋势延续/突破确认`
- **失效条件**: `趋势盘入或cvd持续背离波动窗口内信号滞后`
- **注册插件**: `trading/agent/signals_custom/cvgd_breakout_confirm_v1_v1.py`

#### 【FactorCard】`delta_absorb_reversal_v1`
- **公式/逻辑**: 创波段新低却出现主动买量净流入(CVD回升)=抛压被吸收，左侧接恐慌反弹
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=50, low=10, high=150 (int)
- **适用状态**: `恐慌抛售末端/插针耗竭`
- **失效条件**: `持续单边下跌、主动卖量不衰减`
- **注册插件**: `trading/agent/signals_custom/delta_absorb_reversal_v1.py`

#### 【FactorCard】`delta_absorption_breakout_v1`
- **公式/逻辑**: 价格突破箱体且出现大单反向吸收(Delta逆向巨大)=主动单被被动单吃掉，确认真突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `absorb_mult`: default=1.5, low=0.8, high=3.0 (float)
- **适用状态**: `关键位突破确认期`
- **失效条件**: `突破无量/Delta同向单边`
- **注册插件**: `trading/agent/signals_custom/delta_absorption_breakout_v1.py`

#### 【FactorCard】`delta_absorption_reverse_v1`
- **公式/逻辑**: 价格创窗口新低但主动买盘窗口净流为正=杠杆清算被吸收，反向进场吃事件后动量；窄止损+让反弹奔跑，专捕插针反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
- **适用状态**: `恐慌插针末端/清算耗竭`
- **失效条件**: `持续单边下跌无主动买盘吸收`
- **注册插件**: `trading/agent/signals_custom/delta_absorption_reverse_v1.py`

#### 【FactorCard】`delta_absorption_reverse_v2`
- **公式/逻辑**: 大跌放量但主动买回归+价格不新低=大单吸收，反转入场
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=15, high=120 (int)
  - `vol_ratio`: default=1.8, low=1.2, high=3.0 (float)
- **适用状态**: `趋势回撤末端`
- **失效条件**: `单边暴跌无吸收`
- **注册插件**: `trading/agent/signals_custom/delta_absorption_reverse_v2.py`

#### 【FactorCard】`delta_absorption_sweep_v1`
- **公式/逻辑**: 主动买卖差吸收+放量扫荡后反转,用delta耗竭判定真假突破,震荡低波后爆发时尤有效
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=15, high=80 (int)
  - `delta_absorb`: default=0.15, low=0.05, high=0.3 (float)
  - `vol_mult`: default=2.5, low=1.5, high=4.0 (float)
- **适用状态**: `vol_expand|vol_squeeze`
- **失效条件**: `低波通道无方向突变`
- **注册插件**: `trading/agent/signals_custom/delta_absorption_sweep_v1.py`

#### 【FactorCard】`delta_absorption_v1`
- **公式/逻辑**: 放量且主动买卖方向与价格同向=真实吸收推动，顺势跟单吃整段
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=80 (int)
  - `vol_mult`: default=1.5, low=1.2, high=3.0 (float)
- **适用状态**: `趋势回撤中的大单吸收`
- **失效条件**: `放量但价格继续单向溃败（吸收失败）`
- **注册插件**: `trading/agent/signals_custom/delta_absorption_v1.py`

#### 【FactorCard】`delta_accum_break_v1`
- **公式/逻辑**: 滑动主动买量净额累积+价格突破+净流入确认,持续持仓吃整段单边(非对称进攻)
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=50, low=20, high=120 (int)
- **适用状态**: `主动买盘累积后的突破段`
- **失效条件**: `缩量无flow配合的毛刺突破`
- **注册插件**: `trading/agent/signals_custom/delta_accum_break_v1.py`

#### 【FactorCard】`delta_accumulation_breakout_v1_v1`
- **公式/逻辑**: 窗口内净主动买量占比持续为正且价格突破区间高点=资金驱动突破，流过滤掉无量毛刺
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=24, low=5, high=100 (int)
  - `delta_thr`: default=0.05, low=0.01, high=0.3 (float)
- **适用状态**: `底部资金持续流入后的放量突破`
- **失效条件**: `突破当根无净主动买盘(假突破)`
- **注册插件**: `trading/agent/signals_custom/delta_accumulation_breakout_v1_v1.py`

#### 【FactorCard】`delta_break_thrust_v1`
- **公式/逻辑**: 价格短窗位移+主动买卖流同向累积=动量脉冲确认，放开止盈奔跑
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=12, low=5, high=40 (int)
  - `k`: default=0.02, low=0.005, high=0.05 (float)
- **适用状态**: `放量动量脉冲主升/主跌`
- **失效条件**: `缩量阴跌、无主动流配合`
- **注册插件**: `trading/agent/signals_custom/delta_break_thrust_v1.py`

#### 【FactorCard】`delta_cvd_breakout_confirm_v1`
- **公式/逻辑**: 价格突破N期高低点且主动买量同向激增、CVD净流入确认=真突破，过滤无量假突破；配合窄止损+宽轨追踪吃主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=100 (int)
  - `cvd_thr`: default=0.05, low=0.01, high=0.5 (float)
- **适用状态**: `波动扩张/趋势确立初期`
- **失效条件**: `震荡无方向、无量假突破密集`
- **注册插件**: `trading/agent/signals_custom/delta_cvd_breakout_confirm_v1.py`

#### 【FactorCard】`delta_cvd_breakout_v1`
- **公式/逻辑**: 突破N高且主动买量同向激增+CVD净流入确认=真突破，过滤无flow配合的毛刺假突破，专吃爆发主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
  - `cvd_th`: default=0.05, low=0.0, high=0.6 (float)
- **适用状态**: `波动扩张初期/突破启动`
- **失效条件**: `窄幅横盘无方向、假突破频发`
- **注册插件**: `trading/agent/signals_custom/delta_cvd_breakout_v1.py`

#### 【FactorCard】`delta_cvd_squeeze_break_v1_v1`
- **公式/逻辑**: 布林带宽度历史低分位识别挤压，CVD增量同向激增+主动买卖量确认=真突破而非假突破，天然适配高盈亏比让利润奔跑
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `bb_lb`: default=20, low=15, high=40 (int)
  - `squeeze_pct`: default=0.025, low=0.01, high=0.05 (float)
  - `cvd_thresh`: default=0.05, low=0.01, high=0.2 (float)
- **适用状态**: `波动率极度压缩后的方向性释放`
- **失效条件**: `宽幅震荡/带宽未压缩的毛刺突破`
- **注册插件**: `trading/agent/signals_custom/delta_cvd_squeeze_break_v1_v1.py`

#### 【FactorCard】`delta_cvd_thrust_confirm_v1_v1`
- **公式/逻辑**: 三因子共振过滤假动量脉冲，确保突破有订单流支撑再追
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `move`: default=0.02, low=0.005, high=0.05 (float)
  - `delta_thr`: default=0.5, low=0.1, high=2.0 (float)
  - `cvd_thr`: default=0.05, low=0.01, high=0.3 (float)
- **适用状态**: `波动率扩张初期的真实动量爆发（价/主动流/CVD三者同向）`
- **失效条件**: `无量/背离拉升（仅价格动而流不确认）`
- **注册插件**: `trading/agent/signals_custom/delta_cvd_thrust_confirm_v1_v1.py`

#### 【FactorCard】`delta_distribution_rejection_v1_v1`
- **公式/逻辑**: 价价突破新高但滚动taker_delta净负(派发吸收)→逆向做空；跌破新低而净正→做多接回归
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=20, low=5, high=100 (int)
- **适用状态**: `假突破吸收/派发初期`
- **失效条件**: `真突破伴随持续净买入(多转空)推进价位不回`
- **注册插件**: `trading/agent/signals_custom/delta_distribution_rejection_v1_v1.py`

#### 【FactorCard】`delta_divergence_exhaustion_v1`
- **公式/逻辑**: 价格新高但主动买量递减=买方力竭；价格新低但主动卖量递减=卖方力竭；捕捉趋势反转前兆
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=15, low=5, high=40 (int)
  - `divergence_thr`: default=0.005, low=0.001, high=0.02 (float)
- **适用状态**: `趋势末期/动量衰竭`
- **失效条件**: `强趋势延续中失效`
- **注册插件**: `trading/agent/signals_custom/delta_divergence_exhaustion_v1.py`

#### 【FactorCard】`delta_divergence_fade_v1_v1`
- **公式/逻辑**: 价格创新高而CVD与主动卖盘净流出=动量背离，反向fade抓均值回归
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
  - `cvd_thr`: default=0.05, low=0.0, high=0.3 (float)
- **适用状态**: `假突破诱多/诱空（价格新高但CVD走弱）`
- **失效条件**: `真突破放量同向延续（CVD与delta持续同向）`
- **注册插件**: `trading/agent/signals_custom/delta_divergence_fade_v1_v1.py`

#### 【FactorCard】`delta_divergence_reversal_v1`
- **公式/逻辑**: 价格创新低而主动卖压未同步放大=量价背离，抓恐慌插针反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=120 (int)
- **适用状态**: `下跌/上涨末端抛压或买盘耗竭`
- **失效条件**: `趋势加速中背离反复失效`
- **注册插件**: `trading/agent/signals_custom/delta_divergence_reversal_v1.py`

#### 【FactorCard】`delta_exhaustion_reversal_v1`
- **公式/逻辑**: 主动卖量极值+CVD负值+价格新低=抛压耗竭反转；做多版捕捉恐慌插针底部
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `exh_thr`: default=0.03, low=0.01, high=0.08 (float)
- **适用状态**: `单边趋势末段/恐慌极值`
- **失效条件**: `趋势初段无耗竭特征`
- **注册插件**: `trading/agent/signals_custom/delta_exhaustion_reversal_v1.py`

#### 【FactorCard】`delta_exhaustion_reversal_v2`
- **公式/逻辑**: 价格触及区间极值+放量但taker_delta反向背离=主动推动力衰竭，押注均值回归反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=25, low=10, high=60 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.08 (float)
- **适用状态**: `极端波动后力竭`
- **失效条件**: `趋势加速延伸不衰竭`
- **注册插件**: `trading/agent/signals_custom/delta_exhaustion_reversal_v2.py`

#### 【FactorCard】`delta_flow_acceleration_v1`
- **公式/逻辑**: CVD快线超越慢线且价格同向=主动买卖流加速入场，捕捉趋势起涨瞬间的真突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `fast`: default=8, low=3, high=20 (int)
  - `slow`: default=24, low=12, high=72 (int)
  - `accel_thresh`: default=0.12, low=0.05, high=0.3 (float)
- **适用状态**: `波动率扩张初期/动量脉冲启动`
- **失效条件**: `CVD震荡无方向加速度`
- **注册插件**: `trading/agent/signals_custom/delta_flow_acceleration_v1.py`

#### 【FactorCard】`delta_momentum_acceleration_v1_v1`
- **公式/逻辑**: 主动买卖比例急放且cvd同向加速为入场，兼顾放量与单向承压(或做空承压)判断
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `mg`: default=0.3, low=0.1, high=0.8 (float)
  - `gate`: default=0.05, low=0.0, high=0.6 (float)
- **适用状态**: `动量脉冲启动/主动买卖扩张`
- **失效条件**: `震荡高波市单边taker无持续性易反复离场`
- **注册插件**: `trading/agent/signals_custom/delta_momentum_acceleration_v1_v1.py`

#### 【FactorCard】`delta_momentum_thrust_v1`
- **公式/逻辑**: 成交量激增且主动买卖流强同向推价=真实动量脉冲，切入后由trailing吃满整段
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `momentum_n`: default=5, low=3, high=20 (int)
  - `vol_ratio`: default=2.0, low=1.3, high=4.0 (float)
  - `delta_thr`: default=0.15, low=0.05, high=0.4 (float)
  - `thrust`: default=0.01, low=0.003, high=0.03 (float)
- **适用状态**: `放量脉冲+主动流同向驱动的动量爆发段`
- **失效条件**: `缩量阴跌或主动流背离的诱多/诱空`
- **注册插件**: `trading/agent/signals_custom/delta_momentum_thrust_v1.py`

#### 【FactorCard】`delta_pin_rejection_v1`
- **公式/逻辑**: 长影线=价格拒绝极值，叠加同侧主动买卖流(taker_delta)确认吸收，趋势同向共振时进场吃爆发，纯事件触发不靠方向押注
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `波动扩张初期/插针拒绝`
- **失效条件**: `窄幅横盘无方向、无主动流确认`
- **注册插件**: `trading/agent/signals_custom/delta_pin_rejection_v1.py`

#### 【FactorCard】`delta_pin_rejection_v2`
- **公式/逻辑**: 长下影+主动买盘吸收=多头拒绝下跌，抓恐慌反弹极值
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `恐慌插针/清算耗竭末端`
- **失效条件**: `趋势流畅无影线拒绝`
- **注册插件**: `trading/agent/signals_custom/delta_pin_rejection_v2.py`

#### 【FactorCard】`delta_pin_reversal_v1`
- **公式/逻辑**: 长下影+主动买盘吸收=多头拒绝下跌，趋势同向共振进场吃爆发，配极窄止损放开止盈
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `波动扩张初期/恐慌插针反弹`
- **失效条件**: `窄幅横盘无方向`
- **注册插件**: `trading/agent/signals_custom/delta_pin_reversal_v1.py`

#### 【FactorCard】`delta_pinbar_breakout_filter_v1`
- **公式/逻辑**: pinbar+突破位反向+CVD同向确认三重共振，7参验证真反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=15, high=80 (int)
  - `wick_ratio`: default=2.0, low=1.2, high=3.5 (float)
  - `cvd_thresh`: default=0.05, low=0.01, high=0.3 (float)
- **适用状态**: `假突破后pinbar反转确认期`
- **失效条件**: `真突破主升段(影线是正常回踩非反转)`
- **注册插件**: `trading/agent/signals_custom/delta_pinbar_breakout_filter_v1.py`

#### 【FactorCard】`delta_pinbar_breakout_v1`
- **公式/逻辑**: 长下/上影=多空拒绝，须主动买流与CVD同向确认才扣扳机，过滤假插针
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=20, high=80 (int)
  - `wick_ratio`: default=2.0, low=1.5, high=3.5 (float)
  - `cvd_thr`: default=0.05, low=0.0, high=0.4 (float)
  - `delta_thr`: default=0.1, low=0.02, high=0.5 (float)
- **适用状态**: `波动扩张初期/插针拒绝后放量延续`
- **失效条件**: `窄幅横盘无方向(影线噪声)`
- **注册插件**: `trading/agent/signals_custom/delta_pinbar_breakout_v1.py`

#### 【FactorCard】`delta_pinbar_rejection_v1`
- **公式/逻辑**: 长下影+主动买盘确认=多头拒绝下跌，趋势同向共振进场吃爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=20, high=100 (int)
  - `wick_ratio`: default=2.3, low=1.5, high=4.0 (float)
- **适用状态**: `恐慌插针/流动性扫荡反转`
- **失效条件**: `单边流畅趋势无影线`
- **注册插件**: `trading/agent/signals_custom/delta_pinbar_rejection_v1.py`

#### 【FactorCard】`delta_pressure_swing_v1_v1`
- **公式/逻辑**: 窗口内净主动买盘巨大但价格反跌=暗池吸筹耗尽抛压，逆向反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
  - `delta_thresh`: default=0.3, low=0.05, high=1.0 (float)
- **适用状态**: `恐慌插针后吸筹/派发反转`
- **失效条件**: `主动流与价格同向持续推进`
- **注册插件**: `trading/agent/signals_custom/delta_pressure_swing_v1_v1.py`

#### 【FactorCard】`delta_price_divergence_fade_v1`
- **公式/逻辑**: 价格新高/低但delta和CVD背离=假突破信号，均值回归反向进场
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `div_lb`: default=15, low=8, high=40 (int)
  - `min_price_move`: default=0.005, low=0.002, high=0.02 (float)
  - `delta_corr`: default=0.3, low=0.1, high=0.6 (float)
- **适用状态**: `趋势末端/动量衰竭`
- **失效条件**: `强趋势初期或delta与价格同步共振`
- **注册插件**: `trading/agent/signals_custom/delta_price_divergence_fade_v1.py`

#### 【FactorCard】`delta_range_accumulation_v1`
- **公式/逻辑**: 区间内净主动买持续累积后向上突破=蓄势为真突破，delta门过滤假突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
- **适用状态**: `区间震荡蓄势后的方向突破`
- **失效条件**: `区间中净delta反复翻转、无蓄势`
- **注册插件**: `trading/agent/signals_custom/delta_range_accumulation_v1.py`

#### 【FactorCard】`delta_squeeze_break_v1`
- **公式/逻辑**: 波动挤压后放量突破且主动买流同向确认=真突破，过滤假突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `n`: default=30, low=10, high=80 (int)
  - `k`: default=5, low=2, high=20 (int)
  - `cvd_thr`: default=0.05, low=0.01, high=0.5 (float)
- **适用状态**: `波动率压缩后扩张初期`
- **失效条件**: `持续单边高波动无压缩`
- **注册插件**: `trading/agent/signals_custom/delta_squeeze_break_v1.py`

#### 【FactorCard】`delta_squeeze_breakout_v1`
- **公式/逻辑**: 波动率压缩后由主动买流确认的真突破，窄止损设于挤压区间外，放开吃主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=80 (int)
  - `squeeze`: default=0.5, low=0.3, high=0.8 (float)
  - `cvd_th`: default=0.05, low=0.0, high=0.4 (float)
- **适用状态**: `波动挤压后放量突破初期`
- **失效条件**: `持续扩幅无序毛刺或低波动无方向`
- **注册插件**: `trading/agent/signals_custom/delta_squeeze_breakout_v1.py`

#### 【FactorCard】`delta_thrust_breakout_v1`
- **公式/逻辑**: 突破N期高低点且Taker主动买量占比与CVD同向确认=真突破，过滤影线假突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=24, low=8, high=96 (int)
  - `delta_thr`: default=0.15, low=0.05, high=0.6 (float)
- **适用状态**: `突破爆发段（放量+主动买盘+Taker净流入同向激增）`
- **失效条件**: `假突破缩量、CVD反向背离`
- **注册插件**: `trading/agent/signals_custom/delta_thrust_breakout_v1.py`

#### 【FactorCard】`delta_thrust_pulse_v1`
- **公式/逻辑**: 滚动主动买量净累积+价创新高=资金驱动脉冲，吃动量延续的非对称空间
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=80 (int)
- **适用状态**: `放量动量脉冲启动`
- **失效条件**: `无量阴跌或操纵式对倒放量`
- **注册插件**: `trading/agent/signals_custom/delta_thrust_pulse_v1.py`

#### 【FactorCard】`delta_volume_break_v1`
- **公式/逻辑**: 累积delta净方向+价格突破+放量三重确认，捕捉动量爆发的高赔率启动点
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=15, low=5, high=40 (int)
  - `delta_thr`: default=50000, low=10000, high=200000 (int)
  - `cooldown`: default=5, low=2, high=12 (int)
- **适用状态**: `放量动量突破初期`
- **失效条件**: `delta方向与价格背离（量价背离=假突破）`
- **注册插件**: `trading/agent/signals_custom/delta_volume_break_v1.py`

#### 【FactorCard】`delta_volume_surge_breakout_v1`
- **公式/逻辑**: 唐奇安突破+成交量放大+taker_delta单向主导+CVD同向=真突破高概率确认
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=40 (int)
  - `vol_mult`: default=1.8, low=1.3, high=3.0 (float)
  - `cvd_th`: default=0.05, low=0.01, high=0.25 (float)
- **适用状态**: `波动率挤压后放量突破，主动买卖单同向确认`
- **失效条件**: `突破后3根内CVD反向或回落箱体`
- **注册插件**: `trading/agent/signals_custom/delta_volume_surge_breakout_v1.py`

#### 【FactorCard】`delta_wick_absorption_v1`
- **公式/逻辑**: 长影线=杠杆被扫，须有同向主动买卖流承接且放量确认拒绝，吃事件后动量
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `vol_n`: default=30, low=10, high=60 (int)
  - `wick`: default=2.0, low=1.5, high=4.0 (float)
  - `vmult`: default=1.5, low=1.0, high=3.0 (float)
- **适用状态**: `恐慌插针/清算耗竭后的方向拒绝`
- **失效条件**: `缩量阴针(无主动流承接)=回避不接`
- **注册插件**: `trading/agent/signals_custom/delta_wick_absorption_v1.py`

#### 【FactorCard】`delta_wick_absorption_v1_v1`
- **公式/逻辑**: 长下影=多头拒绝下跌，叠加当根主动买量(taker_delta>0)确认承接真实，专吃插针后动量延续而非极值价差
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `恐慌插针/清算耗竭反弹`
- **失效条件**: `缩量阴针无主动买盘承接`
- **注册插件**: `trading/agent/signals_custom/delta_wick_absorption_v1_v1.py`

#### 【FactorCard】`delta_wick_absorption_v1_v2`
- **公式/逻辑**: 长影线+当根主动买量净流入(delta>0)=真实吸收抛压而非诱多，插针拒绝进场吃事件后动量
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `delta_thr`: default=0.1, low=-0.5, high=0.5 (float)
- **适用状态**: `恐慌插针/流动性猎杀后的耗竭反转`
- **失效条件**: `持续单边下跌中下影被继续砸穿`
- **注册插件**: `trading/agent/signals_custom/delta_wick_absorption_v1_v2.py`

#### 【FactorCard】`delta_wick_rejection_v1`
- **公式/逻辑**: 长下影+当根主动买量激增=杠杆清算耗竭后多头拒绝下跌，吃爆发反弹
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `delta_thresh`: default=1.5, low=0.5, high=5.0 (float)
- **适用状态**: `恐慌插针/波动扩张初期`
- **失效条件**: `窄幅无影线无主动买卖流`
- **注册插件**: `trading/agent/signals_custom/delta_wick_rejection_v1.py`

#### 【FactorCard】`delta_wick_rejection_v2_v1`
- **公式/逻辑**: 长下影+当根主动买量确认=多头拒绝下跌，事件后动量延续进场，吃爆发主升
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `恐慌插针/流动性扫荡后（长影线+主动反向吃单拒绝）`
- **失效条件**: `真突破放量延续（影线被有效突破、收回失败）`
- **注册插件**: `trading/agent/signals_custom/delta_wick_rejection_v2_v1.py`

#### 【FactorCard】`donchian_breakout_hold_v1_v1`
- **公式/逻辑**: 董事会D-022假设H1(趋势跟踪)：唐奇安突破+量能确认入场，固定持有窗+3%止损保护。针对c446诊断的均值回归牛市全灭——趋势段应有正交结构；盈亏比目标>2靠持有窗让利润兑现，而非固定止盈截断
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `n`: default=20, low=10, high=60 (int)
  - `hold`: default=12, low=4, high=48 (int)
  - `vol_ratio`: default=1.5, low=1.0, high=3.0 (float)
- **适用状态**: `波动扩张期的趋势启动段：放量突破N期高低点（枪十七C-04扩张态）`
- **失效条件**: `窄幅压缩横盘（假突破频繁磨损）与放量衰竭末端（突破即顶）`
- **注册插件**: `trading/agent/signals_custom/donchian_breakout_hold_v1_v1.py`

#### 【FactorCard】`ema_taker_div_macrowave_v1`
- **公式/逻辑**: EMA交叉+当根主动买卖流同向爆发同步确认趋势有效性，非高频乱交
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `emal`: default=21, low=8, high=55 (int)
  - `emas`: default=8, low=3, high=21 (int)
  - `div_thr`: default=0.08, low=0.02, high=0.2 (float)
- **适用状态**: `趋势启动初期动量确认放量背冲`
- **失效条件**: `震荡无趋势 EMA 纠缠发散`
- **注册插件**: `trading/agent/signals_custom/ema_taker_div_macrowave_v1.py`

#### 【FactorCard】`engulf_volume_confirm_v1_v1`
- **公式/逻辑**: 吞没形态+放量确认，捕捉K线级反转信号的高盈亏比进场
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `vol_ratio`: default=1.5, low=1.2, high=2.5 (float)
- **适用状态**: `趋势回调/反弹末端`
- **失效条件**: `低波动横盘无方向性K线`
- **注册插件**: `trading/agent/signals_custom/engulf_volume_confirm_v1_v1.py`

#### 【FactorCard】`engulfing_momentum_shift_v1_v1`
- **公式/逻辑**: 经典K线吞没形态+CVD方向确认+放量共振=纯价格行为信号，不需要任何冻结模板。n=20时bar=10根，吞没后立即入场追求2.5:1+赔率
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=30 (int)
  - `min_body_frac`: default=0.3, low=0.15, high=0.5 (float)
  - `cvd_shift`: default=0.02, low=0.005, high=0.045 (float)
- **适用状态**: `trend_down区间反转/trend_up中回调吸收`
- **失效条件**: `假吞没延续反转后快速回撤/缩量吞没`
- **注册插件**: `trading/agent/signals_custom/engulfing_momentum_shift_v1_v1.py`

#### 【FactorCard】`exhaustion_climax_reversal_v1`
- **公式/逻辑**: 放量超长影线K线=情绪极端释放后的反转信号，形态越极端信号越强
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
  - `climax_mult`: default=1.8, low=1.3, high=3.0 (float)
- **适用状态**: `趋势末期放量长影线`
- **失效条件**: `持续缩量横盘无异常K线`
- **注册插件**: `trading/agent/signals_custom/exhaustion_climax_reversal_v1.py`

#### 【FactorCard】`exhaustion_fade_v1_v1`
- **公式/逻辑**: 当taker_delta极端但价格拒绝跟随，表明主动买/卖已耗竭，反向切入吃均值回归波段
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
  - `ext_mult`: default=0.85, low=0.7, high=0.95 (float)
- **适用状态**: `波动扩张期/动量耗竭转折`
- **失效条件**: `单边趋势主升段taker持续净流入`
- **注册插件**: `trading/agent/signals_custom/exhaustion_fade_v1_v1.py`

#### 【FactorCard】`false_breakout_cvd_divergence_v1`
- **公式/逻辑**: 价格突破新高但累积CVD未跟随=机构出货散户接盘=假突破，反向做空吃均值回归
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `cvd_pct`: default=0.0, low=-0.3, high=0.3 (float)
- **适用状态**: `区间震荡/趋势末期假突破频发`
- **失效条件**: `强单边趋势中CVD与价格同步无背离`
- **注册插件**: `trading/agent/signals_custom/false_breakout_cvd_divergence_v1.py`

#### 【FactorCard】`flow_confirmed_breakout_v1_v1`
- **公式/逻辑**: 价格突破区间极值且主动买/卖流同向+净流入确认，过滤假突破，吃真突破主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `cvd_thresh`: default=0.05, low=0.0, high=0.6 (float)
- **适用状态**: `波动扩张初期真突破`
- **失效条件**: `无量毛刺假突破/cvd背离`
- **注册插件**: `trading/agent/signals_custom/flow_confirmed_breakout_v1_v1.py`

#### 【FactorCard】`flow_confirmed_breakout_v2`
- **公式/逻辑**: 放量突破且CVD主动买盘同向激增=真突破确认，过滤无flow配合的假突破，吃趋势主升浪；窄止损+追踪止盈放开空间至2.5:1+
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `vol_mult`: default=1.5, low=1.0, high=4.0 (float)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `波动扩张初期/趋势加速段`
- **失效条件**: `缩量假突破、震荡无方向`
- **注册插件**: `trading/agent/signals_custom/flow_confirmed_breakout_v2.py`

#### 【FactorCard】`flow_exhaustion_reversal_v1`
- **公式/逻辑**: RSI极端+放量衰竭+CVD回收=卖压三重耗竭反转信号，taker流向验证
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=15, high=80 (int)
  - `rsi_thresh`: default=32, low=20, high=40 (float)
  - `vol_ratio`: default=1.3, low=1.1, high=2.0 (float)
  - `cvd_recovery`: default=0.08, low=0.03, high=0.25 (float)
- **适用状态**: `恐慌性抛售后卖压耗竭`
- **失效条件**: `趋势中段的RSI偏低+持续抛压(逆势接刀)`
- **注册插件**: `trading/agent/signals_custom/flow_exhaustion_reversal_v1.py`

#### 【FactorCard】`flow_momentum_continuation_v1`
- **公式/逻辑**: 结构门=价格回收N-bar高低点(突破)，过滤门=滚动taker_delta同向+ cvd_norm确认，纯flow确认的动量延续吃整段趋势
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=80 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `动量延续(vol_expand)`
- **失效条件**: `震荡无方向、突破无flow配合`
- **注册插件**: `trading/agent/signals_custom/flow_momentum_continuation_v1.py`

#### 【FactorCard】`flow_squeeze_breakout_v1_v1`
- **公式/逻辑**: 压缩区间+当根taker_delta同向激增=真实动量脉冲起点，截断快损让利润奔跑
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=15, high=120 (int)
  - `compress_ratio`: default=0.4, low=0.2, high=0.7 (float)
  - `td_thr`: default=0.3, low=0.1, high=1.0 (float)
- **适用状态**: `波动率压缩后主动买单涌入的动量脉冲`
- **失效条件**: `无压缩的毛刺突破`
- **注册插件**: `trading/agent/signals_custom/flow_squeeze_breakout_v1_v1.py`

#### 【FactorCard】`flow_squeeze_release_v1`
- **公式/逻辑**: 结构门=波动率压缩后range爆发突破定方向，过滤门=cvd_norm同向激增确认真突破，专吃vol_expand高PF(4.79)主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `expand_mult`: default=2.0, low=1.2, high=4.0 (float)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `波动扩张初期(vol_expand)：压缩后放量突破`
- **失效条件**: `窄幅横盘无方向、趋势突转`
- **注册插件**: `trading/agent/signals_custom/flow_squeeze_release_v1.py`

#### 【FactorCard】`flow_trend_ignition_v1`
- **公式/逻辑**: 双窗斜率定趋势方向+主动买卖净流与CVD同向确认，专吃trend状态高PF主升浪，过滤震荡假信号
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `fast`: default=20, low=5, high=60 (int)
  - `slow`: default=60, low=20, high=150 (int)
  - `lb`: default=30, low=10, high=80 (int)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
  - `td_mult`: default=0.3, low=0.1, high=0.8 (float)
- **适用状态**: `trend_up/trend_down 趋势加速期`
- **失效条件**: `横盘震荡无方向、CVD与主动流背离`
- **注册插件**: `trading/agent/signals_custom/flow_trend_ignition_v1.py`

#### 【FactorCard】`funding_basis_confluence_v1_v1`
- **公式/逻辑**: 结合资金费率偏移与价格突破结构，双重确认趋势方向后进入，过滤掉单边噪声
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=20, low=10, high=40 (int)
  - `fdb`: default=0.001, low=0.0005, high=0.003 (float)
  - `bas`: default=0.0005, low=0.0001, high=0.002 (float)
- **适用状态**: `trend_up_or_trend_down`
- **失效条件**: `when funding and basis give conflicting directional signals`
- **注册插件**: `trading/agent/signals_custom/funding_basis_confluence_v1_v1.py`

#### 【FactorCard】`funding_basis_divergence_v1_v1`
- **公式/逻辑**: 历史性最低资金费率与价格上涨背离指示做多
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `basis_lb`: default=21, low=10, high=60 (int)
- **适用状态**: `资金利率背离收敛`
- **失效条件**: `趋势强劲持续`
- **注册插件**: `trading/agent/signals_custom/funding_basis_divergence_v1_v1.py`

#### 【FactorCard】`funding_basis_extreme_v1_v1`
- **公式/逻辑**: 极端cvd_norm+资金费率激增+价格创新低=恐慌抄底；反之做空
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `n`: default=48, low=5, high=200 (int)
  - `ft`: default=1.5, low=1.0, high=5.0 (float)
  - `bt`: default=0.98, low=0.85, high=0.99 (float)
- **适用状态**: `vol_expand`
- **失效条件**: `无极端资金费率或basis溢出`
- **注册插件**: `trading/agent/signals_custom/funding_basis_extreme_v1_v1.py`

#### 【FactorCard】`funding_crowd_fade_v1_v1`
- **公式/逻辑**: 资金费率极端+cvd背离=拥挤交易反转信号，做反向吃去杠杆波段
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `fr_extreme`: default=0.0005, low=0.0002, high=0.001 (float)
  - `cvd_extreme`: default=0.35, low=0.2, high=0.5 (float)
- **适用状态**: `拥挤度极端反转`
- **失效条件**: `单边趋势中拥挤度持续`
- **注册插件**: `trading/agent/signals_custom/funding_crowd_fade_v1_v1.py`

#### 【FactorCard】`funding_cvd_divergence_trap_v1`
- **公式/逻辑**: 永续合约特有：费率极高+价格推高但主动买流不跟=杠杆拥挤无现货支撑，高赔率fade
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=24, low=12, high=48 (int)
  - `funding_threshold`: default=0.05, low=0.02, high=0.1 (float)
  - `cvd_divergence`: default=0.15, low=0.08, high=0.3 (float)
- **适用状态**: `资金费率极值+价格创新高但CVD背离=多头陷阱/空头陷阱`
- **失效条件**: `资金费率常态或CVD同向确认`
- **注册插件**: `trading/agent/signals_custom/funding_cvd_divergence_trap_v1.py`

#### 【FactorCard】`funding_cvd_extreme_reversal_v1_v1`
- **公式/逻辑**: 永续合约资金费率极值对应多空拥挤，CVD背离揭示主动流撤退，捕捉拥挤平仓反转波段
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=48, low=24, high=120 (int)
  - `fr_z`: default=2.0, low=1.5, high=3.0 (float)
  - `cvd_z`: default=2.0, low=1.5, high=3.0 (float)
- **适用状态**: `资金费率极值+CVD背离的拥挤度反转`
- **失效条件**: `强趋势单边推进中CVD与价格同步无背离`
- **注册插件**: `trading/agent/signals_custom/funding_cvd_extreme_reversal_v1_v1.py`

#### 【FactorCard】`funding_cvd_extreme_reversion_v1`
- **公式/逻辑**: 极端资金费率代理+CVD单向拥挤=多空单边拥挤度极限，高胜率恐慌均值回归
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=48, low=24, high=96 (int)
  - `funding_thresh`: default=0.05, low=0.02, high=0.15 (float)
  - `cvd_thresh`: default=0.05, low=0.01, high=0.85 (float)
- **适用状态**: `资金费率极端+单边CVD拥挤`
- **失效条件**: `资金费率回归常态/CVD反转`
- **注册插件**: `trading/agent/signals_custom/funding_cvd_extreme_reversion_v1.py`

#### 【FactorCard】`funding_cvd_regime_pump_v1`
- **公式/逻辑**: 结合资金费率利多信号与真实 CVD/taker 确认防止永续烂反弹假突破做多
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `n`: default=20, low=8, high=60 (int)
  - `ft`: default=0.015, low=0.005, high=0.04 (float)
  - `ct`: default=0.1, low=0.05, high=0.3 (float)
- **适用状态**: `资金费率利多+真实买盘推动下行情启动`
- **失效条件**: `僵尸推进 CVD 暴涨但价格未动`
- **注册插件**: `trading/agent/signals_custom/funding_cvd_regime_pump_v1.py`

#### 【FactorCard】`funding_cvd_reversal_v1`
- **公式/逻辑**: 极端资金费率=Crowded Position信号，配合CVD背离确认边际买/卖力衰竭，反向高赔率进场
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=50, low=20, high=200 (int)
  - `fr_threshold`: default=0.0003, low=0.0001, high=0.001 (float)
  - `cvd_threshold`: default=-0.15, low=-0.5, high=0.5 (float)
- **适用状态**: `极端拥挤反转期`
- **失效条件**: `资金费率长期稳定无极端`
- **注册插件**: `trading/agent/signals_custom/funding_cvd_reversal_v1.py`

#### 【FactorCard】`funding_extreme_reversion_v1`
- **公式/逻辑**: 极端正/负资费+价格情绪过热/过冷触发反向
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `funding`: default=0.005, low=0.0, high=0.02 (float)
- **适用状态**: `极端资费市`
- **失效条件**: `资费未达阈值`
- **注册插件**: `trading/agent/signals_custom/funding_extreme_reversion_v1.py`

#### 【FactorCard】`funding_extreme_spring_v1_v1`
- **公式/逻辑**: 融合资金费率极值陷阱信号，低波窗口爆发下影线进场吃恐慌扫尾反弹。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=24, low=8, high=60 (int)
  - `wick_ratio`: default=3.0, low=2.0, high=5.0 (float)
  - `fund_thr`: default=-0.02, low=-0.08, high=-0.005 (float)
- **适用状态**: `极端恐慌均值反弹 + 负超资金费率`
- **失效条件**: `现价缺少 funding 列的标的/周期（七参拒绝）`
- **注册插件**: `trading/agent/signals_custom/funding_extreme_spring_v1_v1.py`

#### 【FactorCard】`funding_rate_extreme_fade_v1`
- **公式/逻辑**: 极端正/负资金费率+动量极值=拥挤头寸反转信号；用动量+量价替代资金费率列(签名无funding参)
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `fr_lookback`: default=20, low=10, high=40 (int)
  - `fr_threshold`: default=0.03, low=0.01, high=0.08 (float)
- **适用状态**: `极端资金费率拥挤`
- **失效条件**: `温和费率无拥挤`
- **注册插件**: `trading/agent/signals_custom/funding_rate_extreme_fade_v1.py`

#### 【FactorCard】`funding_rate_extreme_reversal_v1`
- **公式/逻辑**: 极端funding+cvd背离=多/空头过度拥挤后的反转信号，逆拥挤方向开仓
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `threshold`: default=0.0005, low=0.0001, high=0.002 (float)
  - `lookback`: default=288, low=48, high=576 (int)
- **适用状态**: `极端拥挤仓位反转期`
- **失效条件**: `趋势延续期资金费率持续正但价格继续涨`
- **注册插件**: `trading/agent/signals_custom/funding_rate_extreme_reversal_v1.py`

#### 【FactorCard】`funding_rate_extreme_reverse_v1`
- **公式/逻辑**: 极端资金费率与价格背离反映市场过热迹象，捕捉反转机会
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=15, low=5, high=30 (int)
  - `extreme`: default=0.05, low=0.02, high=0.06 (float)
- **适用状态**: `trend_up`
- **失效条件**: `极端资金费率持续延续趋势可能`
- **注册插件**: `trading/agent/signals_custom/funding_rate_extreme_reverse_v1.py`

#### 【FactorCard】`funding_shock_reversion_v1`
- **公式/逻辑**: 主动买卖量骤然反转+远离历史均值，触发爆仓后的快速均值回归，捕捉恐慌性卖压耗竭
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
  - `pct_thr`: default=0.3, low=0.1, high=0.5 (float)
- **适用状态**: `极端资金费率驱动的短线反转`
- **失效条件**: `资金费率正常波动范围内无显著冲击`
- **注册插件**: `trading/agent/signals_custom/funding_shock_reversion_v1.py`

#### 【FactorCard】`funding_skew_divergence_v1_v1`
- **公式/逻辑**: 价格新高/新低但资金流背离=恐慌性清盘后反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=30, low=15, high=60 (int)
  - `div`: default=0.02, low=0.005, high=0.04 (float)
- **适用状态**: `极限情绪/资金流背离`
- **失效条件**: `趋势市持续单边背离不反转`
- **注册插件**: `trading/agent/signals_custom/funding_skew_divergence_v1_v1.py`

#### 【FactorCard】`funding_skew_divergence_v1_v2`
- **公式/逻辑**: 多空仓位极端分歧 + 价格新高同时cvd_norm走弱预判反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=12, low=6, high=20 (int)
  - `pct`: default=1.5, low=0.5, high=2.5 (float)
- **适用状态**: `极端杠杆钛高`
- **失效条件**: `资金费率归零陷阱`
- **注册插件**: `trading/agent/signals_custom/funding_skew_divergence_v1_v2.py`

#### 【FactorCard】`funding_skew_reversion_v1`
- **公式/逻辑**: 极端 taker skew + 巨幅反向 = 获利了结反转信号
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=20, high=100 (int)
  - `skew_thr`: default=0.04, low=0.01, high=0.1 (float)
- **适用状态**: `极端情绪 or 瞬时爆发后`
- **失效条件**: `资金费率持续延续推动方向`
- **注册插件**: `trading/agent/signals_custom/funding_skew_reversion_v1.py`

#### 【FactorCard】`funding_skew_reversion_v2_v1`
- **公式/逻辑**: 极端 Funding 费率 + CVD 背离 = 多空情绪极端化反转信号
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `funding`: default=0.0001, low=5e-05, high=0.001 (float)
  - `lookback`: default=20, low=10, high=50 (int)
  - `extreme`: default=0.001, low=0.0005, high=0.003 (float)
  - `cvd_thr`: default=0.025, low=0.01, high=0.05 (float)
- **适用状态**: `vol_squeeze`
- **失效条件**: `极端 Funding 抹isz情绪过于一致，均值回归可能延迟`
- **注册插件**: `trading/agent/signals_custom/funding_skew_reversion_v2_v1.py`

#### 【FactorCard】`funding_squeeze_reversal_v1`
- **公式/逻辑**: CVD持续极化+价格同向=市场单边拥挤至极端，反转时序概率升高；捕捉轧空/轧多爆发主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `funding_low`: default=0.05, low=0.01, high=0.15 (float)
  - `funding_high`: default=-0.05, low=-0.15, high=-0.01 (float)
- **适用状态**: `极端拥挤反转期`
- **失效条件**: `持续单边无极值`
- **注册插件**: `trading/agent/signals_custom/funding_squeeze_reversal_v1.py`

#### 【FactorCard】`gap_zone_reclaim_v1`
- **公式/逻辑**: 跳空缺口=天然供需断层，回测缺口半区确认支撑/阻力后反向入场，风控用缺口边界即天然止损
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `gl`: default=0.003, low=0.001, high=0.01 (float)
  - `cch`: default=8, low=3, high=20 (int)
- **适用状态**: `缺口后的均值回归/突破后回踩`
- **失效条件**: `缺口已被完全回补确认`
- **注册插件**: `trading/agent/signals_custom/gap_zone_reclaim_v1.py`

#### 【FactorCard】`grab_cvd_confirm_v1`
- **公式/逻辑**: 长影线扫流动性后CVD确认反转方向，吃供需失衡回摆
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `N`: default=30, low=15, high=80 (int)
  - `wick`: default=2.0, low=1.2, high=4.0 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `区间震荡市扫止损猎杀后反转`
- **失效条件**: `强单边突破不再回踩直接延续`
- **注册插件**: `trading/agent/signals_custom/grab_cvd_confirm_v1.py`

#### 【FactorCard】`iceberg_absorb_break_v1`
- **公式/逻辑**: 区间内异常放量而价格不偏离=隐藏冰山大单吸收,吸收完成后沿cvd方向突破跟进
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=80 (int)
  - `vol_mult`: default=2.0, low=1.2, high=4.0 (float)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `震荡吸筹区间突破`
- **失效条件**: `放量单边趋势确立不回归`
- **注册插件**: `trading/agent/signals_custom/iceberg_absorb_break_v1.py`

#### 【FactorCard】`iceberg_absorb_reclaim_v1`
- **公式/逻辑**: 极小波幅+巨量=冰山吸收于某价位，cvd流向定突破方向，捕捉清洗后爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `vol_mult`: default=2.5, low=1.5, high=4.0 (float)
  - `compress`: default=0.5, low=0.3, high=0.8 (float)
- **适用状态**: `隐藏冰山单吸收(重复价位大单积累)`
- **失效条件**: `放量单边突破且区间不再回归`
- **注册插件**: `trading/agent/signals_custom/iceberg_absorb_reclaim_v1.py`

#### 【FactorCard】`iceberg_absorb_reclaim_v1_v1`
- **公式/逻辑**: 连续放量但价格不推进=大单吸收，突破吸收区顺势跟进
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
  - `absorb_bars`: default=3, low=2, high=8 (int)
  - `vol_mult`: default=1.5, low=1.2, high=3.0 (float)
- **适用状态**: `趋势中回调/冰山吸收区`
- **失效条件**: `回调演变为趋势反转，吸收区被放量跌破`
- **注册插件**: `trading/agent/signals_custom/iceberg_absorb_reclaim_v1_v1.py`

#### 【FactorCard】`iceberg_absorb_rev_v1`
- **公式/逻辑**: 放量不涨=隐藏大单吸收,底部吸收后均值反弹(窄损宽盈)
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `vol_ratio`: default=2.0, low=1.3, high=4.0 (float)
  - `absorb_frac`: default=0.4, low=0.25, high=0.6 (float)
- **适用状态**: `区间震荡市的供需吸收区`
- **失效条件**: `趋势市吸收失败演变为突破`
- **注册插件**: `trading/agent/signals_custom/iceberg_absorb_rev_v1.py`

#### 【FactorCard】`iceberg_absorb_sweep_v1`
- **公式/逻辑**: 放量但实体极小=冰山大单吸收，配合扫荡与taker方向确认反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=5, high=100 (int)
  - `vol_look`: default=20, low=5, high=60 (int)
  - `vol_mult`: default=2.0, low=1.2, high=5.0 (float)
  - `body_ratio`: default=0.3, low=0.1, high=0.6 (float)
- **适用状态**: `盘整吸筹/区间震荡`
- **失效条件**: `趋势市中吸收区被放量跌破`
- **注册插件**: `trading/agent/signals_custom/iceberg_absorb_sweep_v1.py`

#### 【FactorCard】`iceberg_absorption_breakout_v1`
- **公式/逻辑**: 检测冰山订单吸收后突破，确认机构吸筹完成后的趋势启动点
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=15, high=60 (int)
  - `absorb_lookback`: default=10, low=5, high=20 (int)
- **适用状态**: `趋势启动/蓄力突破`
- **失效条件**: `无明确阻力位/震荡市假突破`
- **注册插件**: `trading/agent/signals_custom/iceberg_absorption_breakout_v1.py`

#### 【FactorCard】`iceberg_absorption_proxy_v1`
- **公式/逻辑**: 巨量窄幅=冰山单吸收流动性，沿原趋势方向突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=120 (int)
  - `vol_mult`: default=2.0, low=1.0, high=5.0 (float)
  - `absorp_ratio`: default=0.3, low=0.1, high=0.6 (float)
- **适用状态**: `关键价位大单吸收`
- **失效条件**: `放量突破区间无吸收`
- **注册插件**: `trading/agent/signals_custom/iceberg_absorption_proxy_v1.py`

#### 【FactorCard】`iceberg_absorption_pull_v1`
- **公式/逻辑**: 成交量萎缩且主动量能减弱表明大单吸收，价格可能反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=50 (int)
  - `vol_ratio`: default=0.3, low=0.1, high=0.6 (float)
- **适用状态**: `vol_squeeze`
- **失效条件**: `强趋势中大单吸收无法持续`
- **注册插件**: `trading/agent/signals_custom/iceberg_absorption_pull_v1.py`

#### 【FactorCard】`iceberg_absorption_reversal_v1`
- **公式/逻辑**: 巨量但实体极小=冰山单吸收，taker_delta 由负翻正确认抛压枯竭，反向抓反弹
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `vol_mult`: default=1.8, low=1.2, high=3.0 (float)
  - `range_thr`: default=0.003, low=0.001, high=0.01 (float)
- **适用状态**: `大单隐藏吸收、薄档扫荡后反转`
- **失效条件**: `趋势延续、吸收后被击穿`
- **注册插件**: `trading/agent/signals_custom/iceberg_absorption_reversal_v1.py`

#### 【FactorCard】`iceberg_absorption_v1`
- **公式/逻辑**: 隐藏大单吸收卖压+价格吸收+CVD确认，顺势入场吃主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=20, low=10, high=50 (int)
  - `vol_lb`: default=50, low=20, high=100 (int)
- **适用状态**: `趋势回调`
- **失效条件**: `趋势反转`
- **注册插件**: `trading/agent/signals_custom/iceberg_absorption_v1.py`

#### 【FactorCard】`iceberg_cvd_reclaim_v1`
- **公式/逻辑**: 同价位反复吸收大单且CVD reclaim=冰山护盘,突破方向跟随
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=10, high=120 (int)
  - `band`: default=0.002, low=0.0005, high=0.01 (float)
  - `min_tests`: default=3, low=2, high=8 (int)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `区间震荡吸筹/派发`
- **失效条件**: `趋势突破扫平价位(吸收区被击穿)`
- **注册插件**: `trading/agent/signals_custom/iceberg_cvd_reclaim_v1.py`

#### 【FactorCard】`iceberg_level_absorption_v1`
- **公式/逻辑**: 巨量窄幅=冰山单吸收，方向随CVD倾斜，吃后续突破主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=10, high=80 (int)
  - `vol_mult`: default=2.5, low=1.5, high=4.0 (float)
- **适用状态**: `盘口薄档/隐藏冰山大单吸收区间`
- **失效条件**: `放量突破伴随区间扩张（吸收失败演变为趋势）`
- **注册插件**: `trading/agent/signals_custom/iceberg_level_absorption_v1.py`

#### 【FactorCard】`iceberg_orderflow_confluence_v1`
- **公式/逻辑**: 识别价格反复吸收的冰山价位+放量+方向性taker确认=大资金完成收集后启动
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `ice_len`: default=24, low=8, high=50 (int)
  - `ndiv`: default=3, low=2, high=6 (int)
  - `vol_spike`: default=2.0, low=1.3, high=3.5 (float)
- **适用状态**: `吸筹/出货末期→突破`
- **失效条件**: `冰山位被持续击穿`
- **注册插件**: `trading/agent/signals_custom/iceberg_orderflow_confluence_v1.py`

#### 【FactorCard】`iceberg_orderflow_confluence_v1_v1`
- **公式/逻辑**: 超额成交量+主动买卖流同向=冰山大单吸收入场
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=20, low=10, high=50 (int)
  - `wd`: default=3, low=2, high=5 (int)
- **适用状态**: `订单簿厚度异动/资金流入`
- **失效条件**: `无冰山吸附价位持续假突破`
- **注册插件**: `trading/agent/signals_custom/iceberg_orderflow_confluence_v1_v1.py`

#### 【FactorCard】`impulse_cvd_thrust_v1`
- **公式/逻辑**: 短周期收益脉冲+CVD同向确认=趋势启动，顺趋势让利润奔跑捕捉2.5:1+赔率；转化trend_up/down高PF edge
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=10, low=3, high=40 (int)
  - `thr`: default=0.02, low=0.005, high=0.08 (float)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `动量爆发初期(trend_up/trend_down)`
- **失效条件**: `无flow确认的方向毛刺`
- **注册插件**: `trading/agent/signals_custom/impulse_cvd_thrust_v1.py`

#### 【FactorCard】`inside_bar_delta_v1`
- **公式/逻辑**: 内包线压缩后突破+主动流确认，做低波动后的方向爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `delta_thr`: default=0.15, low=0.05, high=0.4 (float)
- **适用状态**: `盘整收缩后的方向选择窗`
- **失效条件**: `持续收敛无突破、区间无序震荡`
- **注册插件**: `trading/agent/signals_custom/inside_bar_delta_v1.py`

#### 【FactorCard】`inside_bar_volatility_break_v1`
- **公式/逻辑**: inside bar=波动率压缩蓄力，放量突破区间=爆发启动，顺势入场
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=8, high=40 (int)
  - `vol_ratio`: default=1.5, low=1.0, high=3.0 (float)
- **适用状态**: `波动压缩后突破`
- **失效条件**: `假突破后跌回inside bar区间`
- **注册插件**: `trading/agent/signals_custom/inside_bar_volatility_break_v1.py`

#### 【FactorCard】`institutional_absorption_v1`
- **公式/逻辑**: 放量但价格不推进=大单吸收，吸收后方向性突破确认进场，适合捕捉机构建仓后的爆发启动
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=30, low=15, high=60 (int)
  - `vol_spike`: default=2.0, low=1.3, high=3.5 (float)
  - `price_range`: default=0.4, low=0.2, high=0.7 (float)
- **适用状态**: `吸筹末期/蓄力突破`
- **失效条件**: `无成交量异常的随机波动`
- **注册插件**: `trading/agent/signals_custom/institutional_absorption_v1.py`

#### 【FactorCard】`liq_grab_cvd_confirm_v1`
- **公式/逻辑**: 扫荡止损猎杀(spring/upthrust)给方向，cvd同向净流入确认=高胜率反转，双性质信号合作压假突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `vol_mult`: default=1.8, low=1.2, high=3.0 (float)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `区间边缘流动性扫荡后回收`
- **失效条件**: `真突破放量延续(收回失败、连续收于区间外)`
- **注册插件**: `trading/agent/signals_custom/liq_grab_cvd_confirm_v1.py`

#### 【FactorCard】`liq_grab_cvd_divergence_v1`
- **公式/逻辑**: 扫荡止损流动性后CVD背离=假突破猎杀，反向吃回区间，窄止损宽止盈高盈亏比
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
- **适用状态**: `区间震荡边缘的流动性扫荡（假突破插针回收）`
- **失效条件**: `真突破放量延续（收回失败、连续收于区间外）`
- **注册插件**: `trading/agent/signals_custom/liq_grab_cvd_divergence_v1.py`

#### 【FactorCard】`liq_grab_cvd_reclaim_v1`
- **公式/逻辑**: 扫荡流动性后回收+CVD转多确认，吃止损猎杀反转，窄损截断震荡失血
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `vol_mult`: default=1.8, low=1.0, high=3.0 (float)
  - `cvd_thr`: default=0.02, low=0.01, high=0.06 (float)
- **适用状态**: `区间扫荡后反转（Range边缘止损猎杀）`
- **失效条件**: `真突破不回收（连续收于区间外）`
- **注册插件**: `trading/agent/signals_custom/liq_grab_cvd_reclaim_v1.py`

#### 【FactorCard】`liq_sweep_cvd_reclaim_v1`
- **公式/逻辑**: 价格刺穿区间边界猎杀止损后收回，且CVD由负转正确认主动买盘回流，反向吃回收段
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `window`: default=30, low=5, high=100 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `区间震荡边缘的流动性扫荡（假突破插针回收）`
- **失效条件**: `真突破放量延续、收回失败连续收于区间外`
- **注册插件**: `trading/agent/signals_custom/liq_sweep_cvd_reclaim_v1.py`

#### 【FactorCard】`liq_sweep_cvd_reclaim_v2`
- **公式/逻辑**: 价格刺穿近期流动性区(止损猎杀)后回收且CVD同向回归=聪明钱真实方向，吃反转爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=5, high=100 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `波动率扩张/扫荡后反转`
- **失效条件**: `单边趋势市持续突破无回撤`
- **注册插件**: `trading/agent/signals_custom/liq_sweep_cvd_reclaim_v2.py`

#### 【FactorCard】`liq_sweep_reclaim_flow_v1`
- **公式/逻辑**: 扫流动性(破前低/高)后快速回收+CVD反转=机构重新定价回摆
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=10, high=120 (int)
  - `thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `区间震荡/扫止损后反转`
- **失效条件**: `强单边趋势中扫盘后不回踩直接延续`
- **注册插件**: `trading/agent/signals_custom/liq_sweep_reclaim_flow_v1.py`

#### 【FactorCard】`liq_sweep_reclaim_taker_v1`
- **公式/逻辑**: 扫荡前低后收回+放量确认猎杀完成+taker翻多吸收,反向吃回收波段(liquidity_grab结构)
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `window`: default=30, low=10, high=60 (int)
  - `vol_mult`: default=1.8, low=1.2, high=3.0 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `区间震荡边缘流动性扫荡(止损猎杀后回收)`
- **失效条件**: `真突破放量延续(收回失败、连续收于区间外)`
- **注册插件**: `trading/agent/signals_custom/liq_sweep_reclaim_taker_v1.py`

#### 【FactorCard】`liquidation_exhaustion_reversal_v1`
- **公式/逻辑**: 长影线+放量=清算耗竭，收盘收回确认买方接管，止损设影线外侧0.5ATR，止盈打开至2~3倍止损空间吃V反弹主浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=50 (int)
  - `wick_ratio`: default=2.5, low=1.5, high=4.0 (float)
  - `vol_mult`: default=2.0, low=1.5, high=4.0 (float)
- **适用状态**: `恐慌性插针末端/流动性耗竭`
- **失效条件**: `缩量阴跌无插针结构`
- **注册插件**: `trading/agent/signals_custom/liquidation_exhaustion_reversal_v1.py`

#### 【FactorCard】`liquidation_exhaustion_v2_v1`
- **公式/逻辑**: 长影线+放量=清算事件，影线方向反向入场吃事件后动量延续，初始止损在影线极值内
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `wick_ratio`: default=2.0, low=1.5, high=3.0 (float)
  - `vol_spike`: default=1.5, low=1.2, high=3.0 (float)
- **适用状态**: `恐慌性插针后动量延续`
- **失效条件**: `无放量确认的普通影线`
- **注册插件**: `trading/agent/signals_custom/liquidation_exhaustion_v2_v1.py`

#### 【FactorCard】`liquidation_spike_rejection_v1`
- **公式/逻辑**: 长影线拒绝=清算事件后多/空头反扑，cvd_norm确认主动买/卖方向共振，吃清算后动量延续
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.5, low=1.5, high=4.0 (float)
- **适用状态**: `波动扩张初期或恐慌插针后`
- **失效条件**: `窄幅横盘无方向`
- **注册插件**: `trading/agent/signals_custom/liquidation_spike_rejection_v1.py`

#### 【FactorCard】`liquidation_sweep_reentry_v1_v1`
- **公式/逻辑**: 扫过近N期极值且taker_delta极端反向=清算耗竭反转，反手跟随
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `n`: default=24, low=5, high=100 (int)
  - `vr`: default=1.2, low=0.5, high=3.0 (float)
- **适用状态**: `vol_expand`
- **失效条件**: `无显著taker_delta反向激增`
- **注册插件**: `trading/agent/signals_custom/liquidation_sweep_reentry_v1_v1.py`

#### 【FactorCard】`liquidation_sweep_reversal_v1`
- **公式/逻辑**: 长影线+放量确认=清算耗竭，捕捉插针后反弹延续大波段
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=80 (int)
  - `wick_ratio`: default=2.5, low=1.5, high=5.0 (float)
  - `confirm_ratio`: default=1.5, low=1.0, high=3.0 (float)
- **适用状态**: `恐慌插针后反转`
- **失效条件**: `趋势延续放量不回`
- **注册插件**: `trading/agent/signals_custom/liquidation_sweep_reversal_v1.py`

#### 【FactorCard】`liquidation_wick_absorption_v1`
- **公式/逻辑**: 长下/上影+放量+同向主动买/卖流吸收=清算耗竭后订单簿真空回弹，事件驱动高赔率反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=60 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `vol_mult`: default=1.5, low=1.0, high=3.0 (float)
- **适用状态**: `恐慌插针/清算猎杀后`
- **失效条件**: `无影线实体趋势市（无流动性扫荡）`
- **注册插件**: `trading/agent/signals_custom/liquidation_wick_absorption_v1.py`

#### 【FactorCard】`liquidation_wick_climax_v1`
- **公式/逻辑**: 长影线+影线段放量+快速收回=爆仓清算后订单簿真空回弹，t+1吃事件后动量
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=60 (int)
  - `wick_ratio`: default=2.5, low=1.5, high=4.0 (float)
  - `vol_ratio`: default=2.0, low=1.2, high=4.0 (float)
- **适用状态**: `长期下跌末段恐慌插针/杠杆清算耗竭`
- **失效条件**: `缩量阴针（无清算事件，不接刀）`
- **注册插件**: `trading/agent/signals_custom/liquidation_wick_climax_v1.py`

#### 【FactorCard】`liquidity_absorption_pinbar_v1`
- **公式/逻辑**: 长影线+主动卖流未放大=假突破猎杀后回收，高赔率反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=15, low=5, high=50 (int)
  - `wick_threshold`: default=2.0, low=1.5, high=4.0 (float)
  - `cvd_filter`: default=0.3, low=0.1, high=0.6 (float)
- **适用状态**: `关键位流动性扫荡后反转`
- **失效条件**: `趋势延续期无扫荡结构`
- **注册插件**: `trading/agent/signals_custom/liquidity_absorption_pinbar_v1.py`

#### 【FactorCard】`liquidity_absorption_reversal_v1`
- **公式/逻辑**: 极窄止损(影线外)+CVD确认机构吸筹→不对称大赔率反转；七参用cvd_norm区分真吸收vs假插针
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.5, low=1.5, high=5.0 (float)
  - `vol_mult`: default=1.5, low=1.0, high=3.0 (float)
  - `cvd_thresh`: default=0.05, low=0.01, high=0.5 (float)
- **适用状态**: `波动放大的关键位测试`
- **失效条件**: `单边趋势中反复吸筹失败(吸收后继续跌)`
- **注册插件**: `trading/agent/signals_custom/liquidity_absorption_reversal_v1.py`

#### 【FactorCard】`liquidity_gap_engine_v1_v1`
- **公式/逻辑**: 跳空缺口+大影线识别流动性猎杀后反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `gap_ratio`: default=0.6, low=0.3, high=1.2 (float)
  - `wick_ratio`: default=1.5, low=0.8, high=3.0 (float)
- **适用状态**: `vol_expand + high_volatility_breakout`
- **失效条件**: `low volatility regime without significant gaps`
- **注册插件**: `trading/agent/signals_custom/liquidity_gap_engine_v1_v1.py`

#### 【FactorCard】`liquidity_grab_absorption_v1_v1`
- **公式/逻辑**: 烟末式巨量长影+次日低吸收=流动性猎杀陷阱，向价值区中位回归
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=20, low=5, high=60 (int)
  - `vt`: default=2.5, low=1.5, high=5.0 (float)
  - `tt`: default=0.3, low=0.1, high=0.8 (float)
- **适用状态**: `低动能区间扫流后吸收`
- **失效条件**: `强趋势放量顺水推舟、taker_delta同步放大`
- **注册插件**: `trading/agent/signals_custom/liquidity_grab_absorption_v1_v1.py`

#### 【FactorCard】`liquidity_grab_cvd_diverge_v1`
- **公式/逻辑**: 刺穿近期高低点扫流动性后收回，且CVD未同向创新=机构重新定价，反向吃回摆
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
- **适用状态**: `扫止损流动性猎杀后反转`
- **失效条件**: `强单边趋势扫盘后不回踩直接延续`
- **注册插件**: `trading/agent/signals_custom/liquidity_grab_cvd_diverge_v1.py`

#### 【FactorCard】`liquidity_grab_cvd_divergence_v1`
- **公式/逻辑**: 刺穿前低扫止损但收盘收回+CVD未创新低背离=空方衰竭反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=15, high=80 (int)
- **适用状态**: `区间震荡市流动性扫荡`
- **失效条件**: `强趋势突破无回踩`
- **注册插件**: `trading/agent/signals_custom/liquidity_grab_cvd_divergence_v1.py`

#### 【FactorCard】`liquidity_grab_cvd_reclaim_v1`
- **公式/逻辑**: 扫荡止损流动性后CVD反向确认=假突破猎杀反转，极窄止损截断、反转空间吃满
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `区间震荡边缘流动性扫荡`
- **失效条件**: `真突破放量延续（收回失败、连续收于区间外）`
- **注册插件**: `trading/agent/signals_custom/liquidity_grab_cvd_reclaim_v1.py`

#### 【FactorCard】`liquidity_grab_cvd_reclaim_v2_v1`
- **公式/逻辑**: 扫掉前低/前高猎杀止损后收盘回收，且cvd_norm同向转正/负确认买方回归，吃假突破反转的爆发段
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `区间边缘流动性扫荡后回收`
- **失效条件**: `真突破放量延续、价格不回区间`
- **注册插件**: `trading/agent/signals_custom/liquidity_grab_cvd_reclaim_v2_v1.py`

#### 【FactorCard】`liquidity_grab_cvd_v1_v1`
- **公式/逻辑**: 扫荡近期极值后回撤吸收+CVD背离确认，反转吃均值回归
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=5, high=100 (int)
- **适用状态**: `区间震荡流动性扫荡`
- **失效条件**: `强趋势突破后价格不回区间`
- **注册插件**: `trading/agent/signals_custom/liquidity_grab_cvd_v1_v1.py`

#### 【FactorCard】`liquidity_grab_fvg_confirm_v1_v1`
- **公式/逻辑**: 经典流动性扫荡+价格行为PinBar影线确认+FVG结构+cvd方向三重共振——比裸liquidity_grab只用影线结构更干净，CVD作为filter压掉假突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=10, low=5, high=20 (int)
  - `range_bars`: default=8, low=5, high=15 (int)
  - `vol_mult`: default=1.5, low=1.2, high=2.5 (float)
  - `cvd_shift`: default=0.015, low=0.005, high=0.035 (float)
- **适用状态**: `区间震荡/波动扩张`
- **失效条件**: `真突破延续趋势(价格无法收回)/CVD方向不确认`
- **注册插件**: `trading/agent/signals_custom/liquidity_grab_fvg_confirm_v1_v1.py`

#### 【FactorCard】`liquidity_grab_orderflow_v1`
- **公式/逻辑**: 长影线拒绝+CVD未极端=流动性猎杀后反转，捕捉止损清洗后的供需失衡
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=25, low=10, high=60 (int)
  - `wick_ratio`: default=2.0, low=1.5, high=3.5 (float)
- **适用状态**: `区间震荡/流动性扫荡`
- **失效条件**: `强趋势市扫荡后延续`
- **注册插件**: `trading/agent/signals_custom/liquidity_grab_orderflow_v1.py`

#### 【FactorCard】`liquidity_grab_reclaim_v1`
- **公式/逻辑**: 插针扫止损后放量收回=猎杀完成,沿原趋势方向进场,紧止损于影线外吃干净波段
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `vol_mult`: default=1.5, low=1.0, high=3.0 (float)
- **适用状态**: `区间扫荡回收(流动性猎杀)`
- **失效条件**: `真突破放量延续(收回失败)`
- **注册插件**: `trading/agent/signals_custom/liquidity_grab_reclaim_v1.py`

#### 【FactorCard】`liquidity_grab_reversal_v1_v1`
- **公式/逻辑**: 扫荡止损后反转,窄止损+开放止盈吃爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `vol_mult`: default=1.5, low=1.2, high=3.0 (float)
  - `reclaim_thr`: default=0.001, low=0.0005, high=0.003 (float)
- **适用状态**: `区间震荡边缘/波动扩张初期`
- **失效条件**: `真突破放量延续`
- **注册插件**: `trading/agent/signals_custom/liquidity_grab_reversal_v1_v1.py`

#### 【FactorCard】`liquidity_grab_sweep_v1`
- **公式/逻辑**: 扫荡区间边界插针回收+放量确认止损猎杀完成，反向吃流动性回补脉冲
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `vol_mult`: default=1.5, low=1.0, high=4.0 (float)
- **适用状态**: `区间震荡边缘流动性扫荡`
- **失效条件**: `真突破放量延续(收回失败、连续收于区间外)`
- **注册插件**: `trading/agent/signals_custom/liquidity_grab_sweep_v1.py`

#### 【FactorCard】`liquidity_pool_sweep_v1_v1`
- **公式/逻辑**: 识别扫过关键等高/等低流动性池后陪CVD确认反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=30, low=20, high=80 (int)
  - `pct`: default=1.5, low=0.5, high=3.0 (float)
  - `taker_thr`: default=500, low=200, high=2000 (int)
- **适用状态**: `vol_expand`
- **失效条件**: `无关键流动性区域时失效`
- **注册插件**: `trading/agent/signals_custom/liquidity_pool_sweep_v1_v1.py`

#### 【FactorCard】`liquidity_rejection_fade_v1`
- **公式/逻辑**: 扫荡流动性后影线拒绝=止损猎杀完成，反向入场吃回归
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=8, high=60 (int)
  - `wick_ratio`: default=2.0, low=1.2, high=3.5 (float)
- **适用状态**: `区间震荡边缘/假突破后回收`
- **失效条件**: `真突破放量延续不回收`
- **注册插件**: `trading/agent/signals_custom/liquidity_rejection_fade_v1.py`

#### 【FactorCard】`liquidity_rejection_reversal_v1`
- **公式/逻辑**: 长影线拒绝+等待确认=高赔率反转入场，胜率允许低但单笔R>2.5
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `wick_ratio`: default=2.0, low=1.5, high=3.0 (float)
  - `wait_bars`: default=2, low=1, high=5 (int)
- **适用状态**: `流动性清扫后反转初期`
- **失效条件**: `趋势延续市假突破后不回踩直接延续`
- **注册插件**: `trading/agent/signals_custom/liquidity_rejection_reversal_v1.py`

#### 【FactorCard】`liquidity_sweep_cvd_confirm_v1`
- **公式/逻辑**: 刺穿近期高低点扫流动性,CVD背离确认假突破,反向吃回归(窄损高赔率)
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=50, low=15, high=150 (int)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `区间震荡市扫止损流动性后反转`
- **失效条件**: `强趋势市扫荡后价格延续原方向`
- **注册插件**: `trading/agent/signals_custom/liquidity_sweep_cvd_confirm_v1.py`

#### 【FactorCard】`liquidity_sweep_cvd_reclaim_v1`
- **公式/逻辑**: 刺穿近期极值扫止损后快速收回(reclaim),CVD同向确认机构重新定价
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `区间震荡扫流动性后反转`
- **失效条件**: `强单边趋势不回踩`
- **注册插件**: `trading/agent/signals_custom/liquidity_sweep_cvd_reclaim_v1.py`

#### 【FactorCard】`liquidity_sweep_cvd_reverse_v1`
- **公式/逻辑**: 价格刺穿近期高低点扫流动性(gate)+CVD反向偏转(filter)确认猎杀失效，反向进场吃回归，震荡市控回撤
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `区间震荡市流动性扫盘(止损猎杀)`
- **失效条件**: `强单边趋势扫盘后不回踩直接延续`
- **注册插件**: `trading/agent/signals_custom/liquidity_sweep_cvd_reverse_v1.py`

#### 【FactorCard】`liquidity_sweep_cvd_v1`
- **公式/逻辑**: 价格扫荡关键位后CVD背离确认假突破，反转进场高盈亏比
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=30, low=10, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.5, high=3.0 (float)
- **适用状态**: `range震荡`
- **失效条件**: `强趋势突破`
- **注册插件**: `trading/agent/signals_custom/liquidity_sweep_cvd_v1.py`

#### 【FactorCard】`liquidity_sweep_divergence_v1`
- **公式/逻辑**: 价格扫流动性极值但CVD未创新低/高=假突破背离,反向吃均值回归
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=50, low=20, high=150 (int)
  - `cvd_gap`: default=0.005, low=0.001, high=0.02 (float)
- **适用状态**: `区间震荡猎杀扫荡后`
- **失效条件**: `强趋势单边突破(扫荡后不回)`
- **注册插件**: `trading/agent/signals_custom/liquidity_sweep_divergence_v1.py`

#### 【FactorCard】`liquidity_sweep_exhaustion_v1`
- **公式/逻辑**: 流动性清扫后成交量骤降+cvd_norm变化率<0.03=卖方力竭，反向入场捕捉均值回归
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `sweep_lookback`: default=15, low=8, high=40 (int)
  - `exhaustion_thresh`: default=0.4, low=0.15, high=0.8 (float)
  - `weight_cvd`: default=0.6, low=0.3, high=0.9 (float)
  - `cooldown`: default=5, low=2, high=15 (int)
- **适用状态**: `假突破后量价背离、卖方力竭`
- **失效条件**: `真突破伴随持续放量不衰竭`
- **注册插件**: `trading/agent/signals_custom/liquidity_sweep_exhaustion_v1.py`

#### 【FactorCard】`liquidity_sweep_flow_confirm_v1`
- **公式/逻辑**: 扫低点后收盘收回+CVD确认方向+放量=流动性猎杀后真反转，过滤假突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=40 (int)
  - `vol_mult`: default=1.5, low=1.2, high=2.5 (float)
- **适用状态**: `区间震荡边缘流动性扫荡`
- **失效条件**: `真突破放量延续`
- **注册插件**: `trading/agent/signals_custom/liquidity_sweep_flow_confirm_v1.py`

#### 【FactorCard】`liquidity_sweep_flow_v1_v1`
- **公式/逻辑**: 价格扫过关键高低点后以小实体反转+主动买卖流确认衰竭，非对称捕获假突破后的趋势性回归
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `delta_threshold`: default=0.025, low=0.01, high=0.05 (float)
  - `body_ratio`: default=0.4, low=0.25, high=0.6 (float)
- **适用状态**: `低波横盘假突破/扫盘反转`
- **失效条件**: `趋势突破实体K无影线`
- **注册插件**: `trading/agent/signals_custom/liquidity_sweep_flow_v1_v1.py`

#### 【FactorCard】`liquidity_sweep_orderflow_fade_v1`
- **公式/逻辑**: 价格扫过前低/前高后收盘回撤+主动卖/买确认反转方向，吃假突破后的单边反弹/回落，极高盈亏比
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=8, high=50 (int)
  - `swing_thr`: default=1.2, low=0.8, high=2.5 (float)
  - `confirm_bars`: default=3, low=1, high=8 (int)
- **适用状态**: `震荡市/假突破频发`
- **失效条件**: `强单边趋势中扫盘后不反转`
- **注册插件**: `trading/agent/signals_custom/liquidity_sweep_orderflow_fade_v1.py`

#### 【FactorCard】`liquidity_sweep_orderflow_v1_v1`
- **公式/逻辑**: 价格刺穿前高低点(扫止损)+放量+CVD反向确认=流动性猎杀后真反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=40 (int)
  - `vol_mult`: default=2.0, low=1.5, high=3.0 (float)
  - `cvd_lb`: default=12, low=5, high=30 (int)
  - `cvd_thresh`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `流动性扫荡后反转`
- **失效条件**: `趋势延续突破（扫荡后不反转）`
- **注册插件**: `trading/agent/signals_custom/liquidity_sweep_orderflow_v1_v1.py`

#### 【FactorCard】`liquidity_sweep_pinbar_v1`
- **公式/逻辑**: 价格刺穿近期高低点猎杀止损后长影线回收，反向吃流动性陷阱反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `区间震荡扫止损后反转`
- **失效条件**: `强趋势市无回拉吞噬扫荡`
- **注册插件**: `trading/agent/signals_custom/liquidity_sweep_pinbar_v1.py`

#### 【FactorCard】`liquidity_sweep_reclaim_cvd_v1`
- **公式/逻辑**: 扫止损后收回+CVD同向确认=猎杀失败反向,极窄止损抓赔率
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `window`: default=20, low=5, high=100 (int)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `区间边缘流动性扫荡(假突破插针回收)`
- **失效条件**: `真突破放量延续收在区间外`
- **注册插件**: `trading/agent/signals_custom/liquidity_sweep_reclaim_cvd_v1.py`

#### 【FactorCard】`liquidity_sweep_reclaim_cvd_v2`
- **公式/逻辑**: 扫荡区间边界后收盘收回、CVD确认主动方回归，反向吃止损猎杀反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `window`: default=20, low=5, high=60 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `区间震荡边缘流动性扫荡(假突破插针回收)`
- **失效条件**: `真突破放量延续、收回失败`
- **注册插件**: `trading/agent/signals_custom/liquidity_sweep_reclaim_cvd_v2.py`

#### 【FactorCard】`liquidity_sweep_reclaim_v1`
- **公式/逻辑**: 刺穿近期极值扫流动性后收回，cvd确认方向，捕捉止损猎杀后的回摆
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `区间震荡扫盘反转`
- **失效条件**: `强单边趋势扫盘后不回踩直接延续`
- **注册插件**: `trading/agent/signals_custom/liquidity_sweep_reclaim_v1.py`

#### 【FactorCard】`liquidity_sweep_reclaim_v2`
- **公式/逻辑**: 价格扫荡近期流动性池后站回并CVD同向，识别机构重新定价回摆
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=50, low=20, high=120 (int)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `扫止损猎杀后的均值回归`
- **失效条件**: `强单边突破不回踩直接延续`
- **注册插件**: `trading/agent/signals_custom/liquidity_sweep_reclaim_v2.py`

#### 【FactorCard】`liquidity_sweep_reject_v1_v1`
- **公式/逻辑**: 插针扫清止损后快速回收+放量确认=清算事件后动量延续，吃大赔率
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `wick_ratio`: default=2.0, low=1.5, high=4.0 (float)
  - `vol_mult`: default=1.5, low=1.2, high=3.0 (float)
- **适用状态**: `区间边缘流动性扫荡`
- **失效条件**: `真突破放量延续收于区间外`
- **注册插件**: `trading/agent/signals_custom/liquidity_sweep_reject_v1_v1.py`

#### 【FactorCard】`liquidity_sweep_rejection_v1`
- **公式/逻辑**: 猎杀流动性后价格回收=虚假突破确认，窄止损捕捉回归主段，赔率依赖假突破幅度
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `wick_ratio`: default=2.0, low=1.5, high=3.5 (float)
- **适用状态**: `区间震荡边缘或趋势中继假突破`
- **失效条件**: `单边趋势主升浪（真突破不回收）`
- **注册插件**: `trading/agent/signals_custom/liquidity_sweep_rejection_v1.py`

#### 【FactorCard】`liquidity_sweep_reversal_v1`
- **公式/逻辑**: 价格刺破近期极值后高成交量收回，扫掉止损单获利清算
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=10, low=5, high=30 (int)
  - `vol_mult`: default=1.5, low=1.2, high=3.0 (float)
  - `sweep_ratio`: default=0.3, low=0.1, high=0.5 (float)
- **适用状态**: `震荡区间边缘流动性扫荡`
- **失效条件**: `真突破放量延续时失效`
- **注册插件**: `trading/agent/signals_custom/liquidity_sweep_reversal_v1.py`

#### 【FactorCard】`liquidity_sweep_reversal_v2`
- **公式/逻辑**: 刺穿近期高低点猎杀止损后长影线拒绝=流动性扫荡反转，窄损设于影线外、放开让反转奔跑
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `区间震荡/趋势回撤猎杀窗`
- **失效条件**: `强趋势无回调单方向扫荡延续`
- **注册插件**: `trading/agent/signals_custom/liquidity_sweep_reversal_v2.py`

#### 【FactorCard】`liquidity_void_reentry_v1`
- **公式/逻辑**: 识别流动性void(巨幅缺口+低体积)后再次回补时cvd异同确认真突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=20, low=5, high=60 (int)
  - `d`: default=0.03, low=0.01, high=0.05 (float)
  - `thr`: default=0.03, low=0.01, high=0.06 (float)
  - `vdf`: default=0.4, low=0.2, high=0.6 (float)
- **适用状态**: `vol_squeeze`
- **失效条件**: `强趋势持续放量或短线完全无缝隙`
- **注册插件**: `trading/agent/signals_custom/liquidity_void_reentry_v1.py`

#### 【FactorCard】`low_reclaim_absorption_v2_v1`
- **公式/逻辑**: 价格创lb根新低但主动买量转正(卖压被吸收)=吸筹反转；对称顶部派发。与v1不同：以新低/新高+taker方向突变判定，非影线深度代理
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=80 (int)
- **适用状态**: `趋势末端吸筹/派发反转`
- **失效条件**: `真突破放量延续(新低后主动卖盘持续)`
- **注册插件**: `trading/agent/signals_custom/low_reclaim_absorption_v2_v1.py`

#### 【FactorCard】`mock_cvd_flow_test_v1`
- **公式/逻辑**: 
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**: `无外部参数 / 规则型常量`
- **适用状态**: `未标注`
- **失效条件**: `未标注`
- **注册插件**: `trading/agent/signals_custom/mock_cvd_flow_test_v1.py`

#### 【FactorCard】`mock_cvd_flow_test_v2`
- **公式/逻辑**: 
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**: `无外部参数 / 规则型常量`
- **适用状态**: `未标注`
- **失效条件**: `未标注`
- **注册插件**: `trading/agent/signals_custom/mock_cvd_flow_test_v2.py`

#### 【FactorCard】`mock_cvd_flow_test_v3`
- **公式/逻辑**: 
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**: `无外部参数 / 规则型常量`
- **适用状态**: `未标注`
- **失效条件**: `未标注`
- **注册插件**: `trading/agent/signals_custom/mock_cvd_flow_test_v3.py`

#### 【FactorCard】`momentum_burst_trail_v1_v1`
- **公式/逻辑**: 董事会D-022假设H2(动量突破)：m期动量超阈值且当根波幅>1.5倍均值入场，吊灯式移动出场(trail)让利润奔跑——直接回应c446诊断『截断利润放任亏损/盈亏比0.74~1.08』的结构缺陷，目标把单笔赢利空间放到止损的2倍以上
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `mom`: default=6, low=3, high=24 (int)
  - `n`: default=20, low=10, high=40 (int)
  - `trail`: default=0.05, low=0.02, high=0.12 (float)
- **适用状态**: `单边动量释放段：急涨/急跌伴随波幅同步放大（惯性延续窗口）`
- **失效条件**: `高波动震荡市：冲高回落反复扫损，移动出场被噪音打穿`
- **注册插件**: `trading/agent/signals_custom/momentum_burst_trail_v1_v1.py`

#### 【FactorCard】`momentum_regime_shift_v1_v1`
- **公式/逻辑**: 双均线动量突破阈值时入场，捕捉趋势加速段，初始止损设在突破前区间，盈亏比可达3:1以上
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `fast_period`: default=10, low=5, high=30 (int)
  - `slow_period`: default=30, low=20, high=60 (int)
  - `threshold`: default=0.02, low=0.01, high=0.05 (float)
- **适用状态**: `动量加速初期`
- **失效条件**: `动量衰减或反转期`
- **注册插件**: `trading/agent/signals_custom/momentum_regime_shift_v1_v1.py`

#### 【FactorCard】`momentum_shift_reversal_v1`
- **公式/逻辑**: 捕捉动量方向突变点，前期动量为负+近期转正=下跌趋势反转启动，追击趋势拐点大波段
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=60, low=20, high=150 (int)
  - `shift_window`: default=15, low=5, high=40 (int)
- **适用状态**: `趋势加速段动量突变`
- **失效条件**: `低波动横盘无动量`
- **注册插件**: `trading/agent/signals_custom/momentum_shift_reversal_v1.py`

#### 【FactorCard】`momentum_stall_fade_v1`
- **公式/逻辑**: 价格创新高但RSI超买=上涨动能衰竭，逆向入场吃崩塌回调，赔率靠恐慌抛售放大
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=40, low=20, high=80 (int)
  - `rsi_period`: default=14, low=7, high=28 (int)
- **适用状态**: `趋势末端动量耗竭`
- **失效条件**: `强趋势主升段`
- **注册插件**: `trading/agent/signals_custom/momentum_stall_fade_v1.py`

#### 【FactorCard】`multi_bar_rejection_v1`
- **公式/逻辑**: 多根连续影线拒绝=市场结构反转信号，比单根pinbar更可靠
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `wick_ratio`: default=2.0, low=1.5, high=4.0 (float)
  - `confirm_bars`: default=2, low=1, high=5 (int)
- **适用状态**: `下跌/上涨末段出现连续影线拒绝`
- **失效条件**: `强趋势中影线频繁出现无反转`
- **注册插件**: `trading/agent/signals_custom/multi_bar_rejection_v1.py`

#### 【FactorCard】`multi_cond_engulfing_trend_v1`
- **公式/逻辑**: 经典吞没+放量+趋势/资金流双过滤=高质方向确认；止损仅一根K线宽度实现极窄初始风险
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=25, low=15, high=50 (int)
  - `vol_mult`: default=2.0, low=1.2, high=3.0 (float)
  - `flow_strength`: default=0.4, low=0.2, high=0.7 (float)
- **适用状态**: `趋势内动量加速`
- **失效条件**: `震荡市频繁吞没→高误报`
- **注册插件**: `trading/agent/signals_custom/multi_cond_engulfing_trend_v1.py`

#### 【FactorCard】`multi_tf_momentum_burst_v1`
- **公式/逻辑**: 快慢MA交叉+放量确认+delta动量+CVD方向四重过滤，只吃干净爆发段
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `fast_lb`: default=8, low=3, high=20 (int)
  - `slow_lb`: default=30, low=15, high=60 (int)
  - `vol_mult`: default=1.5, low=1.2, high=3.0 (float)
- **适用状态**: `趋势启动/动量爆发期`
- **失效条件**: `无方向震荡市或量能萎缩`
- **注册插件**: `trading/agent/signals_custom/multi_tf_momentum_burst_v1.py`

#### 【FactorCard】`multi_tf_vol_divergence_v1`
- **公式/逻辑**: 短周期与长周期价格动量背离+短周期放量确认=真正反转信号，过滤假背离
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `slow_period`: default=60, low=20, high=120 (int)
  - `fast_period`: default=12, low=3, high=30 (int)
  - `vol_threshold`: default=1.5, low=1.1, high=2.5 (float)
- **适用状态**: `量价背离确认`
- **失效条件**: `快速方向同向无背离`
- **注册插件**: `trading/agent/signals_custom/multi_tf_vol_divergence_v1.py`

#### 【FactorCard】`multi_tf_volatility_squeeze_v1`
- **公式/逻辑**: 双周期波动率收缩比+放量突破=高赔率波动率爆发交易
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `squeeze_threshold`: default=0.5, low=0.3, high=0.8 (float)
- **适用状态**: `波动率压缩后扩张初期`
- **失效条件**: `持续低波动横盘无突破`
- **注册插件**: `trading/agent/signals_custom/multi_tf_volatility_squeeze_v1.py`

#### 【FactorCard】`oi_funding_regime_transition_v1_v1`
- **公式/逻辑**: OI急缩同时funding转正=空头清算完毕吸筹，反之做空布局派发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `op`: default=12, low=3, high=48 (int)
  - `fp`: default=24, low=6, high=96 (int)
  - `th`: default=0.03, low=0.005, high=0.1 (float)
- **适用状态**: `OI骤收+资费反转的建仓切换`
- **失效条件**: `单边持仓未减反增、财经事件冲击`
- **注册插件**: `trading/agent/signals_custom/oi_funding_regime_transition_v1_v1.py`

#### 【FactorCard】`opening_range_breakout_flow_v1`
- **公式/逻辑**: 开盘区间突破+资金流确认方向过滤假突破高盈亏比日内
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `open_bars`: default=6, low=3, high=12 (int)
  - `vol_mult`: default=2.0, low=1.2, high=4.0 (float)
- **适用状态**: `开盘流动性脉冲/方向确认期`
- **失效条件**: `假突破回入区间`
- **注册插件**: `trading/agent/signals_custom/opening_range_breakout_flow_v1.py`

#### 【FactorCard】`order_block_retest_entry_v1`
- **公式/逻辑**: 放量大阳/阴构建需求区，回踩不破前低确认区有效性，跟吃后续趋势延续
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
  - `vol_ratio`: default=1.8, low=1.2, high=3.0 (float)
- **适用状态**: `区间回踩确认`
- **失效条件**: `实体突破止损区`
- **注册插件**: `trading/agent/signals_custom/order_block_retest_entry_v1.py`

#### 【FactorCard】`orderblock_reject_delta_v1_v1`
- **公式/逻辑**: 机构大单驱动形成订单块+价格回踩OB区域+delta确认买方回归=高概率趋势延续
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=50 (int)
  - `delta_thr`: default=1.5, low=0.5, high=3.0 (float)
- **适用状态**: `强趋势中的健康回撤到OB区域`
- **失效条件**: `趋势已反转，OB区域失效无支撑阻力`
- **注册插件**: `trading/agent/signals_custom/orderblock_reject_delta_v1_v1.py`

#### 【FactorCard】`orderflow_absorption_spike_v1_v1`
- **公式/逻辑**: 机构在支撑位吸收筹码(价格止跌但taker_delta持续巨量反向+CVD急剧翻转=卖压耗竭)——典型流动性真空反转的orderflow版本，与liquidity_grab(影线结构)互补
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=40 (int)
  - `taker_vol_thr`: default=0.035, low=0.015, high=0.06 (float)
  - `cvd_shift`: default=0.025, low=0.01, high=0.05 (float)
  - `price_pct_len`: default=15, low=8, high=30 (int)
  - `price_pct`: default=0.6, low=0.3, high=0.9 (float)
- **适用状态**: `expansion高波区间支撑阻力位附近`
- **失效条件**: `无明确支撑阻力的单边趋势/价格远离价值区`
- **注册插件**: `trading/agent/signals_custom/orderflow_absorption_spike_v1_v1.py`

#### 【FactorCard】`orderflow_imbalance_breakout_v1_v1`
- **公式/逻辑**: 放量+主动买卖方向失衡确认真突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=40 (int)
  - `vol_mult`: default=1.8, low=1.3, high=3.0 (float)
  - `imbalance_thr`: default=0.03, low=0.01, high=0.08 (float)
- **适用状态**: `波动扩张/放量突破`
- **失效条件**: `缩量假突破回踩`
- **注册插件**: `trading/agent/signals_custom/orderflow_imbalance_breakout_v1_v1.py`

#### 【FactorCard】`orderflow_imbalance_burst_v1`
- **公式/逻辑**: 成交量尖峰+主动买卖失衡同向，捕捉taker驱动的真实脉冲而非毛刺
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `vol_mult`: default=2.0, low=1.0, high=5.0 (float)
  - `imb_thr`: default=0.15, low=0.02, high=0.5 (float)
- **适用状态**: `放量动量脉冲/资金流异动`
- **失效条件**: `无量震荡无方向`
- **注册插件**: `trading/agent/signals_custom/orderflow_imbalance_burst_v1.py`

#### 【FactorCard】`orderflow_imbalance_thrust_v1`
- **公式/逻辑**: 成交量尖峰+主动买卖量同向失衡+ cvd_norm 激增三方确认真突破，顺势切入让利润奔跑
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `vol_mult`: default=1.5, low=1.0, high=3.0 (float)
  - `delta_thr`: default=0.3, low=0.1, high=0.6 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `放量动量脉冲、波动率扩张初期`
- **失效条件**: `低波动无量震荡、假突破`
- **注册插件**: `trading/agent/signals_custom/orderflow_imbalance_thrust_v1.py`

#### 【FactorCard】`orderflow_squeeze_explosion_v1_v1`
- **公式/逻辑**: cvd被长期压制(低分位窗口)后单边爆发穿越阈值倍数确认方向性突破，吃放量爆发动量
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=40, low=10, high=200 (int)
  - `cvd_thresh`: default=0.05, low=0.01, high=0.9 (float)
  - `mult`: default=1.5, low=1.1, high=3.0 (float)
- **适用状态**: `波动挤压释放初期(cvd低分位→单边爆发)`
- **失效条件**: `持续高位宽幅波动cvd常态跳动信号噪声`
- **注册插件**: `trading/agent/signals_custom/orderflow_squeeze_explosion_v1_v1.py`

#### 【FactorCard】`owner_gapplay_v1`
- **公式/逻辑**: 用户指定：隔夜跳空延续性验证
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `gap_min`: default=0.01, low=0.002, high=0.05 (float)
- **适用状态**: `跳空突破日`
- **失效条件**: `窄幅连续市`
- **注册插件**: `trading/agent/signals_custom/owner_gapplay_v1.py`

#### 【FactorCard】`owner_gapplay_v2`
- **公式/逻辑**: 用户指定：隔夜跳空延续性验证
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `gap_min`: default=0.01, low=0.002, high=0.05 (float)
- **适用状态**: `跳空突破日`
- **失效条件**: `窄幅连续市`
- **注册插件**: `trading/agent/signals_custom/owner_gapplay_v2.py`

#### 【FactorCard】`owner_gapplay_v3`
- **公式/逻辑**: 用户指定：隔夜跳空延续性验证
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `gap_min`: default=0.01, low=0.002, high=0.05 (float)
- **适用状态**: `跳空突破日`
- **失效条件**: `窄幅连续市`
- **注册插件**: `trading/agent/signals_custom/owner_gapplay_v3.py`

#### 【FactorCard】`owner_gapplay_v4`
- **公式/逻辑**: 用户指定：隔夜跳空延续性验证
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `gap_min`: default=0.01, low=0.002, high=0.05 (float)
- **适用状态**: `跳空突破日`
- **失效条件**: `窄幅连续市`
- **注册插件**: `trading/agent/signals_custom/owner_gapplay_v4.py`

#### 【FactorCard】`owner_gapplay_v5`
- **公式/逻辑**: 用户指定：隔夜跳空延续性验证
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `gap_min`: default=0.01, low=0.002, high=0.05 (float)
- **适用状态**: `跳空突破日`
- **失效条件**: `窄幅连续市`
- **注册插件**: `trading/agent/signals_custom/owner_gapplay_v5.py`

#### 【FactorCard】`owner_gapplay_v6`
- **公式/逻辑**: 用户指定：隔夜跳空延续性验证
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `gap_min`: default=0.01, low=0.002, high=0.05 (float)
- **适用状态**: `跳空突破日`
- **失效条件**: `窄幅连续市`
- **注册插件**: `trading/agent/signals_custom/owner_gapplay_v6.py`

#### 【FactorCard】`owner_gapplay_v7`
- **公式/逻辑**: 用户指定：隔夜跳空延续性验证
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `gap_min`: default=0.01, low=0.002, high=0.05 (float)
- **适用状态**: `跳空突破日`
- **失效条件**: `窄幅连续市`
- **注册插件**: `trading/agent/signals_custom/owner_gapplay_v7.py`

#### 【FactorCard】`owner_gapplay_v8`
- **公式/逻辑**: 用户指定：隔夜跳空延续性验证
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `gap_min`: default=0.01, low=0.002, high=0.05 (float)
- **适用状态**: `跳空突破日`
- **失效条件**: `窄幅连续市`
- **注册插件**: `trading/agent/signals_custom/owner_gapplay_v8.py`

#### 【FactorCard】`owner_gapplay_v9`
- **公式/逻辑**: 用户指定：隔夜跳空延续性验证
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `gap_min`: default=0.01, low=0.002, high=0.05 (float)
- **适用状态**: `跳空突破日`
- **失效条件**: `窄幅连续市`
- **注册插件**: `trading/agent/signals_custom/owner_gapplay_v9.py`

#### 【FactorCard】`panic_absorption_revert_v1`
- **公式/逻辑**: 长下影+放量+主动买回补=清算耗竭，吃事件后动量
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
  - `vol_mult`: default=1.5, low=1.1, high=3.0 (float)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `恐慌插针放量耗竭`
- **失效条件**: `缩量阴针回避`
- **注册插件**: `trading/agent/signals_custom/panic_absorption_revert_v1.py`

#### 【FactorCard】`pinbar_absorption_v1`
- **公式/逻辑**: 长下影=多头拒绝下跌而主动卖流(taker<0)被吸收=机构承接，趋势同向时进场吃爆发；gate=影线结构 filter=订单流吸收
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `趋势回撤中的价格拒绝（pinbar吸收），trend态延续`
- **失效条件**: `强单边无回撤、或长影线后CVD继续反向发散`
- **注册插件**: `trading/agent/signals_custom/pinbar_absorption_v1.py`

#### 【FactorCard】`pinbar_aggression_v1`
- **公式/逻辑**: 长下/上影线=多空拒绝，叠加taker同向主动流确认，趋势同向共振进场吃爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `关键支撑/阻力拒绝位`
- **失效条件**: `无方向的窄幅横盘`
- **注册插件**: `trading/agent/signals_custom/pinbar_aggression_v1.py`

#### 【FactorCard】`pinbar_cvd_confluence_v1_v1`
- **公式/逻辑**: pin-bar rejection + cvd_norm opposing = confirmed absorption entry
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `wr`: default=2.0, low=1.0, high=3.0 (float)
  - `lb`: default=5, low=3, high=10 (int)
- **适用状态**: `range_regime`
- **失效条件**: `strong directional momentum`
- **注册插件**: `trading/agent/signals_custom/pinbar_cvd_confluence_v1_v1.py`

#### 【FactorCard】`pinbar_cvd_divergence_v1`
- **公式/逻辑**: 长影线拒绝下跌+CV走平回升，恐慌均值反弹高盈亏比非对称入场
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `趋势末端插针/恐慌反弹`
- **失效条件**: `连续趋势无拒绝影线`
- **注册插件**: `trading/agent/signals_custom/pinbar_cvd_divergence_v1.py`

#### 【FactorCard】`pinbar_cvd_divergence_v2`
- **公式/逻辑**: 价格新低但CVD未新低=假突破背离，长影线拒绝后反向高盈亏比
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `关键位长下/上影线拒绝`
- **失效条件**: `无方向窄幅横盘`
- **注册插件**: `trading/agent/signals_custom/pinbar_cvd_divergence_v2.py`

#### 【FactorCard】`pinbar_cvd_reject_v1`
- **公式/逻辑**: 长影线=订单流拒绝，叠加CVD回流确认，止损仅设影线外极窄
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=60 (int)
  - `wick`: default=2.0, low=1.0, high=4.0 (float)
  - `cvd_th`: default=0.05, low=0.0, high=0.4 (float)
- **适用状态**: `插针拒绝/关键位洗盘后反转`
- **失效条件**: `窄幅横盘无影线方向`
- **注册插件**: `trading/agent/signals_custom/pinbar_cvd_reject_v1.py`

#### 【FactorCard】`pinbar_cvd_reject_v2`
- **公式/逻辑**: 长影线=价格拒绝，趋势同向且cvd确认时进场吃反转爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `震荡末端/插针拒绝`
- **失效条件**: `窄幅横盘无方向`
- **注册插件**: `trading/agent/signals_custom/pinbar_cvd_reject_v2.py`

#### 【FactorCard】`pinbar_cvd_reject_v3`
- **公式/逻辑**: 长影线拒绝+CVD方向配合=扫流动性后反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=60 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `区间边界流动性扫荡拒绝`
- **失效条件**: `强趋势中pin被吞噬延续`
- **注册插件**: `trading/agent/signals_custom/pinbar_cvd_reject_v3.py`

#### 【FactorCard】`pinbar_cvd_reject_v4`
- **公式/逻辑**: 长下/上影线拒绝+CVD同向确认，捕捉插针反转高赔率
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `wick_ratio`: default=2.0, low=1.2, high=4.0 (float)
  - `cvd_thr`: default=0.02, low=0.005, high=0.06 (float)
- **适用状态**: `关键支撑阻力附近长影线拒绝`
- **失效条件**: `强趋势中影线被立即吞没`
- **注册插件**: `trading/agent/signals_custom/pinbar_cvd_reject_v4.py`

#### 【FactorCard】`pinbar_cvd_rejection_v1`
- **公式/逻辑**: 长下影+CVD转强=多头拒绝下跌，影线进场吃反弹爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `关键位长影线拒绝`
- **失效条件**: `趋势流畅无影线`
- **注册插件**: `trading/agent/signals_custom/pinbar_cvd_rejection_v1.py`

#### 【FactorCard】`pinbar_cvd_rejection_v10`
- **公式/逻辑**: 长下影=多头拒绝下跌，须CVD同向发散确认才进场吃爆发，压掉单纯影线假信号
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `波动扩张初期/趋势回踩拒绝位`
- **失效条件**: `窄幅横盘无方向、CVD不配合`
- **注册插件**: `trading/agent/signals_custom/pinbar_cvd_rejection_v10.py`

#### 【FactorCard】`pinbar_cvd_rejection_v2`
- **公式/逻辑**: 长下影+CVD回补=多头拒绝下跌，趋势同向共振进场
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `lookback`: default=20, low=5, high=100 (int)
- **适用状态**: `恐慌插针反弹`
- **失效条件**: `趋势流畅无影线`
- **注册插件**: `trading/agent/signals_custom/pinbar_cvd_rejection_v2.py`

#### 【FactorCard】`pinbar_cvd_rejection_v3`
- **公式/逻辑**: 长下影=多头拒绝下跌,趋势同向且cvd未背离共振时进场吃爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `cvd_thr`: default=0.02, low=0.01, high=0.06 (float)
- **适用状态**: `关键位流动性扫荡后拒绝`
- **失效条件**: `窄幅横盘无方向/影线被反向吞没`
- **注册插件**: `trading/agent/signals_custom/pinbar_cvd_rejection_v3.py`

#### 【FactorCard】`pinbar_cvd_rejection_v4`
- **公式/逻辑**: 长影线拒绝+CVD同向恢复，抓恐慌插针反转，窄损高赔率吃反弹
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `cvd_thr`: default=0.02, low=0.01, high=0.06 (float)
- **适用状态**: `插针拒绝区（恐慌插针反弹）`
- **失效条件**: `无影线趋势延伸`
- **注册插件**: `trading/agent/signals_custom/pinbar_cvd_rejection_v4.py`

#### 【FactorCard】`pinbar_cvd_rejection_v5`
- **公式/逻辑**: 长影线=价格拒绝，叠加cvd_norm同向确认过滤假信号，吃反转爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `波动扩张初期/扫盘反转`
- **失效条件**: `窄幅横盘无方向且cvd无确认`
- **注册插件**: `trading/agent/signals_custom/pinbar_cvd_rejection_v5.py`

#### 【FactorCard】`pinbar_cvd_rejection_v6`
- **公式/逻辑**: 长影线=价格拒绝极值，叠加CVD同向确认=机构重新定价反转，极窄止损放追踪止盈吃反弹
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=80 (int)
  - `wick_ratio`: default=2.0, low=1.2, high=4.0 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `回调末端/扫荡后拒绝`
- **失效条件**: `趋势延续击穿影线、无CVD配合时失效`
- **注册插件**: `trading/agent/signals_custom/pinbar_cvd_rejection_v6.py`

#### 【FactorCard】`pinbar_cvd_rejection_v7`
- **公式/逻辑**: 长下/上影线价格拒绝(gate)+CVD动能反转(filter)共振，方向同向才进场吃反转爆发，非对称截亏放盈
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `回调末端/关键支撑阻力长影拒绝`
- **失效条件**: `窄幅横盘无方向、影线不配合CVD`
- **注册插件**: `trading/agent/signals_custom/pinbar_cvd_rejection_v7.py`

#### 【FactorCard】`pinbar_cvd_rejection_v8`
- **公式/逻辑**: 长影线=价格拒绝,叠加CVD同向=高赔率反转,非对称截断亏损让利润奔跑
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `波动扩张初期/回踩支撑位`
- **失效条件**: `窄幅横盘无方向`
- **注册插件**: `trading/agent/signals_custom/pinbar_cvd_rejection_v8.py`

#### 【FactorCard】`pinbar_cvd_rejection_v9`
- **公式/逻辑**: 长下/上影线=多/空拒绝，叠加CVD同向右移确认，过滤无资金配合的噪音针
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `任何有主动资金确认的反转点`
- **失效条件**: `无影线毛刺市或CVD与影线方向冲突`
- **注册插件**: `trading/agent/signals_custom/pinbar_cvd_rejection_v9.py`

#### 【FactorCard】`pinbar_cvd_reversal_v1`
- **公式/逻辑**: 长影线=价格拒绝+趋势同向；叠加CVD由负转正/主动买流确认，压掉纯影线假信号，窄止损吃反转赔率
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `恐慌插针反弹/波动扩张初期`
- **失效条件**: `连续趋势无影线解剖`
- **注册插件**: `trading/agent/signals_custom/pinbar_cvd_reversal_v1.py`

#### 【FactorCard】`pinbar_delta_reject_v1`
- **公式/逻辑**: 长下/上影=多/空拒绝，须主动买卖流同向确认方向，避免接飞刀与假影线
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `lookback`: default=20, low=5, high=100 (int)
- **适用状态**: `关键位长影线拒绝/方向选择`
- **失效条件**: `无flow确认的单根随机影线`
- **注册插件**: `trading/agent/signals_custom/pinbar_delta_reject_v1.py`

#### 【FactorCard】`pinbar_delta_reject_v2`
- **公式/逻辑**: 长下影=多头拒绝，叠加主动买量确认吃事件后动量延续
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `关键支撑/阻力插针拒绝`
- **失效条件**: `无影线实体趋势市（信号稀疏）`
- **注册插件**: `trading/agent/signals_custom/pinbar_delta_reject_v2.py`

#### 【FactorCard】`pinbar_delta_reject_v3`
- **公式/逻辑**: 长下/上影线=多/空拒绝，叠加主动买卖方向过滤假信号，沿方向共振进场吃爆发，影线管扣扳机+CVD事后动量延续
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `关键支撑/阻力插针拒绝`
- **失效条件**: `趋势中段无影线拒绝`
- **注册插件**: `trading/agent/signals_custom/pinbar_delta_reject_v3.py`

#### 【FactorCard】`pinbar_delta_reject_v3_v1`
- **公式/逻辑**: 长下影=多头拒绝下跌，且当根主动买量转正确认承接，过滤纯影线噪音，极窄影线止损吃反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `关键位拒绝/插针`
- **失效条件**: `影线长但taker反向（诱多/诱空猎杀）`
- **注册插件**: `trading/agent/signals_custom/pinbar_delta_reject_v3_v1.py`

#### 【FactorCard】`pinbar_delta_reject_v4`
- **公式/逻辑**: 长下影刺穿近期低点但主动买量转正=杠杆清算耗竭后多头拒绝下跌，顺势接刀
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `关键支撑/阻力插针拒绝（扫止损后收回）`
- **失效条件**: `单边趋势中影线被实体吞没、delta反向`
- **注册插件**: `trading/agent/signals_custom/pinbar_delta_reject_v4.py`

#### 【FactorCard】`pinbar_fakey_rejection_v1`
- **公式/逻辑**: 长影线=价格拒绝，收盘回收半幅之上同向共振，吃假突破反转爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `插针反转/波动扩张初期`
- **失效条件**: `趋势单边无回调、影线失效`
- **注册插件**: `trading/agent/signals_custom/pinbar_fakey_rejection_v1.py`

#### 【FactorCard】`pinbar_flow_confirm_v1`
- **公式/逻辑**: 长影线拒绝+趋势同向+CVD方向确认，过滤假信号吃干净波段
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `波动扩张初期`
- **失效条件**: `窄幅横盘无方向`
- **注册插件**: `trading/agent/signals_custom/pinbar_flow_confirm_v1.py`

#### 【FactorCard】`pinbar_flow_reject_v1`
- **公式/逻辑**: 长下影=多头拒绝下跌，主动买流+CVD确认后进场吃爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `回调末端/支撑阻力拒绝`
- **失效条件**: `窄幅横盘无方向`
- **注册插件**: `trading/agent/signals_custom/pinbar_flow_reject_v1.py`

#### 【FactorCard】`pinbar_flow_rejection_v1`
- **公式/逻辑**: 长影线订单流拒绝+主动买卖流同向激增+CVD回升=拒绝下跌/上涨，抓插针后动量延续而非影线极值
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `关键支撑/阻力插针拒绝`
- **失效条件**: `趋势中段连续影线、低流动性标的`
- **注册插件**: `trading/agent/signals_custom/pinbar_flow_rejection_v1.py`

#### 【FactorCard】`pinbar_flow_rejection_v2`
- **公式/逻辑**: 长下影=多头拒绝下跌，叠加当根主动买盘(taker_delta>0)确认，吃反转爆发而非裸接飞刀
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=60 (int)
  - `wick_ratio`: default=2.0, low=1.2, high=3.0 (float)
- **适用状态**: `插针反转/波动扩张初期`
- **失效条件**: `趋势延续中影线被实体吞没`
- **注册插件**: `trading/agent/signals_custom/pinbar_flow_rejection_v2.py`

#### 【FactorCard】`pinbar_liquidity_reclaim_v1`
- **公式/逻辑**: 长影线拒绝+放量确认=流动性猎杀完成,收盘回结构内反向入场,窄损宽盈
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `vol_mult`: default=1.5, low=1.0, high=4.0 (float)
- **适用状态**: `扫流动性后的单根拒绝(区间边缘插针回收)`
- **失效条件**: `真突破放量延续(影线被吞没)`
- **注册插件**: `trading/agent/signals_custom/pinbar_liquidity_reclaim_v1.py`

#### 【FactorCard】`pinbar_liquidity_reject_v1`
- **公式/逻辑**: 长下影=多头拒绝下跌，CVD拐头确认拒止有效，顺趋势方向抓爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `趋势回撤末端长影线拒绝`
- **失效条件**: `连续实体击穿无影线趋势市`
- **注册插件**: `trading/agent/signals_custom/pinbar_liquidity_reject_v1.py`

#### 【FactorCard】`pinbar_rejection_cvd_v1`
- **公式/逻辑**: 长下/上影线=多/空拒绝下跌，趋势同向且CVD确认时进场吃爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `关键位长影线拒绝`
- **失效条件**: `影线后无反转、顺势突破`
- **注册插件**: `trading/agent/signals_custom/pinbar_rejection_cvd_v1.py`

#### 【FactorCard】`pinbar_rejection_cvd_v2`
- **公式/逻辑**: 长下影=多头拒绝下跌,趋势同向共振+CVD确认时进场吃爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `wick_ratio`: default=2.5, low=1.5, high=4.0 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `波动扩张初期长影线拒绝`
- **失效条件**: `窄幅无影线`
- **注册插件**: `trading/agent/signals_custom/pinbar_rejection_cvd_v2.py`

#### 【FactorCard】`pinbar_rejection_flow_v1`
- **公式/逻辑**: 长影线=多空一方拒绝，叠加主动买卖流同向确认，过滤假针吃爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=80 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `关键支撑阻力附近拒绝`
- **失效条件**: `极端高波动事件驱动日影线失效`
- **注册插件**: `trading/agent/signals_custom/pinbar_rejection_flow_v1.py`

#### 【FactorCard】`pinbar_rejection_taker_v1_v1`
- **公式/逻辑**: 长影线=流动性猎杀后拒绝，taker_delta确认主动买卖方向+cvd_norm动量同向共振过滤假pinbar，吃事件后动量延续
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.5, high=4.0 (float)
  - `cvd_window`: default=10, low=5, high=30 (int)
- **适用状态**: `波动扩张初期或恐慌插针后动量延续`
- **失效条件**: `窄幅横盘无方向、流动性枯竭期`
- **注册插件**: `trading/agent/signals_custom/pinbar_rejection_taker_v1_v1.py`

#### 【FactorCard】`pinbar_rejection_v1`
- **公式/逻辑**: 长下影=多头拒绝下跌，趋势同向共振时进场吃爆发大波段
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=50 (int)
  - `wick_ratio`: default=2.5, low=1.5, high=4.0 (float)
- **适用状态**: `波动扩张初期`
- **失效条件**: `窄幅横盘无方向`
- **注册插件**: `trading/agent/signals_custom/pinbar_rejection_v1.py`

#### 【FactorCard】`pinbar_rejection_v1_v1`
- **公式/逻辑**: 长下影线 = 流动性扫荡后反转确认，结合价格趋势同向进场
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=20, low=5, high=100 (int)
  - `wr`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `vol_squeeze`
- **失效条件**: `宽幅趋势行情误触发`
- **注册插件**: `trading/agent/signals_custom/pinbar_rejection_v1_v1.py`

#### 【FactorCard】`pinbar_rejection_v2`
- **公式/逻辑**: 长影线拒绝=市场消化极端价格后反转,窄止损截断亏损,趋势同向共振捕捉爆发主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.5, low=1.5, high=5.0 (float)
- **适用状态**: `趋势回调末端或震荡区间边缘`
- **失效条件**: `连续缩量横盘无方向性K线`
- **注册插件**: `trading/agent/signals_custom/pinbar_rejection_v2.py`

#### 【FactorCard】`pinbar_rejection_v2_v1`
- **公式/逻辑**: 长下影线=多头拒绝下跌趋势同向共振
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `波动扩张初期`
- **失效条件**: `窄幅横盘无方向`
- **注册插件**: `trading/agent/signals_custom/pinbar_rejection_v2_v1.py`

#### 【FactorCard】`pinbar_rejection_v3`
- **公式/逻辑**: 长影线拒绝+量价配合+CVD不背离=高概率反转形态，窄止损放止盈追求高赔率
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `wick_ratio`: default=2.0, low=1.5, high=3.5 (float)
  - `cooldown`: default=5, low=2, high=12 (int)
- **适用状态**: `关键支撑阻力位的流动性扫荡`
- **失效条件**: `强趋势中影线被趋势力量吞噬不反转`
- **注册插件**: `trading/agent/signals_custom/pinbar_rejection_v3.py`

#### 【FactorCard】`pinbar_rejection_v4`
- **公式/逻辑**: 长下影=多头拒绝下跌，趋势同向共振时进场吃爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `波动扩张初期`
- **失效条件**: `窄幅横盘无方向`
- **注册插件**: `trading/agent/signals_custom/pinbar_rejection_v4.py`

#### 【FactorCard】`pinbar_rejection_v5`
- **公式/逻辑**: 长下影=多头拒绝下跌，趋势同向共振时进场吃爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `波动扩张初期`
- **失效条件**: `窄幅横盘无方向`
- **注册插件**: `trading/agent/signals_custom/pinbar_rejection_v5.py`

#### 【FactorCard】`pinbar_rejection_v6`
- **公式/逻辑**: 长下影=多头拒绝下跌,趋势同向共振时进场吃爆发;长上影同理做空
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `波动扩张初期`
- **失效条件**: `窄幅横盘无方向`
- **注册插件**: `trading/agent/signals_custom/pinbar_rejection_v6.py`

#### 【FactorCard】`pinbar_rejection_v7`
- **公式/逻辑**: 长下影=多头拒绝下跌，趋势同向共振时进场吃爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `波动扩张初期`
- **失效条件**: `窄幅横盘无方向`
- **注册插件**: `trading/agent/signals_custom/pinbar_rejection_v7.py`

#### 【FactorCard】`pinbar_taker_confirm_v1`
- **公式/逻辑**: 长下影=多头拒绝下跌，主动买流同向确认时进多吃爆发，组合价格行为+订单流双验证
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `回调末端/支撑阻力位拒绝`
- **失效条件**: `窄幅横盘无方向、影线无主动流确认`
- **注册插件**: `trading/agent/signals_custom/pinbar_taker_confirm_v1.py`

#### 【FactorCard】`pinbar_taker_reject_v1`
- **公式/逻辑**: 长下影=多头拒绝下跌，叠加taker主动买量确认吸收，趋势同向共振进场吃爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `波动扩张初期（插针拒绝后趋势同向）`
- **失效条件**: `窄幅横盘无方向、影线无主动流配合`
- **注册插件**: `trading/agent/signals_custom/pinbar_taker_reject_v1.py`

#### 【FactorCard】`pinbar_taker_rejection_v1`
- **公式/逻辑**: 单根长下影=多头拒绝下跌，须taker_delta主动买量转正(订单流确认吸收)才扣扳机，与纯形态区分开，抓干净插针反弹
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `delta_thr`: default=0.3, low=0.05, high=0.8 (float)
- **适用状态**: `关键位长影线拒绝 + 主动买卖流共振`
- **失效条件**: `影线无成交量/无主动流配合的毛刺`
- **注册插件**: `trading/agent/signals_custom/pinbar_taker_rejection_v1.py`

#### 【FactorCard】`pinbar_taker_rejection_v1_v1`
- **公式/逻辑**: 长下影+主动买盘=多头拒绝下跌，与趋势同向共振进场
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `区间震荡假突破后反转`
- **失效条件**: `强趋势中长影被实体吞没延续`
- **注册插件**: `trading/agent/signals_custom/pinbar_taker_rejection_v1_v1.py`

#### 【FactorCard】`pinbar_taker_rejection_v2`
- **公式/逻辑**: 长影线拒绝+当根主动买卖流同向吸收=多头(空头)拒绝下跌(上涨),趋势同向共振进场
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=60 (int)
  - `wick_ratio`: default=2.2, low=1.5, high=4.0 (float)
- **适用状态**: `恐慌插针反弹/波动扩张初期`
- **失效条件**: `窄幅横盘无方向`
- **注册插件**: `trading/agent/signals_custom/pinbar_taker_rejection_v2.py`

#### 【FactorCard】`pinbar_taker_rejection_v3`
- **公式/逻辑**: 长影线=价格拒绝,叠加主动买卖方向确认=高胜率反转扳机
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `wick`: default=2.5, low=1.5, high=4.0 (float)
  - `td_thr`: default=0.2, low=0.1, high=0.4 (float)
- **适用状态**: `关键位长影线拒绝+主动买卖确认`
- **失效条件**: `影线后无主动盘跟进(震荡毛刺假信号)`
- **注册插件**: `trading/agent/signals_custom/pinbar_taker_rejection_v3.py`

#### 【FactorCard】`pinbar_taker_rejection_v4`
- **公式/逻辑**: 长下影=价格拒绝下跌且当根主动买量转正=多头承接，趋势同向共振进场吃爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `回踩趋势线后的长影拒绝`
- **失效条件**: `无方向窄幅横盘反复插针`
- **注册插件**: `trading/agent/signals_custom/pinbar_taker_rejection_v4.py`

#### 【FactorCard】`pinbar_trend_bands_v1_v1`
- **公式/逻辑**: 长影线拒绝+EMA200趋势过滤+布林带边界确认=高胜率反转切入点
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=100, low=50, high=200 (int)
  - `wick_ratio`: default=2.0, low=1.3, high=3.5 (float)
- **适用状态**: `趋势回调至布林带边界出现反转K线`
- **失效条件**: `无趋势横盘或趋势已反转`
- **注册插件**: `trading/agent/signals_custom/pinbar_trend_bands_v1_v1.py`

#### 【FactorCard】`pinbar_trend_filter_v1`
- **公式/逻辑**: 长影线=多头/空头拒绝，EMA趋势同向共振过滤假信号，捕捉流动性猎杀后的方向延续
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.5, high=4.0 (float)
  - `trend_period`: default=30, low=10, high=100 (int)
- **适用状态**: `趋势回调/反弹阶段`
- **失效条件**: `无趋势横盘`
- **注册插件**: `trading/agent/signals_custom/pinbar_trend_filter_v1.py`

#### 【FactorCard】`pinbar_volume_rejection_v1`
- **公式/逻辑**: 长影线+放量拒绝+价格趋势共振，捕捉关键支撑/阻力位的震荡反转机会
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=60 (int)
  - `wick_ratio`: default=0.6, low=0.3, high=0.9 (float)
  - `vol_mult`: default=1.5, low=1.2, high=3.0 (float)
- **适用状态**: `震荡市中的流动性猎杀后反弹`
- **失效条件**: `高波动率趋势市中长影线被持续吞没`
- **注册插件**: `trading/agent/signals_custom/pinbar_volume_rejection_v1.py`

#### 【FactorCard】`pinbar_volume_rejection_v2`
- **公式/逻辑**: 长影线拒绝+放量确认=订单流反转，吃极端恐慌反弹
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `vol_mult`: default=1.2, low=1.0, high=3.0 (float)
- **适用状态**: `恐慌插针/趋势反转初期`
- **失效条件**: `窄幅无方向横盘`
- **注册插件**: `trading/agent/signals_custom/pinbar_volume_rejection_v2.py`

#### 【FactorCard】`pinbar_volume_rejection_v3`
- **公式/逻辑**: 长影线拒绝+放量+趋势同向=机构拒绝价位,吃爆发主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `vol_mult`: default=1.5, low=1.0, high=3.0 (float)
- **适用状态**: `波动扩张初期方向拒绝`
- **失效条件**: `窄幅横盘无长影线`
- **注册插件**: `trading/agent/signals_custom/pinbar_volume_rejection_v3.py`

#### 【FactorCard】`pinbar_wick_continuation_v1`
- **公式/逻辑**: 长下/上影=多空拒绝反向，趋势同向共振时进场吃爆发延续
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `趋势中途回踩拒绝`
- **失效条件**: `无方向窄幅横盘`
- **注册插件**: `trading/agent/signals_custom/pinbar_wick_continuation_v1.py`

#### 【FactorCard】`pinbar_wick_rejection_taker_v1`
- **公式/逻辑**: 长下影=价格拒绝下跌，叠加当根主动买量>0过滤假插针，只进被订单流确认的拒绝位
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=60 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `关键支撑/阻力位长影线拒绝对抗（插针测底/测顶）`
- **失效条件**: `影线极长但taker反向（诱多/诱空猎杀）`
- **注册插件**: `trading/agent/signals_custom/pinbar_wick_rejection_taker_v1.py`

#### 【FactorCard】`pinbar_wick_rejection_v1`
- **公式/逻辑**: 长影线=价格被拒绝，回调趋势方向进场吃爆发；lookback内高低点确认range提供额外过滤
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.2, high=4.0 (float)
- **适用状态**: `波动扩张初期/趋势延续段`
- **失效条件**: `窄幅横盘无方向`
- **注册插件**: `trading/agent/signals_custom/pinbar_wick_rejection_v1.py`

#### 【FactorCard】`pinbar_wick_rejection_v2`
- **公式/逻辑**: 长下影线(>2.5倍实体)=多头拒绝下跌止损猎杀完成，配合lookback趋势同向共振进场吃爆发主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=50 (int)
  - `wick_ratio`: default=2.5, low=1.5, high=4.0 (float)
- **适用状态**: `波动扩张初期/恐慌插针后反转`
- **失效条件**: `窄幅横盘无方向、实体过大无影线`
- **注册插件**: `trading/agent/signals_custom/pinbar_wick_rejection_v2.py`

#### 【FactorCard】`pivot_break_cvd_flow_v1`
- **公式/逻辑**: 滚动高低点突破+CVD同向资金流确认=真突破，过滤无flow配合的假突破，窄止损宽止盈吃主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=60 (int)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `波动率扩张初期(vol_expand)/真突破`
- **失效条件**: `窄幅横盘无突破、假突破放量回撤`
- **注册插件**: `trading/agent/signals_custom/pivot_break_cvd_flow_v1.py`

#### 【FactorCard】`pressure_cooker_squeeze_v1`
- **公式/逻辑**: 波动率极低收缩(ATR归一化区间极窄)时，CVD净方向暗示突破方向，双向追踪止盈吃爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `bb_lookback`: default=20, low=10, high=50 (int)
  - `atr_ma_len`: default=14, low=7, high=30 (int)
  - `cvd_win`: default=30, low=10, high=80 (int)
  - `cooldown`: default=3, low=1, high=10 (int)
- **适用状态**: `低波动压缩盘整后即将突破`
- **失效条件**: `高波动区间无压缩`
- **注册插件**: `trading/agent/signals_custom/pressure_cooker_squeeze_v1.py`

#### 【FactorCard】`price_cvd_divergence_fade_v1`
- **公式/逻辑**: 价创新高但收盘更低且cvd_norm走低=主动流背离假突破,反向fade;极窄初始止损+反向空间奔跑,吃清洗后的回归
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=15, high=120 (int)
- **适用状态**: `震荡/假突破猎杀区间`
- **失效条件**: `真实放量突破(cvd同向放大)`
- **注册插件**: `trading/agent/signals_custom/price_cvd_divergence_fade_v1.py`

#### 【FactorCard】`price_cvd_divergence_v1`
- **公式/逻辑**: 价创新高而cvd_norm从峰值腰斩=主动流背离假突破，反向抓反转赔率大
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
- **适用状态**: `顶部派发/底部恐慌后的背离反转`
- **失效条件**: `强趋势band walk（价格沿单侧跑、cvd持续同向）`
- **注册插件**: `trading/agent/signals_custom/price_cvd_divergence_v1.py`

#### 【FactorCard】`price_vol_divergence_fade_v1`
- **公式/逻辑**: 价格新高+量缩+CVD背离=假突破，反向进场捕捉崩塌主跌浪；反向同理做多
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `div_len`: default=20, low=8, high=50 (int)
  - `div_thresh`: default=0.003, low=0.001, high=0.01 (float)
- **适用状态**: `趋势末期/假突破前夕`
- **失效条件**: `放量真突破伴随资金流确认`
- **注册插件**: `trading/agent/signals_custom/price_vol_divergence_fade_v1.py`

#### 【FactorCard】`pullback_flow_continuation_v1`
- **公式/逻辑**: 上升趋势回踩中CVD由负转正=抄底资金回流，顺势续多，止损窄止盈宽
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
- **适用状态**: `强趋势中的小幅回调`
- **失效条件**: `震荡无趋势`
- **注册插件**: `trading/agent/signals_custom/pullback_flow_continuation_v1.py`

#### 【FactorCard】`range_breakout_vol_v1`
- **公式/逻辑**: 价格突破近期区间+放量确认=有效突破，窄区间突破配高赔率追趋势，区别于无量假突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=40 (int)
  - `vol_mult`: default=1.8, low=1.2, high=3.0 (float)
  - `range_n`: default=15, low=8, high=30 (int)
- **适用状态**: `区间突破/趋势启动`
- **失效条件**: `假突破无量确认`
- **注册插件**: `trading/agent/signals_custom/range_breakout_vol_v1.py`

#### 【FactorCard】`range_compression_breakout_v1`
- **公式/逻辑**: 双触边界确认区间+放量突破=有效突破，窄止损于区间内，赔率来自区间宽度延伸
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=30, low=15, high=60 (int)
  - `min_range`: default=8, low=3, high=20 (int)
- **适用状态**: `区间震荡后方向选择`
- **失效条件**: `无明确区间结构（持续单边）`
- **注册插件**: `trading/agent/signals_custom/range_compression_breakout_v1.py`

#### 【FactorCard】`range_compression_thrust_v1`
- **公式/逻辑**: 区间压缩后放量突破边界=真突破，顺势吃爆发主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `window`: default=30, low=10, high=120 (int)
  - `vol_mult`: default=1.5, low=1.0, high=3.0 (float)
- **适用状态**: `波动率压缩末端向扩张切换`
- **失效条件**: `窄幅无突破、假突破回撤`
- **注册插件**: `trading/agent/signals_custom/range_compression_thrust_v1.py`

#### 【FactorCard】`range_cvd_fade_v1`
- **公式/逻辑**: 突破但CVD背离=假突破，回归区间内做反转，专为压掉追突破假信号
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=48, low=10, high=200 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `区间突破假突破，量能/CVD未确认`
- **失效条件**: `真突破伴随CVD同向放大突破延伸`
- **注册插件**: `trading/agent/signals_custom/range_cvd_fade_v1.py`

#### 【FactorCard】`range_expansion_continuation_v1`
- **公式/逻辑**: 只认波动率真实扩张且收盘强烈站向一方的bar，顺势吃爆发主升浪，回避毛刺噪声
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `mult`: default=1.8, low=1.2, high=4.0 (float)
- **适用状态**: `波动率扩张初期（range expansion 放量突破）`
- **失效条件**: `窄幅横盘无方向、波动持续压缩`
- **注册插件**: `trading/agent/signals_custom/range_expansion_continuation_v1.py`

#### 【FactorCard】`range_fakeout_revert_v1`
- **公式/逻辑**: 刺破区间后收盘回区间内部=假突破，反向吃回归，窄损宽盈控震荡市回撤
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
- **适用状态**: `区间震荡假突破`
- **失效条件**: `真实突破放量脱离区间`
- **注册插件**: `trading/agent/signals_custom/range_fakeout_revert_v1.py`

#### 【FactorCard】`rsi_cvd_reversion_v1_v1`
- **公式/逻辑**: RSI超卖给方向，CVD由负转正过滤假反弹，双信号压掉震荡市假信号
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `rsi_len`: default=14, low=5, high=50 (int)
  - `oversold`: default=25, low=10, high=40 (float)
  - `cvd_thr`: default=0.05, low=0.01, high=0.5 (float)
- **适用状态**: `区间震荡超卖反弹（gate=RSI超卖 + filter=CVD转正）`
- **失效条件**: `单边下跌趋势中CVD持续为负（逆势抄底伪装）`
- **注册插件**: `trading/agent/signals_custom/rsi_cvd_reversion_v1_v1.py`

#### 【FactorCard】`session_liquidity_sweep_v1`
- **公式/逻辑**: UTC 00:00/08:00 机构结算窗前后流动性真空，价格假突破后反转概率高；量能放大确认非噪声
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=30, low=15, high=60 (int)
  - `vol_mult`: default=2.0, low=1.3, high=3.5 (float)
  - `proximity`: default=0.01, low=0.003, high=0.03 (float)
  - `session_bars`: default=48, low=24, high=96 (int)
- **适用状态**: `震荡市/状态转换期`
- **失效条件**: `强单边趋势中失效`
- **注册插件**: `trading/agent/signals_custom/session_liquidity_sweep_v1.py`

#### 【FactorCard】`session_volume_breakout_v1`
- **公式/逻辑**: 开盘时段放量突破=机构进场确认，跟随吃日内大波动段
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `open_bars`: default=6, low=3, high=12 (int)
  - `vol_ratio`: default=2.0, low=1.3, high=3.5 (float)
- **适用状态**: `时段突破/机构进场`
- **失效条件**: `缩量横盘`
- **注册插件**: `trading/agent/signals_custom/session_volume_breakout_v1.py`

#### 【FactorCard】`shadow_pattern_confluence_v1`
- **公式/逻辑**: 长影线拒绝+趋势方向共振+量能确认=双层过滤压制假信号，窄损宽盈让大赔率主升浪延续
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `trend_lb`: default=20, low=10, high=50 (int)
  - `wick_ratio`: default=2.5, low=1.5, high=4.0 (float)
  - `close_lb`: default=60, low=20, high=120 (int)
  - `cooldown`: default=4, low=1, high=12 (int)
- **适用状态**: `趋势回调后的单针拒绝反转点`
- **失效条件**: `无趋势+假影线频发的毛刺区间`
- **注册插件**: `trading/agent/signals_custom/shadow_pattern_confluence_v1.py`

#### 【FactorCard】`squeeze_break_cvd_confirm_v1`
- **公式/逻辑**: 布林挤压释放+价破区间+CVD同向激增=真突破，过滤震荡毛刺，放开止盈吃主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=20, high=80 (int)
  - `width_q`: default=0.6, low=0.3, high=0.9 (float)
  - `cvd_thr`: default=0.05, low=0.01, high=0.3 (float)
- **适用状态**: `波动率压缩（带宽低分位）后放量突破的扩张初期`
- **失效条件**: `窄幅横盘无突破，或假突破后CVD不确认`
- **注册插件**: `trading/agent/signals_custom/squeeze_break_cvd_confirm_v1.py`

#### 【FactorCard】`squeeze_break_cvd_v1`
- **公式/逻辑**: 波动率压缩(标准差坍缩)后放量突破，cvd同向确认真突破才入场，专吃挤压爆发主升浪，窄损宽盈构造高盈亏比
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `sq_len`: default=24, low=10, high=60 (int)
  - `break_mult`: default=2.2, low=1.4, high=3.5 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `vol_squeeze压缩末端向vol_expand切换`
- **失效条件**: `长期高波动无压缩、或假突破后波动率不扩张`
- **注册插件**: `trading/agent/signals_custom/squeeze_break_cvd_v1.py`

#### 【FactorCard】`squeeze_breakout_cvd_v1`
- **公式/逻辑**: 压缩态突破+CVD同向放量确认真突破，避假突破毛刺
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `n`: default=50, low=20, high=120 (int)
  - `m`: default=20, low=10, high=60 (int)
  - `sqz_ratio`: default=0.6, low=0.4, high=0.9 (float)
  - `cvd_thr`: default=0.04, low=0.02, high=0.06 (float)
- **适用状态**: `波动率压缩后扩张初期(低波动→突破)`
- **失效条件**: `高波动无序震荡/假突破频繁`
- **注册插件**: `trading/agent/signals_custom/squeeze_breakout_cvd_v1.py`

#### 【FactorCard】`squeeze_breakout_gate_v1_v1`
- **公式/逻辑**: 波动率压缩后首次突破捕捉爆发主升浪，状态edge数据显示vol_squeeze PF=1.05为最高
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `bb_period`: default=20, low=10, high=40 (int)
- **适用状态**: `vol_squeeze→vol_expand过渡期`
- **失效条件**: `高波动延续市中带宽无压缩`
- **注册插件**: `trading/agent/signals_custom/squeeze_breakout_gate_v1_v1.py`

#### 【FactorCard】`squeeze_breakout_trigger_v1`
- **公式/逻辑**: 波动率挤压后突破=价格脱离压缩区间的爆发时刻，双向捕捉真假突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `threshold`: default=0.6, low=0.3, high=0.9 (float)
- **适用状态**: `低波动盘整后突破`
- **失效条件**: `带宽未压缩时的无序波动`
- **注册插件**: `trading/agent/signals_custom/squeeze_breakout_trigger_v1.py`

#### 【FactorCard】`squeeze_breakout_vol_v1`
- **公式/逻辑**: BB带宽极窄压缩后价格放量突破上轨=波动率扩张启动，顺势吃主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `period`: default=20, low=10, high=50 (int)
  - `squeeze_thresh`: default=1.5, low=0.5, high=3.0 (float)
  - `break_pct`: default=0.3, low=0.1, high=1.0 (float)
- **适用状态**: `波动率收缩后扩张初期`
- **失效条件**: `持续高波动震荡`
- **注册插件**: `trading/agent/signals_custom/squeeze_breakout_vol_v1.py`

#### 【FactorCard】`squeeze_coil_v1`
- **公式/逻辑**: 波动压缩后放量突破+CVD同向确认为真突破，顺势捕捉主升浪(对应state PF=7.59/15.00)
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=60 (int)
  - `k`: default=1.8, low=1.2, high=3.0 (float)
- **适用状态**: `波动率压缩末期转扩张(vol_squeeze→vol_expand)`
- **失效条件**: `假突破后波动率未如期放大、窄幅横盘`
- **注册插件**: `trading/agent/signals_custom/squeeze_coil_v1.py`

#### 【FactorCard】`squeeze_cvd_break_v1`
- **公式/逻辑**: 滚动标准差收缩(挤压)后破位,叠加CVD同向激增确认真突破,放开止盈抓主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
  - `squeeze_ratio`: default=0.5, low=0.3, high=0.9 (float)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `波动率压缩末段→扩张(vol_squeeze)`
- **失效条件**: `长期高波动无压缩`
- **注册插件**: `trading/agent/signals_custom/squeeze_cvd_break_v1.py`

#### 【FactorCard】`squeeze_cvd_breakout_v1`
- **公式/逻辑**: 布林带宽压缩后放量突破且CVD同向确认=真突破，窄止损放开止盈吃主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `window`: default=50, low=20, high=120 (int)
  - `squeeze`: default=0.02, low=0.005, high=0.05 (float)
  - `cvd`: default=0.1, low=0.02, high=0.4 (float)
- **适用状态**: `波动率挤压释放初期`
- **失效条件**: `带宽未压缩的无序毛刺`
- **注册插件**: `trading/agent/signals_custom/squeeze_cvd_breakout_v1.py`

#### 【FactorCard】`squeeze_cvd_breakout_v2`
- **公式/逻辑**: 用高低区间压缩度识别波动率挤压，突破须有cvd_norm同向激增+taker_delta确认才放行，过滤毛刺假突破，吃真突破主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `compress`: default=0.5, low=0.2, high=0.9 (float)
  - `cvd_thr`: default=0.05, low=0.0, high=0.5 (float)
- **适用状态**: `波动挤压后扩张初期（带宽压缩释放）`
- **失效条件**: `窄幅横盘无方向或假突破后无资金流确认`
- **注册插件**: `trading/agent/signals_custom/squeeze_cvd_breakout_v2.py`

#### 【FactorCard】`squeeze_cvd_breakout_v2_v1`
- **公式/逻辑**: 布林挤压低波后用CVD同向激增确认真突破，过滤无flow配合的毛刺假突破，放开止盈吃爆发主升
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `squeeze_n`: default=30, low=15, high=60 (int)
  - `thr`: default=0.15, low=0.05, high=0.4 (float)
- **适用状态**: `波动率压缩释放初期（Squeeze→扩张）`
- **失效条件**: `长期高波动无压缩或假突破无量`
- **注册插件**: `trading/agent/signals_custom/squeeze_cvd_breakout_v2_v1.py`

#### 【FactorCard】`squeeze_cvd_breakout_v3`
- **公式/逻辑**: 布林带宽压缩(标准差近N期最低)后放量突破上轨且cvd_norm同向激增+主动买盘确认=真突破，吃vol_expand PF=7.55高盈亏比主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
  - `z`: default=2.0, low=1.2, high=3.0 (float)
- **适用状态**: `波动挤压后扩张初期(vol_squeeze→vol_expand)`
- **失效条件**: `持续窄幅横盘无方向、CVD不配合`
- **注册插件**: `trading/agent/signals_custom/squeeze_cvd_breakout_v3.py`

#### 【FactorCard】`squeeze_cvd_expand_v1`
- **公式/逻辑**: 带宽压缩判定区间态，释放时放量突破+CVD同向=挤压爆发，放开止盈吃整段主升，符合bollinger_squeeze类非对称进攻
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=48, low=20, high=120 (int)
  - `squeeze_ratio`: default=0.03, low=0.01, high=0.08 (float)
- **适用状态**: `波动率挤压释放初期`
- **失效条件**: `宽幅无序震荡（band常宽不压缩）`
- **注册插件**: `trading/agent/signals_custom/squeeze_cvd_expand_v1.py`

#### 【FactorCard】`squeeze_cvd_expand_v2`
- **公式/逻辑**: 波动率压缩后首次扩张+CVD方向确认=真突破信号，避免假突破磨损
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `squeeze_len`: default=40, low=15, high=80 (int)
  - `cvd_confirm`: default=0.03, low=0.01, high=0.08 (float)
- **适用状态**: `波动率压缩→扩张过渡`
- **失效条件**: `持续高波动无压缩期`
- **注册插件**: `trading/agent/signals_custom/squeeze_cvd_expand_v2.py`

#### 【FactorCard】`squeeze_cvd_ignition_v1_v1`
- **公式/逻辑**: 用多窗极差比识别挤压，仅当CVD同向激增才点火，规避震荡假毛刺
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `short`: default=10, low=3, high=30 (int)
  - `long`: default=80, low=20, high=200 (int)
  - `squeeze`: default=0.3, low=0.1, high=0.6 (float)
  - `cvd_thr`: default=0.05, low=0.01, high=0.3 (float)
- **适用状态**: `波动率压缩（挤压）后的真实方向释放（区间收窄+突破+CVD确认）`
- **失效条件**: `压缩后无量假突破、band walk单边延展`
- **注册插件**: `trading/agent/signals_custom/squeeze_cvd_ignition_v1_v1.py`

#### 【FactorCard】`squeeze_cvd_release_v1`
- **公式/逻辑**: 波动率挤压后首次方向突破且CVD同向=真释放，捕捉压缩后爆发主升浪，杜绝假突破磨损
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `squeeze_ratio`: default=0.6, low=0.4, high=0.9 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `vol_squeeze压缩末端向vol_expand过渡`
- **失效条件**: `长期横盘无量、压缩后无方向释放时失效`
- **注册插件**: `trading/agent/signals_custom/squeeze_cvd_release_v1.py`

#### 【FactorCard】`squeeze_cvd_thrust_v1`
- **公式/逻辑**: 波动率挤压(gate)+CVD同向放量确认(filter)，只做真突破，窄止损截断假突破，放开止盈吃爆发主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `squeeze_win`: default=20, low=10, high=50 (int)
  - `base_win`: default=60, low=40, high=120 (int)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `波动率压缩末期(bollinger/ATR挤压)`
- **失效条件**: `压缩后无方向毛刺、cvd不确认的假突破`
- **注册插件**: `trading/agent/signals_custom/squeeze_cvd_thrust_v1.py`

#### 【FactorCard】`squeeze_cvd_thrust_v2`
- **公式/逻辑**: 窄幅压缩后放量突破+CVD同向发散=真突破，顺势吃整段
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=8, high=60 (int)
  - `big_n`: default=80, low=30, high=200 (int)
  - `sqz_thr`: default=0.5, low=0.2, high=0.9 (float)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `波动率压缩末期向扩张过渡`
- **失效条件**: `长期无方向横盘无放量`
- **注册插件**: `trading/agent/signals_custom/squeeze_cvd_thrust_v2.py`

#### 【FactorCard】`squeeze_delta_break_v1`
- **公式/逻辑**: 波动率压缩识别+放量突破+CVD确认=经典 squeeze break 结构，追求突破后主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `bw_threshold`: default=0.03, low=0.015, high=0.06 (float)
  - `cooldown`: default=10, low=5, high=20 (int)
- **适用状态**: `低波动压缩后放量突破`
- **失效条件**: `假突破（突破后无量延续或cvd反向）`
- **注册插件**: `trading/agent/signals_custom/squeeze_delta_break_v1.py`

#### 【FactorCard】`squeeze_delta_ignition_v1`
- **公式/逻辑**: 布林带宽度历史低位(挤压成型)+收盘价突破轨道+Delta同向确认+CVD同向=真突破点火，窄止损设于中轨/反向轨道，放开止盈吃主升浪，赔率天然高
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `bb_len`: default=20, low=15, high=40 (int)
  - `bb_mult`: default=2.0, low=1.5, high=2.5 (float)
  - `bw_max`: default=0.04, low=0.02, high=0.08 (float)
  - `delta_thr`: default=0.15, low=0.08, high=0.3 (float)
- **适用状态**: `极度波动率压缩后的方向性选择`
- **失效条件**: `带宽未压缩、突破无Delta确认、假突破即回收`
- **注册插件**: `trading/agent/signals_custom/squeeze_delta_ignition_v1.py`

#### 【FactorCard】`squeeze_delta_ignition_v2_v1`
- **公式/逻辑**: 布林挤压+CVD主动买盘同向激增=真突破确认，避开假突破扫损，放开止盈吃主升
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `cvd_thr`: default=0.05, low=0.01, high=0.5 (float)
  - `squeeze_max`: default=0.03, low=0.01, high=0.1 (float)
- **适用状态**: `波动压缩后放量突破初期`
- **失效条件**: `持续高波动无序毛刺（带宽始终高位）`
- **注册插件**: `trading/agent/signals_custom/squeeze_delta_ignition_v2_v1.py`

#### 【FactorCard】`squeeze_directional_expand_v1_v1`
- **公式/逻辑**: BB带宽压缩后首次放量突破+CVD+Taker同向确认=波动率扩张真突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `comp_lb`: default=20, low=10, high=30 (int)
  - `cvd_lb`: default=12, low=5, high=30 (int)
  - `cvd_thresh`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `波动率压缩后扩张`
- **失效条件**: `假突破（压缩后方向失败）`
- **注册插件**: `trading/agent/signals_custom/squeeze_directional_expand_v1_v1.py`

#### 【FactorCard】`squeeze_expansion_entry_v1`
- **公式/逻辑**: BB带宽收缩+ATR分位突破确认真突破，避免假突破磨损
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `bb_period`: default=20, low=10, high=40 (int)
  - `bb_mult`: default=2.0, low=1.5, high=3.0 (float)
  - `atr_period`: default=14, low=7, high=30 (int)
  - `squeeze_thr`: default=0.015, low=0.008, high=0.03 (float)
  - `bb_w_min`: default=0.02, low=0.01, high=0.05 (float)
  - `break_mult`: default=1.0, low=0.98, high=1.02 (float)
- **适用状态**: `波动率压缩→扩张切换初期`
- **失效条件**: `持续高波动或窄幅横盘无方向`
- **注册插件**: `trading/agent/signals_custom/squeeze_expansion_entry_v1.py`

#### 【FactorCard】`squeeze_flow_detonator_v1`
- **公式/逻辑**: 布林带宽低分位挤压+放量+taker_delta和CVD同向确认=真突破概率高，过滤假突破核心靠订单流一致性
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=20, low=10, high=60 (int)
  - `cm`: default=0.3, low=0.1, high=0.5 (float)
  - `sr`: default=0.15, low=0.05, high=0.35 (float)
  - `vt`: default=1.5, low=1.2, high=3.0 (float)
- **适用状态**: `波动率压缩→扩张初期`
- **失效条件**: `无压缩直接假突破`
- **注册插件**: `trading/agent/signals_custom/squeeze_flow_detonator_v1.py`

#### 【FactorCard】`squeeze_flow_gate_v1_v1`
- **公式/逻辑**: 布林压缩识别蓄势+cvd方向门过滤假突破，只吃波动率释放+资金流共振的真突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `squeeze_lb`: default=20, low=8, high=50 (int)
  - `squeeze_thr`: default=0.6, low=0.3, high=1.0 (float)
- **适用状态**: `波动率压缩后释放`
- **失效条件**: `未压缩状态的无序波动`
- **注册插件**: `trading/agent/signals_custom/squeeze_flow_gate_v1_v1.py`

#### 【FactorCard】`squeeze_ignition_flow_v1`
- **公式/逻辑**: 波动率挤压(vol_squeeze状态)后突破+CVD同向确认=真突破，过滤假突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
  - `sq_ratio`: default=0.6, low=0.4, high=0.9 (float)
  - `thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `波动压缩末期/爆发前夜`
- **失效条件**: `压缩后不爆发转长期横盘`
- **注册插件**: `trading/agent/signals_custom/squeeze_ignition_flow_v1.py`

#### 【FactorCard】`squeeze_mom_break_v1`
- **公式/逻辑**: 挤压后放量突破顺动量,配合窄止损抓爆发主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `squeeze_ratio`: default=0.5, low=0.3, high=0.7 (float)
  - `vol_ratio`: default=2.0, low=1.3, high=4.0 (float)
- **适用状态**: `波动率压缩末期的方向选择(vol_squeeze→vol_expand)`
- **失效条件**: `假突破(放量突破后迅速回抽横盘)`
- **注册插件**: `trading/agent/signals_custom/squeeze_mom_break_v1.py`

#### 【FactorCard】`squeeze_momentum_breakout_v1`
- **公式/逻辑**: 波动挤压→放量突破+CVD同向=真突破确认；窄止损在挤压区间外，趋势延续吃大波段实现高PR
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
  - `bw_thresh`: default=0.03, low=0.01, high=0.08 (float)
  - `vol_ratio`: default=1.8, low=1.0, high=3.0 (float)
  - `cvd_min`: default=0.2, low=0.05, high=0.5 (float)
- **适用状态**: `低波动压缩后方向选择`
- **失效条件**: `压缩期持续假突破(bw反复假收窄)`
- **注册插件**: `trading/agent/signals_custom/squeeze_momentum_breakout_v1.py`

#### 【FactorCard】`squeeze_momentum_breakout_v2`
- **公式/逻辑**: BB收窄入KC=经典squeeze信号，压缩后爆发概率高；要求方向确认+放量验证过滤假突破。纯K线量能5参，无需flow数据。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `bb_period`: default=20, low=10, high=40 (int)
  - `bb_std`: default=2.0, low=1.5, high=3.0 (float)
  - `kc_period`: default=20, low=10, high=40 (int)
  - `kc_mult`: default=1.5, low=1.0, high=2.5 (float)
  - `vol_mult`: default=1.2, low=1.0, high=2.0 (float)
  - `confirm`: default=3, low=1, high=8 (int)
- **适用状态**: `波动压缩收敛态（布林带收入凯特纳通道内）`
- **失效条件**: `高波动无压缩态或趋势已充分展开`
- **注册插件**: `trading/agent/signals_custom/squeeze_momentum_breakout_v2.py`

#### 【FactorCard】`squeeze_momentum_pulse_v1_v1`
- **公式/逻辑**: 波动率压缩后放量突破+CVd同向确认=真突破概率高；双重条件过滤假突破，吃趋势启动段的高盈亏比主升/主跌浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `squeeze_lb`: default=30, low=12, high=60 (int)
  - `expansion_thr`: default=0.3, low=0.1, high=0.8 (float)
- **适用状态**: `波动率压缩后扩张初期`
- **失效条件**: `假突破后快速缩回压缩区间`
- **注册插件**: `trading/agent/signals_custom/squeeze_momentum_pulse_v1_v1.py`

#### 【FactorCard】`squeeze_release_brk_v1`
- **公式/逻辑**: 布林带宽突破叠加N根高低点破位双确认，专吃压缩后主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `squeeze_n`: default=20, low=10, high=60 (int)
  - `exp_n`: default=10, low=3, high=40 (int)
  - `mult`: default=2.0, low=1.0, high=3.5 (float)
- **适用状态**: `波动率压缩后扩张释放`
- **失效条件**: `带宽未压缩的无序毛刺`
- **注册插件**: `trading/agent/signals_custom/squeeze_release_brk_v1.py`

#### 【FactorCard】`squeeze_release_momentum_v1`
- **公式/逻辑**: 压缩期窄幅波动+放量突破=波动率扩张初期动量，窄止损于压缩区间外，赔率来自压缩释放后的趋势延续
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=40, low=20, high=80 (int)
  - `squeeze_n`: default=12, low=5, high=25 (int)
- **适用状态**: `低波动压缩后放量突破`
- **失效条件**: `持续高波动环境（无压缩期）`
- **注册插件**: `trading/agent/signals_custom/squeeze_release_momentum_v1.py`

#### 【FactorCard】`squeeze_release_vol_v1`
- **公式/逻辑**: 压缩态放量突破=波动率扩张主升浪启动；窄止损=突破位回测即可止损，目标=趋势延续全段，天然高PR
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `squeeze_lookback`: default=30, low=15, high=60 (int)
  - `vol_breakout`: default=10, low=5, high=20 (int)
  - `squeeze_threshold`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `波动率压缩→扩张切换期（布林带收窄后放量突破）`
- **失效条件**: `无压缩状态的假突破`
- **注册插件**: `trading/agent/signals_custom/squeeze_release_vol_v1.py`

#### 【FactorCard】`squeeze_taker_thrust_v1`
- **公式/逻辑**: 波动率挤压末端放量+Taker同向激增=真突破确认，顺势吃主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `squeeze`: default=10, low=5, high=30 (int)
  - `expand`: default=50, low=20, high=100 (int)
  - `thr`: default=0.6, low=0.3, high=0.9 (float)
- **适用状态**: `波动率压缩→扩张过渡(vol_expand PF=5.9)`
- **失效条件**: `假突破后波动率未如期放大`
- **注册插件**: `trading/agent/signals_custom/squeeze_taker_thrust_v1.py`

#### 【FactorCard】`squeeze_thrust_cvd_confirm_v1`
- **公式/逻辑**: 波动率挤压后仅当CVD与主动买卖流同向激增才确认真突破,过滤假突破挤出血净赔率
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `window`: default=40, low=20, high=60 (int)
  - `thrust`: default=0.7, low=0.3, high=2.0 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `波动率挤压末期→扩张突破(bollinger/ATR压缩后真突破)`
- **失效条件**: `假突破:放量插针后CVD未同向、价格迅速收回区间`
- **注册插件**: `trading/agent/signals_custom/squeeze_thrust_cvd_confirm_v1.py`

#### 【FactorCard】`sweep_absorb_cvd_v1`
- **公式/逻辑**: 刺穿近期高低点猎杀止损后快速收回+主动流反转确认，抓清扫后均值回归，止损极窄盈亏比高
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=120 (int)
- **适用状态**: `区间震荡市的流动性扫荡后反转`
- **失效条件**: `强趋势中扫荡演变为趋势延续、cvd持续单向`
- **注册插件**: `trading/agent/signals_custom/sweep_absorb_cvd_v1.py`

#### 【FactorCard】`sweep_absorption_reversal_v1`
- **公式/逻辑**: 价格扫荡近期极值后长影线吸收拒绝+CVD反向确认=流动性猎杀后反转，窄初始止损配合2.5+盈亏比
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `wick_ratio`: default=1.5, low=1.0, high=3.0 (float)
  - `atr_window`: default=14, low=7, high=28 (int)
- **适用状态**: `区间震荡/均值回归`
- **失效条件**: `单边趋势突破市`
- **注册插件**: `trading/agent/signals_custom/sweep_absorption_reversal_v1.py`

#### 【FactorCard】`sweep_cvd_div_v1`
- **公式/逻辑**: 价格扫新低/新高触发止损猎杀，但CVD未同步创新低/高=假突破背离，taker同向确认反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
- **适用状态**: `区间震荡扫流动性后反转`
- **失效条件**: `强趋势无回调单边市，扫荡演变为趋势延续`
- **注册插件**: `trading/agent/signals_custom/sweep_cvd_div_v1.py`

#### 【FactorCard】`sweep_cvd_divergence_fade_v1`
- **公式/逻辑**: 价格扫穿前期流动性边界但CVD不确认(背离)即判定止损猎杀陷阱，反向回收吃均值回归，窄止损控回撤
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=120 (int)
  - `cvd_thr`: default=0.02, low=0.005, high=0.06 (float)
- **适用状态**: `区间震荡/vol_squeeze扫荡回收段`
- **失效条件**: `真突破放量延续(价格收回失败、连续收于区间外)`
- **注册插件**: `trading/agent/signals_custom/sweep_cvd_divergence_fade_v1.py`

#### 【FactorCard】`sweep_cvd_divergence_reclaim_v1`
- **公式/逻辑**: 价格扫新低但cvd不新低=CVD底背离回收,确认反转方向反手
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
- **适用状态**: `区间震荡扫荡后反转`
- **失效条件**: `强趋势突破市,扫荡后不回`
- **注册插件**: `trading/agent/signals_custom/sweep_cvd_divergence_reclaim_v1.py`

#### 【FactorCard】`sweep_cvd_divergence_v1`
- **公式/逻辑**: 价格扫荡前低但CVD未新低=空头力量枯竭背离，反转吃反弹；纯价格+CVD多根结构非单根影线
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=10, high=80 (int)
- **适用状态**: `区间震荡扫荡(liquidity sweep)`
- **失效条件**: `真突破放量延续、扫荡后价格不回区间`
- **注册插件**: `trading/agent/signals_custom/sweep_cvd_divergence_v1.py`

#### 【FactorCard】`sweep_cvd_divergence_v1_v1`
- **公式/逻辑**: 价格扫新高低但CVD背离=止损猎杀假突破，反向均值回归
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `区间扫荡反转(流动性猎杀后)`
- **失效条件**: `强趋势突破持续单向`
- **注册插件**: `trading/agent/signals_custom/sweep_cvd_divergence_v1_v1.py`

#### 【FactorCard】`sweep_cvd_divergence_v2`
- **公式/逻辑**: 价格刺穿近期高低点扫流动性止损，但CVD未同步创新低(背离)并回收，确认猎杀后反向吃均值回归爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `流动性扫荡后的反转区间(止损猎杀区)`
- **失效条件**: `强趋势突破市(扫荡演变为趋势延续)`
- **注册插件**: `trading/agent/signals_custom/sweep_cvd_divergence_v2.py`

#### 【FactorCard】`sweep_cvd_divergence_v3`
- **公式/逻辑**: 价格扫新低但CVD未新低=背离衰竭，均值回归做多
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=110, low=40, high=200 (int)
- **适用状态**: `vol_squeeze 区间震荡`
- **失效条件**: `强趋势突破延续`
- **注册插件**: `trading/agent/signals_custom/sweep_cvd_divergence_v3.py`

#### 【FactorCard】`sweep_cvd_divergence_v4`
- **公式/逻辑**: 价格扫荡前低但 CVD 未创新低=主动卖压耗尽背离，反转均值回归，控震荡失血
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=50, low=20, high=150 (int)
- **适用状态**: `区间震荡扫荡（Range Regime）`
- **失效条件**: `强趋势突破市，扫荡后价格不回归`
- **注册插件**: `trading/agent/signals_custom/sweep_cvd_divergence_v4.py`

#### 【FactorCard】`sweep_cvd_divergence_v5`
- **公式/逻辑**: 价格刺穿近期极值(扫流动性)但CVD未确认(背离)，回撤收线即反向吃猎杀回归，窄止损截损
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=50, low=20, high=120 (int)
- **适用状态**: `区间震荡扫止损后反转`
- **失效条件**: `强趋势市扫荡后不回撤直接延续`
- **注册插件**: `trading/agent/signals_custom/sweep_cvd_divergence_v5.py`

#### 【FactorCard】`sweep_cvd_reclaim_v1_v1`
- **公式/逻辑**: Spring/Upthrust假突破结构+CVD主动流反向=止损猎杀完成，精准捕捉区间边界反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `vol_mult`: default=1.3, low=1.1, high=2.5 (float)
  - `cvd_lb`: default=8, low=4, high=24 (int)
- **适用状态**: `区间边界流动性扫荡收回+CVD反向确认`
- **失效条件**: `真突破放量收于区间外、CVD同向加速`
- **注册插件**: `trading/agent/signals_custom/sweep_cvd_reclaim_v1_v1.py`

#### 【FactorCard】`sweep_cvd_reclaim_v2`
- **公式/逻辑**: 刺穿前区间边界但收盘收回+cvd反向拐头=止损猎杀完成，反向吃回归
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=120 (int)
  - `vol_mult`: default=1.3, low=1.0, high=3.0 (float)
- **适用状态**: `区间震荡边缘流动性扫荡(Spring/Upthrust)`
- **失效条件**: `真突破放量延续(收盘未收回区间内)`
- **注册插件**: `trading/agent/signals_custom/sweep_cvd_reclaim_v2.py`

#### 【FactorCard】`sweep_cvd_reclaim_v3`
- **公式/逻辑**: 插针扫穿区间极值后收回且CVD确认方向=假突破猎杀反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=120 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `区间震荡边缘流动性扫荡`
- **失效条件**: `真突破放量延续(收回失败)`
- **注册插件**: `trading/agent/signals_custom/sweep_cvd_reclaim_v3.py`

#### 【FactorCard】`sweep_cvd_reclaim_v4`
- **公式/逻辑**: 扫荡止损流动性后+CVD买压同向确认回收=假突破反转扳机,吃区间反转高赔率
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `vol_mult`: default=1.8, low=1.0, high=3.0 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `区间震荡边缘流动性扫荡(假突破猎杀)`
- **失效条件**: `真突破放量延续(收回失败,连续收于区间外)`
- **注册插件**: `trading/agent/signals_custom/sweep_cvd_reclaim_v4.py`

#### 【FactorCard】`sweep_cvd_reclaim_v5`
- **公式/逻辑**: 插针扫止损后收回区间且CVD转正=空方耗尽，反向吃反弹；震荡市低回撤，与vol_squeeze sink隔离
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=10, high=120 (int)
  - `vol_mult`: default=1.5, low=1.0, high=4.0 (float)
- **适用状态**: `区间边缘流动性扫荡后回收`
- **失效条件**: `扫荡后不收回、真突破延续`
- **注册插件**: `trading/agent/signals_custom/sweep_cvd_reclaim_v5.py`

#### 【FactorCard】`sweep_cvd_reclaim_v6`
- **公式/逻辑**: 扫流动性后CVD确认回补方向，吃猎杀回摆
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=20, high=100 (int)
  - `cvd_thr`: default=0.04, low=0.02, high=0.06 (float)
- **适用状态**: `区间震荡扫止损后回补(流动性猎杀)`
- **失效条件**: `单边突破不回踩市`
- **注册插件**: `trading/agent/signals_custom/sweep_cvd_reclaim_v6.py`

#### 【FactorCard】`sweep_cvd_reclaim_v7`
- **公式/逻辑**: 扫流动性创极值后CVD同向回收=机构重新定价，极窄止损截断假突破反向吃赔率
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `震荡蓄势后的流动性扫荡反转`
- **失效条件**: `单边强趋势无回踩`
- **注册插件**: `trading/agent/signals_custom/sweep_cvd_reclaim_v7.py`

#### 【FactorCard】`sweep_cvd_reclaim_v8`
- **公式/逻辑**: 价格刺穿近期极值扫止损后迅速回收，CVD确认回收方向才反向入场，捕捉机构重新定价
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=10, high=120 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `区间震荡边缘的流动性猎杀后复位`
- **失效条件**: `扫荡后被有效突破不回踩`
- **注册插件**: `trading/agent/signals_custom/sweep_cvd_reclaim_v8.py`

#### 【FactorCard】`sweep_cvd_reversal_v1_v1`
- **公式/逻辑**: 流动性扫荡制造插针+CVD背离确认主动卖压耗竭=干净反转信号
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=8, high=40 (int)
  - `wick_ratio`: default=2.0, low=1.3, high=3.5 (float)
  - `vol_mult`: default=1.8, low=1.2, high=3.0 (float)
- **适用状态**: `区间震荡与趋势回撤均适用`
- **失效条件**: `强单边趋势中扫荡后无反转`
- **注册插件**: `trading/agent/signals_custom/sweep_cvd_reversal_v1_v1.py`

#### 【FactorCard】`sweep_cvd_squeeze_detonator_v1`
- **公式/逻辑**: 识别扫荡区间末端低波+极度恐慌清算耗竭后反向入场放量离突爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `w`: default=28, low=10, high=80 (int)
  - `br`: default=0.25, low=0.1, high=0.5 (float)
  - `cvd_thr`: default=0.05, low=0.01, high=0.3 (float)
- **适用状态**: `波动率极度收缩+清算耗尽后震荡离厂爆发`
- **失效条件**: `未完全收缩趋势直接放量突破`
- **注册插件**: `trading/agent/signals_custom/sweep_cvd_squeeze_detonator_v1.py`

#### 【FactorCard】`sweep_fade_cvd_v1`
- **公式/逻辑**: 价格刺穿近期极值后回撤(扫止损)+CVD背离确认，反向吃均值回归
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=50, low=20, high=200 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `区间震荡市的流动性扫荡假突破`
- **失效条件**: `强单边趋势中扫荡后不回踩直接延续`
- **注册插件**: `trading/agent/signals_custom/sweep_fade_cvd_v1.py`

#### 【FactorCard】`sweep_pinbar_reject_v1`
- **公式/逻辑**: 刺穿区间后长影线拒绝=流动性扫荡猎杀，反向吃回归
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=24, low=10, high=80 (int)
  - `wick_ratio`: default=2.2, low=1.2, high=4.0 (float)
- **适用状态**: `区间震荡扫单末期`
- **失效条件**: `强趋势无回缩`
- **注册插件**: `trading/agent/signals_custom/sweep_pinbar_reject_v1.py`

#### 【FactorCard】`sweep_reclaim_delta_v1`
- **公式/逻辑**: 扫荡止损猎杀+主动买盘回归双确认，窄止损抓插针反弹的非对称结构
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `delta_thr`: default=0.15, low=0.05, high=0.4 (float)
- **适用状态**: `区间震荡边缘流动性扫荡后回收`
- **失效条件**: `真突破放量延续、价格不回区间`
- **注册插件**: `trading/agent/signals_custom/sweep_reclaim_delta_v1.py`

#### 【FactorCard】`sweep_reclaim_reversal_v1`
- **公式/逻辑**: 多根条件价格结构(D-012示例类)：区间边界止损猎杀+当根收回+量能放大确认；纯OHLCV五参、增量滑窗O(n)因果实现，与CVD/费率族结构性不相关。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=48, low=24, high=120 (int)
  - `vol_mult`: default=1.5, low=1.0, high=3.0 (float)
  - `max_hold`: default=24, low=8, high=72 (int)
- **适用状态**: `区间边缘流动性扫荡：插针刺穿W期高低点且当根收回（spring/upthrust）`
- **失效条件**: `真突破放量延续（收回失败、连续收于区间外）即结构证伪；极窄波动市信号自然稀疏`
- **注册插件**: `trading/agent/signals_custom/sweep_reclaim_reversal_v1.py`

#### 【FactorCard】`sweep_reclaim_revert_v1`
- **公式/逻辑**: 刺穿前期低点猎止损后长下影收复=空头力竭，反向做多抓反弹爆发，窄损宽盈非对称
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `区间震荡/扫荡末期`
- **失效条件**: `强趋势单边不回`
- **注册插件**: `trading/agent/signals_custom/sweep_reclaim_revert_v1.py`

#### 【FactorCard】`sweep_reclaim_taker_v1`
- **公式/逻辑**: 价格刺穿近期极值扫流动性后回缩，须回缩根主动流+CVD同向确认才反向入场，压假扫荡
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=30, low=10, high=100 (int)
  - `sweep_thr`: default=0.1, low=0.0, high=0.5 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `流动性扫荡后回缩反转`
- **失效条件**: `强单边突破不再回踩直接延续`
- **注册插件**: `trading/agent/signals_custom/sweep_reclaim_taker_v1.py`

#### 【FactorCard】`sweep_reversal_v1`
- **公式/逻辑**: 价格刺穿近期高低点扫流动性后收盘回区间内，捕捉猎杀反转，极窄止损截断亏损
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
- **适用状态**: `区间震荡/扫荡止损猎杀反转`
- **失效条件**: `强趋势单边市(ADX>30)扫荡后不回归`
- **注册插件**: `trading/agent/signals_custom/sweep_reversal_v1.py`

#### 【FactorCard】`sweep_reversal_wick_v1`
- **公式/逻辑**: 刺穿前swing极值后长影线拒绝并收回=流动性猎杀反转，窄损高赔率
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `swing`: default=30, low=10, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `区间震荡扫流动性后`
- **失效条件**: `强趋势扫荡后延续突破`
- **注册插件**: `trading/agent/signals_custom/sweep_reversal_wick_v1.py`

#### 【FactorCard】`sweep_reversal_wick_v2`
- **公式/逻辑**: 刺穿近期高低点猎杀止损后长影线回收=流动性扫荡反转，窄止损截断、放利润吃回归
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `趋势回撤/区间边界流动性扫荡`
- **失效条件**: `单边强趋势中扫荡不回（演变为突破延续）`
- **注册插件**: `trading/agent/signals_custom/sweep_reversal_wick_v2.py`

#### 【FactorCard】`sweep_taker_revert_v1`
- **公式/逻辑**: 扫荡止损流动性后主动买盘回流确认假突破,吃反转赔率
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `taker_frac`: default=0.05, low=0.01, high=0.2 (float)
  - `sweep_eps`: default=0.003, low=0.001, high=0.01 (float)
- **适用状态**: `流动性扫荡后的反转窗口(区间/震荡)`
- **失效条件**: `强趋势顺势扫荡不回头(扫荡后继续单边)`
- **注册插件**: `trading/agent/signals_custom/sweep_taker_revert_v1.py`

#### 【FactorCard】`sweep_volatility_reclaim_v1_v1`
- **公式/逻辑**: 扫描前窗口插针刺破但立即收回造成的清算耗竭，做反向回归获取波段利润。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `w`: default=20, low=10, high=50 (int)
  - `ret`: default=0.5, low=0.25, high=0.75 (float)
- **适用状态**: `震荡区间扫荡后清理止损反向`
- **失效条件**: `真突 breakout 未收回，连续收于区间外`
- **注册插件**: `trading/agent/signals_custom/sweep_volatility_reclaim_v1_v1.py`

#### 【FactorCard】`sweep_wick_revert_v1`
- **公式/逻辑**: 价格刺穿近期极值扫流动性后长影线拒绝，且主动买卖流同向确认，吃猎杀后的干净反转，窄损宽盈
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `taker_thr`: default=0.15, low=0.05, high=0.5 (float)
- **适用状态**: `流动性扫荡（止损猎杀）后的反向爆发初期`
- **失效条件**: `强趋势无回撤连续推进、扫荡后不回归`
- **注册插件**: `trading/agent/signals_custom/sweep_wick_revert_v1.py`

#### 【FactorCard】`swing_absorption_reversal_v1`
- **公式/逻辑**: swing附近长影线=多空主力交锋，伴随放量+价格快速收回=机构吸收确认，是liquidity_grab概念的七参flow增强版
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `wick_ratio`: default=1.5, low=1.0, high=4.0 (float)
  - `vol_mult`: default=1.5, low=1.0, high=3.0 (float)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `趋势回调中的关键位支撑/阻力`
- **失效条件**: `无影线结构的直线下跌`
- **注册插件**: `trading/agent/signals_custom/swing_absorption_reversal_v1.py`

#### 【FactorCard】`taker_absorp_wick_v1`
- **公式/逻辑**: 长下/上影线=多/空拒绝，主动买卖流同向吸收确认拒绝有效
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `波动扩张初期插针`
- **失效条件**: `窄幅横盘无方向`
- **注册插件**: `trading/agent/signals_custom/taker_absorp_wick_v1.py`

#### 【FactorCard】`taker_absorption_breakout_v1`
- **公式/逻辑**: 关键位放量突破且taker_delta同向激增=真突破确认，窄止损吃主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `volume_mult`: default=1.5, low=1.2, high=3.0 (float)
  - `delta_threshold`: default=0.6, low=0.4, high=0.8 (float)
- **适用状态**: `区间震荡后放量突破+主动买卖流确认`
- **失效条件**: `缩量突破或CVD反向`
- **注册插件**: `trading/agent/signals_custom/taker_absorption_breakout_v1.py`

#### 【FactorCard】`taker_absorption_edge_v1`
- **公式/逻辑**: 放量长影线实体小+主动买卖单极度不平衡但价格未跟随=大单被吸收/冰山单防守，反向入场吃流动性猎杀后的反弹，止损极窄(影线外)目标开阔
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `vol_mult`: default=2.0, low=1.5, high=4.0 (float)
  - `delta_thr`: default=0.2, low=0.1, high=0.5 (float)
- **适用状态**: `关键支撑/阻力位·量价背离吸筹`
- **失效条件**: `单边趋势中无明显吸筹、成交量温和`
- **注册插件**: `trading/agent/signals_custom/taker_absorption_edge_v1.py`

#### 【FactorCard】`taker_absorption_fade_v1_v1`
- **公式/逻辑**: 大主动买卖量被微小实体吸收=被动方承接/派发完成，反向捕捉伪突破回马枪，配合cvd_norm可过滤趋势态
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `vol_mult`: default=1.5, low=1.0, high=3.0 (float)
  - `delta_thresh`: default=2.0, low=1.2, high=4.0 (float)
- **适用状态**: `区间震荡边缘/流动性扫荡后`
- **失效条件**: `单边强趋势放量延续`
- **注册插件**: `trading/agent/signals_custom/taker_absorption_fade_v1_v1.py`

#### 【FactorCard】`taker_absorption_flip_v1`
- **公式/逻辑**: 大成交量小实体=大单吸收，taker_delta转向+cvd确认捕捉反转起点
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=60 (int)
  - `vol_ratio`: default=1.5, low=1.0, high=3.0 (float)
  - `cvd_thr`: default=0.02, low=0.01, high=0.05 (float)
- **适用状态**: `趋势回撤吸收期`
- **失效条件**: `趋势衰竭反转、吸收区被放量击穿`
- **注册插件**: `trading/agent/signals_custom/taker_absorption_flip_v1.py`

#### 【FactorCard】`taker_absorption_flip_v1_v1`
- **公式/逻辑**: taker异向巨幅反转后与CVD背离为反转信号
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=50, low=30, high=100 (int)
  - `abs_thr`: default=300, low=100, high=1000 (int)
- **适用状态**: `vol_squeeze`
- **失效条件**: `持续单向CVD无法吸收`
- **注册插件**: `trading/agent/signals_custom/taker_absorption_flip_v1_v1.py`

#### 【FactorCard】`taker_absorption_reclaim_v1_v1`
- **公式/逻辑**: 区间边界长影线+主动流反向吸收=止损猎杀完成，顺应机构回收流动性方向进场
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `vol_mult`: default=1.5, low=1.2, high=3.0 (float)
  - `wick_ratio`: default=2.0, low=1.5, high=4.0 (float)
  - `td_lb`: default=12, low=6, high=36 (int)
  - `td_thr`: default=0.3, low=0.1, high=1.0 (float)
- **适用状态**: `关键支阻位的流动性扫荡后主动买卖单吸收反转`
- **失效条件**: `无明显区间结构、主动流单向持续无吸收`
- **注册插件**: `trading/agent/signals_custom/taker_absorption_reclaim_v1_v1.py`

#### 【FactorCard】`taker_absorption_rejection_v2_v1`
- **公式/逻辑**: 长下影+主动买盘delta为正=清算耗竭后absorption反弹，趋势同向共振进场
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `delta_thr`: default=0.1, low=0.02, high=0.5 (float)
- **适用状态**: `恐慌插针/杠杆清算后的流动性低点`
- **失效条件**: `真突破放量持续单边（影线被吞噬不收回）`
- **注册插件**: `trading/agent/signals_custom/taker_absorption_rejection_v2_v1.py`

#### 【FactorCard】`taker_absorption_rejection_v3_v1`
- **公式/逻辑**: 长下影=价格拒绝下跌，taker_delta转正=真实主动买盘吸收抛压，共振才进
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `delta_thr`: default=0.5, low=0.0, high=2.0 (float)
- **适用状态**: `恐慌插针/关键支撑的订单流拒绝（影线+主动买流共振）`
- **失效条件**: `影线无主动买盘配合（被动反弹）或趋势加速段`
- **注册插件**: `trading/agent/signals_custom/taker_absorption_rejection_v3_v1.py`

#### 【FactorCard】`taker_absorption_reversal_v1`
- **公式/逻辑**: 价格新低但主动买量净流入=下方absorption拒跌，捕捉均值反弹
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=120 (int)
- **适用状态**: `恐慌下跌末端/清算插针`
- **失效条件**: `单边下行无主动买盘`
- **注册插件**: `trading/agent/signals_custom/taker_absorption_reversal_v1.py`

#### 【FactorCard】`taker_absorption_reversal_v10`
- **公式/逻辑**: taker_delta极端放大但价格未动=大单吸收完成，反转启动前的静默期
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=50 (int)
  - `absorp_ratio`: default=2.5, low=1.5, high=5.0 (float)
- **适用状态**: `震荡市/回调末期`
- **失效条件**: `强趋势延续市`
- **注册插件**: `trading/agent/signals_custom/taker_absorption_reversal_v10.py`

#### 【FactorCard】`taker_absorption_reversal_v1_v1`
- **公式/逻辑**: 价跌但主动买占比激增=大单吸收恐慌盘，delta背离逆向反转，止损极窄于影线
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `net_frac`: default=0.15, low=0.05, high=0.5 (float)
- **适用状态**: `急跌/急涨后筹码吸收区`
- **失效条件**: `主动抛压与价格同向持续（趋势未衰竭）`
- **注册插件**: `trading/agent/signals_custom/taker_absorption_reversal_v1_v1.py`

#### 【FactorCard】`taker_absorption_reversal_v2`
- **公式/逻辑**: 主动卖单巨大但价格上收(多头吸收)/主动买单巨大但价格下收(空头吸收)，放量确认流动性扫荡完成，极窄止损博取反转主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `abs_thresh`: default=0.3, low=0.15, high=0.5 (float)
  - `vol_mult`: default=1.5, low=1.1, high=3.0 (float)
- **适用状态**: `关键位流动性扫荡后吸收反转`
- **失效条件**: `单边无回踩强趋势/缩量横盘`
- **注册插件**: `trading/agent/signals_custom/taker_absorption_reversal_v2.py`

#### 【FactorCard】`taker_absorption_reversal_v3`
- **公式/逻辑**: 价格创新高但主动买单被大量吸收(taker_delta反向巨大)且CVD掉头向下=多头耗尽陷阱，反向捕捉急跌/急涨修正
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `td_thresh`: default=1.5, low=0.5, high=4.0 (float)
  - `cv_thresh`: default=0.3, low=0.1, high=0.6 (float)
- **适用状态**: `趋势末端/关键位扫荡`
- **失效条件**: `单边强趋势无回踩`
- **注册插件**: `trading/agent/signals_custom/taker_absorption_reversal_v3.py`

#### 【FactorCard】`taker_absorption_reversal_v4`
- **公式/逻辑**: 长下影=多头拒绝下跌，主动买量差转正确认吸收完成，顺趋势方向抄恐慌底
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `delta_th`: default=0.2, low=0.05, high=0.5 (float)
- **适用状态**: `恐慌插针后的杠杆清算耗竭`
- **失效条件**: `趋势主跌段接飞刀、缩量阴针`
- **注册插件**: `trading/agent/signals_custom/taker_absorption_reversal_v4.py`

#### 【FactorCard】`taker_absorption_reversal_v5`
- **公式/逻辑**: 大额主动买卖被吸收(cvd反向)=机构对手盘埋伏,价格反转概率高
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=60 (int)
  - `absorb_thr`: default=1.8, low=1.2, high=3.0 (float)
- **适用状态**: `恐慌超卖/逼空顶部`
- **失效条件**: `无方向窄幅盘`
- **注册插件**: `trading/agent/signals_custom/taker_absorption_reversal_v5.py`

#### 【FactorCard】`taker_absorption_reversal_v6`
- **公式/逻辑**: 价格创近期新低但主动买量(taker_delta)骤然转正且cvd_norm自超卖回升=抛压被吸收，极窄止损吃恐慌反弹非对称赔率
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=120 (int)
  - `delta_thr`: default=0.3, low=0.05, high=0.8 (float)
  - `cvd_thr`: default=0.05, low=0.0, high=0.4 (float)
- **适用状态**: `急跌末段主动卖盘耗竭、恐慌插针反弹`
- **失效条件**: `持续单边下跌且买盘未回流（cvd不转正）`
- **注册插件**: `trading/agent/signals_custom/taker_absorption_reversal_v6.py`

#### 【FactorCard】`taker_absorption_reversal_v7`
- **公式/逻辑**: 新低下探却现净主动买流=杠杆清算耗竭/吸筹,抓恐慌反弹而非接刀
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=10, high=120 (int)
  - `delta_k`: default=0.25, low=0.05, high=0.6 (float)
- **适用状态**: `恐慌插针/波动挤压末端(vol_squeeze,PF=5.14)`
- **失效条件**: `趋势单边流畅下跌途中(接刀)`
- **注册插件**: `trading/agent/signals_custom/taker_absorption_reversal_v7.py`

#### 【FactorCard】`taker_absorption_reversal_v8`
- **公式/逻辑**: 放量但实体极小=大单吸收，Taker翻向确认后反向，窄损放盈
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=80 (int)
  - `vol_ratio`: default=2.0, low=1.3, high=4.0 (float)
- **适用状态**: `趋势回撤大单吸收`
- **失效条件**: `吸收失败演变为趋势反转破位`
- **注册插件**: `trading/agent/signals_custom/taker_absorption_reversal_v8.py`

#### 【FactorCard】`taker_absorption_reversal_v9`
- **公式/逻辑**: 放量但振幅收窄=大单吸收抛压，主动买卖流反向即反转起点，窄损宽盈
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=80 (int)
  - `vol_ratio`: default=2.0, low=1.2, high=4.0 (float)
- **适用状态**: `区间震荡/回撤末端大单吸收`
- **失效条件**: `趋势延续市吸收区被击穿`
- **注册插件**: `trading/agent/signals_custom/taker_absorption_reversal_v9.py`

#### 【FactorCard】`taker_absorption_sweep_v1_v1`
- **公式/逻辑**: 大主动买卖量差但CVD净流入温和+实体小=大单被吸收/冰山单防守，价格未大幅移动但流向明确，下一根往往启动方向性波段
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `td_thresh`: default=1.5, low=0.8, high=3.0 (float)
  - `cv_thresh`: default=0.25, low=0.1, high=0.5 (float)
- **适用状态**: `关键位流动性扫荡/吸筹完成`
- **失效条件**: `无量窄幅震荡、单边趋势无回踩`
- **注册插件**: `trading/agent/signals_custom/taker_absorption_sweep_v1_v1.py`

#### 【FactorCard】`taker_absorption_sweep_v1_v2`
- **公式/逻辑**: 长影线+主动买卖量极大反向吸收=止损猎杀完成,主动流确认真吸筹而非被动挂单,进场捕捉扫荡后反弹主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=5, low=3, high=15 (int)
  - `vol_lb`: default=20, low=10, high=50 (int)
  - `wick_mult`: default=2.0, low=1.5, high=4.0 (float)
  - `td_thr`: default=0.3, low=0.1, high=0.8 (float)
- **适用状态**: `关键支撑/阻力附近的流动性扫荡`
- **失效条件**: `无明显结构位或单边趋势中无回踩`
- **注册插件**: `trading/agent/signals_custom/taker_absorption_sweep_v1_v2.py`

#### 【FactorCard】`taker_absorption_v1_v1`
- **公式/逻辑**: 主动买卖量尖峰+价格吸收确认，捕捉大单吸收后的方向性突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `absorp_ratio`: default=2.5, low=1.5, high=4.0 (float)
- **适用状态**: `趋势中回调吸收`
- **失效条件**: `CVD持续同向发散无吸收`
- **注册插件**: `trading/agent/signals_custom/taker_absorption_v1_v1.py`

#### 【FactorCard】`taker_break_confirm_v1`
- **公式/逻辑**: 突破+主动买盘净额+资金流同向确认,过滤假突破吃主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `taker_frac`: default=0.05, low=0.01, high=0.2 (float)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `波动率扩张初期的真突破`
- **失效条件**: `无量假突破(cvd/taker不配合方向)`
- **注册插件**: `trading/agent/signals_custom/taker_break_confirm_v1.py`

#### 【FactorCard】`taker_break_confirm_v2`
- **公式/逻辑**: 收盘价突破N根区间且主动买卖量同向=真突破确认，顺势吃主升浪，仅双条件放宽防零交易
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
- **适用状态**: `波动率扩张突破初期`
- **失效条件**: `区间无序毛刺无方向主动流`
- **注册插件**: `trading/agent/signals_custom/taker_break_confirm_v2.py`

#### 【FactorCard】`taker_breakout_confirm_v1`
- **公式/逻辑**: 放量突破+N根高点+主动买流同向激增(cvd_norm同向)=真突破确认门，过滤假突破，让赢单在趋势中奔跑
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
  - `cvd_thr`: default=0.04, low=0.02, high=0.06 (float)
  - `vol_mult`: default=2.0, low=1.3, high=3.5 (float)
- **适用状态**: `波动扩张初期(vol_expand真突破)`
- **失效条件**: `窄幅横盘无量能 cvd 无同向激增`
- **注册插件**: `trading/agent/signals_custom/taker_breakout_confirm_v1.py`

#### 【FactorCard】`taker_breakout_confirm_v2`
- **公式/逻辑**: 突破N根高低点必须伴随主动买卖流净占比同向放大(真突破确认)，过滤无量假突破，让利润在突破趋势中奔跑
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `window`: default=48, low=20, high=150 (int)
  - `flow`: default=10, low=5, high=30 (int)
  - `taker_thr`: default=0.15, low=0.05, high=0.4 (float)
- **适用状态**: `趋势启动/突破扩张期`
- **失效条件**: `低波动无序毛刺(无主动流配合)`
- **注册插件**: `trading/agent/signals_custom/taker_breakout_confirm_v2.py`

#### 【FactorCard】`taker_breakout_true_v1`
- **公式/逻辑**: 价破N期高低点且主动买卖量占比同向激增=真实突破确认，过滤无量毛刺
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=15, low=5, high=40 (int)
  - `conf`: default=3, low=2, high=10 (int)
  - `delta_ratio`: default=0.04, low=0.01, high=0.15 (float)
- **适用状态**: `波动扩张初期真突破`
- **失效条件**: `缩量假突破/价格创新高而主动买卖比不跟进`
- **注册插件**: `trading/agent/signals_custom/taker_breakout_true_v1.py`

#### 【FactorCard】`taker_burst_continuation_v1_v1`
- **公式/逻辑**: 成交量突放+主动买卖流同向爆发+价格创新高，捕捉放量动量脉冲的启动点，让利润奔跑
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `vol_n`: default=30, low=10, high=80 (int)
  - `vol_mult`: default=1.8, low=1.2, high=3.0 (float)
- **适用状态**: `放量脉冲启动的趋势段`
- **失效条件**: `无量毛刺或缩量假突破`
- **注册插件**: `trading/agent/signals_custom/taker_burst_continuation_v1_v1.py`

#### 【FactorCard】`taker_capitulation_rebound_v1`
- **公式/逻辑**: 主动卖盘极端宣泄后当根买盘转正+cvd回升=抛压枯竭,吃恐慌插针高盈亏比反弹
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=10, high=80 (int)
  - `cap_k`: default=2.0, low=1.0, high=5.0 (float)
- **适用状态**: `极端恐慌插针/下跌末段`
- **失效条件**: `持续单边下跌无抛压耗竭`
- **注册插件**: `trading/agent/signals_custom/taker_capitulation_rebound_v1.py`

#### 【FactorCard】`taker_capitulation_rebound_v2`
- **公式/逻辑**: 累计主动卖量占比极端+反转K线=抛压耗尽反弹，专吃恐慌插针赔率
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=45, low=10, high=120 (int)
  - `cap_k`: default=0.6, low=0.3, high=0.9 (float)
- **适用状态**: `极度恐慌抛售末端`
- **失效条件**: `主动卖压持续无反弹`
- **注册插件**: `trading/agent/signals_custom/taker_capitulation_rebound_v2.py`

#### 【FactorCard】`taker_capitulation_rebound_v3`
- **公式/逻辑**: 放量抛售+长下影+主动卖盘衰竭并反转=恐慌底反弹，极窄止损吃均值反弹
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=60 (int)
  - `vol_mult`: default=1.5, low=1.0, high=4.0 (float)
- **适用状态**: `恐慌抛售末端插针`
- **失效条件**: `持续下跌无主动买盘承接`
- **注册插件**: `trading/agent/signals_custom/taker_capitulation_rebound_v3.py`

#### 【FactorCard】`taker_capitulation_reversal_v1`
- **公式/逻辑**: 窗口内净主动卖盘后单根主动买量激增+长下影=空头回补/吸筹反转，窄止损于影线低点、放大盈亏比
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `n`: default=20, low=10, high=60 (int)
  - `delta_th`: default=0.3, low=0.1, high=0.6 (float)
- **适用状态**: `下跌末段抛压耗竭后的主动买盘反转`
- **失效条件**: `下跌中继的持续净卖盘`
- **注册插件**: `trading/agent/signals_custom/taker_capitulation_reversal_v1.py`

#### 【FactorCard】`taker_capitulation_spike_v1`
- **公式/逻辑**: 主动卖量极端spike打出下影但CVD未崩=抛压耗竭,抄恐慌反弹
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=10, high=120 (int)
  - `cap_k`: default=2.0, low=1.0, high=5.0 (float)
  - `cvd_floor`: default=0.3, low=0.0, high=0.8 (float)
- **适用状态**: `恐慌抛售插针末端(CVD未确认彻底崩塌)`
- **失效条件**: `CVD同步崩塌的趋势性杀跌`
- **注册插件**: `trading/agent/signals_custom/taker_capitulation_spike_v1.py`

#### 【FactorCard】`taker_cascade_absorb_v1`
- **公式/逻辑**: 回撤期主动卖压后单根主动买量反超=大单吸收买方回归,顺势跟单
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=60 (int)
  - `flip_ratio`: default=0.5, low=0.2, high=1.5 (float)
- **适用状态**: `强趋势中健康回撤(trend_up/trend_down)`
- **失效条件**: `趋势衰竭期回撤变反转,CVD持续为负`
- **注册插件**: `trading/agent/signals_custom/taker_cascade_absorb_v1.py`

#### 【FactorCard】`taker_cascade_absorption_v1_v1`
- **公式/逻辑**: taker_delta sudden spike + cvd divergence = forced absorption & reversal
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=20, low=10, high=50 (int)
  - `at`: default=2.5, low=1.5, high=4.0 (float)
- **适用状态**: `orderflow_imbalance`
- **失效条件**: `low vol & steady trend`
- **注册插件**: `trading/agent/signals_custom/taker_cascade_absorption_v1_v1.py`

#### 【FactorCard】`taker_cascade_breakout_v1`
- **公式/逻辑**: 放量+主动买占比高+收盘突破近期区间+CVD确认=真突破，顺向吃爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `vol_mult`: default=1.8, low=1.2, high=3.0 (float)
  - `taker_ratio`: default=0.08, low=0.02, high=0.3 (float)
- **适用状态**: `放量突破初期`
- **失效条件**: `无量假突破`
- **注册插件**: `trading/agent/signals_custom/taker_cascade_breakout_v1.py`

#### 【FactorCard】`taker_cascade_regime_v1`
- **公式/逻辑**: 主动买卖量尖峰+CVD方向确认，捕捉机构资金流驱动的爆发行情
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=20, low=10, high=50 (int)
  - `taker_thr`: default=2.5, low=1.5, high=4.0 (float)
- **适用状态**: `vol_expand`
- **失效条件**: `低波动横盘`
- **注册插件**: `trading/agent/signals_custom/taker_cascade_regime_v1.py`

#### 【FactorCard】`taker_cascade_shift_v1`
- **公式/逻辑**: 最近N根taker相对历史均值的Z-score突变+放量=资金流方向性碾压，顺流进场
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `norm_len`: default=60, low=30, high=120 (int)
  - `te_bar`: default=5, low=2, high=10 (int)
  - `flip_mult`: default=1.8, low=1.0, high=3.0 (float)
- **适用状态**: `趋势延续/动量转换期`
- **失效条件**: `被动方反击导致趋势逆转`
- **注册插件**: `trading/agent/signals_custom/taker_cascade_shift_v1.py`

#### 【FactorCard】`taker_cascade_shift_v1_v1`
- **公式/逻辑**: 主动买卖量标准差激增+单边爆时=资金链迅速反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=15, low=10, high=40 (int)
  - `cs`: default=0.5, low=0.2, high=1.0 (float)
- **适用状态**: `订单流剧烈反转/波动率激增`
- **失效条件**: `订单流平稳无剧烈波动`
- **注册插件**: `trading/agent/signals_custom/taker_cascade_shift_v1_v1.py`

#### 【FactorCard】`taker_cascade_shift_v2_v1`
- **公式/逻辑**: 主动买卖流持续偏离+价格新高新低共振确认趋势延续，过滤假突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=20, high=60 (int)
  - `taker_thr`: default=0.002, low=0.0005, high=0.005 (float)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `trend_up|trend_down`
- **失效条件**: `震荡市CVD归零频繁，taker_delta无法持续`
- **注册插件**: `trading/agent/signals_custom/taker_cascade_shift_v2_v1.py`

#### 【FactorCard】`taker_cascade_snapback_v1`
- **公式/逻辑**: Taker卖出过度集中后CVD回转为买方所控，流动性耗尽后价格必然反弹，做高赔率吸收式反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=80 (int)
  - `taker_thr`: default=500, low=100, high=2000 (int)
- **适用状态**: `orderflow_exhaustion_recovery`
- **失效条件**: `unidirectional strong trend`
- **注册插件**: `trading/agent/signals_custom/taker_cascade_snapback_v1.py`

#### 【FactorCard】`taker_cascade_snapback_v2`
- **公式/逻辑**: 主动买卖流持续单向但价格无法创新高/低(gate)+价格反向(filter)识别力竭，反向抓均值回归爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=15, low=5, high=60 (int)
- **适用状态**: `脉冲行情尾段主动方力竭`
- **失效条件**: `强趋势中消耗方短暂减速后立即恢复`
- **注册插件**: `trading/agent/signals_custom/taker_cascade_snapback_v2.py`

#### 【FactorCard】`taker_climax_exhaustion_v1`
- **公式/逻辑**: 放量+主动卖极致后delta翻正=抛压耗尽反转，专吃恐慌插针反弹，窄止损高赔率
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=60 (int)
  - `vol_mult`: default=2.5, low=1.5, high=5.0 (float)
  - `delta_thr`: default=0.4, low=0.1, high=0.8 (float)
- **适用状态**: `恐慌抛售末端/放量见底`
- **失效条件**: `持续单边放量无delta翻转、趋势加速段`
- **注册插件**: `trading/agent/signals_custom/taker_climax_exhaustion_v1.py`

#### 【FactorCard】`taker_climax_reversal_v1`
- **公式/逻辑**: 结构门=价格无法创新高/低(耗竭)，过滤门=主动买卖流z-score极端 climax，捕捉taker追单力竭后的均值反弹，窄止损吃反转赔率
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
  - `zscore`: default=2.5, low=1.5, high=4.0 (float)
- **适用状态**: `极度超买/超卖耗竭(恐慌插针反弹)`
- **失效条件**: `持续强趋势无衰竭、单向逼空`
- **注册插件**: `trading/agent/signals_custom/taker_climax_reversal_v1.py`

#### 【FactorCard】`taker_climax_reversal_v2`
- **公式/逻辑**: 主动买卖流极端单边堆积于高低位=买盘/卖盘耗竭,反向吃恐慌反弹或脉冲回落
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=3, high=60 (int)
  - `imbalance_k`: default=0.2, low=0.05, high=0.5 (float)
- **适用状态**: `放量脉冲末端(动量耗竭)`
- **失效条件**: `持续主升/主跌无衰竭`
- **注册插件**: `trading/agent/signals_custom/taker_climax_reversal_v2.py`

#### 【FactorCard】`taker_climax_reversal_v3`
- **公式/逻辑**: 长影线拒绝+主动买卖流同向确认=脉冲衰竭反转，极窄止损截断亏损
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `taker_ratio`: default=0.3, low=0.1, high=0.7 (float)
- **适用状态**: `极端恐慌/ euphoria 脉冲后的衰竭阶段`
- **失效条件**: `趋势中途持续单向taker，反转假信号频发`
- **注册插件**: `trading/agent/signals_custom/taker_climax_reversal_v3.py`

#### 【FactorCard】`taker_climax_thrust_v1`
- **公式/逻辑**: 放量+主动买卖同向+价格确认=动量脉冲，窄止损截断、trailing吃爆发主升
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
  - `vol_ratio`: default=2.0, low=1.2, high=4.0 (float)
- **适用状态**: `放量动量脉冲爆发`
- **失效条件**: `缩量随机毛刺`
- **注册插件**: `trading/agent/signals_custom/taker_climax_thrust_v1.py`

#### 【FactorCard】`taker_confirmed_breakout_v1`
- **公式/逻辑**: 压缩后放量突破且主动买卖量同向激增=真突破确认，放开止盈吃主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `squeeze`: default=20, low=5, high=60 (int)
  - `base`: default=40, low=10, high=120 (int)
  - `comp_ratio`: default=0.6, low=0.4, high=0.9 (float)
  - `delta_frac`: default=0.2, low=0.05, high=0.5 (float)
- **适用状态**: `波动率压缩末期→扩张过渡`
- **失效条件**: `假突破(波动扩张但Taker背离)`
- **注册插件**: `trading/agent/signals_custom/taker_confirmed_breakout_v1.py`

#### 【FactorCard】`taker_cvd_breakout_confirm_v1`
- **公式/逻辑**: 价格突破N周期高低点时，若CVD归一化指标同步确认资金流向，则突破更可靠，过滤假突破信号。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `threshold`: default=0.3, low=0.1, high=0.8 (float)
- **适用状态**: `波动扩张初期`
- **失效条件**: `无序震荡`
- **注册插件**: `trading/agent/signals_custom/taker_cvd_breakout_confirm_v1.py`

#### 【FactorCard】`taker_cvd_breakout_confirm_v2`
- **公式/逻辑**: 放量突破+CVD同向激增=真突破确认，避开假突破，吃主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `cvd_thresh`: default=0.05, low=0.01, high=0.8 (float)
- **适用状态**: `波动扩张/趋势启动初期`
- **失效条件**: `窄幅横盘无量能动能`
- **注册插件**: `trading/agent/signals_custom/taker_cvd_breakout_confirm_v2.py`

#### 【FactorCard】`taker_cvd_breakout_v1`
- **公式/逻辑**: 价破区间且cvd_norm同向激增=真突破确认，过滤假突破，对应vol_expand PF=6.92
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `window`: default=40, low=10, high=120 (int)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `波动扩张/真突破`
- **失效条件**: `假突破横盘(cvd未同向)`
- **注册插件**: `trading/agent/signals_custom/taker_cvd_breakout_v1.py`

#### 【FactorCard】`taker_cvd_breakout_v2`
- **公式/逻辑**: 放量突破且cvd_norm同向激增=真突破确认，过滤无量假突破，顺势吃主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
  - `vol_mult`: default=1.4, low=1.1, high=3.0 (float)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `波动率扩张初期/真突破`
- **失效条件**: `无量毛刺或cvd背离假突破`
- **注册插件**: `trading/agent/signals_custom/taker_cvd_breakout_v2.py`

#### 【FactorCard】`taker_cvd_breakout_v3`
- **公式/逻辑**: 放量突破+CVD同向激增=真突破确认，过滤假突破毛刺
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=50, low=20, high=200 (int)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `波动率扩张初期`
- **失效条件**: `窄幅横盘无方向`
- **注册插件**: `trading/agent/signals_custom/taker_cvd_breakout_v3.py`

#### 【FactorCard】`taker_cvd_breakout_v4`
- **公式/逻辑**: 放量突破且CVD同向激增=主动买卖流真突破确认，压掉假突破毛刺，顺突破吃主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=60 (int)
  - `vol_mult`: default=2.0, low=1.5, high=4.0 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `波动率扩张初期/真突破`
- **失效条件**: `无量假突破或CVD与价格背离时失效`
- **注册插件**: `trading/agent/signals_custom/taker_cvd_breakout_v4.py`

#### 【FactorCard】`taker_cvd_confluence_break_v1_v1`
- **公式/逻辑**: cvd_norm滚动累积与主动买卖量差同向放大=真突破确认，过滤影线/布林噪音
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=3, low=1, high=20 (int)
  - `dt`: default=10, low=3, high=30 (int)
  - `ct`: default=0.04, low=0.01, high=0.1 (float)
- **适用状态**: `波动扩张 + 主动买卖流确认突破`
- **失效条件**: `震荡横盘、taker_delta与cvd_norm背离`
- **注册插件**: `trading/agent/signals_custom/taker_cvd_confluence_break_v1_v1.py`

#### 【FactorCard】`taker_cvd_divergence_breakout_v1`
- **公式/逻辑**: cvd_norm走平而taker_delta异向冲击=流动性快速抽干后真突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
- **适用状态**: `波动率突破初期`
- **失效条件**: `震荡收敛无动量`
- **注册插件**: `trading/agent/signals_custom/taker_cvd_divergence_breakout_v1.py`

#### 【FactorCard】`taker_cvd_divergence_entry_v1`
- **公式/逻辑**: taker_delta累积背离+价格新低未破，cvd_norm历史高位反转信号，捕捉爆发主升浪回调落袋
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=60, low=20, high=200 (int)
  - `div_thr`: default=0.8, low=0.5, high=1.0 (float)
- **适用状态**: `波动率挤压爆发后的回调`
- **失效条件**: `单边趋势延续阶段无背离机会`
- **注册插件**: `trading/agent/signals_custom/taker_cvd_divergence_entry_v1.py`

#### 【FactorCard】`taker_cvd_divergence_entry_v1_v1`
- **公式/逻辑**: taker_delta与cvd_norm同向背离=流动性耗尽反转；正背离做多负背离做空
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=20, low=5, high=100 (int)
  - `thr`: default=0.8, low=0.1, high=3.0 (float)
- **适用状态**: `vol_expand, vol_squeeze`
- **失效条件**: `cvd_norm绝对值过小无趋向`
- **注册插件**: `trading/agent/signals_custom/taker_cvd_divergence_entry_v1_v1.py`

#### 【FactorCard】`taker_cvd_divergence_entry_v2`
- **公式/逻辑**: CVD 归零回拉确认流动性耗尽，配合价格撤破前栏极值锁定低胜率陷阱
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=10, low=5, high=50 (int)
  - `thr`: default=0.03, low=0.01, high=0.08 (float)
- **适用状态**: `震荡市 CVD 极值反转`
- **失效条件**: `短期趋势强烈推离`
- **注册插件**: `trading/agent/signals_custom/taker_cvd_divergence_entry_v2.py`

#### 【FactorCard】`taker_cvd_divergence_fade_v1`
- **公式/逻辑**: 价创新高而CVD净流背离走低=假突破，反向做回归，专吃诱多陷阱
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `div_thresh`: default=0.15, low=0.05, high=0.5 (float)
- **适用状态**: `假突破诱多/诱空（派发）`
- **失效条件**: `真突破放量延续不回头`
- **注册插件**: `trading/agent/signals_custom/taker_cvd_divergence_fade_v1.py`

#### 【FactorCard】`taker_cvd_divergence_fade_v2`
- **公式/逻辑**: 价创新高但滚动CVD走软=无真实买盘推升，做空猎杀假突破，止损极窄于刺穿高点、目标回区间
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `n`: default=30, low=10, high=80 (int)
  - `cvd_th`: default=0.05, low=0.0, high=0.3 (float)
- **适用状态**: `区间上沿假突破（价格新高而CVD净流入回落）`
- **失效条件**: `真突破伴随CVD同向激增`
- **注册插件**: `trading/agent/signals_custom/taker_cvd_divergence_fade_v2.py`

#### 【FactorCard】`taker_cvd_divergence_v1`
- **公式/逻辑**: 价格创新高/低而CVD反向，识别假突破耗竭反转(极度恐慌均值反弹)
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=120 (int)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `价格极值+CVD背离反转`
- **失效条件**: `CVD与价格同向无背离`
- **注册插件**: `trading/agent/signals_custom/taker_cvd_divergence_v1.py`

#### 【FactorCard】`taker_cvd_divergence_v2`
- **公式/逻辑**: 价格创新高但cvd_norm不创新高=资金流不支持突破，反向做空
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=25, low=10, high=60 (int)
  - `div_threshold`: default=0.2, low=0.1, high=0.4 (float)
- **适用状态**: `假突破识别/背离交易`
- **失效条件**: `趋势加速期`
- **注册插件**: `trading/agent/signals_custom/taker_cvd_divergence_v2.py`

#### 【FactorCard】`taker_cvd_fvg_lipoison_v1`
- **公式/逻辑**: 长影线+极度恐慌CVD背离+主动卖量枯竭三因子共振做多，方向相反做空
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=15, low=5, high=40 (int)
  - `cvd_thr`: default=0.05, low=0.01, high=0.25 (float)
  - `taker_thr`: default=0.05, low=0.01, high=0.15 (float)
- **适用状态**: `低波震荡+恐慌插针后流动性清算耗竭`
- **失效条件**: `单边趋势持续放量扩张`
- **注册插件**: `trading/agent/signals_custom/taker_cvd_fvg_lipoison_v1.py`

#### 【FactorCard】`taker_cvd_range_breakout_v1`
- **公式/逻辑**: 价格突破N根区间且CVD同向+主动买流确认=真突破，顺势吃主升浪避免假突破扫损
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=24, low=5, high=120 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `波动扩张/趋势启动初期`
- **失效条件**: `横盘无突破且资金流零轴附近`
- **注册插件**: `trading/agent/signals_custom/taker_cvd_range_breakout_v1.py`

#### 【FactorCard】`taker_cvd_thrust_v1`
- **公式/逻辑**: 主动买卖流与CVD同向持续累加=真实资金推动，过滤无量毛刺，顺主升浪放开止盈
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=60 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `波动率扩张初期真突破`
- **失效条件**: `假突破CVD瞬时反转回中性`
- **注册插件**: `trading/agent/signals_custom/taker_cvd_thrust_v1.py`

#### 【FactorCard】`taker_cvd_thrust_v1_v1`
- **公式/逻辑**: 价格脉冲+主动买卖同向+CVD确认=真突破，压掉弱信号
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=12, low=3, high=60 (int)
  - `thrust`: default=0.01, low=0.003, high=0.05 (float)
  - `cvd_thr`: default=0.02, low=0.01, high=0.06 (float)
- **适用状态**: `放量动量脉冲初期`
- **失效条件**: `缩量假突破与震荡毛刺`
- **注册插件**: `trading/agent/signals_custom/taker_cvd_thrust_v1_v1.py`

#### 【FactorCard】`taker_delta_breakout_v1`
- **公式/逻辑**: 价格突破N期高低点且主动买量占比同向激增=真突破确认,过滤无量毛刺
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `taker_thresh`: default=0.2, low=0.0, high=1.0 (float)
- **适用状态**: `放量突破真突破段(主动买盘确认)`
- **失效条件**: `缩量假突破/震荡无方向`
- **注册插件**: `trading/agent/signals_custom/taker_delta_breakout_v1.py`

#### 【FactorCard】`taker_delta_divergence_fade_v1`
- **公式/逻辑**: cvd_norm极值+价格未能新高/新低+taker_delta反转=机构扫盘后承接背离，顺势fade假突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.1 (float)
- **适用状态**: `vol_squeeze`
- **失效条件**: `trend_up/dn持续推进，taker_delta持续单侧`
- **注册插件**: `trading/agent/signals_custom/taker_delta_divergence_fade_v1.py`

#### 【FactorCard】`taker_delta_divergence_reversal_v1`
- **公式/逻辑**: 价格新低而主动买量回升=抛压枯竭背离，吃恐慌反转后的非对称爆发，cvd/taker门过滤假信号
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `div_thr`: default=0.3, low=0.05, high=1.0 (float)
- **适用状态**: `下跌/上涨末端动能衰竭、价格创新低/高但主动买盘背离`
- **失效条件**: `强单边趋势中假背离频繁、taker噪声主导`
- **注册插件**: `trading/agent/signals_custom/taker_delta_divergence_reversal_v1.py`

#### 【FactorCard】`taker_delta_divergence_v1_v1`
- **公式/逻辑**: 价格新高而taker_delta为负 = 主动买入乏力，假突破背离
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=10, low=5, high=30 (int)
  - `thr`: default=0.02, low=0.001, high=0.1 (float)
- **适用状态**: `波动扩张初期`
- **失效条件**: `宽幅横盘无方向`
- **注册插件**: `trading/agent/signals_custom/taker_delta_divergence_v1_v1.py`

#### 【FactorCard】`taker_delta_divergence_v2`
- **公式/逻辑**: 价创新低但主动买量>卖量=底部吸收背离做多，价新高主动卖>买做空
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `window`: default=30, low=10, high=100 (int)
- **适用状态**: `吸筹/派发背离`
- **失效条件**: `趋势加速同向(无背离)`
- **注册插件**: `trading/agent/signals_custom/taker_delta_divergence_v2.py`

#### 【FactorCard】`taker_delta_exhaustion_fade_v1`
- **公式/逻辑**: 主动买卖量差耗尽+持续CVD背离为趋势反转预警
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=10, low=5, high=30 (int)
  - `taker_delta_thr`: default=0.02, low=0.005, high=0.05 (float)
  - `cvd_thr`: default=0.03, low=0.01, high=0.08 (float)
- **适用状态**: `趋势末端流动性耗尽`
- **失效条件**: `高波扩张时td信号稀少`
- **注册插件**: `trading/agent/signals_custom/taker_delta_exhaustion_fade_v1.py`

#### 【FactorCard】`taker_delta_exhaustion_reversal_v1`
- **公式/逻辑**: 价格创新高但主动买量转负=派发耗尽，反向拦截衰竭拐点
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
- **适用状态**: `脉冲行情尾段主动方力竭`
- **失效条件**: `强趋势中主动吃单持续加码不减速`
- **注册插件**: `trading/agent/signals_custom/taker_delta_exhaustion_reversal_v1.py`

#### 【FactorCard】`taker_delta_momentum_burst_v1_v1`
- **公式/逻辑**: taker_delta捕捉主动买/卖盘的瞬时力量对比，爆发阈值过滤噪声，CVD对齐确保非单根异常，专捕捉日内动量启动初期、盈亏比极高
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `burst_mult`: default=3.0, low=2.0, high=5.0 (float)
  - `cvd_align`: default=0.2, low=0.1, high=0.4 (float)
- **适用状态**: `主动买卖量差瞬间爆发(>均值3倍)+CVD同向对齐的动量脉冲`
- **失效条件**: `主动流温和、CVD方向不一致、震荡市假脉冲`
- **注册插件**: `trading/agent/signals_custom/taker_delta_momentum_burst_v1_v1.py`

#### 【FactorCard】`taker_delta_momentum_ignition_v1`
- **公式/逻辑**: taker_delta连续多根放大且加速=主动攻击型资金入场，捕捉动量脉冲初期，高换手高赔率
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=20, high=60 (int)
  - `ignite_multiplier`: default=2.5, low=2.0, high=4.0 (float)
  - `persist_bars`: default=3, low=2, high=8 (int)
- **适用状态**: `主动买卖流突然点火+持续加速+价格同步爆发`
- **失效条件**: `单根放量无持续或CVD反向`
- **注册插件**: `trading/agent/signals_custom/taker_delta_momentum_ignition_v1.py`

#### 【FactorCard】`taker_delta_peak_reversal_v1`
- **公式/逻辑**: 主动买卖力达到峰值后衰竭，配合cvd确认反向，捕捉动量耗尽后的反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
  - `peak_threshold`: default=0.6, low=0.3, high=0.9 (float)
- **适用状态**: `波动扩张末期/动量衰竭`
- **失效条件**: `趋势加速期`
- **注册插件**: `trading/agent/signals_custom/taker_delta_peak_reversal_v1.py`

#### 【FactorCard】`taker_delta_reversal_v1_v1`
- **公式/逻辑**: 主动买卖量急转为空翻为反转信号
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=20, low=10, high=60 (int)
  - `thr`: default=0.3, low=0.1, high=0.7 (float)
- **适用状态**: `orderflow_exhaustion_reversion`
- **失效条件**: `trend_continuation_no_exhaustion`
- **注册插件**: `trading/agent/signals_custom/taker_delta_reversal_v1_v1.py`

#### 【FactorCard】`taker_delta_surge_reversal_v1`
- **公式/逻辑**: taker delta z-score极端+价格反转确认=情绪耗竭后的均值回归，假信号靠价格反转过滤
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=15, high=60 (int)
  - `surge_thresh`: default=2.0, low=1.5, high=3.0 (float)
- **适用状态**: `极端情绪反转，taker流量耗竭`
- **失效条件**: `持续单边情绪无反转信号`
- **注册插件**: `trading/agent/signals_custom/taker_delta_surge_reversal_v1.py`

#### 【FactorCard】`taker_div_cvd_snapback_v1`
- **公式/逻辑**: 价格创新高/低但CVD反向=主动流背离,警惕诱多诱空后回摆
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `k`: default=5, low=2, high=20 (int)
- **适用状态**: `假突破配对震荡/扩张初期`
- **失效条件**: `真突破伴随CVD同向发散(无背离)`
- **注册插件**: `trading/agent/signals_custom/taker_div_cvd_snapback_v1.py`

#### 【FactorCard】`taker_divergence_break_v1`
- **公式/逻辑**: 价格破位而CVD反向=假突破反手;同向=真突破确认,多指标合作过滤假信号
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `波动率扩张/假突破识别`
- **失效条件**: `低波无方向横盘无突破`
- **注册插件**: `trading/agent/signals_custom/taker_divergence_break_v1.py`

#### 【FactorCard】`taker_divergence_exhaustion_v1`
- **公式/逻辑**: 主动买卖量与CVD背离为交易方向反转提供高质量入场信号
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `thr`: default=0.03, low=0.01, high=0.08 (float)
- **适用状态**: `vol_expand`
- **失效条件**: `震荡市持续方向不确定`
- **注册插件**: `trading/agent/signals_custom/taker_divergence_exhaustion_v1.py`

#### 【FactorCard】`taker_divergence_fade_v1`
- **公式/逻辑**: 价创新高而CVD背离走低=主动买盘枯竭假突破，逆向收割；仅在区间边缘触发控次回撤，契合range_pf>=1.0约束
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
  - `k`: default=5, low=3, high=20 (int)
- **适用状态**: `假突破顶部/底部(区间边缘)`
- **失效条件**: `真突破CVD持续同向发散`
- **注册插件**: `trading/agent/signals_custom/taker_divergence_fade_v1.py`

#### 【FactorCard】`taker_divergence_fade_v2`
- **公式/逻辑**: 价创新高而主动买卖差转负=顶部派发背离，逆向吃回落
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
- **适用状态**: `假突破背离(价创新高主动卖压)`
- **失效条件**: `真突破放量延续、taker同向`
- **注册插件**: `trading/agent/signals_custom/taker_divergence_fade_v2.py`

#### 【FactorCard】`taker_divergence_rejection_v1_v1`
- **公式/逻辑**: 捕捉‘价格创新高/低而 CVD 反向挤出’的流动性耗竭假突破，结合窄 AT R 初始止损吃事件后反转动量。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=48, low=16, high=120 (int)
  - `cvd_gate`: default=0.3, low=0.15, high=0.6 (float)
- **适用状态**: `波动率挤压爆发 + 主动买卖流背离`
- **失效条件**: `震荡市中 cvd_norm 低频抖动误触发，或趋势持续未背离`
- **注册插件**: `trading/agent/signals_custom/taker_divergence_rejection_v1_v1.py`

#### 【FactorCard】`taker_divergence_reversal_v1`
- **公式/逻辑**: 价创新低/高但窗口内主动买卖净流反向=吸收耗竭反转；gate=极值结构,filter=主动流背离，专吃插针后动量延续
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=120 (int)
  - `cvd_thr`: default=0.02, low=0.01, high=0.06 (float)
- **适用状态**: `下跌/上涨末端杠杆清算耗竭`
- **失效条件**: `持续单向无吸收`
- **注册插件**: `trading/agent/signals_custom/taker_divergence_reversal_v1.py`

#### 【FactorCard】`taker_divergence_reversal_v2`
- **公式/逻辑**: 价创新高而CVD走低=假突破背离，长影线确认后反向，极窄止损博弈反转大赔率
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `价格创新高/新低但资金流背离`
- **失效条件**: `强趋势中CVD持续同向发散`
- **注册插件**: `trading/agent/signals_custom/taker_divergence_reversal_v2.py`

#### 【FactorCard】`taker_divergence_reversal_v3`
- **公式/逻辑**: 价量背离+CVD反转确认抄底逃顶，捕捉均值回归
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `cvd_thr`: default=0.04, low=0.02, high=0.06 (float)
- **适用状态**: `区间震荡/下跌末端(价格新低但资金不跟)`
- **失效条件**: `强趋势市价格与CVD同向`
- **注册插件**: `trading/agent/signals_custom/taker_divergence_reversal_v3.py`

#### 【FactorCard】`taker_divergence_reversal_v4`
- **公式/逻辑**: 价创新高而taker净卖出=虚假突破背离，反向抓回摆
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `N`: default=40, low=20, high=100 (int)
  - `M`: default=10, low=5, high=30 (int)
- **适用状态**: `价格创新高/新低但主动买盘力竭`
- **失效条件**: `趋势极强时主动流与价格持续同向（无背离）`
- **注册插件**: `trading/agent/signals_custom/taker_divergence_reversal_v4.py`

#### 【FactorCard】`taker_divergence_revert_v1`
- **公式/逻辑**: 价格创新高而CVD未跟上=假突破背离，反向做均值回归，捕捉分歧后的反转而非追加速尾部
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
  - `thr`: default=0.03, low=0.005, high=0.06 (float)
- **适用状态**: `价格创新高/低但CVD背离`
- **失效条件**: `真突破CVD同步发散`
- **注册插件**: `trading/agent/signals_custom/taker_divergence_revert_v1.py`

#### 【FactorCard】`taker_drive_breakout_v2_v1`
- **公式/逻辑**: 放量突破区间高点且主动买量超均值才确认真突破，过滤无资金推动的毛刺，抓干净的趋势启动
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `delta_ratio`: default=0.5, low=0.1, high=3.0 (float)
- **适用状态**: `波动扩张突破初期（真突破伴随主动买盘涌入）`
- **失效条件**: `缩量假突破、震荡无序毛刺（taker无方向确认）`
- **注册插件**: `trading/agent/signals_custom/taker_drive_breakout_v2_v1.py`

#### 【FactorCard】`taker_exhaust_fade_v1`
- **公式/逻辑**: 巨量K线但主动买卖流与价格反向=资金衰竭，逆向吃回摆，窄损放盈
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=120 (int)
  - `vol_mult`: default=2.0, low=1.3, high=4.0 (float)
- **适用状态**: `放量脉冲末端/动量衰竭`
- **失效条件**: `持续放量且主动流与价格同向（真趋势延续）`
- **注册插件**: `trading/agent/signals_custom/taker_exhaust_fade_v1.py`

#### 【FactorCard】`taker_exhaust_flip_v1`
- **公式/逻辑**: 价创新低而taker_delta转正=抛压耗竭主动买盘进场，抓恐慌反转非接刀
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=80 (int)
- **适用状态**: `价格创新低/高但主动买卖流反转`
- **失效条件**: `趋势流畅无反转迹象`
- **注册插件**: `trading/agent/signals_custom/taker_exhaust_flip_v1.py`

#### 【FactorCard】`taker_exhaust_flip_v2`
- **公式/逻辑**: 单根主动买卖量突变高于历史3倍=情绪穷尽，反向进场抓挖泄缓区间
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=36, low=20, high=100 (int)
  - `exhaust_ratio`: default=3.0, low=1.5, high=5.0 (float)
- **适用状态**: `单边情绪 extreme 主动性枯竭`
- **失效条件**: `成交量持续放大未出现主动性反转`
- **注册插件**: `trading/agent/signals_custom/taker_exhaust_flip_v2.py`

#### 【FactorCard】`taker_exhaust_flip_v2_v1`
- **公式/逻辑**: 一段净买盘后当根主动流骤然翻负=多头耗竭，逆向翻转吃均值回归，极窄止损+反向赔率空间
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `net_thr`: default=0.3, low=0.1, high=0.8 (float)
- **适用状态**: `动量末端主动买卖耗竭`
- **失效条件**: `持续放量单边推动（delta无翻转）`
- **注册插件**: `trading/agent/signals_custom/taker_exhaust_flip_v2_v1.py`

#### 【FactorCard】`taker_exhaust_pin_v1`
- **公式/逻辑**: 主动买卖流连续衰减+长影线拒绝=推动者力竭，反向开仓捕捉回摆，止损贴影线极窄
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=80 (int)
  - `wick`: default=2.0, low=1.0, high=4.0 (float)
  - `ks`: default=5, low=3, high=15 (int)
- **适用状态**: `脉冲行情尾段主动买卖力竭（taker_drive衰减）`
- **失效条件**: `强趋势中消耗方短暂减速后立即恢复`
- **注册插件**: `trading/agent/signals_custom/taker_exhaust_pin_v1.py`

#### 【FactorCard】`taker_exhaustion_absorption_v1`
- **公式/逻辑**: 放量但主动买卖方向与价格背离=单向耗竭，反向抓反转，极窄初始止损截断亏损
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
  - `vol_mult`: default=1.8, low=1.2, high=3.0 (float)
- **适用状态**: `趋势末端/脉冲后的主动买卖量能耗竭`
- **失效条件**: `真趋势延续（taker_delta持续同向放大）`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_absorption_v1.py`

#### 【FactorCard】`taker_exhaustion_fade_v1`
- **公式/逻辑**: 急跌后主动买量占比激增=抛压枯竭抄底；急涨后主动卖量激增=追涨力竭做空
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `conf`: default=3, low=2, high=10 (int)
  - `move`: default=0.03, low=0.01, high=0.1 (float)
  - `delta_ratio`: default=0.04, low=0.01, high=0.15 (float)
- **适用状态**: `极度恐慌/逼空后的耗竭反转`
- **失效条件**: `趋势中后段主动买卖流持续同向(未耗竭)`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_fade_v1.py`

#### 【FactorCard】`taker_exhaustion_fade_v1_v1`
- **公式/逻辑**: 价格创极值但taker_delta出现拐头，cvd_norm走软确认获空方主导，低波趋态切换时反向进场
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `动量枯竭后的流动性反转`
- **失效条件**: `趋势持续放量背离延续，无法出现爆发性反转`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_fade_v1_v1.py`

#### 【FactorCard】`taker_exhaustion_fade_v2`
- **公式/逻辑**: 主动买卖流连续单边后价格停滞=力竭，反向窄止损截断捕捉回摆
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `bars`: default=6, low=3, high=15 (int)
  - `taker_thr`: default=0.05, low=0.02, high=0.2 (float)
- **适用状态**: `脉冲行情尾段/消耗力竭`
- **失效条件**: `强趋势中消耗方持续恢复`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_fade_v2.py`

#### 【FactorCard】`taker_exhaustion_fade_v2_v1`
- **公式/逻辑**: 价升但主动买流耗尽且CVD背离=衰竭反抽,吃反向爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `window`: default=40, low=10, high=120 (int)
  - `move`: default=0.02, low=0.005, high=0.06 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `放量冲顶/赶底衰竭(动量末端)`
- **失效条件**: `趋势中taker持续同向主导`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_fade_v2_v1.py`

#### 【FactorCard】`taker_exhaustion_flip_v1_v1`
- **公式/逻辑**: 主动买卖量消耗完毕后CVD背离反转做均值回归
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `taker_lb`: default=15, low=5, high=50 (int)
  - `cvd_thr`: default=0.015, low=0.005, high=0.06 (float)
- **适用状态**: `vol_squeeze + trend_transmit`
- **失效条件**: `trend_up/trend_down strong momentum continuation`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_flip_v1_v1.py`

#### 【FactorCard】`taker_exhaustion_flip_v1_v2`
- **公式/逻辑**: taker delta spike followed by aggressive decay + cvd_norm divergence = front-runner flip trap; narrow initial stop under recent swing
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=8, high=40 (int)
  - `cvd_thr`: default=0.04, low=0.01, high=0.08 (float)
  - `taker_cap`: default=500, low=200, high=2000 (int)
  - `decay_mult`: default=0.7, low=0.3, high=1.5 (float)
- **适用状态**: `orderflow_exhaustion / vol_expand`
- **失效条件**: `sustained trend with no taker flip`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_flip_v1_v2.py`

#### 【FactorCard】`taker_exhaustion_flowflip_v1_v1`
- **公式/逻辑**: 主动买卖差极值反转 + cvd 背离确认真突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=10, low=5, high=20 (int)
  - `thr`: default=0.6, low=0.4, high=0.8 (float)
- **适用状态**: `动量衰竭反爆`
- **失效条件**: `流动性枯竭后继续单边`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_flowflip_v1_v1.py`

#### 【FactorCard】`taker_exhaustion_reclaim_v1`
- **公式/逻辑**: 主动买卖量在关键位耗竭+价格回收区间=流动性陷阱，反向入场
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `exhaustion_thr`: default=0.6, low=0.4, high=0.9 (float)
  - `reclaim_pct`: default=0.3, low=0.1, high=0.6 (float)
- **适用状态**: `区间震荡边缘/假突破后回收`
- **失效条件**: `单边趋势中止损猎杀后不回收延续方向`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_reclaim_v1.py`

#### 【FactorCard】`taker_exhaustion_reversal_cvd_v1`
- **公式/逻辑**: 价格触极值但主动买卖流翻负/翻正且CVD背离=抛压/买盘枯竭，反向抓拐点
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `window`: default=30, low=10, high=80 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `脉冲末端主动买卖耗竭反转`
- **失效条件**: `强趋势无耗竭延续、耗竭后继续加速`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_reversal_cvd_v1.py`

#### 【FactorCard】`taker_exhaustion_reversal_v1`
- **公式/逻辑**: 极端taker_delta+放量+CVD反向=流动性清算耗竭，影线管扣扳机吃反弹主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=50, low=20, high=100 (int)
  - `vol_th`: default=1.5, low=1.2, high=3.0 (float)
  - `delta_ext`: default=2.5, low=1.8, high=4.0 (float)
- **适用状态**: `恐慌性插针/冲顶，主动流单向耗尽且CVD背离`
- **失效条件**: `成交量萎缩或CVD快速反向`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_reversal_v1.py`

#### 【FactorCard】`taker_exhaustion_reversal_v10`
- **公式/逻辑**: 价格仍创新高但主动买量近根骤衰减转负=买入耗竭,反向截顶;配合窄损实现非对称
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=60 (int)
- **适用状态**: `脉冲爆发后主动流耗竭(thrust exhaustion)`
- **失效条件**: `主动流持续同向放量(真趋势延续)`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_reversal_v10.py`

#### 【FactorCard】`taker_exhaustion_reversal_v11`
- **公式/逻辑**: 价格与CVD背离+成交量萎缩确认主动买卖力枯竭，捕捉趋势反转点
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=40 (int)
  - `exhaustion_threshold`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `趋势末期/动量衰竭`
- **失效条件**: `趋势中期/强势延续`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_reversal_v11.py`

#### 【FactorCard】`taker_exhaustion_reversal_v12`
- **公式/逻辑**: 主动买卖流极端放量但价格长影拒绝=买方耗尽反转，博高盈亏比反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `spike_mult`: default=3.0, low=2.0, high=6.0 (float)
- **适用状态**: `脉冲行情尾段主动方力竭`
- **失效条件**: `强趋势中消耗方持续恢复`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_reversal_v12.py`

#### 【FactorCard】`taker_exhaustion_reversal_v13`
- **公式/逻辑**: 主动卖压耗尽且末根主动性翻多=空方力竭反转，吃恐慌插针
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=15, high=120 (int)
  - `taker_frac`: default=0.3, low=0.1, high=0.8 (float)
- **适用状态**: `脉冲行情尾段/极端超卖反弹`
- **失效条件**: `强趋势中消耗方短暂减速后立刻恢复`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_reversal_v13.py`

#### 【FactorCard】`taker_exhaustion_reversal_v1_v1`
- **公式/逻辑**: 主动卖量连续极端后插针拒绝=抛压枯竭，逆向抓恐慌反弹非对称赔率
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=15, high=120 (int)
  - `z_thr`: default=2.0, low=1.0, high=4.0 (float)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `单边抛售/逼空后的主动流动耗尽`
- **失效条件**: `趋势健康放量延续（无耗竭信号）`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_reversal_v1_v1.py`

#### 【FactorCard】`taker_exhaustion_reversal_v1_v2`
- **公式/逻辑**: 主动买卖力衰竭+CVD背离,抓反转爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=60 (int)
  - `exhaustion_thr`: default=0.5, low=0.3, high=0.8 (float)
  - `div_lookback`: default=10, low=5, high=20 (int)
- **适用状态**: `趋势末端/极端拥挤`
- **失效条件**: `趋势加速延续`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_reversal_v1_v2.py`

#### 【FactorCard】`taker_exhaustion_reversal_v1_v3`
- **公式/逻辑**: 当主动买卖量差极端化(significant taker_delta)伴随cvd_norm极值时，趋势likely Exhaustion,反向开仓捕捉主动力突然反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=10, low=5, high=20 (int)
  - `thr`: default=0.04, low=0.01, high=0.08 (float)
- **适用状态**: `trend_exhaustion_or_vol_expand`
- **失效条件**: `strong_trend_continuation_with_sustained_taker_domination`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_reversal_v1_v3.py`

#### 【FactorCard】`taker_exhaustion_reversal_v2`
- **公式/逻辑**: 主动卖量达统计极值而价格止跌+CVD回升= capitulation耗竭，反转赔率极高
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `z`: default=2.0, low=1.2, high=3.5 (float)
  - `cvd_th`: default=0.05, low=0.0, high=0.4 (float)
- **适用状态**: `恐慌抛售高潮末段（主动卖量极端但价不新低）`
- **失效条件**: `无量阴跌或放量暴跌无回流`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_reversal_v2.py`

#### 【FactorCard】`taker_exhaustion_reversal_v3`
- **公式/逻辑**: 极端主动流+长影线反向=杠杆清算真空后回弹，taker_delta方向与影线相反=被动方耗尽
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `td_thresh`: default=2.5, low=1.5, high=5.0 (float)
  - `wick_ratio`: default=0.6, low=0.4, high=0.85 (float)
- **适用状态**: `极度恐慌/贪婪插针清算耗竭`
- **失效条件**: `单边趋势中无长影线的正常回调`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_reversal_v3.py`

#### 【FactorCard】`taker_exhaustion_reversal_v3_v1`
- **公式/逻辑**: 极度恐慌下 taker_delta 骤缩为抛压耗竭信号，反转进入放量反弹段
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
- **适用状态**: `vol_squeeze→vol_expand`
- **失效条件**: `trend_up/trend_down单边推进`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_reversal_v3_v1.py`

#### 【FactorCard】`taker_exhaustion_reversal_v4`
- **公式/逻辑**: 一段同向主动买盘耗尽后当根反向主动流反转=脉冲衰竭，逆小反转吃回归
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
  - `delta_thr`: default=0.3, low=0.1, high=1.0 (float)
- **适用状态**: `动量脉冲末端/放量滞涨`
- **失效条件**: `持续单向主动流未衰减的强趋势`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_reversal_v4.py`

#### 【FactorCard】`taker_exhaustion_reversal_v5`
- **公式/逻辑**: 价格创N期新低但当根主动买量转正且均量偏空=抛压耗竭反转做多；对称做空，吃恐慌插针后修复
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
- **适用状态**: `恐慌抛售末端/逼空末端`
- **失效条件**: `持续放量单边无耗竭`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_reversal_v5.py`

#### 【FactorCard】`taker_exhaustion_reversal_v6`
- **公式/逻辑**: 价格急跌后主动买盘delta翻正=抛压枯竭反转吃反弹
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=80 (int)
  - `min_move`: default=0.02, low=0.005, high=0.08 (float)
- **适用状态**: `趋势末端耗竭/恐慌插针`
- **失效条件**: `强趋势无衰减持续`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_reversal_v6.py`

#### 【FactorCard】`taker_exhaustion_reversal_v7`
- **公式/逻辑**: 连跌后长下影+主动买盘翻正=抛压枯竭反转,吃恐慌插针赔率
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `bars`: default=3, low=2, high=6 (int)
  - `wick`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `下跌末段恐慌插针/杠杆清算耗竭`
- **失效条件**: `缩量阴针(无主动买盘接,影线后继续下破)`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_reversal_v7.py`

#### 【FactorCard】`taker_exhaustion_reversal_v8`
- **公式/逻辑**: 主动买卖量极值 + 价格未能击新高/低 = 流动性耗竭反转信号
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `taker_thr`: default=0.035, low=0.01, high=0.08 (float)
- **适用状态**: `波动率扩张初期`
- **失效条件**: `持续单边趋势中taker持续同向不收敛`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_reversal_v8.py`

#### 【FactorCard】`taker_exhaustion_reversal_v9`
- **公式/逻辑**: 主动买卖流极端z值后反转+价格拒绝，抓脉冲末端反转，高盈亏比反向切入
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
  - `z_thr`: default=2.0, low=1.0, high=4.0 (float)
  - `vol_mult`: default=1.5, low=1.0, high=3.0 (float)
- **适用状态**: `放量脉冲末端耗竭`
- **失效条件**: `趋势延续无耗竭（主动流持续同向）`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_reversal_v9.py`

#### 【FactorCard】`taker_exhaustion_snapback_v1_v2`
- **公式/逻辑**: 主动吃单极度过度但实体无法推进=买方/卖方力竭，反向snapback
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=80 (int)
  - `taker_thr`: default=0.15, low=0.05, high=0.4 (float)
  - `body_frac`: default=0.35, low=0.1, high=0.6 (float)
- **适用状态**: `脉冲行情尾段/力竭`
- **失效条件**: `强趋势中消耗方短暂减速后立即恢复`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_snapback_v1_v2.py`

#### 【FactorCard】`taker_exhaustion_snapback_v2`
- **公式/逻辑**: 单边暴冲后 taker_delta 极值衰竭,快速反向
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=15, high=80 (int)
  - `exhaustion_ratio`: default=2.5, low=1.5, high=5.0 (float)
- **适用状态**: `波动率扩张初期`
- **失效条件**: `持续单边趋势无 exhaustion`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_snapback_v2.py`

#### 【FactorCard】`taker_exhaustion_snapback_v3`
- **公式/逻辑**: 主动买卖量尖峰后价格不跟=消耗方力竭，反向吃回摆，CVD/量价背离过滤假信号
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=5, high=120 (int)
  - `spike_mult`: default=3.0, low=1.5, high=8.0 (float)
- **适用状态**: `脉冲行情尾段/消耗者力竭`
- **失效条件**: `强趋势持续放量单向推进时失效`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_snapback_v3.py`

#### 【FactorCard】`taker_exhaustion_snapback_v4`
- **公式/逻辑**: 主动买卖量差极度单向耗尽后反向回摆,极窄止损抓订单流拐点
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
  - `z_thr`: default=0.15, low=0.05, high=0.4 (float)
- **适用状态**: `脉冲行情尾段/主动单力竭`
- **失效条件**: `强趋势持续放量推进`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_snapback_v4.py`

#### 【FactorCard】`taker_exhaustion_snapback_v5`
- **公式/逻辑**: 滚动主动买卖量持续单向后当根翻向=推动者力竭，反向吃超卖/超买回弹
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=24, low=8, high=80 (int)
- **适用状态**: `脉冲行情尾段/趋势末期主动方力竭`
- **失效条件**: `强趋势中消耗方短暂减速后立即恢复`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_snapback_v5.py`

#### 【FactorCard】`taker_exhaustion_snapback_v6`
- **公式/逻辑**: 主动买卖极端但价格未创新高=推手力竭，反向吃均值回归小止损大赔率
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=80 (int)
  - `mult`: default=1.0, low=0.5, high=3.0 (float)
- **适用状态**: `脉冲行情末端主动单力竭`
- **失效条件**: `趋势持续放量加速突破`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_snapback_v6.py`

#### 【FactorCard】`taker_exhaustion_snapback_v7`
- **公式/逻辑**: 主动买卖流持续单向后骤反转=推动者力竭，反向抓均值回摆
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=50 (int)
  - `press_ratio`: default=0.7, low=0.5, high=0.9 (float)
  - `flip_ratio`: default=1.5, low=1.0, high=3.0 (float)
- **适用状态**: `脉冲行情尾段消耗力竭`
- **失效条件**: `强趋势中减速后即恢复`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_snapback_v7.py`

#### 【FactorCard】`taker_exhaustion_snapback_v8`
- **公式/逻辑**: 主动买卖量集中爆发+价格未能延续=力竭反转，抓挖爆发主升浪初翻盘时机
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=10, low=5, high=30 (int)
  - `vol_mult`: default=2.0, low=1.5, high=3.0 (float)
- **适用状态**: `vol_expand`
- **失效条件**: `无休力竭，持续放量单侧推进`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_snapback_v8.py`

#### 【FactorCard】`taker_exhaustion_snapback_v9`
- **公式/逻辑**: taker_delta极值反转后快速反向=主动买卖双爆发穿透后的吸收性反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=80 (int)
  - `exhaust_ratio`: default=3.0, low=1.5, high=6.0 (float)
- **适用状态**: `volatility_expansion`
- **失效条件**: `persistent_monotony`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_snapback_v9.py`

#### 【FactorCard】`taker_exhaustion_swing_v1_v1`
- **公式/逻辑**: 价格接近区间边界但cvd未同步确认=主动买卖力耗竭，反向入场捕捉区间回归；仅用flow确认的price结构做反转判定，避免纯价格假信号
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=48, low=12, high=120 (int)
  - `exhaustion_thr`: default=0.015, low=0.005, high=0.06 (float)
- **适用状态**: `区间震荡+趋势末端反转`
- **失效条件**: `强趋势延续段`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_swing_v1_v1.py`

#### 【FactorCard】`taker_exhaustion_v2_v1`
- **公式/逻辑**: 主动买卖量爆发+均线回归快速反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=20, low=5, high=50 (int)
  - `thr`: default=3.0, low=1.5, high=5.0 (float)
- **适用状态**: `vol_expand`
- **失效条件**: `持续单边趋势无背离`
- **注册插件**: `trading/agent/signals_custom/taker_exhaustion_v2_v1.py`

#### 【FactorCard】`taker_flow_breakout_v1`
- **公式/逻辑**: 主动买量激增+破位=CVD同向真突破，放开止盈吃主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=50, low=10, high=200 (int)
  - `delta_ratio`: default=0.08, low=0.02, high=0.3 (float)
  - `win`: default=20, low=5, high=80 (int)
- **适用状态**: `波动扩张初期放量突破`
- **失效条件**: `窄幅横盘无量假突破`
- **注册插件**: `trading/agent/signals_custom/taker_flow_breakout_v1.py`

#### 【FactorCard】`taker_flow_burst_v1`
- **公式/逻辑**: 放量突破区间+主动买流同向激增+CVD确认=真突破，窄损进趋势吃主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `vol_mult`: default=1.5, low=1.0, high=4.0 (float)
- **适用状态**: `波动扩张初期(放量真突破)`
- **失效条件**: `缩量假突破/横盘`
- **注册插件**: `trading/agent/signals_custom/taker_flow_burst_v1.py`

#### 【FactorCard】`taker_flow_confluence_v1_v1`
- **公式/逻辑**: 主动买卖流持续净转账+价格创新高=真突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=20, low=10, high=50 (int)
  - `tk`: default=500, low=200, high=1000 (int)
- **适用状态**: `vol_expand/趋势动量确认`
- **失效条件**: `震荡市低波动无成交量放大`
- **注册插件**: `trading/agent/signals_custom/taker_flow_confluence_v1_v1.py`

#### 【FactorCard】`taker_flow_momentum_v1`
- **公式/逻辑**: 双时间框架taker+CV同步确认=高置信动量启动，止损紧贴波动扩张前低，止盈trailing 2~3倍止损距离捕获完整趋势段
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `taker_lb`: default=8, low=3, high=25 (int)
  - `taker_thr`: default=0.03, low=0.005, high=0.15 (float)
- **适用状态**: `波动率扩张初期/趋势启动信号`
- **失效条件**: `高波动无序毛刺`
- **注册插件**: `trading/agent/signals_custom/taker_flow_momentum_v1.py`

#### 【FactorCard】`taker_flow_reversal_v1`
- **公式/逻辑**: 主动卖压极端放大且价格拒绝维持=恐慌清洗后均值回归，高赔率
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=60 (int)
  - `taker_threshold`: default=2.0, low=1.2, high=4.0 (float)
  - `wick_ratio`: default=1.5, low=1.0, high=3.0 (float)
- **适用状态**: `恐慌插针+动量衰竭后的反转`
- **失效条件**: `趋势延续期无反转`
- **注册插件**: `trading/agent/signals_custom/taker_flow_reversal_v1.py`

#### 【FactorCard】`taker_flow_trend_v1`
- **公式/逻辑**: 滚动主动买卖流同向+价格创新高(低)且CVD确认=趋势有真金白银驱动，让利润奔跑
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
  - `cvd_th`: default=0.05, low=0.0, high=0.4 (float)
- **适用状态**: `中大周期趋势延续（资金持续同向流入）`
- **失效条件**: `区间震荡CVD反复穿越零轴`
- **注册插件**: `trading/agent/signals_custom/taker_flow_trend_v1.py`

#### 【FactorCard】`taker_momentum_break_v1_v1`
- **公式/逻辑**: 动量突破+ATR强度门+主动买卖量方向共振确认，三重过滤假突破，窄止损放止盈吃爆发主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `delta_threshold`: default=0.02, low=0.01, high=0.05 (float)
- **适用状态**: `波动率扩张初期/趋势启动`
- **失效条件**: `ATR收缩横盘期方向不明`
- **注册插件**: `trading/agent/signals_custom/taker_momentum_break_v1_v1.py`

#### 【FactorCard】`taker_momentum_burst_v1`
- **公式/逻辑**: 滚动主动买卖流净额为正的动量脉冲，配合cvd同向确认真突破，放开止盈让利润奔跑
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `win`: default=30, low=10, high=80 (int)
  - `cvd_thr`: default=0.05, low=0.01, high=0.4 (float)
- **适用状态**: `主动买盘持续涌入的动量加速段`
- **失效条件**: `被动跟涨无主动流(价涨cvd平)=动量不可持续`
- **注册插件**: `trading/agent/signals_custom/taker_momentum_burst_v1.py`

#### 【FactorCard】`taker_momentum_burst_v2`
- **公式/逻辑**: 放量+主动买盘主导+价格推力+CVD同向=真突破确认，顺势吃动量主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=60 (int)
  - `vol_mult`: default=2.0, low=1.3, high=4.0 (float)
- **适用状态**: `放量突破初期(vol_expand)`
- **失效条件**: `低波动无量横盘`
- **注册插件**: `trading/agent/signals_custom/taker_momentum_burst_v2.py`

#### 【FactorCard】`taker_momentum_burst_v3`
- **公式/逻辑**: taker_delta持续单向积累表明主动买卖力量倾斜，配合价格方向确认动量延续
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=50 (int)
  - `threshold`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `波动扩张初期`
- **失效条件**: `窄幅横盘无方向`
- **注册插件**: `trading/agent/signals_custom/taker_momentum_burst_v3.py`

#### 【FactorCard】`taker_momentum_exhaustion_v1_v1`
- **公式/逻辑**: 主动买卖量偏离指数衰减平均时异常抖动，且cvd_norm仍保持方向确认，说明主动力已耗尽反向
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=20, low=5, high=50 (int)
  - `mult`: default=2.0, low=1.0, high=5.0 (float)
- **适用状态**: `动量衰竭初期`
- **失效条件**: `趋势延续市单边推进`
- **注册插件**: `trading/agent/signals_custom/taker_momentum_exhaustion_v1_v1.py`

#### 【FactorCard】`taker_momentum_impulse_v1`
- **公式/逻辑**: 主动买卖流(taker_delta)与价格同向激增=真突破动量确认,过滤无量假突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=14, low=5, high=40 (int)
  - `thr`: default=0.15, low=0.05, high=0.4 (float)
- **适用状态**: `波动扩张/放量动量脉冲`
- **失效条件**: `低波动横盘无量能配合`
- **注册插件**: `trading/agent/signals_custom/taker_momentum_impulse_v1.py`

#### 【FactorCard】`taker_pin_reclaim_v1`
- **公式/逻辑**: 长下影(多头拒绝下跌)且当根主动买量>主动卖量(taker_delta>0)=真实吸筹拒绝，方向与前lb根趋势同向共振进场吃反弹爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `恐慌插针反转/超卖均值反弹`
- **失效条件**: `单边主跌浪中影线被连续击穿`
- **注册插件**: `trading/agent/signals_custom/taker_pin_reclaim_v1.py`

#### 【FactorCard】`taker_pin_rejection_v1_v1`
- **公式/逻辑**: 长下影=多头拒绝下跌，且当根主动买量(taker_delta>0)确认承接，影线扣扳机吃事件后动量
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `恐慌插针/杠杆清算末端`
- **失效条件**: `无影线实体趋势延续（扫损型毛刺）`
- **注册插件**: `trading/agent/signals_custom/taker_pin_rejection_v1_v1.py`

#### 【FactorCard】`taker_pinbar_rejection_v1`
- **公式/逻辑**: 长下影=多头拒绝下跌,taker同向+趋势同向共振进场吃爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `波动扩张初期/吞没反转`
- **失效条件**: `窄幅横盘无方向`
- **注册插件**: `trading/agent/signals_custom/taker_pinbar_rejection_v1.py`

#### 【FactorCard】`taker_pinbar_rejection_v2`
- **公式/逻辑**: 长影线=多空拒绝，主动买卖流同向确认过滤噪音，窄止损吃爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `波动扩张初期/扫盘反转`
- **失效条件**: `连续趋势无影线单向推进`
- **注册插件**: `trading/agent/signals_custom/taker_pinbar_rejection_v2.py`

#### 【FactorCard】`taker_pressure_breakout_v1`
- **公式/逻辑**: 滚动窗口主动买卖净流持续同向叠加价格突破前高/前低，靠真实资金流推力切入主升/主跌，而非裸价格突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=60, low=20, high=200 (int)
  - `taker_thr`: default=0.15, low=0.05, high=0.4 (float)
- **适用状态**: `波动扩张初期/趋势延续`
- **失效条件**: `窄幅横盘无方向、taker持续双向噪音`
- **注册插件**: `trading/agent/signals_custom/taker_pressure_breakout_v1.py`

#### 【FactorCard】`taker_pressure_fade_v1`
- **公式/逻辑**: 主动买卖流持续单向后单根反向剧变=耗尽，反向吃均值回归
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=15, low=5, high=40 (int)
  - `taker_frac`: default=0.12, low=0.05, high=0.3 (float)
- **适用状态**: `动量耗尽极值反转`
- **失效条件**: `趋势健康延续主动买卖持续单向`
- **注册插件**: `trading/agent/signals_custom/taker_pressure_fade_v1.py`

#### 【FactorCard】`taker_reclaim_breakout_v1`
- **公式/逻辑**: taker主动买量翻正+价格收复前高=机构重新定价突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=20, high=80 (int)
  - `taker_thr`: default=0.01, low=0.005, high=0.05 (float)
- **适用状态**: `波动率扩张/趋势启动初期`
- **失效条件**: `假突破后CVD未确认反向`
- **注册插件**: `trading/agent/signals_custom/taker_reclaim_breakout_v1.py`

#### 【FactorCard】`taker_regime_flip_v1_v1`
- **公式/逻辑**: 主动买卖量骤转+价格反转=被动方陷阱落空，顺势吃爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `taker_thr`: default=2.0, low=0.5, high=5.0 (float)
- **适用状态**: `主动买卖反转爆发初期`
- **失效条件**: `长期单边趋势中持续被扫刀`
- **注册插件**: `trading/agent/signals_custom/taker_regime_flip_v1_v1.py`

#### 【FactorCard】`taker_structural_breakout_v1_v1`
- **公式/逻辑**: 主动吃单净差突破阈值且CVD同向确认为真突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `taker_lb`: default=14, low=5, high=50 (int)
  - `taker_thr`: default=0.03, low=0.01, high=0.08 (float)
- **适用状态**: `动量异质爆发期`
- **失效条件**: `震荡收敛市无主动性`
- **注册插件**: `trading/agent/signals_custom/taker_structural_breakout_v1_v1.py`

#### 【FactorCard】`taker_surge_breakout_v1`
- **公式/逻辑**: 主动买卖量差z-score尖峰=真实资金涌入,叠加CVD同向与突破确认方向
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=50, low=20, high=100 (int)
  - `mult`: default=2.5, low=1.5, high=4.0 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `放量动能脉冲启动`
- **失效条件**: `缩量假突破`
- **注册插件**: `trading/agent/signals_custom/taker_surge_breakout_v1.py`

#### 【FactorCard】`taker_sweep_divergence_v1`
- **公式/逻辑**: 价格刺穿近期高低点扫流动性，但CVD未同向创新(背离)=假突破猎杀，反向吃回摆
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=120 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `区间震荡市(range regime)，流动性扫荡后均值回归`
- **失效条件**: `强趋势突破市，扫荡后价格不回摆直接延续`
- **注册插件**: `trading/agent/signals_custom/taker_sweep_divergence_v1.py`

#### 【FactorCard】`taker_sweep_reclaim_v1`
- **公式/逻辑**: 扫荡止损猎杀后主动买盘回流确认反转，窄止损截断假信号
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=24, low=8, high=60 (int)
  - `taker_frac`: default=0.12, low=0.05, high=0.3 (float)
- **适用状态**: `区间震荡边缘流动性扫荡`
- **失效条件**: `真突破放量延续(收回失败)`
- **注册插件**: `trading/agent/signals_custom/taker_sweep_reclaim_v1.py`

#### 【FactorCard】`taker_sweep_reject_v1`
- **公式/逻辑**: 价格扫新低但主动买流与CVD回升=空头流动性被吸收，反转做多
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
- **适用状态**: `流动性扫荡后反转（区间震荡/吸筹末期）`
- **失效条件**: `强趋势单边市，扫荡后不回`
- **注册插件**: `trading/agent/signals_custom/taker_sweep_reject_v1.py`

#### 【FactorCard】`taker_sweep_rejection_v1`
- **公式/逻辑**: 长下影+当根主动买量占比极高=杠杆扫损后被吸筹，taker_delta确认非假破，窄损吃反弹
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `delta_thr`: default=0.15, low=0.05, high=0.4 (float)
- **适用状态**: `插针扫损后主动买盘反向涌入的拒绝位`
- **失效条件**: `影线无方向性主动流配合（delta中性）的毛刺`
- **注册插件**: `trading/agent/signals_custom/taker_sweep_rejection_v1.py`

#### 【FactorCard】`taker_sweep_reversal_v1_v1`
- **公式/逻辑**: 主动买卖量急转反转为流动性抽空信号，抓机构扫尾
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `sw`: default=3, low=2, high=10 (int)
  - `t`: default=2.5, low=1.5, high=5.0 (float)
  - `mm`: default=5, low=1, high=20 (int)
- **适用状态**: `orderflow_imbalance`
- **失效条件**: `低波段震荡无动能`
- **注册插件**: `trading/agent/signals_custom/taker_sweep_reversal_v1_v1.py`

#### 【FactorCard】`taker_sweep_vol_expansion_v1`
- **公式/逻辑**: 放量+主动买量确认+CVD方向发散,吃高波动扩张突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=10, low=5, high=30 (int)
  - `vol_mult`: default=1.5, low=1.2, high=3.0 (float)
  - `cvd_thr`: default=0.02, low=0.01, high=0.06 (float)
- **适用状态**: `vol_expand`
- **失效条件**: `震荡市中频繁假突破`
- **注册插件**: `trading/agent/signals_custom/taker_sweep_vol_expansion_v1.py`

#### 【FactorCard】`taker_thrust_break_v1`
- **公式/逻辑**: 成交量尖峰+主动买卖流方向性激增+突破近期区间，识别真突破顺势切入，放开止盈让利润奔跑
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `vol_mult`: default=2.0, low=1.3, high=4.0 (float)
  - `taker_thr`: default=0.15, low=0.05, high=0.5 (float)
- **适用状态**: `放量动量脉冲突破初始段`
- **失效条件**: `低波动无量配合的毛刺`
- **注册插件**: `trading/agent/signals_custom/taker_thrust_break_v1.py`

#### 【FactorCard】`taker_thrust_breakout_v1_v1`
- **公式/逻辑**: 唐奇安突破+主动买量超均值m倍+CVD同向激增=真突破确认，吃爆发主升浪，避免无量假突破洗损
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
  - `td_mult`: default=2.0, low=1.0, high=5.0 (float)
- **适用状态**: `波动扩张突破初期`
- **失效条件**: `缩量毛刺假突破（taker无同向确认）`
- **注册插件**: `trading/agent/signals_custom/taker_thrust_breakout_v1_v1.py`

#### 【FactorCard】`taker_thrust_confirm_v1`
- **公式/逻辑**: 主动买卖流尖峰+突破前高+CVP同向=真突破确认,顺势切入让利润奔跑
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
  - `thrust`: default=2.0, low=1.0, high=5.0 (float)
- **适用状态**: `波动率扩张初期动量脉冲`
- **失效条件**: `低波动横盘无方向性主动流`
- **注册插件**: `trading/agent/signals_custom/taker_thrust_confirm_v1.py`

#### 【FactorCard】`taker_vwap_squeeze_breakout_v1`
- **公式/逻辑**: 波动率压缩+放量+主动买卖流同向确认=高概率突破启动点，窄止损+宽止盈
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
  - `squeeze_thr`: default=0.8, low=0.5, high=1.2 (float)
- **适用状态**: `波动率压缩期+方向性资金流`
- **失效条件**: `宽幅震荡无方向性`
- **注册插件**: `trading/agent/signals_custom/taker_vwap_squeeze_breakout_v1.py`

#### 【FactorCard】`taker_wick_absorp_v1`
- **公式/逻辑**: 长下影+主动卖量枯竭=多头拒绝下跌,同向共振进场吃爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.2, high=4.0 (float)
  - `taker_thr`: default=0.2, low=0.05, high=0.5 (float)
- **适用状态**: `波动扩张初期/恐慌插针拒绝`
- **失效条件**: `趋势流畅无影线单边推进`
- **注册插件**: `trading/agent/signals_custom/taker_wick_absorp_v1.py`

#### 【FactorCard】`taker_wick_rejection_v1`
- **公式/逻辑**: 长下/上影线=多空拒绝，配合当根主动买卖流反向(taker_delta背离)确认假突破，放量过滤假信号
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=50, low=20, high=150 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `vol_mult`: default=1.5, low=1.0, high=4.0 (float)
- **适用状态**: `波动率扩张初期长影线拒绝`
- **失效条件**: `窄幅横盘无方向、影线噪声频发`
- **注册插件**: `trading/agent/signals_custom/taker_wick_rejection_v1.py`

#### 【FactorCard】`thrust_break_cvd_v1`
- **公式/逻辑**: 短周期动量急剧爆发(均幅倍数)+CVD同向激增确认真脉冲，放开止盈奔跑
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
  - `mult`: default=2.5, low=1.5, high=5.0 (float)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `放量动量脉冲启动初期`
- **失效条件**: `低波动无序毛刺、无CVD配合的假突破`
- **注册插件**: `trading/agent/signals_custom/thrust_break_cvd_v1.py`

#### 【FactorCard】`thrust_exhaustion_fade_v1`
- **公式/逻辑**: 巨量窄幅+资金流背离=抛压耗竭，反向吃反转脉冲，捕捉恐慌反弹赔率
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `vol_win`: default=20, low=5, high=60 (int)
  - `vol_ratio`: default=2.0, low=1.2, high=4.0 (float)
  - `cvd`: default=0.1, low=0.02, high=0.4 (float)
- **适用状态**: `放量滞涨/派发末端`
- **失效条件**: `真实放量突破延续`
- **注册插件**: `trading/agent/signals_custom/thrust_exhaustion_fade_v1.py`

#### 【FactorCard】`trend_cvd_confirm_v1`
- **公式/逻辑**: gate=价格突破N-bar高低点(方向) + filter=CVD同向且主动买/卖流确认，压掉无资金流配合的假突破，只在趋势态出手吃主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
  - `taker_thr`: default=0.1, low=0.02, high=0.4 (float)
- **适用状态**: `trend_up/trend_down 趋势态（state_edge PF=2.12/1.93为正期望区）`
- **失效条件**: `vol_squeeze/vol_expand 无方向压缩震荡（PF<1，假突破频发）`
- **注册插件**: `trading/agent/signals_custom/trend_cvd_confirm_v1.py`

#### 【FactorCard】`trend_flow_resonance_v1`
- **公式/逻辑**: N根价格趋势方向+CVD同向净流入滑动共振，只在真实资金流推动的趋势态出手，压掉无flow配合的假突破，契合state_edge趋势态正期望
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `window`: default=60, low=20, high=200 (int)
  - `conf`: default=12, low=5, high=40 (int)
  - `cvd_thr`: default=0.04, low=0.02, high=0.06 (float)
- **适用状态**: `趋势态(trend_up/trend_down, PF>1.3)`
- **失效条件**: `震荡压缩态(vol_squeeze/vol_expand)无方向流`
- **注册插件**: `trading/agent/signals_custom/trend_flow_resonance_v1.py`

#### 【FactorCard】`trend_pullback_volume_confirm_v1`
- **公式/逻辑**: 趋势方向+回调低量+反弹放量+CVD同向=机构在回调中吸筹后二次启动
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=15, high=80 (int)
  - `vol_mult`: default=1.5, low=1.1, high=2.5 (float)
- **适用状态**: `强趋势中回调/反弹末端`
- **失效条件**: `无明确趋势的震荡市MA反复穿越`
- **注册插件**: `trading/agent/signals_custom/trend_pullback_volume_confirm_v1.py`

#### 【FactorCard】`value_area_cvd_migration_v1_v1`
- **公式/逻辑**: 价值区代表机构成交集中区，价格离区且主动流反向=不平衡修复，高胜率均值回归
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `va_len`: default=48, low=24, high=120 (int)
  - `z`: default=1.5, low=1.0, high=2.5 (float)
  - `cvd_lb`: default=12, low=6, high=36 (int)
- **适用状态**: `价格偏离成交量价值区后CVD确认回归`
- **失效条件**: `单边趋势价值区单向扩张不回归`
- **注册插件**: `trading/agent/signals_custom/value_area_cvd_migration_v1_v1.py`

#### 【FactorCard】`value_area_edge_rejection_v1`
- **公式/逻辑**: 真正的成交密集区（Volume Profile/VPVR）必须由价格分箱成交量直方图刻画。系统现有 value_area_* 用成交量加权布林(均值±z·标准差)，是单峰矩统计，数学上无法表达多峰分布，故把 POC/VAH/VAL 拟合成一条带状而非真实密集区。本因子按 bins 分箱累计成交量求 POC，再从 POC 双向扩张至累计 va_frac(70%) 得 VAH/VAL，构成真正的价值区边界；上沿被刺破但收回=供给压制做空，下沿被刺破但收回=需求托举做多。形态确认为已闭合 bar，无前视。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=96, low=24, high=240 (int)
  - `bins`: default=24, low=6, high=60 (int)
  - `stride`: default=8, low=1, high=64 (int)
  - `va_frac`: default=0.7, low=0.5, high=0.9 (float)
  - `pierce`: default=0.2, low=0.05, high=0.6 (float)
- **适用状态**: `区间震荡/均值回归市；价值区内成交密集、上下沿为公认的供需分界`
- **失效条件**: `单边强趋势放量突破且不回撤（价值区被整体甩开）；或成交极清淡致价值区无意义`
- **注册插件**: `trading/agent/signals_custom/value_area_edge_rejection_v1.py`

#### 【FactorCard】`value_area_migration_v1`
- **公式/逻辑**: D-014附带审查点名的Volume Profile/价值区方向落地：滚动成交量加权价值区(VWAP±z·σ)，区外扫掠后当根收回=向价值均值回归；纯OHLCV五参签名，与订单流/CVD插件族结构性不相关，回应D-016①/D-019新结构强制令。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=96, low=48, high=240 (int)
  - `z_enter`: default=1.7, low=1.2, high=2.5 (float)
  - `max_hold`: default=24, low=8, high=96 (int)
- **适用状态**: `震荡区间内价格离开成交量价值区后的回收迁移段`
- **失效条件**: `放量单边趋势确立、价格离开价值区后不回归（趋势市该结构必然磨损，禁用）`
- **注册插件**: `trading/agent/signals_custom/value_area_migration_v1.py`

#### 【FactorCard】`velocity_exhaustion_flip_v1`
- **公式/逻辑**: 单方向动量极化(>85%同向bar)+长影线拒绝+反向突破近期极值=经典动量耗竭反转，不追末段趋势
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lb`: default=20, low=10, high=60 (int)
  - `sig`: default=5, low=3, high=15 (int)
  - `oc`: default=0.6, low=0.4, high=0.85 (float)
  - `th`: default=0.85, low=0.75, high=0.95 (float)
- **适用状态**: `趋势末端动量耗竭`
- **失效条件**: `强趋势延续期`
- **注册插件**: `trading/agent/signals_custom/velocity_exhaustion_flip_v1.py`

#### 【FactorCard】`velocity_slowdown_reversal_v1`
- **公式/逻辑**: 一阶导(速度)为正但二阶导(加速度)转负=上升动量正在减速，趋势即将耗竭反转。纯价格微分结构，无需额外指标。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `vel_lookback`: default=20, low=5, high=50 (int)
  - `accel_lookback`: default=5, low=2, high=15 (int)
  - `slowdown_thresh`: default=0.3, low=0.1, high=0.7 (float)
  - `cooldown`: default=5, low=2, high=15 (int)
- **适用状态**: `趋势运行中后段，动量开始衰减`
- **失效条件**: `强趋势主升/主跌段（二阶导仍正/负）`
- **注册插件**: `trading/agent/signals_custom/velocity_slowdown_reversal_v1.py`

#### 【FactorCard】`vol_absorb_cvd_follow_v1`
- **公式/逻辑**: 放量却极小实体=冰山/大单吸收，taker与CVD同向确认后跟随方向，吃吸收后的趋势启动
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=80 (int)
  - `vol_mult`: default=2.5, low=1.5, high=5.0 (float)
  - `max_body`: default=0.003, low=0.001, high=0.01 (float)
  - `cvd_thr`: default=0.025, low=0.01, high=0.06 (float)
- **适用状态**: `大单吸收区（巨量成交换手但价格不推进）`
- **失效条件**: `吸收区被有效击穿且伴随放量延续`
- **注册插件**: `trading/agent/signals_custom/vol_absorb_cvd_follow_v1.py`

#### 【FactorCard】`vol_break_flow_confirm_v1`
- **公式/逻辑**: 真实波动扩张突破需主动流+CVD同向才确认，过滤vol_squeeze/vol_expand中的假突破慢性失血
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=40, low=20, high=100 (int)
  - `vol_mult`: default=2.0, low=1.3, high=3.5 (float)
  - `cvd_thr`: default=0.025, low=0.02, high=0.06 (float)
- **适用状态**: `波动率压缩后扩张突破初期`
- **失效条件**: `假突破型脉冲后CVD快速回中性`
- **注册插件**: `trading/agent/signals_custom/vol_break_flow_confirm_v1.py`

#### 【FactorCard】`vol_breakout_cvd_v1`
- **公式/逻辑**: 波动率扩张+布林突破+CVD确认三重共振，捕捉爆发主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=20, low=10, high=50 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.08 (float)
- **适用状态**: `vol_expand`
- **失效条件**: `vol_squeeze或trend_up状态`
- **注册插件**: `trading/agent/signals_custom/vol_breakout_cvd_v1.py`

#### 【FactorCard】`vol_climax_cvd_divergence_v1`
- **公式/逻辑**: 巨量创新高但CVD未同步走高=主动性买盘枯竭背离，反向抓脉冲衰竭反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `vol_window`: default=20, low=5, high=100 (int)
  - `vol_mult`: default=2.5, low=1.5, high=5.0 (float)
- **适用状态**: `放量脉冲后量价背离（ exhaustion）`
- **失效条件**: `持续放量趋势延续、CVD与价格同向不背离`
- **注册插件**: `trading/agent/signals_custom/vol_climax_cvd_divergence_v1.py`

#### 【FactorCard】`vol_climax_delta_flip_v1`
- **公式/逻辑**: 成交量尖峰+主动买卖delta方向翻转=主力派发/吸筹耗竭，逆向极窄止损抓反转脉冲
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=60 (int)
  - `vol_mult`: default=2.5, low=1.5, high=5.0 (float)
- **适用状态**: `动量脉冲顶部/底部耗竭（放量极端后反转）`
- **失效条件**: `趋势延续中放量继续同向（无耗竭）`
- **注册插件**: `trading/agent/signals_custom/vol_climax_delta_flip_v1.py`

#### 【FactorCard】`vol_climax_reversal_v1`
- **公式/逻辑**: 异常放量+长反向影线=多空衰竭节点，吃恐慌插针反弹的爆发赔率
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `vol_mult`: default=2.5, low=1.0, high=5.0 (float)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `情绪极端放量见顶/底`
- **失效条件**: `放量后趋势延续无反向影线`
- **注册插件**: `trading/agent/signals_custom/vol_climax_reversal_v1.py`

#### 【FactorCard】`vol_climax_revert_v1`
- **公式/逻辑**: 放量长下影=抛压耗尽，恐慌极值均值反弹，专吃高盈亏比插针
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `vol_lookback`: default=20, low=5, high=80 (int)
  - `vol_mult`: default=2.5, low=1.5, high=5.0 (float)
  - `wick_ratio`: default=1.8, low=1.0, high=4.0 (float)
- **适用状态**: `恐慌放量抛售尾段`
- **失效条件**: `缩量阴跌无放量`
- **注册插件**: `trading/agent/signals_custom/vol_climax_revert_v1.py`

#### 【FactorCard】`vol_coil_breakout_v1`
- **公式/逻辑**: 压缩后扩张突破+CVD同向=真突破确认，放开止盈追踪吃主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `width`: default=0.6, low=0.3, high=0.9 (float)
- **适用状态**: `波动率压缩末期爆发`
- **失效条件**: `长期低波动横盘无突破`
- **注册插件**: `trading/agent/signals_custom/vol_coil_breakout_v1.py`

#### 【FactorCard】`vol_coil_cvd_break_v1`
- **公式/逻辑**: 波动率挤压（近窗标准差骤降）后方向突破且cvd确认，捕捉压缩爆发主升浪；需跨多OOS窗验证PF稳定（c529）
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `window`: default=20, low=10, high=60 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
  - `coil_ratio`: default=0.5, low=0.3, high=0.8 (float)
- **适用状态**: `波动率压缩末期→扩张过渡（vol_squeeze/vol_expand）`
- **失效条件**: `假突破：波动率未如期扩张、cvd背离`
- **注册插件**: `trading/agent/signals_custom/vol_coil_cvd_break_v1.py`

#### 【FactorCard】`vol_coil_cvd_thrust_v1`
- **公式/逻辑**: 低波动蓄力后放量扫荡突破，仅当taker与CVD同向确认才入场，过滤假突破，抓真爆发主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
  - `ks`: default=3, low=2, high=10 (int)
  - `coil`: default=0.6, low=0.3, high=0.9 (float)
- **适用状态**: `波动率压缩末期向扩张过渡（vol_squeeze→vol_expand）`
- **失效条件**: `假突破：扫荡后CVD未同向发散，回中性区`
- **注册插件**: `trading/agent/signals_custom/vol_coil_cvd_thrust_v1.py`

#### 【FactorCard】`vol_coil_thrust_v1`
- **公式/逻辑**: 波动率压缩后被放量突破，须CVD方向性推力确认才是真突破而非毛刺
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
  - `compress`: default=0.6, low=0.4, high=0.8 (float)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `低波动压缩末期向高波动扩张过渡`
- **失效条件**: `假突破型扩张，CVD未同向发散`
- **注册插件**: `trading/agent/signals_custom/vol_coil_thrust_v1.py`

#### 【FactorCard】`vol_compress_break_v1`
- **公式/逻辑**: 滚动波动率降至历史低分位=挤压，放量突破且taker同向=真突破，吃主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `window`: default=20, low=10, high=60 (int)
  - `comp_ratio`: default=0.6, low=0.3, high=0.9 (float)
  - `mult`: default=1.5, low=1.0, high=3.0 (float)
- **适用状态**: `波动率压缩末期向扩张切换`
- **失效条件**: `长期高波动无压缩，或假突破后波动率未放大`
- **注册插件**: `trading/agent/signals_custom/vol_compress_break_v1.py`

#### 【FactorCard】`vol_compress_delta_burst_v1`
- **公式/逻辑**: 布林带宽处于近期低位(压缩)且价格带外突破+cvd同向确认=真突破,吃vol_expand爆发主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `bb`: default=20, low=5, high=100 (int)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
  - `sq_n`: default=30, low=10, high=100 (int)
- **适用状态**: `波动率压缩→扩张转换(vol_squeeze→vol_expand)`
- **失效条件**: `持续高波动无压缩、假突破频繁`
- **注册插件**: `trading/agent/signals_custom/vol_compress_delta_burst_v1.py`

#### 【FactorCard】`vol_compress_taker_burst_v1`
- **公式/逻辑**: 布林压缩后taker主动流脉冲确认方向突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `window`: default=20, low=5, high=60 (int)
  - `base`: default=100, low=30, high=300 (int)
  - `squeeze_ratio`: default=0.5, low=0.3, high=0.8 (float)
- **适用状态**: `波动率压缩末期向扩张过渡`
- **失效条件**: `长期高波动无压缩`
- **注册插件**: `trading/agent/signals_custom/vol_compress_taker_burst_v1.py`

#### 【FactorCard】`vol_compression_orderflow_v1_v1`
- **公式/逻辑**: ATR分位BB压缩检测波动蓄能+放量orderflow主动流入确认方向=捕捉爆发主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `squeeze_thr`: default=0.2, low=0.05, high=0.4 (float)
  - `vol_mult`: default=1.8, low=1.2, high=3.0 (float)
- **适用状态**: `低波动压缩末期→波动扩张初期`
- **失效条件**: `持续高波动无压缩期`
- **注册插件**: `trading/agent/signals_custom/vol_compression_orderflow_v1_v1.py`

#### 【FactorCard】`vol_cvd_breakout_v1`
- **公式/逻辑**: 放量突破且CVD同向激增=真突破确认，顺势放开止盈让利润奔跑
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=80 (int)
  - `vol_mult`: default=2.5, low=1.5, high=5.0 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `波动率扩张初期(放量突破)`
- **失效条件**: `无量毛刺或CVD反向`
- **注册插件**: `trading/agent/signals_custom/vol_cvd_breakout_v1.py`

#### 【FactorCard】`vol_cvd_squeeze_break_v1`
- **公式/逻辑**: BB压缩+ATR扩张三重共振，CVD确认真突破方向，捕捉压缩释放主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=40 (int)
  - `squeeze_thr`: default=0.015, low=0.008, high=0.04 (float)
- **适用状态**: `vol_squeeze→vol_expand过渡期`
- **失效条件**: `持续高波动无压缩态`
- **注册插件**: `trading/agent/signals_custom/vol_cvd_squeeze_break_v1.py`

#### 【FactorCard】`vol_cvd_squeeze_confirm_v1`
- **公式/逻辑**: 波动压缩后假突破被CVD+量价双重否决→真突破才入场，7参完整链路
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=50, low=20, high=100 (int)
  - `wick_ratio`: default=1.5, low=1.0, high=3.0 (float)
  - `obv_ratio`: default=1.5, low=1.2, high=3.0 (float)
  - `cvd_thresh`: default=0.05, low=0.01, high=0.4 (float)
- **适用状态**: `波动压缩→释放过渡期`
- **失效条件**: `无压缩的噪声横盘(假信号密集)`
- **注册插件**: `trading/agent/signals_custom/vol_cvd_squeeze_confirm_v1.py`

#### 【FactorCard】`vol_cvd_squeeze_release_v1`
- **公式/逻辑**: 区间振幅压缩后扩张且CVD同向=挤压爆发吃主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=8, high=60 (int)
  - `expand`: default=1.5, low=1.2, high=3.0 (float)
  - `cvd_thr`: default=0.02, low=0.01, high=0.05 (float)
- **适用状态**: `波动率压缩后释放`
- **失效条件**: `假突破(放量后迅速回区间)`
- **注册插件**: `trading/agent/signals_custom/vol_cvd_squeeze_release_v1.py`

#### 【FactorCard】`vol_delta_squeeze_ignition_v1`
- **公式/逻辑**: 成交量+CVD双重压缩后首根放量+Delta定向=挤压点燃瞬间，捕捉主升浪起爆点
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=15, high=80 (int)
  - `vol_pctile`: default=0.6, low=0.4, high=0.8 (float)
  - `cvd_compress`: default=0.3, low=0.15, high=0.5 (float)
- **适用状态**: `波动率挤压/量能CVD双压缩`
- **失效条件**: `量能放大但CVD不跟随/假突破`
- **注册插件**: `trading/agent/signals_custom/vol_delta_squeeze_ignition_v1.py`

#### 【FactorCard】`vol_delta_thrust_v1`
- **公式/逻辑**: 量能骤增+主动买卖同向=动量脉冲真启动，敏捷抓取
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `vol_mult`: default=2.5, low=1.5, high=5.0 (float)
- **适用状态**: `动量脉冲爆发段`
- **失效条件**: `低波动无序震荡`
- **注册插件**: `trading/agent/signals_custom/vol_delta_thrust_v1.py`

#### 【FactorCard】`vol_expand_breakout_cvd_v1`
- **公式/逻辑**: 波动扩张+主动买盘确认顺势追突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `n`: default=50, low=20, high=120 (int)
  - `m`: default=20, low=10, high=60 (int)
  - `expand_ratio`: default=1.4, low=1.1, high=2.0 (float)
  - `cvd_thr`: default=0.04, low=0.02, high=0.06 (float)
- **适用状态**: `波动率扩张趋势市(vol_expand状态)`
- **失效条件**: `波动率骤降压缩市`
- **注册插件**: `trading/agent/signals_custom/vol_expand_breakout_cvd_v1.py`

#### 【FactorCard】`vol_expand_breakout_v1`
- **公式/逻辑**: 纯OHLCV runway-safe结构：识别区间压缩后放量突破边界，捕捉波动率扩张主升浪，放开止盈让利润奔跑
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=80 (int)
  - `compress`: default=0.6, low=0.4, high=0.9 (float)
- **适用状态**: `波动率压缩后扩张过渡期`
- **失效条件**: `持续窄幅无突破`
- **注册插件**: `trading/agent/signals_custom/vol_expand_breakout_v1.py`

#### 【FactorCard】`vol_expand_breakout_v2`
- **公式/逻辑**: 当根振幅远超近期均值(波动扩张)且主动流与CVD同向确认，捕捉突破延续
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=60 (int)
  - `range_mult`: default=1.8, low=1.2, high=3.0 (float)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `波动率由压缩转向扩张`
- **失效条件**: `假突破(波动率扩张但方向错)`
- **注册插件**: `trading/agent/signals_custom/vol_expand_breakout_v2.py`

#### 【FactorCard】`vol_expand_cvd_break_v1`
- **公式/逻辑**: 波动率骤扩且CVD同向激增=真突破确认,顺势吃主升浪(只做vol_expand态)
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=60 (int)
  - `expand_mult`: default=1.8, low=1.3, high=3.0 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `波动率扩张(vol_expand)`
- **失效条件**: `低波动横盘无方向`
- **注册插件**: `trading/agent/signals_custom/vol_expand_cvd_break_v1.py`

#### 【FactorCard】`vol_expand_cvd_breakout_v1_v1`
- **公式/逻辑**: 波动率扩张突破+资金流同向确认=真突破，过滤毛刺假突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `range_mult`: default=2.2, low=1.5, high=4.0 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `波动率扩张初期(vol_expand)`
- **失效条件**: `窄幅横盘无方向放量`
- **注册插件**: `trading/agent/signals_custom/vol_expand_cvd_breakout_v1_v1.py`

#### 【FactorCard】`vol_expand_cvd_thrust_v1`
- **公式/逻辑**: 波动放大(振幅中位数倍数突破)+CVD同向发散确认真突破,顺势吃爆发主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=20, high=100 (int)
  - `sq_thr`: default=0.5, low=0.3, high=0.8 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `波动扩张初期(vol_expand)`
- **失效条件**: `窄幅横盘无方向波动`
- **注册插件**: `trading/agent/signals_custom/vol_expand_cvd_thrust_v1.py`

#### 【FactorCard】`vol_expand_fade_cvd_v1`
- **公式/逻辑**: 波动扩张+CVD背离=假突破衰竭，反向均值回归吃回撤
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `short`: default=20, low=10, high=60 (int)
  - `long`: default=60, low=30, high=120 (int)
  - `ex_thr`: default=1.5, low=1.2, high=3.0 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `波动率骤扩张但资金流未确认（假突破）`
- **失效条件**: `放量伴随CVD同向激增的真突破`
- **注册插件**: `trading/agent/signals_custom/vol_expand_fade_cvd_v1.py`

#### 【FactorCard】`vol_expand_flow_continue_v1`
- **公式/逻辑**: 波动率从压缩扩张时顺势跟进，且要求CVD同向流确认方向，捕捉主升/主跌浪，避免震荡市持续失血
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `window`: default=60, low=20, high=200 (int)
  - `flow`: default=12, low=5, high=40 (int)
  - `expand_mult`: default=1.8, low=1.3, high=3.0 (float)
  - `cvd_thr`: default=0.04, low=0.02, high=0.06 (float)
- **适用状态**: `波动率扩张初期(vol_expand)`
- **失效条件**: `窄幅横盘(波动未放大)`
- **注册插件**: `trading/agent/signals_custom/vol_expand_flow_continue_v1.py`

#### 【FactorCard】`vol_expand_momentum_cvd_v1`
- **公式/逻辑**: 波动率扩张突破+CVD同向激增=真突破确认，趋势段吃3:1以上
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `expand_ratio`: default=1.5, low=1.1, high=3.0 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `波动率扩张初期(Vol_Expand)`
- **失效条件**: `窄幅横盘无方向`
- **注册插件**: `trading/agent/signals_custom/vol_expand_momentum_cvd_v1.py`

#### 【FactorCard】`vol_expand_momentum_trap_v1`
- **公式/逻辑**: 波动率扩张+收盘突破前高/低+CVD方向确认，捕捉动量爆发但拒绝震荡市假突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=40 (int)
  - `atr_lookback`: default=14, low=5, high=30 (int)
- **适用状态**: `波动率扩张初期/动量爆发`
- **失效条件**: `波动率收缩/无方向性突破`
- **注册插件**: `trading/agent/signals_custom/vol_expand_momentum_trap_v1.py`

#### 【FactorCard】`vol_expand_taker_breakout_v1`
- **公式/逻辑**: vol_state扩张为主指标 + 主动买卖流(taker)与CVD双确认，捕捉挤压释放后的真实方向突破而非毛刺
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=24, low=10, high=60 (int)
  - `range_mult`: default=2.0, low=1.5, high=3.5 (float)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
  - `taker_thr`: default=0.05, low=0.01, high=0.3 (float)
- **适用状态**: `波动率扩张初期(vol_expand + 强CVD同向确认，把raw vol_expand负EV过滤成正EV)`
- **失效条件**: `窄幅横盘无放量（range未扩张），或CVD背离反向`
- **注册插件**: `trading/agent/signals_custom/vol_expand_taker_breakout_v1.py`

#### 【FactorCard】`vol_expand_taker_thrust_v1`
- **公式/逻辑**: 波动率扩张+主动买占比高+CVD同向=真突破确认，顺向吃主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=24, low=10, high=80 (int)
  - `range_mult`: default=1.8, low=1.2, high=3.0 (float)
  - `taker_ratio`: default=0.1, low=0.02, high=0.3 (float)
- **适用状态**: `vol_expand 突破初期`
- **失效条件**: `假突破后CVD快速回中性区`
- **注册插件**: `trading/agent/signals_custom/vol_expand_taker_thrust_v1.py`

#### 【FactorCard】`vol_expand_thrust_flow_v1`
- **公式/逻辑**: 波动扩张+放量脉冲+主动买流确认=真突破动量，放开止盈跑趋势
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
  - `vol_mult`: default=2.0, low=1.2, high=4.0 (float)
  - `thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `波动扩张初期(vol_expand状态)`
- **失效条件**: `高波动延续中波动率信号失真`
- **注册插件**: `trading/agent/signals_custom/vol_expand_thrust_flow_v1.py`

#### 【FactorCard】`vol_expansion_delta_thrust_v1`
- **公式/逻辑**: 量能与波幅同步扩张且主动流同向=动量爆发真信号，配合窄止损放开止盈吃整段
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `vol_win`: default=20, low=5, high=60 (int)
  - `mult`: default=1.8, low=1.2, high=4.0 (float)
  - `mom`: default=5, low=2, high=20 (int)
- **适用状态**: `动量脉冲/波动率扩张启动`
- **失效条件**: `低波动毛刺期(量能未放大)`
- **注册插件**: `trading/agent/signals_custom/vol_expansion_delta_thrust_v1.py`

#### 【FactorCard】`vol_expansion_momentum_v1`
- **公式/逻辑**: 价格+ATR+成交量三重加速=趋势爆发确认，吃整段主升浪不做小止盈
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `accel_lb`: default=10, low=3, high=30 (int)
  - `accel_th`: default=0.03, low=0.01, high=0.1 (float)
- **适用状态**: `波动率压缩后扩张初期`
- **失效条件**: `低波动横盘`
- **注册插件**: `trading/agent/signals_custom/vol_expansion_momentum_v1.py`

#### 【FactorCard】`vol_pin_exhaustion_v1`
- **公式/逻辑**: 放量长上影收跌=多头耗竭顶部，放量长下影收涨=空头耗竭底部，极致情绪反向开仓
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `vol_ratio`: default=2.0, low=1.2, high=4.0 (float)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `极度恐慌/狂热放量极点`
- **失效条件**: `放量后持续单向推进无拒绝`
- **注册插件**: `trading/agent/signals_custom/vol_pin_exhaustion_v1.py`

#### 【FactorCard】`vol_price_breakout_confirm_v1`
- **公式/逻辑**: 价格突破N周期区间+成交量超均量ratio倍确认真突破，用ATR过滤噪声；高盈亏比来自突破后惯性延伸
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `vol_lookback`: default=20, low=10, high=40 (int)
  - `vol_ratio`: default=1.5, low=1.2, high=3.0 (float)
  - `atr_lb`: default=14, low=7, high=21 (int)
- **适用状态**: `波动压缩后放量突破`
- **失效条件**: `缩量横盘假突破`
- **注册插件**: `trading/agent/signals_custom/vol_price_breakout_confirm_v1.py`

#### 【FactorCard】`vol_spike_pullback_v1`
- **公式/逻辑**: 成交暴增但价格暂时回撤，且流向仍支持趋势时抓取回调转折入场
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=20, low=10, high=50 (int)
  - `ratio`: default=3.0, low=2.0, high=5.0 (float)
- **适用状态**: `放量回调入场`
- **失效条件**: `放量持续趋势延续不回调`
- **注册插件**: `trading/agent/signals_custom/vol_spike_pullback_v1.py`

#### 【FactorCard】`vol_squeeze_breakout_cvd_v1`
- **公式/逻辑**: 挤压后CVD同向放量突破=真突破,极窄止损抓爆发主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `window`: default=30, low=10, high=100 (int)
  - `squeeze`: default=0.012, low=0.005, high=0.03 (float)
  - `k`: default=2.0, low=1.0, high=4.0 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `波动率挤压末期向扩张过渡(vol_squeeze→vol_expand)`
- **失效条件**: `持续窄幅无突破放量`
- **注册插件**: `trading/agent/signals_custom/vol_squeeze_breakout_cvd_v1.py`

#### 【FactorCard】`vol_squeeze_breakout_cvd_v2`
- **公式/逻辑**: 布林式压缩后放量突破，须CVD同向确认才是真突破，截断假突破亏损
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `short`: default=10, low=5, high=30 (int)
  - `long`: default=40, low=20, high=100 (int)
  - `frac`: default=0.5, low=0.2, high=0.8 (float)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `波动率压缩末端突破`
- **失效条件**: `假突破CVD不确认方向`
- **注册插件**: `trading/agent/signals_custom/vol_squeeze_breakout_cvd_v2.py`

#### 【FactorCard】`vol_squeeze_breakout_cvd_v3`
- **公式/逻辑**: 波动率压缩后突破+CVD方向确认+放量共振，过滤假突破，精准捕捉爆发主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=60 (int)
  - `cvd_threshold`: default=0.03, low=0.01, high=0.08 (float)
- **适用状态**: `波动率压缩末期→扩张初期`
- **失效条件**: `震荡市无压缩结构/趋势已充分展开`
- **注册插件**: `trading/agent/signals_custom/vol_squeeze_breakout_cvd_v3.py`

#### 【FactorCard】`vol_squeeze_breakout_v1_v1`
- **公式/逻辑**: BB带宽压缩至极值后放量突破，捕捉波动率regime切换的爆发首段
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=40 (int)
  - `squeeze_thr`: default=0.03, low=0.01, high=0.08 (float)
  - `vol_ma`: default=20, low=10, high=40 (int)
- **适用状态**: `波动率压缩→扩张过渡初期`
- **失效条件**: `带宽未压缩或假突破后急速回归`
- **注册插件**: `trading/agent/signals_custom/vol_squeeze_breakout_v1_v1.py`

#### 【FactorCard】`vol_squeeze_breakout_v2`
- **公式/逻辑**: 识别波动率压缩态再突破，cvd_norm确认方向，捕捉挤压后主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `window`: default=30, low=10, high=100 (int)
  - `mult`: default=2.0, low=1.2, high=3.0 (float)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `vol_squeeze压缩后扩张`
- **失效条件**: `波动率持续低位无突破(假突破反复)`
- **注册插件**: `trading/agent/signals_custom/vol_squeeze_breakout_v2.py`

#### 【FactorCard】`vol_squeeze_coil_v1`
- **公式/逻辑**: 短期振幅被压缩进长周期区间内(挤压)+cvd同向=突破爆发前夜扣扳机
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `short`: default=5, low=3, high=20 (int)
  - `long`: default=40, low=20, high=120 (int)
  - `cvd_thr`: default=0.02, low=0.01, high=0.06 (float)
- **适用状态**: `波动率压缩后扩张(vol_squeeze→vol_expand,PF=2.66→6.72)`
- **失效条件**: `窄幅横盘无扩张或cvd未确认方向`
- **注册插件**: `trading/agent/signals_custom/vol_squeeze_coil_v1.py`

#### 【FactorCard】`vol_squeeze_cvd_break_v1`
- **公式/逻辑**: 布林式波动压缩后,CVD同向确认的方向突破才入场,把噪音突破转成压缩释放
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=20, high=80 (int)
  - `sq_ratio`: default=0.6, low=0.4, high=0.9 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `波动率压缩→扩张释放`
- **失效条件**: `带宽未压缩的无序毛刺`
- **注册插件**: `trading/agent/signals_custom/vol_squeeze_cvd_break_v1.py`

#### 【FactorCard】`vol_squeeze_cvd_break_v2`
- **公式/逻辑**: 窗口总跨度小于单根均幅*系数=波动率挤压末段，放量突破且CVD同向激增确认真突破顺势
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=15, high=120 (int)
  - `cvd_thr`: default=0.03, low=0.005, high=0.06 (float)
  - `squeeze_mult`: default=0.6, low=0.3, high=1.0 (float)
- **适用状态**: `低波压缩→扩张过渡(vol_squeeze)`
- **失效条件**: `假突破波动率未如期放大、价格迅速回区间`
- **注册插件**: `trading/agent/signals_custom/vol_squeeze_cvd_break_v2.py`

#### 【FactorCard】`vol_squeeze_cvd_break_v3`
- **公式/逻辑**: 区间压缩（蓄力）后由 cvd_norm 方向确认突破启动，吃膨胀主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=20, high=120 (int)
  - `squeeze_ratio`: default=0.6, low=0.4, high=0.9 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `vol_squeeze→扩张过渡（PF=3.74）`
- **失效条件**: `波动率持续扩张无压缩（无蓄力结构）`
- **注册插件**: `trading/agent/signals_custom/vol_squeeze_cvd_break_v3.py`

#### 【FactorCard】`vol_squeeze_cvd_breakout_v1`
- **公式/逻辑**: 压缩后突破+CVD同向激增=真突破确认，state_edge显示vol_squeeze PF=3.70，放开止盈让利润奔跑
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `波动率压缩末期向扩张过渡（vol_squeeze）`
- **失效条件**: `假突破（突破后迅速回撤，CVD未确认）`
- **注册插件**: `trading/agent/signals_custom/vol_squeeze_cvd_breakout_v1.py`

#### 【FactorCard】`vol_squeeze_cvd_burst_v1`
- **公式/逻辑**: 挤压后放量+CVD同向突破=真突破确认,吃扩张主升浪(PF=3.88)
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=40 (int)
  - `long_win`: default=60, low=40, high=120 (int)
  - `squeeze`: default=0.6, low=0.4, high=0.8 (float)
  - `cvd_thr`: default=0.04, low=0.02, high=0.06 (float)
  - `vol_mult`: default=2.0, low=1.5, high=3.0 (float)
- **适用状态**: `波动率压缩后扩张初期(vol_squeeze→vol_expand)`
- **失效条件**: `假突破(收回区间,波动率未如期扩张)`
- **注册插件**: `trading/agent/signals_custom/vol_squeeze_cvd_burst_v1.py`

#### 【FactorCard】`vol_squeeze_cvd_ignition_v1`
- **公式/逻辑**: 窄幅K线(压缩)+CVD脱离中性轴=积压能量点火,非对称吃主升/主跌
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=10, high=120 (int)
  - `squeeze`: default=0.5, low=0.3, high=0.8 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `波动率压缩末期向扩张过渡`
- **失效条件**: `长期无序宽幅震荡无压缩`
- **注册插件**: `trading/agent/signals_custom/vol_squeeze_cvd_ignition_v1.py`

#### 【FactorCard】`vol_squeeze_cvd_release_v1`
- **公式/逻辑**: 波动率压缩后放量突破+CVD同向确认=真突破，窄止损吃爆发主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `squeeze_ratio`: default=0.7, low=0.4, high=1.1 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `波动压缩末期(Squeeze)向扩张过渡`
- **失效条件**: `高波动无序震荡或假突破频繁`
- **注册插件**: `trading/agent/signals_custom/vol_squeeze_cvd_release_v1.py`

#### 【FactorCard】`vol_squeeze_cvd_thrust_v1`
- **公式/逻辑**: 低波动压缩后放量突破+CVD方向性确认，捕捉主升/主跌爆发浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `short`: default=20, low=10, high=60 (int)
  - `long`: default=60, low=30, high=120 (int)
  - `sq_thr`: default=0.5, low=0.3, high=0.8 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `波动挤压末期向扩张过渡`
- **失效条件**: `波动率持续高位无序震荡、CVD未同向发散`
- **注册插件**: `trading/agent/signals_custom/vol_squeeze_cvd_thrust_v1.py`

#### 【FactorCard】`vol_squeeze_delta_burst_v1`
- **公式/逻辑**: 滚动波动率挤压+主动买流同向确认=真突破，放开止盈跑主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=10, high=120 (int)
  - `band_mult`: default=2.0, low=1.0, high=3.5 (float)
  - `delta_thresh`: default=1.0, low=0.3, high=4.0 (float)
- **适用状态**: `低波动压缩后突破`
- **失效条件**: `带宽未压缩的无序毛刺`
- **注册插件**: `trading/agent/signals_custom/vol_squeeze_delta_burst_v1.py`

#### 【FactorCard】`vol_squeeze_delta_burst_v3_v1`
- **公式/逻辑**: 窄幅压缩后放量突破且CVD同向才出击，捕捉挤压释放的主升/主跌爆发浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=60 (int)
  - `squeeze`: default=0.5, low=0.3, high=0.8 (float)
- **适用状态**: `波动率挤压（布林压缩）后的释放突破`
- **失效条件**: `带宽未压缩的无序毛刺、持续宽幅震荡`
- **注册插件**: `trading/agent/signals_custom/vol_squeeze_delta_burst_v3_v1.py`

#### 【FactorCard】`vol_squeeze_expansion_v1`
- **公式/逻辑**: 布林挤压后放量突破捕捉主升浪，方向随突破给出，窄止损截断假突破让利润奔跑
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=60 (int)
  - `squeeze_ratio`: default=0.6, low=0.3, high=0.9 (float)
  - `expand_mult`: default=2.5, low=1.5, high=5.0 (float)
- **适用状态**: `波动率压缩末期向扩张过渡`
- **失效条件**: `长期窄幅无量、突破后CVD立即反转回中性`
- **注册插件**: `trading/agent/signals_custom/vol_squeeze_expansion_v1.py`

#### 【FactorCard】`vol_squeeze_ignition_v1`
- **公式/逻辑**: 识别波动挤压末端+放量点火+CVD同向确认，捕捉爆发主升浪起点
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=40 (int)
  - `squeeze_ratio`: default=0.5, low=0.3, high=0.7 (float)
  - `ignite_mult`: default=2.0, low=1.3, high=3.0 (float)
  - `cvd_thr`: default=0.02, low=0.01, high=0.06 (float)
- **适用状态**: `波动率压缩转扩张`
- **失效条件**: `长期横盘不爆发`
- **注册插件**: `trading/agent/signals_custom/vol_squeeze_ignition_v1.py`

#### 【FactorCard】`vol_squeeze_launch_v1`
- **公式/逻辑**: 先识别波动率挤压态(状态级gate)，突破须CVD同向激增确认为真突破，杜绝假突破诱杀
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `squeeze`: default=30, low=10, high=60 (int)
  - `compress`: default=0.6, low=0.4, high=0.8 (float)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `vol_squeeze压缩末期向vol_expand过渡`
- **失效条件**: `长期横盘无波动放大`
- **注册插件**: `trading/agent/signals_custom/vol_squeeze_launch_v1.py`

#### 【FactorCard】`vol_squeeze_launch_v1_v1`
- **公式/逻辑**: 挤压后放量突破+CVD同向确认过滤假突破，捕捉主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=5, high=100 (int)
  - `squeeze`: default=0.5, low=0.2, high=0.9 (float)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `波动率压缩末期向扩张过渡`
- **失效条件**: `带宽未压缩的无序毛刺震荡`
- **注册插件**: `trading/agent/signals_custom/vol_squeeze_launch_v1_v1.py`

#### 【FactorCard】`vol_squeeze_momentum_combo_v1`
- **公式/逻辑**: 结合布林带带宽收缩判定低波动陷阱，放量突破+主动买卖流确认为真突破，杜绝假突破伪信号
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=50 (int)
  - `bb_std`: default=2.0, low=1.5, high=3.0 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `波动率压缩→扩张过渡期`
- **失效条件**: `波动率持续低迷未释放，或假突破快速回落`
- **注册插件**: `trading/agent/signals_custom/vol_squeeze_momentum_combo_v1.py`

#### 【FactorCard】`vol_squeeze_momentum_v1`
- **公式/逻辑**: 超低波动后放量突破 = 动量启动信号
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=60, low=30, high=120 (int)
  - `bb_std`: default=0.008, low=0.003, high=0.02 (float)
- **适用状态**: `波动率压缩`
- **失效条件**: `突破后持续大波幅`
- **注册插件**: `trading/agent/signals_custom/vol_squeeze_momentum_v1.py`

#### 【FactorCard】`vol_squeeze_release_v1`
- **公式/逻辑**: 布林带宽降至历史低分位后放量释放,顺动量方向切入吃整段单边(纯K线,跑道立即可用)
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `bb`: default=20, low=10, high=60 (int)
  - `lookback`: default=50, low=20, high=120 (int)
  - `expand_ratio`: default=1.5, low=1.2, high=3.0 (float)
  - `squeeze_f`: default=0.8, low=0.5, high=1.0 (float)
  - `mom`: default=5, low=2, high=20 (int)
- **适用状态**: `波动率压缩→扩张过渡期(vol_expand)`
- **失效条件**: `带宽未压缩时的无序毛刺/假突破`
- **注册插件**: `trading/agent/signals_custom/vol_squeeze_release_v1.py`

#### 【FactorCard】`vol_squeeze_taker_ignition_v1`
- **公式/逻辑**: BB带宽低位(波动率锥低位)后放量扩张且主动买卖流确认方向,吃启动爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
  - `k`: default=2.0, low=1.0, high=4.0 (float)
  - `squeeze_mult`: default=0.8, low=0.5, high=0.95 (float)
- **适用状态**: `波动率压缩未端向扩张过渡(vol_squeeze→vol_expand)`
- **失效条件**: `压缩后继续横盘无量、无taker方向确认`
- **注册插件**: `trading/agent/signals_custom/vol_squeeze_taker_ignition_v1.py`

#### 【FactorCard】`vol_squeeze_taker_thrust_v1`
- **公式/逻辑**: 挤压→释放的瞬间放量+主动流同向冲击，捕捉脉冲起点让利润奔跑
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `len`: default=20, low=10, high=50 (int)
  - `squeeze`: default=0.04, low=0.02, high=0.1 (float)
  - `delta_th`: default=0.2, low=0.05, high=0.5 (float)
  - `vol_mult`: default=1.5, low=1.1, high=3.0 (float)
- **适用状态**: `波动率挤压释放的放量脉冲`
- **失效条件**: `无量毛刺或假突破`
- **注册插件**: `trading/agent/signals_custom/vol_squeeze_taker_thrust_v1.py`

#### 【FactorCard】`vol_squeeze_thrust_v1`
- **公式/逻辑**: 压缩区间放量刺突破=波动率挤压爆发，窄损放盈吃主升浪，对应state_edge vol_squeeze PF=3.81
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `window`: default=30, low=10, high=100 (int)
  - `compress`: default=0.6, low=0.3, high=0.9 (float)
  - `vol_mult`: default=1.5, low=1.1, high=3.0 (float)
- **适用状态**: `波动压缩末期/vol_squeeze`
- **失效条件**: `趋势市持续单向突破`
- **注册插件**: `trading/agent/signals_custom/vol_squeeze_thrust_v1.py`

#### 【FactorCard】`vol_squeeze_thrust_v2`
- **公式/逻辑**: 压缩后放量突破+CVD同向确认=真突破,极窄止损截断假突破,放开止盈吃主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
  - `squeeze_ratio`: default=0.5, low=0.3, high=0.8 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `波动率挤压后扩张初期(vol_squeeze,PF=1.64)`
- **失效条件**: `高波动无序震荡无方向`
- **注册插件**: `trading/agent/signals_custom/vol_squeeze_thrust_v2.py`

#### 【FactorCard】`vol_state_breakout_v1`
- **公式/逻辑**: 波动率扩张突破配合成交量放大，确认真突破
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `vol_percentile`: default=1.5, low=1.2, high=2.0 (float)
- **适用状态**: `波动率扩张期`
- **失效条件**: `波动率收缩期`
- **注册插件**: `trading/agent/signals_custom/vol_state_breakout_v1.py`

#### 【FactorCard】`vol_state_transition_surge_v1_v1`
- **公式/逻辑**: vol_state作为主指标: 当缩量横盘后成交量爆发(vol_ratio>mult)且主动吃货确认方向时进场,这捕捉了震荡→趋势的结构转换
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=14, low=10, high=30 (int)
  - `mult`: default=2.5, low=1.5, high=5.0 (float)
- **适用状态**: `vol_squeeze_to_vol_expand_transition`
- **失效条件**: `volume surge without directional confirmation from taker/cvd`
- **注册插件**: `trading/agent/signals_custom/vol_state_transition_surge_v1_v1.py`

#### 【FactorCard】`vol_taker_sync_breakout_v1`
- **公式/逻辑**: 放量+taker_delta同向+cvd确认=三重过滤真突破，避免假突破陷阱
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `vol_mult`: default=2.0, low=1.5, high=3.0 (float)
- **适用状态**: `波动率扩张初期/真突破确认`
- **失效条件**: `假突破/流动性陷阱`
- **注册插件**: `trading/agent/signals_custom/vol_taker_sync_breakout_v1.py`

#### 【FactorCard】`vol_thrust_cvd_breakout_v1`
- **公式/逻辑**: 放量刺穿近期区间且CVD同向激增=真突破确认，顺势吃主升/主跌浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `vol_mult`: default=1.8, low=1.2, high=3.0 (float)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `波动率扩张初期，放量突破`
- **失效条件**: `低波动无序毛刺或CVD与突破反向(假突破)`
- **注册插件**: `trading/agent/signals_custom/vol_thrust_cvd_breakout_v1.py`

#### 【FactorCard】`vol_thrust_cvd_trend_v1`
- **公式/逻辑**: 放量宽幅K线为gate、CVD斜率同向为filter，双性质信号压假脉冲、抓敏捷动量
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=60 (int)
  - `vol_mult`: default=1.5, low=1.0, high=4.0 (float)
  - `cvd_win`: default=10, low=3, high=50 (int)
  - `rng_thresh`: default=0.01, low=0.005, high=0.05 (float)
- **适用状态**: `放量动量启动段`
- **失效条件**: `缩量毛刺与无流假脉冲`
- **注册插件**: `trading/agent/signals_custom/vol_thrust_cvd_trend_v1.py`

#### 【FactorCard】`vol_thrust_cvd_v1`
- **公式/逻辑**: 成交量突增且主动买流同向确认、价格越过窗口基线=动量脉冲真启动，放开止盈奔跑
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `vol_lb`: default=30, low=10, high=100 (int)
  - `vol_ratio`: default=2.0, low=1.2, high=4.0 (float)
  - `cvd_thresh`: default=0.05, low=0.01, high=0.4 (float)
- **适用状态**: `放量动量脉冲启动段`
- **失效条件**: `缩量假突破、CVD不配合的孤立大棒`
- **注册插件**: `trading/agent/signals_custom/vol_thrust_cvd_v1.py`

#### 【FactorCard】`vol_thrust_delta_v1`
- **公式/逻辑**: 放量突破+N根高低点突破+主动买卖方向确认，抓动量脉冲主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `vol_mult`: default=1.5, low=1.0, high=3.0 (float)
  - `delta_thr`: default=0.1, low=0.02, high=0.3 (float)
- **适用状态**: `波动率扩张初期的放量突破`
- **失效条件**: `无量假突破、突破后迅速回撤`
- **注册插件**: `trading/agent/signals_custom/vol_thrust_delta_v1.py`

#### 【FactorCard】`vol_weighted_breakout_orderflow_v1`
- **公式/逻辑**: 窄幅压缩蓄势+主动买/卖流同步确认方向=机构真突破，避免假突破噪音
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `range_thr`: default=0.005, low=0.001, high=0.02 (float)
  - `vol_mult`: default=1.8, low=1.2, high=3.0 (float)
  - `cvd_thr`: default=0.03, low=0.01, high=0.08 (float)
- **适用状态**: `vol_squeeze→vol_expand过渡态`
- **失效条件**: `持续单边趋势中压缩后假突破反复失败`
- **注册插件**: `trading/agent/signals_custom/vol_weighted_breakout_orderflow_v1.py`

#### 【FactorCard】`vol_wick_absorption_v1`
- **公式/逻辑**: 放量长影线=隐形大单吸收，价格不推进反向吃回归，纯量价不依赖flow
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `vol_mult`: default=2.0, low=1.2, high=4.0 (float)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `趋势回撤/区间中的大单吸收`
- **失效条件**: `吸收区被放量击穿演变为反转`
- **注册插件**: `trading/agent/signals_custom/vol_wick_absorption_v1.py`

#### 【FactorCard】`volatility_expansion_cvd_thrust_v1`
- **公式/逻辑**: 真实放量突破须CVD同向激增确认，过滤假突破毛刺，放止盈吃主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
  - `range_mult`: default=2.5, low=1.5, high=5.0 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `波动率扩张初期(vol_expand)`
- **失效条件**: `窄幅横盘无方向(vol_squeeze主导)`
- **注册插件**: `trading/agent/signals_custom/volatility_expansion_cvd_thrust_v1.py`

#### 【FactorCard】`volatility_squeeze_breakout_v1_v1`
- **公式/逻辑**: 波动率挤压后放量突破是经典非对称机会，初始止损窄于潜在趋势空间，盈亏比天然偏向多头
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `bb_period`: default=20, low=10, high=50 (int)
  - `bb_mult`: default=2.0, low=1.5, high=3.0 (float)
  - `vol_mult`: default=1.5, low=1.2, high=3.0 (float)
- **适用状态**: `波动率压缩后扩张初期`
- **失效条件**: `无压缩的单边趋势`
- **注册插件**: `trading/agent/signals_custom/volatility_squeeze_breakout_v1_v1.py`

#### 【FactorCard】`volatility_squeeze_breakout_v1_v2`
- **公式/逻辑**: BB挤压+放量+CVD方向共振捕捉波动扩张首段爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `pct_bb_thr`: default=0.06, low=0.03, high=0.15 (float)
  - `vol_mult`: default=2.0, low=1.3, high=3.5 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `波动率压缩后扩张初期`
- **失效条件**: `低波动持续横盘无方向突破`
- **注册插件**: `trading/agent/signals_custom/volatility_squeeze_breakout_v1_v2.py`

#### 【FactorCard】`volatility_squeeze_cvd_breakout_v1`
- **公式/逻辑**: 布林带宽度历史低分位识别波动挤压，CVD同向确认过滤假突破，突破入场不设硬止盈仅用ATR追踪止损让利润奔跑
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `bb_len`: default=20, low=15, high=40 (int)
  - `bb_mult`: default=2.0, low=1.5, high=2.5 (float)
  - `squeeze_pct`: default=0.15, low=0.05, high=0.3 (float)
  - `cvd_thresh`: default=0.05, low=0.01, high=0.4 (float)
  - `atr_len`: default=14, low=10, high=30 (int)
- **适用状态**: `波动率极度压缩后的方向性爆发启动`
- **失效条件**: `宽幅震荡/带宽扩张期/无CVD确认假突破`
- **注册插件**: `trading/agent/signals_custom/volatility_squeeze_cvd_breakout_v1.py`

#### 【FactorCard】`volatility_squeeze_cvd_breakout_v2`
- **公式/逻辑**: 布林带宽度收缩至历史低分位(波动挤压)且CVD提前建仓(taker_delta同向确认)=真突破前兆，窄止损博大赔率
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `sq_lb`: default=30, low=15, high=80 (int)
  - `br_lb`: default=5, low=2, high=15 (int)
  - `sq_ratio`: default=0.6, low=0.3, high=0.9 (float)
  - `cv_thresh`: default=0.2, low=0.05, high=0.4 (float)
  - `td_thresh`: default=0.8, low=0.2, high=2.5 (float)
- **适用状态**: `波动率挤压后的方向性突破`
- **失效条件**: `宽幅震荡/无方向放量`
- **注册插件**: `trading/agent/signals_custom/volatility_squeeze_cvd_breakout_v2.py`

#### 【FactorCard】`volume_absorption_breakout_v1`
- **公式/逻辑**: 巨量小实体=大单吸收流动性,CVD同向确认方向,突破吸收区后跟趋势奔跑
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=40, low=10, high=120 (int)
  - `vol_mul`: default=2.0, low=1.3, high=4.0 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `吸筹/派发区间(震荡蓄力)`
- **失效条件**: `趋势日成交量直接跟进突破致吸收被击穿`
- **注册插件**: `trading/agent/signals_custom/volume_absorption_breakout_v1.py`

#### 【FactorCard】`volume_absorption_reversal_v1`
- **公式/逻辑**: 大单在关键位被吸收(放量但价格停)=多空僵持后反转，高赔率左侧入场
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `vol_mult`: default=2.0, low=1.3, high=3.5 (float)
  - `tol_bars`: default=10, low=3, high=30 (int)
- **适用状态**: `震荡市/趋势中回调触及支撑阻力`
- **失效条件**: `强突破市中巨量直接击穿吸收层`
- **注册插件**: `trading/agent/signals_custom/volume_absorption_reversal_v1.py`

#### 【FactorCard】`volume_absorption_reversal_v2`
- **公式/逻辑**: 价缩量缩至均线附近+放量长影线=大资金吸收对手盘后反转；量能确认非假吸收
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=40 (int)
  - `vol_mult`: default=1.8, low=1.3, high=3.0 (float)
  - `proximity`: default=0.008, low=0.003, high=0.02 (float)
- **适用状态**: `震荡市/均值回归阶段`
- **失效条件**: `强趋势中失效`
- **注册插件**: `trading/agent/signals_custom/volume_absorption_reversal_v2.py`

#### 【FactorCard】`volume_absorption_revert_v1`
- **公式/逻辑**: 放量长影但实体极小=大单吸收对手盘,主动买卖方向耗尽后反转,吃反向爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `vol_ratio`: default=2.0, low=1.2, high=4.0 (float)
- **适用状态**: `趋势回撤大单吸收`
- **失效条件**: `流动性真空无成交`
- **注册插件**: `trading/agent/signals_custom/volume_absorption_revert_v1.py`

#### 【FactorCard】`volume_breakout_confirmation_v1`
- **公式/逻辑**: 放量突破+N期高低点+CVD确认三重共振,过滤假突破,放止盈让利润奔跑吃爆发主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
  - `vol_ratio`: default=1.8, low=1.2, high=3.0 (float)
- **适用状态**: `波动压缩后的方向选择期`
- **失效条件**: `低波动无量毛刺假突破`
- **注册插件**: `trading/agent/signals_custom/volume_breakout_confirmation_v1.py`

#### 【FactorCard】`volume_climax_exhaustion_v1`
- **公式/逻辑**: 极端放量+价格仅探极值未回撤=流动性耗竭；量化'天量见天价'经验，PR目标≥2.5：窄止损入场+趋势性回撤
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `vol_spike`: default=2.5, low=1.5, high=4.0 (float)
  - `reversal_tp_ratio`: default=0.35, low=0.15, high=0.6 (float)
- **适用状态**: `上涨末端放量滞涨/下跌末端放量滞跌（量能衰竭型反转）`
- **失效条件**: `缩量突破或单边强趋势延续`
- **注册插件**: `trading/agent/signals_custom/volume_climax_exhaustion_v1.py`

#### 【FactorCard】`volume_climax_exhaustion_v2`
- **公式/逻辑**: 巨量但收盘贴近低点=抛压耗尽 capitulation，逆势接恐慌插针后让反弹奔跑，纯量能结构无需flow跑道
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=60 (int)
  - `vol_ratio`: default=3.0, low=1.5, high=6.0 (float)
- **适用状态**: `恐慌抛售/逼空末端的成交量 climax 耗尽`
- **失效条件**: `放量延续趋势（量价齐升非耗尽）`
- **注册插件**: `trading/agent/signals_custom/volume_climax_exhaustion_v2.py`

#### 【FactorCard】`volume_climax_fade_v1`
- **公式/逻辑**: 天量+量能骤降=买/卖力耗尽，反向做均值回归
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=60 (int)
  - `vol_spike`: default=2.0, low=1.3, high=4.0 (float)
- **适用状态**: `极端单边后量能衰竭`
- **失效条件**: `量能持续放大延续趋势不衰竭`
- **注册插件**: `trading/agent/signals_custom/volume_climax_fade_v1.py`

#### 【FactorCard】`volume_climax_reversal_v1`
- **公式/逻辑**: 极端放量+长影线拒绝=市场情绪耗竭反转点，捕捉V型反弹或顶部反转大赔率机会
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=40, low=15, high=100 (int)
  - `vol_surge`: default=2.5, low=1.5, high=5.0 (float)
  - `wick_ratio`: default=1.8, low=1.2, high=3.5 (float)
- **适用状态**: `恐慌抛售末端或贪婪派发顶端`
- **失效条件**: `低波动无量盘整`
- **注册插件**: `trading/agent/signals_custom/volume_climax_reversal_v1.py`

#### 【FactorCard】`volume_climax_reversal_v3`
- **公式/逻辑**: 新低/新高+爆量+收盘收回上/下半身=恐慌抛售耗竭，左侧接反转吃大赔率反弹
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=120 (int)
  - `vol_mult`: default=2.0, low=1.2, high=5.0 (float)
- **适用状态**: `极度恐慌放量插针（capitulation 抛压枯竭）`
- **失效条件**: `持续阴跌无量、无恐慌量能`
- **注册插件**: `trading/agent/signals_custom/volume_climax_reversal_v3.py`

#### 【FactorCard】`volume_climax_reversal_v4`
- **公式/逻辑**: 巨量长实体反向收盘=抛压耗竭，极窄损接恐慌反弹博高赔率
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=80 (int)
  - `vol_mult`: default=2.0, low=1.2, high=5.0 (float)
- **适用状态**: `恐慌抛售量能枯竭末端`
- **失效条件**: `持续放量单边趋势`
- **注册插件**: `trading/agent/signals_custom/volume_climax_reversal_v4.py`

#### 【FactorCard】`volume_climax_reversal_v5`
- **公式/逻辑**: 巨量长下影+阴线收盘=卖压耗尽，均值反弹抓恐慌插针
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=80 (int)
  - `vol_mult`: default=2.0, low=1.2, high=4.0 (float)
- **适用状态**: `放量恐慌极值/抛压耗竭`
- **失效条件**: `持续放量单边趋势`
- **注册插件**: `trading/agent/signals_custom/volume_climax_reversal_v5.py`

#### 【FactorCard】`volume_climax_reversal_v6`
- **公式/逻辑**: 量能尖峰+反向长影线+主动流反转=耗尽性拐点，极窄止损反向吃回归
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `vol_window`: default=20, low=10, high=60 (int)
  - `vol_mult`: default=2.5, low=1.5, high=5.0 (float)
  - `wick`: default=0.6, low=0.4, high=0.9 (float)
- **适用状态**: `恐慌抛售/暴涨的量能 climax`
- **失效条件**: `趋势性放量延续（量能不回归）`
- **注册插件**: `trading/agent/signals_custom/volume_climax_reversal_v6.py`

#### 【FactorCard】`volume_climax_taker_reversal_v1`
- **公式/逻辑**: 量能尖峰+主动买卖方向反向(买盘高潮却主动卖单主导)=消耗殆尽，逆向抓插针
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `vol_look`: default=48, low=20, high=120 (int)
  - `mult`: default=2.5, low=1.8, high=4.0 (float)
- **适用状态**: `脉冲放量见局部极端后的力竭反转`
- **失效条件**: `放量突破后继续顺势加速(真突破)`
- **注册插件**: `trading/agent/signals_custom/volume_climax_taker_reversal_v1.py`

#### 【FactorCard】`volume_delta_climax_v1_v1`
- **公式/逻辑**: 成交量与主动买卖流同向极值Z-score>2.5且价格反向收盘=单边力量耗尽,捕捉V型反转首波反弹,止损极窄赔率极高
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `vol_lb`: default=50, low=30, high=100 (int)
  - `td_lb`: default=50, low=30, high=100 (int)
  - `z_thr`: default=2.5, low=1.8, high=4.0 (float)
- **适用状态**: `恐慌性抛售/逼空高潮单根K线`
- **失效条件**: `温和波动期或成交量温和放大`
- **注册插件**: `trading/agent/signals_custom/volume_delta_climax_v1_v1.py`

#### 【FactorCard】`volume_price_breakout_structure_v1`
- **公式/逻辑**: 价格突破前期区间+放量确认+收盘站稳=真突破，比单根K线突破更可靠
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=30, low=15, high=60 (int)
  - `breakout_bars`: default=3, low=1, high=5 (int)
  - `vol_mult`: default=1.5, low=1.0, high=3.0 (float)
- **适用状态**: `区间压缩后放量突破`
- **失效条件**: `假突破后快速回落，无量突破`
- **注册插件**: `trading/agent/signals_custom/volume_price_breakout_structure_v1.py`

#### 【FactorCard】`volume_price_divergence_v1`
- **公式/逻辑**: 缩量创新高=诱多放量创新低=恐慌耗竭高盈亏比反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=14, low=5, high=40 (int)
  - `div_threshold`: default=0.3, low=0.1, high=0.7 (float)
- **适用状态**: `趋势末端/量价背离期`
- **失效条件**: `放量突破确认趋势延续`
- **注册插件**: `trading/agent/signals_custom/volume_price_divergence_v1.py`

#### 【FactorCard】`volume_price_imbalance_v1`
- **公式/逻辑**: 长影线比例异常+放量=供需失衡证据，上影长+放量=卖压拒绝=做空；下影长+放量=买盘支撑=做多，纯量价结构无参数膨胀
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lb`: default=20, low=10, high=50 (int)
  - `vr`: default=1.5, low=1.2, high=3.0 (float)
  - `pr`: default=1.8, low=1.3, high=3.0 (float)
- **适用状态**: `放量异常区域（可能是假突破或派发）`
- **失效条件**: `缩量自然波动`
- **注册插件**: `trading/agent/signals_custom/volume_price_imbalance_v1.py`

#### 【FactorCard】`volume_thrust_flow_v1`
- **公式/逻辑**: 量能突发放大+主动买卖流同向+收盘确认方向=真动量脉冲，放开止盈吃整段
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `vol_lb`: default=30, low=10, high=100 (int)
  - `vol_mult`: default=2.0, low=1.3, high=4.0 (float)
- **适用状态**: `放量动量脉冲（Momentum Thrust）`
- **失效条件**: `无量阴跌、放量滞涨背离`
- **注册插件**: `trading/agent/signals_custom/volume_thrust_flow_v1.py`

#### 【FactorCard】`volume_thrust_pulse_v1`
- **公式/逻辑**: ROC动量+倍量+主动买卖流与cvd同向三重确认放量脉冲，放开止盈让主升浪奔跑
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `roc_len`: default=12, low=3, high=40 (int)
  - `vol_len`: default=20, low=5, high=60 (int)
  - `vol_mult`: default=2.0, low=1.2, high=4.0 (float)
  - `roc_thr`: default=0.02, low=0.005, high=0.08 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `放量动量脉冲启动段`
- **失效条件**: `无量毛刺、taker与cvd背离的假脉冲`
- **注册插件**: `trading/agent/signals_custom/volume_thrust_pulse_v1.py`

#### 【FactorCard】`volume_thrust_taker_v1`
- **公式/逻辑**: 放量尖峰+主动买卖同向=taker驱动的真实动量脉冲，窄止损+trailing止盈让利润奔跑吃高盈亏比
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `vol_lookback`: default=20, low=10, high=50 (int)
  - `vol_mult`: default=2.0, low=1.5, high=4.0 (float)
- **适用状态**: `放量动量脉冲(vol_expand)`
- **失效条件**: `缩量阴跌无动量、流动性真空`
- **注册插件**: `trading/agent/signals_custom/volume_thrust_taker_v1.py`

#### 【FactorCard】`volume_weighted_close_hold_v1`
- **公式/逻辑**: 长影线+收盘强势回到半区+放量确认=真实拒绝，吞噬小实体伪拒绝
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=60 (int)
  - `wick_ratio`: default=2.0, low=1.2, high=4.0 (float)
  - `vol_confirm`: default=1.3, low=1.0, high=2.5 (float)
- **适用状态**: `影线拒绝确认`
- **失效条件**: `收盘不守K线半区`
- **注册插件**: `trading/agent/signals_custom/volume_weighted_close_hold_v1.py`

#### 【FactorCard】`volume_weighted_liquidity_sweep_v1`
- **公式/逻辑**: 扫描近期高低点流动性→插针刺穿后收盘回入+放量确认=止损猎杀完成，反向入场吃流动性回收波段
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=50 (int)
  - `wick_ratio`: default=2.5, low=1.5, high=4.0 (float)
  - `vol_mult`: default=1.8, low=1.2, high=3.0 (float)
- **适用状态**: `区间震荡边缘流动性扫荡/止损猎杀后反转`
- **失效条件**: `真突破放量延续(收回失败)、极窄区间无流动性可扫`
- **注册插件**: `trading/agent/signals_custom/volume_weighted_liquidity_sweep_v1.py`

#### 【FactorCard】`volume_weighted_momentum_burst_v1`
- **公式/逻辑**: 放量+大实体=动量爆发确认，追踪止损吃满主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `atr_mult`: default=1.0, low=0.5, high=2.0 (float)
  - `vol_mult`: default=2.0, low=1.5, high=3.0 (float)
- **适用状态**: `放量动量脉冲期`
- **失效条件**: `缩量毛刺无持续性`
- **注册插件**: `trading/agent/signals_custom/volume_weighted_momentum_burst_v1.py`

#### 【FactorCard】`volume_wick_reject_v1`
- **公式/逻辑**: 长影线拒绝+放量确认=真拒绝vs假影线，精准捕捉流动性扫荡后的反转
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `wick_ratio`: default=2.0, low=1.5, high=3.5 (float)
  - `vol_ratio`: default=1.5, low=1.0, high=2.5 (float)
- **适用状态**: `震荡区间边缘/插针后确认`
- **失效条件**: `趋势中段假信号频发`
- **注册插件**: `trading/agent/signals_custom/volume_wick_reject_v1.py`

#### 【FactorCard】`vwap_anchor_exhaust_v1`
- **公式/逻辑**: 价格大幅偏离VWAP锚定+CVD确认流入/流出耗竭=回归力量蓄势，反向入场吃回归波段
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `anchor_len`: default=40, low=15, high=100 (int)
  - `exhaust_thr`: default=1.5, low=0.5, high=4.0 (float)
  - `cooldown`: default=5, low=2, high=15 (int)
- **适用状态**: `超涨超跌后动能衰竭的均值回归窗口`
- **失效条件**: `单边趋势持续偏离VWAP不回归`
- **注册插件**: `trading/agent/signals_custom/vwap_anchor_exhaust_v1.py`

#### 【FactorCard】`vwap_dev_pullback_v1`
- **公式/逻辑**: 价格偏离VWAP均值后回归=均值回归交易；VWAP是公认的公允价值锚点
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=96, low=24, high=288 (int)
  - `dev_thresh`: default=0.003, low=0.001, high=0.01 (float)
- **适用状态**: `均值回归/区间震荡`
- **失效条件**: `强趋势单边不回撤`
- **注册插件**: `trading/agent/signals_custom/vwap_dev_pullback_v1.py`

#### 【FactorCard】`wick_absorption_flow_v1`
- **公式/逻辑**: 长下/上影线=多/空拒绝，叠加趋势同向与主动买流+CVD确认，捕捉吸收后爆发而非裸针
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lb`: default=30, low=10, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `波动扩张初期的长影线拒绝位`
- **失效条件**: `窄幅横盘无影线结构、无主动流确认`
- **注册插件**: `trading/agent/signals_custom/wick_absorption_flow_v1.py`

#### 【FactorCard】`wick_absorption_v1`
- **公式/逻辑**: 长影线占K线50%以上+方向同向收盘=价格拒绝极端水平,市场消化失败动量后反转,止损设于影线极值外
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=60 (int)
  - `wick_ratio`: default=0.4, low=0.25, high=0.65 (float)
- **适用状态**: `恐慌插针或流动性扫荡后回收`
- **失效条件**: `实体大阴/阳无长影线的真突破行情`
- **注册插件**: `trading/agent/signals_custom/wick_absorption_v1.py`

#### 【FactorCard】`wick_cvd_reject_v1`
- **公式/逻辑**: 长下/上影线拒绝+订单流同向确认，趋势同向共振进场吃爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=80 (int)
  - `wick_ratio`: default=2.5, low=1.5, high=4.0 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `波动扩张初期/回调拒绝`
- **失效条件**: `窄幅横盘无方向`
- **注册插件**: `trading/agent/signals_custom/wick_cvd_reject_v1.py`

#### 【FactorCard】`wick_cvd_rejection_v1`
- **公式/逻辑**: 长下/上影线=价格被拒，叠加CVD同向转向确认真实主动流拒绝，顺势进场吃反转波段
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=60 (int)
  - `wick_ratio`: default=2.0, low=1.2, high=4.0 (float)
- **适用状态**: `关键位长影线拒绝（流动性扫荡后收回）`
- **失效条件**: `影线后无收回的延续突破`
- **注册插件**: `trading/agent/signals_custom/wick_cvd_rejection_v1.py`

#### 【FactorCard】`wick_cvd_rejection_v2`
- **公式/逻辑**: 长下影=多头拒绝下跌，叠加cvd_norm同向激增确认真拒接，过滤影线噪声抓爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `cvd_thr`: default=0.05, low=0.01, high=0.5 (float)
- **适用状态**: `波动扩张初期/插针拒绝`
- **失效条件**: `窄幅横盘无方向、cvd无同向确认`
- **注册插件**: `trading/agent/signals_custom/wick_cvd_rejection_v2.py`

#### 【FactorCard】`wick_delta_exhaustion_v1`
- **公式/逻辑**: 长影线(>2.5x实体)+主动单反向极度不平衡+CVD同向确认=杠杆清算/止损单触发后的流动性真空回弹，止损设影线端点外1-2个tick，目标向VWAP/均值回归，单笔风极窄赢极大
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `wick_ratio`: default=2.5, low=1.5, high=4.0 (float)
  - `delta_thr`: default=0.2, low=0.1, high=0.4 (float)
- **适用状态**: `恐慌插针/射箭顶·清算耗竭`
- **失效条件**: `趋势延续无影线、影线无Delta配合、缩量影线`
- **注册插件**: `trading/agent/signals_custom/wick_delta_exhaustion_v1.py`

#### 【FactorCard】`wick_delta_rejection_v1_v1`
- **公式/逻辑**: 长下影+主动买量激增+CVD转正=清算耗竭/多头强力拒绝下跌；长上影+主动卖量激增+CVD转负=诱多派发确认。单根K线结构+资金流双重确认，胜率与盈亏比兼顾
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `wick_ratio`: default=2.5, low=1.5, high=4.0 (float)
  - `delta_confirm`: default=0.05, low=0.02, high=0.15 (float)
- **适用状态**: `关键支撑/阻力位的流动性猎杀后反转`
- **失效条件**: `无结构位的随机长影线/单边趋势回踩`
- **注册插件**: `trading/agent/signals_custom/wick_delta_rejection_v1_v1.py`

#### 【FactorCard】`wick_flow_reject_v1`
- **公式/逻辑**: 长下影=多头拒绝下跌，须有主动买量(taker>0)与CVD同向确认才扣扳机，过滤无资金配合的假针
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `波动扩张初期/恐慌插针后`
- **失效条件**: `窄幅横盘无方向、cvd与主动流背离`
- **注册插件**: `trading/agent/signals_custom/wick_flow_reject_v1.py`

#### 【FactorCard】`wick_flow_rejection_v1_v1`
- **公式/逻辑**: 长下影+CVd正=多头拒绝+主动买流确认=清算事件后动量做多；比纯pinbar多flow确认层降假信号
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=80 (int)
  - `wick_ratio`: default=2.5, low=1.5, high=4.0 (float)
- **适用状态**: `插针后趋势同向共振`
- **失效条件**: `缩量阴针无flow确认`
- **注册插件**: `trading/agent/signals_custom/wick_flow_rejection_v1_v1.py`

#### 【FactorCard】`wick_flow_rejection_v2_v1`
- **公式/逻辑**: 长影线拒绝+CVD幅度确认资金流参与+delta方向验证，三重过滤假影线
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=5, low=2, high=20 (int)
  - `wick_ratio`: default=2.5, low=1.5, high=5.0 (float)
  - `flow_threshold`: default=0.02, low=0.01, high=0.06 (float)
- **适用状态**: `恐慌插针/流动性事件后`
- **失效条件**: `低波动横盘无方向性影线`
- **注册插件**: `trading/agent/signals_custom/wick_flow_rejection_v2_v1.py`

#### 【FactorCard】`wick_orderflow_confirm_v1`
- **公式/逻辑**: 长影线拒绝配合CVD确认主动买卖方向，过滤假影线信号
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=10, low=3, high=30 (int)
  - `wick_ratio`: default=2.0, low=1.5, high=3.0 (float)
- **适用状态**: `波动压缩后反转`
- **失效条件**: `趋势延续无反转信号`
- **注册插件**: `trading/agent/signals_custom/wick_orderflow_confirm_v1.py`

#### 【FactorCard】`wick_reject_cvd_v1`
- **公式/逻辑**: 长下/上影线=价格拒绝，叠加CVD同向确认过滤假影线，吃反转爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `区间下沿/上沿长影线拒绝（震荡/转折）`
- **失效条件**: `窄幅横盘无方向、趋势极强无回撤`
- **注册插件**: `trading/agent/signals_custom/wick_reject_cvd_v1.py`

#### 【FactorCard】`wick_reject_flow_v1`
- **公式/逻辑**: 长下影=多头拒绝下跌，CVD同向确认=机构主动接盘，趋势同向共振进场
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=1.5, low=1.0, high=4.0 (float)
  - `cvd_thr`: default=0.02, low=0.005, high=0.06 (float)
- **适用状态**: `波动扩张初期长影线拒绝`
- **失效条件**: `窄幅横盘无方向`
- **注册插件**: `trading/agent/signals_custom/wick_reject_flow_v1.py`

#### 【FactorCard】`wick_rejection_confirm_v1`
- **公式/逻辑**: 长影线=止损猎杀完成后的回收，结合lookback区间极值确认方向过滤假信号；PR≥2.5来自单根K线结构决定窄止损+趋势延续利润
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `wick_ratio`: default=2.8, low=1.8, high=4.0 (float)
- **适用状态**: `关键支撑阻力位的流动性扫荡（假突破洗盘后回收）`
- **失效条件**: `宽幅震荡无方向时的噪声信号`
- **注册插件**: `trading/agent/signals_custom/wick_rejection_confirm_v1.py`

#### 【FactorCard】`wick_rejection_taker_flow_v1`
- **公式/逻辑**: 长影线=价格行为拒绝,叠加taker主动流同向确认,吃趋势爆发段干净头寸
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `cvd_thr`: default=0.03, low=0.02, high=0.06 (float)
- **适用状态**: `趋势同向长影线拒绝(多头/空头拒接)`
- **失效条件**: `窄幅横盘无方向、影线后出现反向主动流`
- **注册插件**: `trading/agent/signals_custom/wick_rejection_taker_flow_v1.py`

#### 【FactorCard】`wick_rejection_taker_v1`
- **公式/逻辑**: 长下/上影线=价格拒绝，taker_delta同向确认主动方回归，极窄止损截断失败、让反向回归奔跑
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `插针拒绝段（长影线测单后回归）`
- **失效条件**: `连续趋势市无影线、taker方向与影线同向失效`
- **注册插件**: `trading/agent/signals_custom/wick_rejection_taker_v1.py`

#### 【FactorCard】`wick_rejection_taker_v2`
- **公式/逻辑**: 长下/上影线=价格拒绝，须有taker主动流同向确认且趋势同向，过滤假针，窄损吃反转爆发
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `区间边缘/回踩需求区的拒接`
- **失效条件**: `趋势末端长影被实体吞没、无taker配合`
- **注册插件**: `trading/agent/signals_custom/wick_rejection_taker_v2.py`

#### 【FactorCard】`wick_rejection_trend_v1`
- **公式/逻辑**: 长影线拒绝+趋势同向共振=洗盘结束确认，顺势进场吃主升浪延续
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=25, low=10, high=80 (int)
  - `wick_ratio`: default=2.2, low=1.5, high=4.0 (float)
- **适用状态**: `趋势回踩关键支撑/阻力后的拒绝`
- **失效条件**: `无趋势的震荡区间`
- **注册插件**: `trading/agent/signals_custom/wick_rejection_trend_v1.py`

#### 【FactorCard】`wick_rejection_volume_v1`
- **公式/逻辑**: 长影线+放量是价格行为拒绝信号，趋势同向共振时进场吃爆发主升浪
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=60 (int)
  - `wick_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `vol_mult`: default=1.5, low=1.0, high=3.0 (float)
- **适用状态**: `放量长影线方向拒绝`
- **失效条件**: `无成交量配合的毛刺`
- **注册插件**: `trading/agent/signals_custom/wick_rejection_volume_v1.py`

#### 【FactorCard】`wick_taker_absorption_v1`
- **公式/逻辑**: 长下影=多头拒绝下跌,要求当根taker_delta同向为正确认主动买盘吸收,避免裸影线假信号,结构门+资金流确认双保险
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume', 'taker_buy']`
- **参数范围**:
  - `wick_ratio`: default=2.0, low=1.2, high=4.0 (float)
- **适用状态**: `波动扩张初期/恐慌插针回收段`
- **失效条件**: `影线无主动流配合(纯毛刺)`
- **注册插件**: `trading/agent/signals_custom/wick_taker_absorption_v1.py`

#### 【FactorCard】`wick_trend_reject_v1`
- **公式/逻辑**: 上升趋势中长下影拒绝下跌=多头吸筹，回撤买点顺势，窄止损截断亏损放开止盈
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=30, low=10, high=100 (int)
  - `wick_ratio`: default=2.0, low=1.2, high=4.0 (float)
- **适用状态**: `趋势中的健康回撤末端`
- **失效条件**: `窄幅横盘无方向、影线无拒绝`
- **注册插件**: `trading/agent/signals_custom/wick_trend_reject_v1.py`

#### 【FactorCard】`wick_volume_absorption_v1`
- **公式/逻辑**: 长影线+放量+收盘确认=清算耗竭后的动量反转，单根影线假信号多需次根确认
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=50 (int)
  - `wick_ratio`: default=2.0, low=1.5, high=4.0 (float)
  - `vol_mult`: default=1.5, low=1.0, high=3.0 (float)
- **适用状态**: `恐慌插针后反转，流动性扫荡完成`
- **失效条件**: `连续插针无吸收，趋势延续`
- **注册插件**: `trading/agent/signals_custom/wick_volume_absorption_v1.py`

#### 【FactorCard】`wick_volume_rejection_v1`
- **公式/逻辑**: 长影线(拒绝)+放量(确认)+趋势同向(过滤)三重共振，过滤假突破后反转的高赔率入场点
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (int)
  - `wick_ratio`: default=1.5, low=1.0, high=4.0 (float)
  - `vol_ratio`: default=2.0, low=1.0, high=4.0 (float)
  - `wick_len_thresh`: default=0.002, low=0.001, high=0.01 (float)
  - `cvd_thr`: default=0.03, low=0.01, high=0.06 (float)
- **适用状态**: `假突破后拒绝反转`
- **失效条件**: `实体为主的趋势突破`
- **注册插件**: `trading/agent/signals_custom/wick_volume_rejection_v1.py`

### 2.159 订单流微观结构
#### 【FactorCard】`FRACCEL_OI_001`
- **公式/逻辑**: tanh( (Δ²FR_8h / ts_std(ΔFR_8h, lookback)) × (ΔOI / (ts_mean(OI, lookback) + ε)) )
- **数据依赖**: `['funding_rate_8h', 'open_interest', 'close']`
- **参数范围**:
  - `lookback`: default=48, low=12, high=144 (int)
  - `tanh_scale`: default=1.0, low=0.3, high=3.0 (float)
  - `trend_persistence`: default=6, low=3, high=18 (int)
- **适用状态**: `['trend_up', 'vol_expand']`
- **失效条件**: `1) 资金费率长期处于极低/零值区间（如冷门时段或政策压制期），加速度信号退化为噪声；2) 闪崩/闪涨行情中OI骤变由强平驱动而非主动建仓，此时OI变化方向与价格发现逻辑脱钩；3) 交易所资金费率机制调整或插针导致费率失真；4) 费率加速度与OI变化同向持续超过阈值trend_persistence时，市场可能处于结构性牛市/熊市，因子持续给出反转信号但价格单边运行。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`FRDIVERGE_OI_002`
- **公式/逻辑**: rank( (ts_mean(FR_8h, w_short) - ts_mean(FR_8h, w_long)) × tanh(k × ΔOI_ema) ) × sign(FR_8h)
- **数据依赖**: `['funding_rate_8h', 'open_interest']`
- **参数范围**:
  - `w_short`: default=3, low=1, high=9 (int)
  - `w_long`: default=9, low=3, high=27 (int)
  - `k`: default=5.0, low=1.0, high=20.0 (float)
  - `oi_ema_span`: default=12, low=4, high=36 (int)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand']`
- **失效条件**: `1) 资金费率长期横盘在窄幅区间（如±0.001%内），离散度信号失真；2) OI变化由交割/合约到期引起的被动平仓驱动，非主动建仓；3) 多空费率不对称机制（如极端负费率区间）使均值回归假设失效；4) 市场处于低波动率压缩状态（vol_squeeze末期），信号可能过早触发。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`FRD_CVD_Divergence_v1`
- **公式/逻辑**: sign(corr(ts_delta(funding_rate, 1), cvd_norm, 24)) * ts_rank(abs(taker_delta) / (volume + 1e-9), 12)
- **数据依赖**: `['funding_rate', 'cvd_norm', 'taker_delta', 'volume']`
- **参数范围**:
  - `corr_window`: default=24, low=12, high=48 (int)
  - `rank_window`: default=12, low=6, high=24 (int)
  - `fr_delay`: default=1, low=1, high=3 (int)
- **适用状态**: `['trend_up', 'trend_down']`
- **失效条件**: `资金费率处于极端正值（>0.05%）且CVD同步加速时为单边挤压信号，背离因子失效；高波动率环境下噪音增大，信号可靠性下降。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`ExchangeWhaleDelta5m_v1`
- **公式/逻辑**: zscore(ts_sum(taker_delta, 12) - ts_sum(exchange_netflow_large, 12)) * sign(taker_delta_ma60 - taker_delta)
- **数据依赖**: `['closes', 'volumes', 'taker_delta', 'exchange_netflow_large']`
- **参数范围**:
  - `lookback`: default=12, low=6, high=24 (int)
  - `zscore_window`: default=60, low=30, high=120 (int)
- **适用状态**: `['trend_down', 'vol_expand']`
- **失效条件**: `市场处于低波动率盘整且链上活跃度低于阈值时信号失效；交易所出现大规模热钱包互转（非真实抛压）会制造虚假流入信号。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`cvd_trend_pullback_v1`
- **公式/逻辑**: ts_rank(cvd_norm * (1 - ts_rank(close / ts_max(high, 20), 10)), 5) * ts_std(taker_delta, 10)
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes', 'taker_delta', 'cvd_norm']`
- **参数范围**:
  - `high_lookback`: default=20, low=10, high=50 (int)
  - `rank_window`: default=10, low=5, high=20 (int)
  - `std_window`: default=10, low=5, high=20 (int)
- **适用状态**: `['trend_down', 'vol_expand']`
- **失效条件**: `连续3根K线收盘价低于20周期MA，且CVD连续转负`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`taker_imbalance_reversal_v1`
- **公式/逻辑**: (-1) * ts_zscore(taker_delta / (taker_delta + maker_delta), 20) * ts_rank(close - ts_ema(close, 12), 5)
- **数据依赖**: `['closes', 'taker_delta', 'maker_delta']`
- **参数范围**:
  - `zscore_window`: default=20, low=10, high=30 (int)
  - `ema_fast`: default=12, low=8, high=20 (int)
  - `momentum_window`: default=5, low=3, high=10 (int)
- **适用状态**: `['trend_down', 'vol_squeeze']`
- **失效条件**: `taker_imbalance持续3周期位于±1.5sigma之外不回归`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`CVD_Absorption_Reversal_v1`
- **公式/逻辑**: ts_delta(cvd_norm, 5) * (low == ts_min(low, 20))
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes', 'taker_delta', 'cvd_norm']`
- **参数范围**:
  - `lookback`: default=20, low=10, high=60 (float)
- **适用状态**: `trend_down, vol_expand`
- **失效条件**: `单边强趋势持续放量杀跌`
- **注册插件**: `trading/agent/signals_custom/cvd_absorption_reversal_v1.py`

#### 【FactorCard】`OBI_TakerFlow_Confirm_30`
- **公式/逻辑**: ts_zscore(ts_mean(((bids_volume - asks_volume) / (bids_volume + asks_volume)) * cvd_norm, smooth), lookback)
- **数据依赖**: `['bids_volume', 'asks_volume', 'cvd_norm']`
- **参数范围**:
  - `smooth`: default=5, low=1, high=10 (int)
  - `lookback`: default=30, low=5, high=200 (int)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand']`
- **失效条件**: `当订单簿快照与主动成交数据的时间片不一致，或cvd_norm的滚动归一化参数与当前波动率错配时失效；行情极速跳动时，挂单和成交方向滞后于最新价格。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`OBI_Z_20`
- **公式/逻辑**: ts_zscore(ts_mean((bids_volume - asks_volume) / (bids_volume + asks_volume), smooth), lookback)
- **数据依赖**: `['bids_volume', 'asks_volume', 'spread', 'taker_delta']`
- **参数范围**:
  - `smooth`: default=5, low=1, high=10 (int)
  - `lookback`: default=20, low=5, high=100 (int)
- **适用状态**: `['trend_up', 'vol_expand']`
- **失效条件**: `当市场价差严重扩张、深度极薄或出现高频撤单操纵时，失衡信号会失真；若同一根K线taker_delta方向与OBI方向不一致，视为失效。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`VolSqRev_CvdOsc_v1`
- **公式/逻辑**: squeeze = max(0, 1 - ts_std(close, lookback) / (ts_std(close, ref_lookback) * threshold)); cvd_z = (cvd_norm - ts_mean(cvd_norm, lookback)) / (ts_std(cvd_norm, lookback) + 1e-8); factor = -1 * cvd_z * squeeze
- **数据依赖**: `['closes', 'cvd_norm']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=200 (int)
  - `ref_lookback`: default=80, low=20, high=500 (int)
  - `threshold`: default=1.15, low=0.8, high=2.0 (float)
- **适用状态**: `['vol_squeeze']`
- **失效条件**: `若出现持续吃单导致CVD单边走高并伴随价格突破区间，说明新趋势信息正在被吸收，反向逻辑失效；同时在交易所插针导致CVD噪声极端值下失效。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`SqueezeDeltaReversal_v1`
- **公式/逻辑**: range_width = (rolling_max(high,N)-rolling_min(low,N))/close; sq = 1 - ts_rank(range_width,M); rp = (close-rolling_min(low,N))/(rolling_max(high,N)-rolling_min(low,N)+eps); d_z = ts_zscore(taker_delta,K); factor = (rp - 0.5) * sq * (-d_z)
- **数据依赖**: `['closes', 'highs', 'lows', 'taker_delta']`
- **参数范围**:
  - `N`: default=20, low=5, high=60 (int)
  - `M`: default=100, low=20, high=500 (int)
  - `K`: default=60, low=10, high=200 (int)
- **适用状态**: `['vol_squeeze']`
- **失效条件**: `大单持续吸收或委托队列吞没导致 taker_delta 与价格趋势同步延续时失效；若订单流数据异常或延迟，因子质量下降。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`AlphaVolSqueezeOBIReversal_v1`
- **公式/逻辑**: pos = (close - ts_min(low, n)) / (ts_max(high, n) - ts_min(low, n))
obi = (bid_vol - ask_vol) / (bid_vol + ask_vol)
obi_z = ts_zscore(obi, m)
bbw = ts_std(close, n) / ts_mean(close, n)
squeeze = 1 - ts_rank(bbw, n)
factor = -squeeze * (pos - 0.5) * obi_z
- **数据依赖**: `['closes', 'highs', 'lows', 'bid_vol', 'ask_vol']`
- **参数范围**:
  - `n`: default=20, low=10, high=60 (int)
  - `m`: default=20, low=10, high=60 (int)
- **适用状态**: `['vol_squeeze']`
- **失效条件**: `波动率扩张（bbw超过历史阈值）或订单簿失衡未引发均值回归而直接突破区间`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`AlphaVolSqueezeOBITakerConsensus_v1`
- **公式/逻辑**: pos = (close - ts_min(low, n)) / (ts_max(high, n) - ts_min(low, n))
obi = (bid_vol - ask_vol) / (bid_vol + ask_vol)
obi_z = ts_zscore(obi, m)
taker_ratio = taker_buy_vol / (taker_buy_vol + taker_sell_vol)
taker_z = ts_zscore(taker_ratio, m)
consensus = obi_z * taker_z
bbw = ts_std(close, n) / ts_mean(close, n)
squeeze = 1 - ts_rank(bbw, n)
factor = -squeeze * (pos - 0.5) * consensus
- **数据依赖**: `['closes', 'highs', 'lows', 'bid_vol', 'ask_vol', 'taker_buy_vol', 'taker_sell_vol']`
- **参数范围**:
  - `n`: default=20, low=10, high=60 (int)
  - `m`: default=20, low=10, high=60 (int)
- **适用状态**: `['vol_squeeze']`
- **失效条件**: `两个指标背离（异号）或数据缺失导致共识失真，波动率扩张`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`AlphaVolSqueezeTakerFlowReversal_v1`
- **公式/逻辑**: pos = (close - ts_min(low, n)) / (ts_max(high, n) - ts_min(low, n))
taker_ratio = taker_buy_vol / (taker_buy_vol + taker_sell_vol)
taker_z = ts_zscore(taker_ratio, m)
bbw = ts_std(close, n) / ts_mean(close, n)
squeeze = 1 - ts_rank(bbw, n)
factor = -squeeze * (pos - 0.5) * taker_z
- **数据依赖**: `['closes', 'highs', 'lows', 'taker_buy_vol', 'taker_sell_vol']`
- **参数范围**:
  - `n`: default=20, low=10, high=60 (int)
  - `m`: default=20, low=10, high=60 (int)
- **适用状态**: `['vol_squeeze']`
- **失效条件**: `真实吸收（absorption）导致主动流持续单向而价格不反转，或波动率突破`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`InvMicroRev_PressureDecay_v1`
- **公式/逻辑**: -ts_decay_linear(close / ts_max(high,15) - 1, 8) * (1 + abs(cvd_norm)) / (1 + ts_std(volume,15) / ts_mean(volume,15))
- **数据依赖**: `['close', 'high', 'volume', 'cvd_norm']`
- **参数范围**:
  - `decay_len`: default=8, low=3, high=15 (int)
  - `pressback`: default=15, low=8, high=30 (int)
- **适用状态**: `['vol_expand', 'trend_down']`
- **失效条件**: `cvd持续单向极值（如>2std）时反转逻辑不成立；流动性枯竭导致volume噪音主导`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`BTC_c1400_CVD_FlowConfirm_v1`
- **公式/逻辑**: flow = tanh(ts_mean(taker_delta, td_win) / (ts_std(taker_delta, td_win) + eps)); cvd_slope = (cvd_norm - ts_delay(cvd_norm, cvd_lag)) / (ts_std(cvd_norm - ts_delay(cvd_norm, 1), cvd_std_win) + eps); factor = flow * cvd_slope
- **数据依赖**: `['closes', 'volumes', 'taker_delta', 'cvd_norm']`
- **参数范围**:
  - `td_win`: default=12, low=6, high=48 (int)
  - `cvd_lag`: default=12, low=3, high=24 (int)
  - `cvd_std_win`: default=96, low=48, high=288 (int)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand']`
- **失效条件**: `Price makes new high/low while cvd_slope reverses for cvd_lag bars; taker_delta z-score flips sign; funding/OI crowding causes liquidation cascades; factor unreliable in vol_squeeze or thin liquidity where taker_delta is noisy.`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`TakerDeltaCVDImpulse_v1`
- **公式/逻辑**: gate_vol_expand * zscore( ts_sum(taker_delta, flow_n) / (ts_sum(volumes, flow_n) + eps), z_n ) + 0.5 * gate_vol_expand * zscore( cvd_norm - ts_mean(cvd_norm, cvd_n), cvd_z_n ), where gate_vol_expand = 1 if ts_std(returns, vol_n) > ts_quantile(ts_std(returns, vol_n), q) else 0
- **数据依赖**: `['closes', 'volumes', 'taker_delta', 'cvd_norm', 'returns']`
- **参数范围**:
  - `flow_n`: default=12, low=5, high=48 (int)
  - `z_n`: default=60, low=20, high=240 (int)
  - `cvd_n`: default=20, low=10, high=80 (int)
  - `cvd_z_n`: default=60, low=20, high=240 (int)
  - `vol_n`: default=20, low=10, high=60 (int)
  - `q`: default=0.7, low=0.5, high=0.9 (float)
- **适用状态**: `['vol_expand', 'trend_up', 'trend_down']`
- **失效条件**: `当出现吸收形态即大 taker_delta 但价格不移动、存在 spoofing/流动性缺口、CVD 数据滞后，或 vol_expand 仅为单根新闻尖峰后立即均值回归时失效。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`OFI_Continuation_v1`
- **公式/逻辑**: zscore(taker_delta,96) * ts_rank(volume/ts_mean(volume,96),96) * sign(close-ts_delay(close,3))
- **数据依赖**: `['closes', 'volumes', 'taker_delta']`
- **参数范围**:
  - `delta_window`: default=96, low=24, high=288 (int)
  - `volume_window`: default=96, low=24, high=288 (int)
  - `price_lag`: default=3, low=1, high=12 (int)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand']`
- **失效条件**: `做市商库存回补、虚假挂单或流动性陷阱、低量环境、资金费率反转、订单流与价格背离。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`CVD_Momentum_Confirm_v1`
- **公式/逻辑**: signal = ts_zscore(cvd_norm, cvd_len) * ts_zscore(ts_delta(close, ret_lb) / close, ret_z_len) * sign(ts_slope(ts_mean(close, trend_len), trend_slope_win))
- **数据依赖**: `['closes', 'volumes', 'taker_delta', 'cvd_norm']`
- **参数范围**:
  - `cvd_len`: default=48, low=12, high=192 (int)
  - `ret_lb`: default=12, low=3, high=48 (int)
  - `ret_z_len`: default=96, low=48, high=288 (int)
  - `trend_len`: default=96, low=48, high=192 (int)
  - `trend_slope_win`: default=24, low=6, high=72 (int)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand']`
- **失效条件**: `CVD与价格背离、清算瀑布主导、盘口深度不足、资金费率极端导致反向挤压、taker_delta数据延迟或异常。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`CVD_Exhaustion_Reversion_v1`
- **公式/逻辑**: ts_zscore(cvd_norm, 20)
- **数据依赖**: `['cvd_norm']`
- **参数范围**:
  - `z_window`: default=20, low=5, high=120 (int)
- **适用状态**: `['vol_squeeze']`
- **失效条件**: `趋势加速期主动流具有持续性，CVD与价格同向创新高/低时反转失效；重大宏观事件、流动性骤降、资金费率极端时失效。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`C1710_Ternary_DownFlowGate_v1`
- **公式/逻辑**: ret = close / ts_delay(close, 1) - 1; vol = ts_std(ret, 24); vol_base = ts_mean(ts_std(ret, 24), 96); gate = I(close < ts_mean(close, 96)) * I(vol > vol_base) * I(cvd_norm < 0); factor = gate * (-zscore(cvd_norm, 48)) * (vol / (vol_base + 1e-12))
- **数据依赖**: `['closes', 'volumes', 'taker_delta', 'cvd_norm']`
- **参数范围**:
  - `trend_window`: default=96, low=48, high=192 (int)
  - `vol_window`: default=24, low=12, high=96 (int)
  - `vol_base_window`: default=96, low=48, high=288 (int)
  - `flow_window`: default=48, low=12, high=192 (int)
  - `cvd_cut`: default=0.0, low=-1.0, high=0.0 (float)
- **适用状态**: `['trend_down', 'vol_expand']`
- **失效条件**: `若价格重新站上 96 周期均线、CVD 转正且波动回落，或出现大额被动买盘吸收，门控失效；资金费率极端负值后的空头挤压会使反向风险骤升。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`sqz_delta_accum_v1`
- **公式/逻辑**: squeeze_flag × sign(ts_sum(taker_delta, n_squeeze)) × (ts_sum(taker_delta, n_squeeze) / (ts_mean(abs(taker_delta), lookback) + eps))
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes', 'taker_delta']`
- **参数范围**:
  - `bb_period`: default=20, low=10, high=30 (int)
  - `sqz_width_pct`: default=0.2, low=0.1, high=0.35 (float)
  - `n_squeeze`: default=20, low=10, high=40 (int)
  - `lookback`: default=100, low=50, high=200 (int)
- **适用状态**: `['vol_squeeze']`
- **失效条件**: `1) squeeze持续时间过长（>40根K线）后信号衰减为噪声——长期横盘中微观结构信息被市场消化；2) 全市场流动性骤降（如交易所维护/闪崩前兆）时taker_delta出现极端异常值，累积值失真；3) BTC出现宏观事件驱动的跳空（如ETF审批消息），order flow被事件噪声淹没，squeeze state被暴力打破。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`sqz_flow_kurtosis_v1`
- **公式/逻辑**: squeeze_flag × ts_kurtosis(taper_delta, n_kurt) × sign(ts_sum(taker_delta, n_kurt))
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes', 'taker_delta']`
- **参数范围**:
  - `bb_period`: default=20, low=10, high=30 (int)
  - `sqz_width_pct`: default=0.2, low=0.1, high=0.35 (float)
  - `n_kurt`: default=20, low=10, high=40 (int)
  - `min_volume_threshold`: default=1.5, low=1.0, high=3.0 (float)
- **适用状态**: `['vol_squeeze']`
- **失效条件**: `1) 少量极端异常单（如fat finger误操作）导致kurtosis虚高但无真实方向含义——需附加最低成交量过滤；2) squeeze后突然进入宽幅震荡而非单边突破，kurtosis信号的方向先验失效；3) 低流动性时段（亚洲深夜）order flow数据稀疏，kurtosis估计不稳定。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`VolRegime_FundingFlow_v1`
- **公式/逻辑**: (taker_buy_vol - taker_sell_vol) / (taker_buy_vol + taker_sell_vol + epsilon) * ts_rank(realized_vol / implied_vol, vol_ratio_len) * funding_regime_label
- **数据依赖**: `['taker_buy_vol', 'taker_sell_vol', 'realized_vol_1h', 'implied_vol_proxy', 'funding_rate']`
- **参数范围**:
  - `vol_ratio_len`: default=12, low=6, high=24 (int)
  - `funding_regime_threshold`: default=0.00015, low=0.0001, high=0.0003 (float)
  - `epsilon`: default=1e-08, low=1e-10, high=1e-06 (float)
  - `flow_smoothing`: default=3, low=1, high=7 (int)
- **适用状态**: `['vol_expand', 'trend_down']`
- **失效条件**: `API限流或数据缺失导致taker_delta不准时因子完全失效；极端行情中交易所撮合引擎延迟导致volume数据失真；当资金费率被治理干预（如负费率保护）时regime标签失效。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`VLRC_002_squeeze_burst_liq_exhaustion`
- **公式/逻辑**: (-1) * ts_delta(ts_sum(abs(taker_delta),5),5) * (1 - ts_rank(atr(close,14)/ema(atr(close,14),50),20))
- **数据依赖**: `['closes', 'highs', 'lows', 'taker_delta']`
- **参数范围**:
  - `liq_sum_window`: default=5, low=3, high=10 (int)
  - `exhaust_delta_window`: default=5, low=3, high=15 (int)
  - `atr_long`: default=14, low=10, high=20 (int)
  - `atr_ema_window`: default=50, low=30, high=100 (int)
  - `squeeze_rank_window`: default=20, low=10, high=40 (int)
- **适用状态**: `['vol_squeeze']`
- **失效条件**: `持续趋势行情中(vol_expand+trend)，清算耗竭后价格继续沿趋势运行而非回归；黑天鹅事件导致新清算聚类形成覆盖前次耗竭信号`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`VLRC_003_vol_state_weighted_liquidation_pressure`
- **公式/逻辑**: ema( (taker_delta / ema(abs(taker_delta),100)) * (atr(close,14)/ema(atr(close,14),100) - 1), 3)
- **数据依赖**: `['closes', 'highs', 'lows', 'taker_delta']`
- **参数范围**:
  - `taker_norm_window`: default=100, low=50, high=200 (int)
  - `atr_short`: default=14, low=7, high=20 (int)
  - `atr_long`: default=100, low=50, high=200 (int)
  - `smooth_window`: default=3, low=1, high=10 (int)
- **适用状态**: `['vol_expand', 'vol_squeeze']`
- **失效条件**: `低波动低清算区间的噪声交易产生虚假信号；高波动但双向清算(多空对冲)导致taker_delta接近零使信号失效；流动性充裕时清算聚类被即时吸收`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`OI_CVD_DIVERGE_V2`
- **公式/逻辑**: ts_corr(ts_delta(open_interest, 1), taker_delta, w) - ts_corr(ts_delta(open_interest, 1), -taker_delta, w)
- **数据依赖**: `['open_interest', 'taker_delta', 'close']`
- **参数范围**:
  - `k`: default=1, low=1, high=3 (int)
  - `w`: default=36, low=12, high=72 (int)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand']`
- **失效条件**: `横盘震荡市场中OI变化由套利或对冲驱动而非方向性投机，信号失效；当交易所OI数据口径变化（如全仓/逐仓切换）时失效`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`OI_D_MOM_V1`
- **公式/逻辑**: ts_zscore(ts_delta(open_interest, k) / ts_delay(open_interest, k), w) * sign(ts_delta(close, k))
- **数据依赖**: `['open_interest', 'close']`
- **参数范围**:
  - `k`: default=6, low=2, high=24 (int)
  - `w`: default=48, low=24, high=120 (int)
- **适用状态**: `['trend_up', 'trend_down']`
- **失效条件**: `当OI急剧膨胀但价格停滞或反转（背离）时失效；极端挤仓(short squeeze / long squeeze)期间信号反向；低OI标的中噪音过大导致假信号`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`TakerCVD_Divergence_V1`
- **公式/逻辑**: ts_corr(taker_delta_norm,cvd_norm,15)
- **数据依赖**: `['taker_delta', 'cvd_norm']`
- **参数范围**:
  - `corr_window`: default=15, low=5, high=30 (int)
- **适用状态**: `vol_expand`
- **失效条件**: `市场情绪一致看涨或看跌且无明显背离时失效`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`delta_vol_zscore_fade_v1`
- **公式/逻辑**: taker_delta = taker_buy_vol - taker_sell_vol  cvd = cumsum(taker_delta)  cvd_norm = cvd / ts_max(abs(cvd), 120)  vol_zscore = (volumes - ts_mean(volumes, 60)) / ts_std(volumes, 60)  fade_signal = -1 * cvd_norm * sign(vol_zscore) * ts_rank(abs(taker_delta), 12)  invalidation_mask = (abs(vol_zscore) < 0.5) | (atr_ratio < 0.8)
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes', 'taker_buy_vol', 'taker_sell_vol']`
- **参数范围**:
  - `cvd_norm_lookback`: default=120, low=60, high=240 (int)
  - `vol_zscore_window`: default=60, low=30, high=120 (int)
  - `atr_short`: default=14, low=7, high=21 (int)
  - `atr_long`: default=60, low=30, high=120 (int)
  - `activity_rank_window`: default=12, low=6, high=24 (int)
- **适用状态**: `['vol_expand', 'trend_up', 'trend_down']`
- **失效条件**: `(1)在强趋势行情中CVD持续单边运动，fade信号会反复被止损——此时需叠加regime_v1的状态过滤器，仅在vol_squeeze→vol_expand转折期使用。(2)当vol_zscore的Z-score低于0.5时放量信号不够显著，因子被mask掉。(3)交易所若缺失taker数据则因子完全不可用，需降级为纯价格因子。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`FundOIMom_003_v1`
- **公式/逻辑**: zscore(ts_delta(open_interest, 1), window) * sign(ts_delta(funding_rate, 1)) * ts_decay_linear(sign(taker_delta), decay_window)
- **数据依赖**: `['funding_rate', 'open_interest', 'taker_delta', 'closes']`
- **参数范围**:
  - `window`: default=36, low=12, high=72 (int)
  - `decay_window`: default=12, low=4, high=24 (int)
  - `oi_change_threshold`: default=0.5, low=0.1, high=2.0 (float)
- **适用状态**: `['trend_up', 'trend_down']`
- **失效条件**: `当taker_delta方向与OI/费率信号持续背离时(持续超过decay_window的2倍)，信号可能为虚假建仓或对冲行为；极端市场事件(闪崩、监管新闻)导致所有microstructure指标失效`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`Alpha_FR_OI_Divergence_v1`
- **公式/逻辑**: -rank_z(ts_mean(funding_rate, fwnd)) * rank_z(ts_delta(open_interest, oiwnd))
- **数据依赖**: `['funding_rate', 'open_interest', 'mark_price']`
- **参数范围**:
  - `fwnd`: default=24, low=6, high=72 (int)
  - `oiwnd`: default=12, low=3, high=36 (int)
  - `rank_wnd`: default=96, low=48, high=288 (int)
- **适用状态**: `['vol_expand', 'trend_up', 'trend_down']`
- **失效条件**: `当FR与OI同向运动（FR正+OI增 或 FR负+OI增）时无背离信号，因子趋近于零；在极端单边趋势中（如连续暴跌/暴涨超过3σ），资金费率可能因交易所限价机制被压缩至接近零，此时OI变化主要反映流动性冲击而非方向性信号，因子失效；在低OI环境下（OI低于历史10分位），OI的绝对变化噪声过大，信号不可靠。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`CVD_REGIME_MOMENTUM_v1`
- **公式/逻辑**: cvd = ts_sum(taker_delta, lookback_regime); cvd_norm = cvd / (ts_max(abs(cvd), long_lookback) + eps); adaptive_lookback = base_lb * (1 + regime_expand_mult * (1 if vol_expand else 0) + regime_squeeze_mult * (1 if vol_squeeze else 0)); alpha = ts_delta(cvd_norm, adaptive_lookback) / (ts_std(cvd_norm, adaptive_lookback) + eps)
- **数据依赖**: `['taker_buy_vol', 'taker_sell_vol', 'volumes', 'highs', 'lows', 'closes']`
- **参数范围**:
  - `base_lb`: default=24, low=6, high=48 (int)
  - `long_lookback`: default=120, low=48, high=240 (int)
  - `regime_expand_mult`: default=1.0, low=0.5, high=2.0 (float)
  - `regime_squeeze_mult`: default=-0.4, low=-0.7, high=0.0 (float)
  - `lookback_regime`: default=18, low=6, high=48 (int)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand', 'vol_squeeze']`
- **失效条件**: `当 taker_delta 数据存在采样延迟或交易所 API 限流导致数据缺失时，CVD 累积产生断点；在极端低流动性时段（如亚洲凌晨），volume 极小导致归一化不稳定；当市场出现大幅跳空后 regime 分类失效（滞后 1-2 根 bar）。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`OFI_IMPACT_REGIME_v1`
- **公式/逻辑**: impact_raw = abs(ts_delta(close, 1)) / (volumes * avg_price + eps); ofi = (taker_buy_vol - taker_sell_vol) / (taker_buy_vol + taker_sell_vol + eps); regime_weight = sigmoid((ts_ewm_vol(returns, ewm_alpha) - vol_median) / (vol_iqr + eps)); alpha = ts_corr(ofi, impact_raw, corr_window) * regime_weight
- **数据依赖**: `['closes', 'volumes', 'taker_buy_vol', 'taker_sell_vol', 'highs', 'lows']`
- **参数范围**:
  - `ewm_alpha`: default=0.1, low=0.02, high=0.3 (float)
  - `corr_window`: default=30, low=10, high=60 (int)
  - `vol_median_lb`: default=120, low=48, high=240 (int)
  - `sigmoid_sharpness`: default=2.0, low=0.5, high=5.0 (float)
- **适用状态**: `['vol_expand', 'trend_up', 'trend_down']`
- **失效条件**: `当市场出现单边极端行情（如连续涨停/跌停板级别波动）时，impact_raw 饱和失真；当做市商撤单导致 bid-ask spread 突然扩大时，taker 数据不能反映真实供需；在波动率 regime 快速切换区间（vol_median 过时）时权重不稳定。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`FR_EXHAUSTION_DELTA_REGIME_V1`
- **公式/逻辑**: sign(funding_rate) * (1 - ts_corr(taker_delta, ts_delta(close, 1), lookback)) * ts_rank(abs(funding_rate), fr_lookback)
- **数据依赖**: `['closes', 'taker_delta', 'funding_rate']`
- **参数范围**:
  - `lookback`: default=30, low=15, high=60 (int)
  - `fr_lookback`: default=120, low=60, high=240 (int)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand']`
- **失效条件**: `资金费率长时间处于中性区间（零附近±1σ内），taker_delta与returns的滚动相关性保持稳定高位（>0.6），表明攻击力量仍与价格紧密耦合，耗竭尚未发生；趋势中段taker攻击持续放量且价格同步响应时信号为噪声`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`FR_TAKER_EXHAUSTION_VELOCITY_V1`
- **公式/逻辑**: sign(funding_rate) * (-1 * ts_delta(ts_ema(taker_delta, fast_k), slow_k)) * ts_rank(abs(funding_rate), fr_lookback)
- **数据依赖**: `['taker_delta', 'funding_rate']`
- **参数范围**:
  - `fast_k`: default=3, low=2, high=10 (int)
  - `slow_k`: default=15, low=10, high=30 (int)
  - `fr_lookback`: default=120, low=60, high=240 (int)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand']`
- **失效条件**: `资金费率无明显偏向（z-score绝对值<1.0），taker_delta短期EMA持续高于长期EMA且差值扩大（攻击仍在加速），或市场处于低波动横盘期taker攻击本身稀疏`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`OrderBook_Depth_Imbalance`
- **公式/逻辑**: imb = (bid_sz[0]-ask_sz[0]) / (bid_sz[0]+ask_sz[0]); delta_imbalance = ts_delta(imb, 5); snapback_z = ts_standardize(delta_imbalance, 20)
- **数据依赖**: `['bid_sz', 'ask_sz']`
- **参数范围**:
  - `depth_window`: default=5, low=3, high=10 (int)
  - `z_window`: default=20, low=10, high=40 (int)
- **适用状态**: `['vol_squeeze', 'trend_up']`
- **失效条件**: `若盘口深度持续增长且未出现反转，则 imbalance 失效；在极大行情波动时 (如 1h 跳空外缘 ) 该因子可能提前触发`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`TakerExhaustion_Ratio`
- **公式/逻辑**: te_ratio = abs(taker_delta) / (vol * pct_change(close,1)*100); z_te = ts_standardize(te_ratio, 30)
- **数据依赖**: `['taker_delta', 'vol', 'close']`
- **参数范围**:
  - `window_te`: default=20, low=10, high=60 (int)
  - `window_z`: default=30, low=20, high=60 (int)
- **适用状态**: `['vol_expand', 'trend_up']`
- **失效条件**: `若 price momentum 持续增强且 volume 同步放大，则 taker exhaustion 未发生；止损为 close 突破 1h 阻力/支撑位`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`ExhaustionSnapback_v1`
- **公式/逻辑**: eps=1e-8; wick_long=(close-low)/(high-low+eps); wick_short=(high-close)/(high-low+eps); vol_ratio=volume/ts_median(volume,vol_med_lb); sweep_long=((wick_long>wick_thr)&(vol_ratio>vol_mul)&(low<ts_delay(low,1))).astype(float); sweep_short=((wick_short>wick_thr)&(vol_ratio>vol_mul)&(high>ts_delay(high,1))).astype(float); liq_event=sweep_long+sweep_short; recent_rate=ts_sum(liq_event,rate_win); older_rate=ts_delay(ts_sum(liq_event,rate_win),rate_delay); exhaustion=clip(older_rate-recent_rate,0,Inf); recent_range=ts_max(high,range_win)-ts_min(low,range_win); older_range=ts_delay(ts_max(high,range_win)-ts_min(low,range_win),range_win)+eps; range_contract=clip((older_range-recent_range)/older_range,0,1); bias=ts_sum(sweep_long-sweep_short,bias_lb); factor=bias*exhaustion*range_contract
- **数据依赖**: `['opens', 'closes', 'highs', 'lows', 'volumes']`
- **参数范围**:
  - `wick_thr`: default=0.6, low=0.4, high=0.8 (float)
  - `vol_mul`: default=1.8, low=1.2, high=3.0 (float)
  - `rate_win`: default=5, low=3, high=10 (int)
  - `rate_delay`: default=5, low=3, high=10 (int)
  - `range_win`: default=5, low=3, high=10 (int)
  - `bias_lb`: default=10, low=5, high=20 (int)
  - `vol_med_lb`: default=50, low=30, high=100 (int)
- **适用状态**: `['vol_expand', 'vol_squeeze']`
- **失效条件**: `清算潮未进入耗竭阶段（持续级联中）时因子持续输出零信号，可能错过趋势延续行情；市场出现新的外部冲击（如宏观数据发布）打断耗竭过程、重新触发新一轮清算潮时，前一轮耗竭信号失效；在极端低流动性时段（如亚洲凌晨），波幅自然收缩不代表耗竭，产生伪信号；rate_win与rate_delay的比值决定耗竭检测的灵敏度，过短则噪声大，过长则信号滞后。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`LiqSweepDensity_v1`
- **公式/逻辑**: eps=1e-8; wick_long=(close-low)/(high-low+eps); wick_short=(high-close)/(high-low+eps); vol_ratio=volume/ts_median(volume,vol_med_lb); sweep_long=((wick_long>wick_thr)&(vol_ratio>vol_mul)&(low<ts_delay(low,1))).astype(float); sweep_short=((wick_short>wick_thr)&(vol_ratio>vol_mul)&(high>ts_delay(high,1))).astype(float); factor=ts_sum(sweep_long-sweep_short,density_lb)
- **数据依赖**: `['opens', 'closes', 'highs', 'lows', 'volumes']`
- **参数范围**:
  - `wick_thr`: default=0.6, low=0.4, high=0.8 (float)
  - `vol_mul`: default=1.8, low=1.2, high=3.0 (float)
  - `density_lb`: default=20, low=10, high=40 (int)
  - `vol_med_lb`: default=50, low=30, high=100 (int)
- **适用状态**: `['vol_expand', 'trend_down']`
- **失效条件**: `低波动率震荡市中，长影线为常规随机噪声而非清算信号，因子失效；单边强趋势行情中（如BTC连续单边上涨/下跌超15%），长影线为趋势延续的中继形态而非反转信号，因子产生反向噪声；交易所突然调整维持保证金率或引入渐进式平仓机制时，清算事件的K线形态特征发生结构性变化，历史参数失效。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`CVD_momentum_regime_v1`
- **公式/逻辑**: ts_regression_slope(cvd_norm, reg_len) * (taker_delta_ema_fast - taker_delta_ema_slow) / ts_std(taker_delta_ema_fast - taker_delta_ema_slow, std_len) * ifelse(close > ema(close, trend_len), 1, 0)
- **数据依赖**: `['closes', 'taker_delta', 'cvd_norm', 'volumes']`
- **参数范围**:
  - `reg_len`: default=15, low=8, high=30 (int)
  - `ema_fast`: default=8, low=3, high=15 (int)
  - `ema_slow`: default=21, low=12, high=34 (int)
  - `std_len`: default=20, low=10, high=30 (int)
  - `trend_len`: default=50, low=30, high=100 (int)
- **适用状态**: `['trend_up']`
- **失效条件**: `trend_down中资金流反转频繁，CVD斜率信号与价格走势背离率高；横盘震荡中taker_delta信号噪声大，信噪比不足以覆盖交易成本。极端流动性事件（如闪崩/闪涨）中taker_delta严重扭曲。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`Microstructural_gap_fill_v1`
- **公式/逻辑**: sum(taker_buy_volume - taker_sell_volume, gap_detect_len) / sum(volumes, gap_detect_len) * (ts_mean(close, fast_ma) - ts_mean(close, slow_ma)) / ts_std(close, slow_ma) * zscore(taker_large_trade_ratio, 20)
- **数据依赖**: `['closes', 'volumes', 'taker_buy_volume', 'taker_sell_volume', 'taker_large_trade_ratio']`
- **参数范围**:
  - `gap_detect_len`: default=12, low=6, high=24 (int)
  - `fast_ma`: default=8, low=3, high=15 (int)
  - `slow_ma`: default=34, low=21, high=55 (int)
  - `zscore_window`: default=20, low=10, high=40 (int)
- **适用状态**: `['trend_up', 'vol_expand']`
- **失效条件**: `trend_down中大单净买入可能是抄底行为而非趋势延续，信号反转概率高；低流动性时段大单占比指标噪声极大；taker数据缺失或延迟时因子完全失效。高频闪崩场景中大单指标方向性错误。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`LiQuid_Cascade_Mom_01`
- **公式/逻辑**: z_score(taker_buy_vol - taker_sell_vol, 50) * sign(ts_delta(close, 3)) * exp(-decay_rate * bars_since_liquidation_spike)
- **数据依赖**: `['closes', 'taker_buy_vol', 'taker_sell_vol', 'volumes', 'funding_rate', 'open_interest']`
- **参数范围**:
  - `zscore_window`: default=50, low=20, high=100 (int)
  - `momentum_lag`: default=3, low=1, high=6 (int)
  - `decay_rate`: default=0.15, low=0.05, high=0.4 (float)
  - `liq_spike_threshold`: default=2.5, low=1.5, high=4.0 (float)
- **适用状态**: `['trend_down', 'vol_expand']`
- **失效条件**: `当清算事件后立即出现反向大单（主动抄底/抛压）导致 taker_delta 迅速反转时失效；在极端低波动（vol_squeeze）环境下清算事件本身稀少且深度浅，信号噪声比恶化；连续多次清算后的第三次及以后清算动量显著衰减（级联饱和）。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`Microstructure_TakerImbal_CVDZscore_v1`
- **公式/逻辑**: delta = taker_buy_vol - taker_sell_vol; cvd = cumsum(delta); z_cvd = (cvd - ts_mean(cvd, 30)) / ts_std(cvd, 30); imbalance_ratio = delta / (taker_buy_vol + taker_sell_vol + epsilon); alpha = ts_rank(z_cvd, 10) * sign(ema(imbalance_ratio, 5))
- **数据依赖**: `['closes', 'volumes', 'taker_delta', 'cvd_norm', 'taker_buy_vol', 'taker_sell_vol', 'highs', 'lows', 'opens']`
- **参数范围**:
  - `cvd_zscore_window`: default=30, low=15, high=60 (int)
  - `cvd_rank_window`: default=10, low=5, high=20 (int)
  - `imbalance_ema_span`: default=5, low=3, high=12 (int)
  - `neutral_threshold`: default=0.05, low=0.03, high=0.1 (float)
  - `epsilon`: default=1e-08, low=1e-10, high=1e-06 (float)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand', 'vol_squeeze']`
- **失效条件**: `当taker_delta数据缺失或占总成交量比例低于15%时因子不可用；当imbalance_ratio连续5根K线绝对值<0.05时视为订单流中性区，信号衰减50%；当出现极端插针(K线实体/影线比<0.2且振幅>3%)时冻结信号1根K线`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`OFI_persistence_score_v1`
- **公式/逻辑**: ts_mean(sign(taker_delta) == sign(ts_delta(close, 1)), lookback) * (ts_sum(taker_delta, lookback) / ts_sum(abs(taker_delta), lookback))
- **数据依赖**: `['closes', 'taker_delta']`
- **参数范围**:
  - `lookback`: default=24, low=6, high=48 (int)
- **适用状态**: `['trend_up', 'trend_down']`
- **失效条件**: `1) 高频震荡市场中taker_delta符号频繁翻转导致一致性得分趋近0.5，信号失效；2) 低流动性时段（亚洲深夜/节假日）taker_delta分布扭曲，持久性得分产生虚假信号；3) 极端单边行情中所有bar方向一致导致得分饱和，丧失区分度。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`cvd_price_divergence_v1`
- **公式/逻辑**: ts_rank(ts_delta(close, lookback), lookback) - ts_rank(ts_delta(cvd_norm, lookback), lookback)
- **数据依赖**: `['closes', 'cvd_norm']`
- **参数范围**:
  - `lookback`: default=12, low=4, high=36 (int)
- **适用状态**: `['trend_up', 'trend_down']`
- **失效条件**: `1) 低波动盘整期中价格与CVD同步无方向移动，背离信号无经济含义；2) 单根巨量K线（如清算瀑布）导致CVD瞬间跳跃产生假背离；3) 交割/交割前资金费率极端时CVD分布偏移，rank值失真。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`delta_impulse_absorb_v1`
- **公式/逻辑**: abs(ts_sum(taker_delta, impulse_window)) / (ts_std(taker_delta, decay_window) * sqrt(decay_window) + eps) * sign(ts_sum(taker_delta, impulse_window))
- **数据依赖**: `['taker_delta']`
- **参数范围**:
  - `impulse_window`: default=6, low=3, high=12 (int)
  - `decay_window`: default=36, low=12, high=72 (int)
  - `eps`: default=1e-08, low=1e-10, high=1e-06 (float)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand']`
- **失效条件**: `1) 流动性真空期（极端行情/闪崩）中分母标准差飙升导致信号压缩至零；2) 大量冰山订单/算法拆单导致taker_delta无法反映真实流动性吸收；3) 同向持续单边市中impulse持续累积不回归，信号饱和。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`OI_PRICE_REGIME_003_v1`
- **公式/逻辑**: ret_5m = (close - ts_delay(close, 5)) / ts_delay(close, 5)
oi_chg_pct = (open_interest - ts_delay(open_interest, 5)) / ts_delay(open_interest, 5)
regime = sign(ret_5m) * sign(oi_chg_pct)
factor = ts_mean(regime, 6) * abs(ts_std(oi_chg_pct, 24))
- **数据依赖**: `['close', 'open_interest']`
- **参数范围**:
  - `ret_k`: default=5, low=3, high=12 (int)
  - `regime_ma`: default=6, low=3, high=18 (int)
  - `vol_scale_lookback`: default=24, low=12, high=48 (int)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand']`
- **失效条件**: `当OI变动率的标准差极低（低于历史5分位），说明市场处于'死水'状态，regime信号本身是噪音而非信息。在BTC现货ETF大额申赎期间（可通过链上数据确认），OI变动可能由套利交易驱动而非方向性交易，此时regime解读失效。单K线OI跳变（>3σ）可能是数据异常，需过滤。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`PFIMOM_001`
- **公式/逻辑**: ts_corr(ts_delta(cvd_norm,1), ts_delta(close,1), window) * sign(taker_delta_ma) * (1 - ts_corr(vol_taker_ratio, close_pct, window))
- **数据依赖**: `['closes', 'taker_delta', 'cvd_norm', 'volumes', 'taker_buy_vol', 'taker_sell_vol']`
- **参数范围**:
  - `window`: default=20, low=10, high=40 (int)
  - `taker_ma_window`: default=10, low=5, high=20 (int)
- **适用状态**: `['trend_up', 'vol_squeeze']`
- **失效条件**: `vol_expand阶段价格跳空时，被动挂单流信号快速失效，因为跳空直接穿透簿层不触发挂单消耗逻辑；趋势反转初期cvd与价格解耦导致信号滞后反转`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`TEXS_002`
- **公式/逻辑**: -ts_rank(taker_delta, decay_window) * tanh(ts_zscore(close - ts_ema(close, ema_window), ema_window)) * (1 - ts_rank(ts_std(close_pct, vol_window), vol_window))
- **数据依赖**: `['closes', 'taker_delta', 'taker_buy_vol', 'taker_sell_vol', 'volumes']`
- **参数范围**:
  - `decay_window`: default=30, low=15, high=60 (int)
  - `ema_window`: default=20, low=8, high=40 (int)
  - `vol_window`: default=20, low=10, high=40 (int)
- **适用状态**: `['vol_squeeze', 'vol_expand']`
- **失效条件**: `强单边趋势中taker连续消耗是正常的趋势推进特征而非耗尽信号，导致大量虚假反转信号；宏观事件驱动的流动性枯竭场景下snapback逻辑完全失效`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`cvDivergence_v1`
- **公式/逻辑**: price_rank = ts_rank(high, L); cvd_rank = ts_rank(cvd, L); div_raw = price_rank - cvd_rank; div_z = (div_raw - ts_mean(div_raw, L)) / (ts_std(div_raw, L) + 1e-8); score = div_z * sign(price_rank - 0.5); clip(score, -3, 3)
- **数据依赖**: `['highs', 'lows', 'closes', 'volumes', 'cvd']`
- **参数范围**:
  - `lookback`: default=48, low=24, high=120 (int)
  - `clip_bound`: default=3.0, low=1.5, high=5.0 (float)
- **适用状态**: `['trend_up', 'trend_down']`
- **失效条件**: `1) vol_squeeze 期间 CVD 信号噪声极大，排名分布退化导致虚假背离; 2) 极端趋势行情中（如连续 >7σ 事件），价格惯性可长期压制 CVD 回归; 3) 当 CVD 数据源出现采样缺失或交易所 API 滞后更新时，排名计算不可靠`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`cvdPersistDiv_v1`
- **公式/逻辑**: div_sign = sign(ts_rank(high, L1) - ts_rank(cvd, L1)); persist = 0; for i in 1..L2: persist += (div_sign[i] == div_sign[0]) ? 1 : 0; persist_ratio = persist / L2; intensity = ts_zscore(ts_rank(high, L1) - ts_rank(cvd, L1), L1); score = persist_ratio * intensity * div_sign
- **数据依赖**: `['highs', 'closes', 'cvd']`
- **参数范围**:
  - `lookback_rank`: default=48, low=24, high=120 (int)
  - `lookback_persist`: default=5, low=3, high=12 (int)
  - `min_persist_ratio`: default=0.6, low=0.4, high=0.85 (float)
- **适用状态**: `['trend_up', 'trend_down']`
- **失效条件**: `1) 在高波动区间 vol_expand 中，背离可能因价格剧烈反转而假性持续; 2) 持续性计算对 lookback_l2 窗口敏感，过短窗口产生伪持续; 3) 当 CVD 计算基于有限 tick 级数据（非全量逐笔）时，持续性可能被放大`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`cvdSlopeCross_v1`
- **公式/逻辑**: price_slope = ts_linreg_slope(close, L); cvd_slope = ts_linreg_slope(cvd, L); slope_ratio = cvd_slope / (abs(price_slope) + 1e-8); cross_score = sigmoid(slope_ratio - 1) * 2 - 1; adjusted = cross_score * sign(price_slope)
- **数据依赖**: `['closes', 'cvd']`
- **参数范围**:
  - `lookback`: default=36, low=12, high=96 (int)
  - `sigmoid_k`: default=2.0, low=0.5, high=5.0 (float)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand']`
- **失效条件**: `1) vol_squeeze 中斜率估计的方差急剧增大，t 检验效力不足; 2) 当 CV 和近似线性背离但价格处于流动性真空（thin book）时，小量 CVD 变化可扭曲斜率; 3) 重大事件前后（如 ETF 审批/宏观数据发布），结构性断裂使历史斜率外推失效`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`cvdVolProfileDiv_v1`
- **公式/逻辑**: vol_ratio = volume / (ts_ewm(volume, L) + 1e-8); high_vol_mask = (vol_ratio > vol_thresh); cvd_hv = ts_sum(cvd * high_vol_mask, L) / (ts_sum(high_vol_mask, L) + 1e-8); cvd_lv = ts_sum(cvd * (1 - high_vol_mask), L) / (ts_sum(1 - high_vol_mask, L) + 1e-8); regime_div = (cvd_hv - cvd_lv) / (abs(cvd_hv + cvd_lv) + 1e-8); price_dir = sign(ts_mean(close, L) - ts_delay(ts_mean(close, L), L)); score = regime_div * (-price_dir)
- **数据依赖**: `['closes', 'volumes', 'cvd']`
- **参数范围**:
  - `ewm_span`: default=60, low=20, high=180 (int)
  - `vol_threshold`: default=1.5, low=1.2, high=2.5 (float)
  - `lookback`: default=72, low=24, high=144 (int)
- **适用状态**: `['vol_expand', 'trend_up', 'trend_down']`
- **失效条件**: `1) vol_squeeze 中高/低量样本量不均衡，regime 划分失效; 2) 当做市商大量对冲导致 CVD 本身失真时，体制内 CVD 均值不可靠; 3) 极端单边行情中高量持续出现，阈值判断退化为噪声`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`EXP_CONFIRM_003`
- **公式/逻辑**: recent_squeeze = ts_mean(squeeze_state, squeeze_lb); vol_surge = ts_mean(volumes, vol_short) / (ts_mean(volumes, vol_long) + 1e-9); cvd_dir = ts_sum(taker_delta, cvd_short) / (ts_sum(abs(taker_delta), cvd_short) + eps); signal = clamp(recent_squeeze, 0, 1) * clamp(vol_surge - vol_thresh, 0, Inf) * cvd_dir
- **数据依赖**: `['volumes', 'taker_delta', 'closes', 'highs', 'lows']`
- **参数范围**:
  - `squeeze_lb`: default=30, low=10, high=60 (int)
  - `vol_short`: default=3, low=1, high=10 (int)
  - `vol_long`: default=60, low=30, high=120 (int)
  - `cvd_short`: default=12, low=3, high=24 (int)
  - `vol_thresh`: default=1.5, low=1.2, high=3.0 (float)
- **适用状态**: `['vol_expand']`
- **失效条件**: `交易所taker_delta数据延迟或缺失；大户操纵成交量制造假vol_surge（wash trading）；低流动性时段order flow噪声过大；市场结构变化导致历史squeeze→expand关系失效（如监管限制导致的结构性流动性断裂）`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`LiquidityHysteresis_v1`
- **公式/逻辑**: ts_regression_slope(depth_imbalance, return_lag1, window_reg) * ts_kurtosis(taker_delta, window_kurt) / (ts_entropy(volume_bucketed, window_ent) + eps)
- **数据依赖**: `['closes', 'volumes', 'taker_buy_vol', 'taker_sell_vol', 'taker_delta', 'depth_bid', 'depth_ask']`
- **参数范围**:
  - `window_reg`: default=60, low=30, high=120 (int)
  - `window_kurt`: default=30, low=15, high=60 (int)
  - `window_ent`: default=48, low=24, high=96 (int)
  - `n_vol_buckets`: default=10, low=5, high=20 (int)
  - `lag_return`: default=1, low=1, high=3 (int)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand']`
- **失效条件**: `(1) 深度数据质量差时（如只有一档盘口），depth_imbalance信号不可靠；(2) 成交量集中度极端高（top 10% K线贡献>60%总量）时熵估计偏差大；(3) 高频做市策略集中时段（如开盘前15min）限价单簿结构被策略性扭曲`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`TakerFlowMomentum_v1`
- **公式/逻辑**: ts_rank(cvd_norm / (ts_std(cvd_norm, lookback_cvd) + eps), window_rank) - ts_rank(ts_std(returns, lookback_vol) / (ts_std(returns, lookback_vol_ref) + eps), window_rank)
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes', 'taker_buy_vol', 'taker_sell_vol', 'cvd_norm']`
- **参数范围**:
  - `lookback_cvd`: default=20, low=10, high=40 (int)
  - `lookback_vol`: default=20, low=10, high=60 (int)
  - `lookback_vol_ref`: default=120, low=60, high=240 (int)
  - `window_rank`: default=30, low=15, high=60 (int)
- **适用状态**: `['trend_up', 'trend_down']`
- **失效条件**: `(1) 极端vol_squeeze期间(tks_avg < 0.3*ma20)，CVD归一化噪声放大，信号失真；(2) 跨所套利活跃时段（亚洲凌晨03:00-05:00 UTC）CVD在单所上的信息含量下降；(3) 当ts_kurtosis(returns, 50) > 8时，尾部事件使rank统计量不稳定`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`CostResilientFlowDivergence_v1`
- **公式/逻辑**: ts_rank(taker_delta_norm, lb1) - sign(ts_regression_slope(close, lb2)) * ts_rank(abs(close - vwap), lb1)
- **数据依赖**: `['taker_buy_volume', 'taker_sell_volume', 'volume', 'closes', 'highs', 'lows', 'cumulative_quote_volume']`
- **参数范围**:
  - `lb1`: default=10, low=6, high=24 (int)
  - `lb2`: default=20, low=10, high=48 (int)
  - `vwap_half_life`: default=1.0, low=0.5, high=3.0 (float)
- **适用状态**: `['trend_up', 'trend_down', 'vol_squeeze']`
- **失效条件**: `1) vol_expand 阶段跳空或极端事件中 VWAP 锚定失效，VWAP 本身滞后；2) 交易所维护或 API 延迟导致 volume 数据缺失时 taker_delta_norm 计算异常；3) 低波动横盘末期突破方向不确定时，簿层弹性信号可能与突破方向相反。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`TakerFlowImpulse_v1`
- **公式/逻辑**: ts_sum(taker_delta, lookback) / ts_sum(volume, lookback) * ts_zscore(taker_delta / volume, lookback)
- **数据依赖**: `['taker_buy_volume', 'taker_sell_volume', 'volume', 'closes', 'trades_count']`
- **参数范围**:
  - `lookback`: default=12, low=6, high=30 (int)
  - `zscore_threshold`: default=1.5, low=0.5, high=3.0 (float)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand']`
- **失效条件**: `1) vol_squeeze 状态下连续窄幅横盘，taker_delta 在零附近高频振荡导致信号退化为噪声；2) 极端流动性枯竭事件（如闪崩/闪电拉升）中 order book 薄层被穿透，taker_delta 信号会因 price impact 非线性而产生误导性高值；3) 巨鲸分拆大单为冰山单或 TWAP 执行时，taker_ratio 会被人为压低。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`TakerRegimePersistence_v1`
- **公式/逻辑**: clamp(taker_ratio_ma - taker_ratio_slow_ma, -1, 1) * ts_corr(taker_delta, returns, lb)
- **数据依赖**: `['taker_buy_volume', 'taker_sell_volume', 'volume', 'closes', 'returns']`
- **参数范围**:
  - `fast_ma`: default=6, low=3, high=12 (int)
  - `slow_ma`: default=24, low=12, high=48 (int)
  - `corr_lb`: default=15, low=6, high=30 (int)
- **适用状态**: `['trend_up', 'trend_down']`
- **失效条件**: `1) vol_expand 期间短周期均线系统容易产生交叉噪声；2) 市场出现结构性断裂（如监管事件、交易所故障）时历史 regime 分类失效；3) 单一大型被动单吃掉连续多笔 taker 单时 taker_ratio 会产生虚假脉冲。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`cvd_abs_regime_v1`
- **公式/逻辑**: cvd_abs_ratio = sign(ts_sum(taker_delta, W_abs)) * (ts_sum(abs(taker_delta), W_abs) / (ts_sum(abs(close - ts_delay(close, 1)), W_abs) + eps)); gate = sigmoid(k_gate * (cvd_abs_ratio - tau_abs)); regime_signal = gate
- **数据依赖**: `['close', 'taker_delta']`
- **参数范围**:
  - `W_abs`: default=12, low=6, high=36 (int)
  - `k_gate`: default=2.5, low=1.0, high=5.0 (float)
  - `tau_abs`: default=1.5, low=0.5, high=4.0 (float)
- **适用状态**: `['vol_squeeze', 'vol_expand']`
- **失效条件**: `长时间维持极高abs_ratio但价格未突破（可能是僵尸单/非真实吸收）；CVD持续单向但价格反向运动超过2倍ATR（吸收方被击败，趋势反转）；网络延迟或数据缺失导致taker_delta不准`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`vacuum_cvd_imbal_v1`
- **公式/逻辑**: vol_range = ts_max(high, W_outer) - ts_min(low, W_outer) + eps; density = ts_sum(volume, W_inner) / vol_range; vac_depth = 1 - sigmoid(k_vac * (log(density) - ts_median(log(density), W_calib))); buy_vol = ts_sum(max(taker_delta, 0), W_imbal); sell_vol = ts_sum(max(-taker_delta, 0), W_imbal); imbalance = (buy_vol - sell_vol) / (buy_vol + sell_vol + eps); entry_signal = vac_depth * imbalance * tanh(imbalance * conf_scale)
- **数据依赖**: `['high', 'low', 'close', 'volume', 'taker_delta']`
- **参数范围**:
  - `W_inner`: default=6, low=3, high=12 (int)
  - `W_outer`: default=48, low=24, high=96 (int)
  - `W_calib`: default=120, low=48, high=288 (int)
  - `W_imbal`: default=6, low=3, high=15 (int)
  - `k_vac`: default=3.0, low=1.5, high=6.0 (float)
  - `conf_scale`: default=2.0, low=1.0, high=4.0 (float)
- **适用状态**: `['vol_squeeze']`
- **失效条件**: `volume突然暴增导致vac_depth快速下降（真空被填充）；imbalance信号方向与价格已走出方向超过1ATR（滞后入场）；wash trading/taker_delta噪声导致imbalance失真；跨交易所套利行为干扰单所微观结构`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`CvdAbsorptionReversal_5m_v1`
- **公式/逻辑**: signal = -sign(cvd_norm) * ts_regression_slope(cvd_norm, 20) * ts_zscore(close, 20) * ts_kurtosis(close, 20)
- **数据依赖**: `['closes', 'volumes', 'cvd_norm']`
- **参数范围**:
  - `cvd_lookback`: default=20, low=10, high=40 (int)
  - `price_lookback`: default=20, low=10, high=40 (int)
  - `kurt_window`: default=20, low=10, high=40 (int)
- **适用状态**: `['vol_squeeze', 'trend_down']`
- **失效条件**: `趋势加速期（close与cvd同向且斜率>2σ）；低流动性时段（成交量<均值0.3x）；宏观事件驱动单边行情（如ETF审批消息后2h内）`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`TakerPressureDecay_5m_v1`
- **公式/逻辑**: taker_delta = taker_buy_vol - taker_sell_vol; alpha = ts_ewm_alpha(taker_delta, 5); decay_halflife = -log(2) / log(abs(alpha / ts_delay(alpha, 5)) + 1e-8); signal = -sign(alpha) * ts_zscore(alpha, 50) * ts_clip(decay_halflife, 0, 20) / 20
- **数据依赖**: `['closes', 'volumes', 'taker_buy_vol', 'taker_sell_vol']`
- **参数范围**:
  - `ewma_span`: default=5, low=3, high=10 (int)
  - `zscore_lookback`: default=50, low=30, high=100 (int)
  - `min_alpha_threshold`: default=0.05, low=0.02, high=0.1 (float)
- **适用状态**: `['trend_up', 'vol_expand']`
- **失效条件**: `alpha绝对值<0.05（压力信号太弱无统计意义）；连续8根K线同向taker delta（强单边行情，decay模型失效）；成交量低于10周期均值20%（流动性不足导致EWMA估计偏误）`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`AbsorptionIntensityRatio_v2`
- **公式/逻辑**: intensity = sum(abs(taker_delta), N) / (ts_std(returns, N) * sqrt(N) + eps); price_efficiency = abs(sum(returns, N)) / (sum(abs(returns), N) + eps); absorption_ratio = intensity * (1 - price_efficiency); signal = ts_rank(absorption_ratio, M)
- **数据依赖**: `['taker_delta', 'returns', 'closes', 'volumes', 'spread']`
- **参数范围**:
  - `N`: default=8, low=4, high=20 (int)
  - `M`: default=30, low=15, high=60 (int)
  - `eff_floor`: default=0.02, low=0.005, high=0.1 (float)
- **适用状态**: `['vol_squeeze', 'trend_down', 'trend_up']`
- **失效条件**: `在波动率持续膨胀的恐慌性抛售中失效（此时吸收力量不足以阻止价格下跌）；当bid-ask spread异常扩大时信号失真（做市商撤退导致吸收判断失效）；若连续多根K线均为高absorption_ratio但价格持续下行，说明吸收方已被耗尽`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`CvdPriceDivergence_v1`
- **公式/逻辑**: diverge = corr(taker_delta, returns, N) * std(taker_delta, N) / (std(returns, N) + eps); absorption_score = -diverge * ts_rank(-cvd_norm - ts_regression(cvd_norm, bar_idx, N), N)
- **数据依赖**: `['closes', 'taker_delta', 'cvd_norm', 'volumes', 'returns']`
- **参数范围**:
  - `N`: default=12, low=6, high=24 (int)
  - `rank_N`: default=20, low=10, high=40 (int)
- **适用状态**: `['trend_down', 'vol_squeeze', 'vol_expand']`
- **失效条件**: `当市场处于单边强趋势且无吸收迹象时失效；若taker_delta与价格同向极端波动（无背离），说明是真实的价格发现而非吸收；在流动性极低的闪崩场景中，吸收判断不可靠`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`cvd_absorb_duration_v2`
- **公式/逻辑**: pressure = abs(taker_delta) / (ts_max(highs, 5) - ts_min(lows, 5) + 1e-9); is_absorb = (pressure > ts_quantile(pressure, window, pct) AND abs(taker_delta) > ts_mean(abs(taker_delta), window)); consec_absorb = consec_true(is_absorb); cvd_bias = ts_sum(taker_delta, window) / (ts_sum(abs(taker_delta), window) + 1e-9); signal = consec_absorb * cvd_bias / (ts_std(closes / ts_delay(closes, 1) - 1, window) + 1e-9)
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes', 'taker_delta']`
- **参数范围**:
  - `window`: default=12, low=6, high=24 (int)
  - `pct`: default=0.7, low=0.5, high=0.9 (float)
  - `vol_mult`: default=3.0, low=2.0, high=5.0 (float)
- **适用状态**: `['vol_squeeze', 'trend_up', 'trend_down']`
- **失效条件**: `当 consec_absorb 超过阈值但价格已出现大幅单边运动时，可能不是吸收而是趋势中的流动性陷阱；在交易所维护或API延迟导致连续K线 taker_delta 为零的场景下，is_absorb 会产生伪信号；若 market_state 为 vol_expand 且成交量突增3倍以上，吸收假设不成立（主动方力量过强）。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`cvd_absorb_pressure_ratio_v1`
- **公式/逻辑**: absorb = ts_sum(abs(taker_delta), window) / (ts_max(highs, window) - ts_min(lows, window) + 1e-9); cvd_absorb = ts_sum(taker_delta, window); signal = cvd_absorb / ts_std(abs(taker_delta), window) * sign(taker_delta); reveal = ts_rank(signal, reveal_window) * (ts_delay(closes, 1) - closes) / (ts_std(closes, lookback) + 1e-9)
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes', 'taker_delta', 'bid_volume', 'ask_volume']`
- **参数范围**:
  - `window`: default=12, low=4, high=30 (int)
  - `reveal_window`: default=6, low=2, high=12 (int)
  - `lookback`: default=60, low=30, high=120 (int)
- **适用状态**: `['vol_squeeze', 'trend_up', 'trend_down']`
- **失效条件**: `当 absorb_ratio 持续高但价格出现趋势性位移（非压缩）时，说明不是吸收而是单边趋势推进，因子信号被噪声淹没；在极端波动率扩张（vol_expand）且伴随流动性崩塌时，限价单被撤回，吸收模式瓦解；若 taker_delta 本身因数据源问题失真（如深度快照缺失），则因子完全失效。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`cvd_bid_ask_absorb_asym_v3`
- **公式/逻辑**: bid_absorb = ts_sum(max(0, -taker_delta) * (1 - abs(close - low) / (high - low + 1e-9)), window); ask_absorb = ts_sum(max(0, taker_delta) * (1 - abs(close - high) / (high - low + 1e-9)), window); asym = (bid_absorb - ask_absorb) / (bid_absorb + ask_absorb + 1e-9); cvd_net = ts_sum(taker_delta, window); signal = asym * sign(cvd_net) * ts_rank(abs(asym), window) / (ts_std(closes / ts_delay(closes,1) - 1, window) + 1e-9)
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes', 'taker_delta']`
- **参数范围**:
  - `window`: default=10, low=4, high=20 (int)
  - `displacement_threshold`: default=0.3, low=0.1, high=0.5 (float)
- **适用状态**: `['vol_squeeze', 'trend_down']`
- **失效条件**: `在单边急速下跌（连续大阴线+高成交量）中，bid_absorb 高可能是限价单被连续击穿而非真正吸收，需配合价格位移率过滤；当 bid_absorb 和 ask_absorb 同时极高时（如重大新闻事件），不对称信号被对冲掉，因子钝化；若 half_range 长期为零（如交易所数据缺失高低点），加权失效。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`CascadeFunding_Conviction_v1`
- **公式/逻辑**: cascade_raw = ts_sum(taker_delta, L1) / (ts_ewm_std(taker_delta, L1) + ε) × (1 - ts_pct_change(oi, L1) / OI_drop_threshold).clip(0,5) × (volume / ts_ema(volume, L2)).clip(0, V_cap)
cascade_norm = sign(cascade_raw) × (tanh(|cascade_raw|) - tanh(|cascade_raw| - conv_halfwidth))
funding_raw = (funding_rate - ts_mean(funding_rate, L_long)) / (ts_std(funding_rate, L_long) + ε)
funding_norm = sign(funding_raw) × tanh(|funding_raw| / funding_scale)
conviction = cascade_norm × funding_norm × |2×sigmoid(agreement_boost × cascade_norm × funding_norm) - 1|
- **数据依赖**: `['taker_delta', 'oi', 'volumes', 'funding_rate', 'closes', 'highs', 'lows']`
- **参数范围**:
  - `L1`: default=6, low=3, high=15 (int)
  - `L2`: default=20, low=12, high=40 (int)
  - `OI_drop_threshold`: default=0.08, low=0.03, high=0.15 (float)
  - `V_cap`: default=5.0, low=2.0, high=10.0 (float)
  - `L_long`: default=48, low=24, high=120 (int)
  - `funding_scale`: default=0.03, low=0.01, high=0.08 (float)
  - `conv_halfwidth`: default=2.0, low=1.0, high=4.0 (float)
  - `agreement_boost`: default=3.0, low=1.0, high=6.0 (float)
- **适用状态**: `['vol_expand', 'vol_squeeze']`
- **失效条件**: `(1) 两个信号源之一失效时退化为噪声乘积；(2) 市场进入低流动性黑洞（orderbook极薄）导致信号失真；(3) CME/现货ETF大额套利导致永续funding信号脱钩`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`LiqCascade_TakerPressure_v1`
- **公式/逻辑**: signal = ts_rank(ts_sum(taker_delta, L1) / (ts_ewm_std(taker_delta, L1) + ε) × (1 - ts_pct_change(oi, L1) / OI_drop_threshold).clip(0, 5) × (volume / ts_ema(volume, L2)).clip(0, V_spike_cap), L1)
- **数据依赖**: `['taker_delta', 'oi', 'volumes', 'closes', 'highs', 'lows']`
- **参数范围**:
  - `L1`: default=6, low=3, high=15 (int)
  - `L2`: default=20, low=12, high=40 (int)
  - `OI_drop_threshold`: default=0.08, low=0.03, high=0.15 (float)
  - `V_spike_cap`: default=5.0, low=2.0, high=10.0 (float)
- **适用状态**: `['vol_expand']`
- **失效条件**: `(1) OI下降为渐进式去杠杆（无成交量尖峰），非强制清算；(2) 跨标的清算传导导致方向混淆；(3) 极端单边趋势中清算持续叠加不衰减`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`TakerFlow_2H_Delta`
- **公式/逻辑**: cvd_delta_2h_norm = (taker_buy_vol_2h - taker_sell_vol_2h) / ts_std(taker_buy_vol_2h + taker_sell_vol_2h, 24); sign(ts_zscore(cvd_delta_2h_norm, 24))
- **数据依赖**: `['taker_buy_vol_2h', 'taker_sell_vol_2h']`
- **参数范围**:
  - `z_window`: default=24, low=10, high=72 (int)
  - `vol_window`: default=24, low=10, high=72 (int)
- **适用状态**: `vol_squeeze,trend_up`
- **失效条件**: `大额做市单撤单导致CVD剧烈波动但价格未动时误判方向。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`OI_Velocity_Taker_Imbalance_Confirm`
- **公式/逻辑**: ts_sign(oi_v) * ts_sign(taker_delta_norm) * ts_vwap_ratio(close, volume)
- **数据依赖**: `['closes', 'volumes', 'oi', 'taker_delta', 'cvd_norm']`
- **参数范围**:
  - `oi_length`: default=7, low=1, high=30 (int)
  - `taker_length`: default=5, low=1, high=20 (int)
- **适用状态**: `trend_up, trend_down`
- **失效条件**: `价格偏离 VWAP 明显一方向而 OI velocity 与 taker_delta 符号相反，表明资金流向与持仓变化背离，信号失效`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`OI_Velocity_Taker_Imbalance_Momentum`
- **公式/逻辑**: ts_rank(oi_v, 5) * ts_sign(taker_delta_norm)
- **数据依赖**: `['oi', 'taker_delta', 'cvd_norm']`
- **参数范围**:
  - `oi_length`: default=10, low=1, high=50 (int)
  - `taker_length`: default=5, low=1, high=20 (int)
- **适用状态**: `trend_up`
- **失效条件**: `当价格反转穿越最近均线且 OI velocity 信号反转，或 taker_delta_norm 符号突变，表明主力建仓方向已改变`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`OFI_KFSI_NL_INTERACT_v1`
- **公式/逻辑**: ofi = Σ_{i=0}^{W-1} (bid_vol_delta_i - ask_vol_delta_i) where delta at best bid/ask level; kfsi = ts_cov(dclose_t, signed_vol_t, N) / ts_var(signed_vol_t, N); factor = ofi * sign(kfsi) * sqrt(|kfsi|) * ts_norm(ofi, M); W=5min bars, N=6 bars, M=12
- **数据依赖**: `['best_bid_volume', 'best_ask_volume', 'best_bid_price', 'best_ask_price', 'close', 'volume', 'taker_buy_volume', 'taker_sell_volume']`
- **参数范围**:
  - `W`: default=5, low=3, high=12 (int)
  - `N`: default=6, low=3, high=15 (int)
  - `M`: default=12, low=6, high=24 (int)
  - `eps_var`: default=1e-08, low=1e-10, high=1e-05 (float)
- **适用状态**: `['vol_expand', 'trend_up', 'trend_down']`
- **失效条件**: `vol_squeeze 期间 KFSI 趋近零且噪声主导，因子输出退化为纯 OFI 白噪声；极端 flash crash 场景中 bid/ask level 变化不连续，OFI 信号失真；连续 3+ 根 5m 线无显著成交（小时级别低活跃期），数据质量不足`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`TAKER_PRESSURE_SURVIVAL_v1`
- **公式/逻辑**: taker_delta = taker_buy_vol - taker_sell_vol; z_delta = taker_delta / (ts_std(taker_delta, N) + eps); slip_proxy = |vwap_trade - mid_price| / spread; pressure_surv = min(1, (1/K) * Σ_{k=0}^{K-1} I(sign(taker_delta_t) == sign(taker_delta_{t-k})) ) * I(slip_proxy > τ); factor = z_delta * pressure_surv; N=12, K=3, τ=0.6
- **数据依赖**: `['taker_buy_volume', 'taker_sell_volume', 'vwap', 'mid_price', 'best_bid_price', 'best_ask_price', 'close']`
- **参数范围**:
  - `N`: default=12, low=6, high=24 (int)
  - `K`: default=3, low=2, high=6 (int)
  - `tau`: default=0.6, low=0.3, high=1.5 (float)
  - `eps`: default=1e-08, low=1e-10, high=1e-05 (float)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand']`
- **失效条件**: `低流动性时段（如亚洲凌晨盘）滑点 proxy 被宽 spread 污染，τ 阈值失效；大型市价单拆分（TWAP/VWAP 执行）会造成多根 K 线方向一致的假象但无预测力；极端单边行情中 slip_proxy 持续高位但信息已被价格吸收`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`MTF_Vol_Convergence_v1`
- **公式/逻辑**: vol_ratio_5m_1h = ATR(5m, n_atr) / ATR(1h, n_atr), vol_ratio_15m_1h = ATR(15m, n_atr) / ATR(1h, n_atr), convergence_score = exp(-|log(vol_ratio_5m_1h) - log(vol_ratio_15m_1h)|), taker_imbalance = (taker_buys - taker_sells) / (taker_buys + taker_sells + ε), flow_divergence = taker_imbalance - sign(close_5m - ts_delay(close_5m, 5)) * |taker_imbalance|, signal = convergence_score * flow_divergence * squeeze_gate, squeeze_gate = sigmoid(-(squeeze_width_pctile - τ)/σ), ATR(frame, n) resampled to 1h base
- **数据依赖**: `['closes_5m', 'closes_15m', 'closes_1h', 'highs_5m', 'lows_5m', 'highs_1h', 'lows_1h', 'taker_buys', 'taker_sells', 'volumes']`
- **参数范围**:
  - `n_atr`: default=14, low=7, high=21 (int)
  - `bb_n`: default=20, low=15, high=30 (int)
  - `bb_k`: default=2.0, low=1.5, high=2.5 (float)
  - `τ`: default=30.0, low=20.0, high=50.0 (float)
  - `σ`: default=15.0, low=8.0, high=25.0 (float)
  - `lookback_L`: default=120, low=60, high=240 (int)
- **适用状态**: `['vol_squeeze', 'trend_up', 'trend_down']`
- **失效条件**: `(1) 5m/15m数据延迟 > 2个K线周期（数据同步失效，跨周期比较不可靠）；(2) 1h级别出现异常大K线（实体 > 3*ATR，可能是闪崩/插针事件）；(3) 交易所API限流导致volume数据缺失率 > 10%；(4) convergence_score持续 > 0.95超过1h（过度收敛可能是低流动性陷阱而非真squeeze）`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`CVD_MOMENTUM_DIVERGENCE_v1`
- **公式/逻辑**: cvd_slope = ts_ols_slope(cvd_norm, t, N); price_slope = ts_ols_slope(close, t, N); beta = ts_ols_slope(close, t, N)相对于cvd_slope的回归系数; divergence = cvd_slope - beta_ref * price_slope; signal = ts_rank(divergence, W) * 𝟙(vol_ratio > thresh_expand) where vol_ratio = ts_atr(close,20)/ts_atr(close,60)
- **数据依赖**: `['closes', 'cvd_norm', 'taker_delta', 'volumes', 'highs', 'lows']`
- **参数范围**:
  - `N_slope`: default=20, low=10, high=40 (int)
  - `W_rank`: default=60, low=20, high=120 (int)
  - `beta_ref`: default=1.0, low=0.5, high=2.0 (float)
  - `thresh_expand`: default=1.2, low=1.0, high=2.0 (float)
- **适用状态**: `['vol_expand', 'trend_up', 'trend_down']`
- **失效条件**: `低波动横盘期价格微幅震荡导致slope估计方差极高，信噪比不足；ETF大额申赎带来的非市场driven taker流量会制造虚假divergence；高杠杆清算级联中CVD和价格可同步失控偏离。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`TAKER_EXHAUST_TF_GATE_v1`
- **公式/逻辑**: score_tf = -ts_corr(cumsum(taker_delta, N_tf), ts_delta(close, 1), M_tf); composite = Σ(w_tf * score_tf) for tf ∈ {5m, 15m, 1h}; signal = composite * 𝟙(vol_regime ∈ {vol_squeeze}) where vol_regime = 𝟙(ts_atr(close,20)/ts_atr(close,60) < thresh_squeeze)
- **数据依赖**: `['closes', 'opens', 'taker_delta', 'volumes']`
- **参数范围**:
  - `N_5m`: default=12, low=6, high=24 (int)
  - `N_15m`: default=8, low=4, high=16 (int)
  - `N_1h`: default=6, low=3, high=12 (int)
  - `M_5m`: default=12, low=6, high=24 (int)
  - `M_15m`: default=8, low=4, high=16 (int)
  - `M_1h`: default=6, low=3, high=12 (int)
  - `w_5m`: default=0.3, low=0.1, high=0.5 (float)
  - `w_15m`: default=0.4, low=0.2, high=0.6 (float)
  - `w_1h`: default=0.3, low=0.1, high=0.5 (float)
  - `thresh_squeeze`: default=0.85, low=0.6, high=1.1 (float)
- **适用状态**: `['vol_squeeze']`
- **失效条件**: `趋势爆发期（vol_expand + 高momentum）中主动流量可持续推动价格远超耗尽预期；此外CME大额对冲单可能扭曲taker_delta读数导致虚假耗尽信号；黑天鹅事件中liquidity vacuum使挂单簿吸收失效。`
- **注册插件**: `内置/待注册`

### 2.160 订单流微观结构 / 主动成交背离
#### 【FactorCard】`CvdVelocityDivergence_v1`
- **公式/逻辑**: px_slope = ts_sum(close - ts_delay(close,1), n_flow) / atr14; cvd_slope = ts_sum(taker_delta, n_flow) / ts_std(taker_delta, n_std); px_r = ts_rank(px_slope, n_rank); cvd_r = ts_rank(cvd_slope, n_rank); div = -sign(px_slope) * (px_r - cvd_r); signal = ts_rank(div, n_rank)
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes', 'taker_delta', 'cvd_norm', 'atr14']`
- **参数范围**:
  - `n_flow`: default=5, low=3, high=20 (int)
  - `n_std`: default=50, low=20, high=200 (int)
  - `n_rank`: default=30, low=10, high=120 (int)
  - `atr_len`: default=14, low=7, high=28 (int)
- **适用状态**: `['vol_expand', 'trend_up', 'trend_down']`
- **失效条件**: `(1) taker_delta 在极端行情或交易所断流时存在缺口，窗口累加被低估，cvd_r 失真产生假背离；(2) 现货-永续基差或资金费率剧烈变化时，跨市场对冲流会主导 taker_delta 并与标的价脱钩，因子失效；(3) 做市商库存中性回补导致的被动成交会被计为 taker，与方向意图无关，形成结构性噪声；(4) vol_squeeze 下 taker_delta 标准差极小，cvd_slope 的分母不稳，需设最小波动下限或降权。`
- **注册插件**: `内置/待注册`

### 2.161 订单流微观结构 / 均值反转
#### 【FactorCard】`CVD_BearDivergence_Fade_v10`
- **公式/逻辑**: ts_zscore( ((cvd_norm - ts_min(cvd_norm, lb)) / (ts_max(cvd_norm, lb) - ts_min(cvd_norm, lb) + 1e-9)) - ((close - ts_min(close, lb)) / (ts_max(close, lb) - ts_min(close, lb) + 1e-9)), zlb )
- **数据依赖**: `['closes', 'taker_delta', 'cvd_norm']`
- **参数范围**:
  - `lb`: default=30, low=10, high=120 (int)
  - `zlb`: default=30, low=10, high=120 (int)
- **适用状态**: `['trend_down', 'vol_squeeze']`
- **失效条件**: `若价格继续创新低且 cvd_norm 同步创新低，或 taker_delta 持续为负且 volume 放大，则背离失效，因子转为止损/反手做空条件。`
- **注册插件**: `内置/待注册`

### 2.162 订单流微观结构/均值反转
#### 【FactorCard】`TrendDown_CVD_MeanRev_v1`
- **公式/逻辑**: rsi_rank = ts_rank(rsi(close,14),50); price_z = ts_zscore(close,20); cvd_div = cvd_norm - ts_mean(cvd_norm,20); trend_down = ema(close,20) < ema(close,80); factor = max(0, -price_z) * (1 - rsi_rank) * max(0, cvd_div) * trend_down
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes', 'cvd_norm']`
- **参数范围**:
  - `rsi_window`: default=14, low=7, high=30 (int)
  - `rank_window`: default=50, low=20, high=120 (int)
  - `z_window`: default=20, low=10, high=60 (int)
  - `cvd_window`: default=20, low=10, high=60 (int)
  - `ema_fast`: default=20, low=8, high=50 (int)
  - `ema_slow`: default=80, low=30, high=200 (int)
- **适用状态**: `['trend_down']`
- **失效条件**: `下跌趋势加速并伴随 CVD 同步走弱、出现清算瀑布或负基差极端扩大、反弹被均线压制、手续费高于反转空间、单一交易所 CVD 代表性不足。`
- **注册插件**: `内置/待注册`

### 2.163 订单流微观结构/流动性
#### 【FactorCard】`LiquidityAdjustedCVDImpact_BTC_15m_v1`
- **公式/逻辑**: cvd_z = ts_zscore(cvd_norm, 96); cvd_mom = sign(ts_delta(cvd_norm, 4)); vol_amp = 1 + max(0, ts_zscore(volume, 96)); spread_penalty = 1 / (1 + max(0, ts_zscore(bid_ask_spread, 96))); depth_penalty = 1 / (1 + max(0, ts_zscore(depth_imbalance, 96))); score = cvd_z * cvd_mom * vol_amp * spread_penalty * depth_penalty;
- **数据依赖**: `['cvd_norm', 'taker_delta', 'volumes', 'bid_ask_spread', 'depth_imbalance']`
- **参数范围**:
  - `cvd_z_window`: default=96, low=48, high=288 (int)
  - `cvd_mom_lag`: default=4, low=1, high=12 (int)
  - `vol_z_window`: default=96, low=48, high=288 (int)
  - `spread_z_window`: default=96, low=48, high=288 (int)
  - `depth_z_window`: default=96, low=48, high=288 (int)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand']`
- **失效条件**: `幌骗、刷量或CVD数据延迟造成假订单流；价差突然扩大或深度抽离导致冲击不可持续；单交易所微观结构异常与跨所价差背离。`
- **注册插件**: `内置/待注册`

### 2.164 订单流微观结构/趋势确认
#### 【FactorCard】`OBI_SkewBreak_v1`
- **公式/逻辑**: if(ts_zscore((bids_volume - asks_volume)/(bids_volume + asks_volume), lookback) > z_threshold and close > ts_delay(close, trend_lookback), 1, if(ts_zscore((bids_volume - asks_volume)/(bids_volume + asks_volume), lookback) < -z_threshold and close < ts_delay(close, trend_lookback), -1, 0))
- **数据依赖**: `['bids_volume', 'asks_volume', 'closes']`
- **参数范围**:
  - `lookback`: default=20, low=5, high=100 (int)
  - `z_threshold`: default=2, low=1, high=4 (float)
  - `trend_lookback`: default=10, low=3, high=50 (int)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand']`
- **失效条件**: `若价格突破后OBI快速衰减而价格继续前进(空头挤压/轧空)，信号会提前结束；在消息面跳空或插针行情中，close的滞后比较可能产生假突破。`
- **注册插件**: `内置/待注册`

### 2.165 资产配置/轮动
#### 【FactorCard】`动量强弱轮动`
- **公式/逻辑**: 持有过去N日动量最强的标的，按固定周期调仓，牛市中进攻性配置强势资产。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback_days`: default=60, low=20, high=250 (float)
  - `top_n`: default=1, low=1, high=5 (float)
  - `rebalance_days`: default=20, low=5, high=60 (float)
  - `vol_target`: default=15, low=5, high=30 (float)
- **适用状态**: `风险偏好上行、板块/资产轮动市（强者恒强）`
- **失效条件**: `系统性熊市/相关性飙升（所有资产同跌，轮动选出的最强者也亏损）`
- **注册插件**: `内置/待注册`

### 2.166 资金流微观结构
#### 【FactorCard】`FundingRate_Dispersion_OI_Skew_v1`
- **公式/逻辑**: z_score(ts_std(funding_rate, lookback) * sign(ts_corr(funding_rate, oi_delta, lookback)), lookback)
- **数据依赖**: `['funding_rate', 'open_interest', 'close', 'oi_delta']`
- **参数范围**:
  - `lookback`: default=24, low=12, high=72 (int)
  - `dispersion_bands`: default=5, low=3, high=10 (int)
- **适用状态**: `['vol_expand', 'trend_down']`
- **失效条件**: `当 funding_rate 在零轴附近窄幅波动（abs(ts_mean(funding_rate, 48)) < 0.00001）时信号退化；极端单边行情（连续 >48 根5m K线 funding rate 同向）导致离散度伪信号；交易所惩罚机制突然切换费率计算公式的事件窗口失效。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`OI_Weighted_Funding_Divergence_v1`
- **公式/逻辑**: ts_sum(oi_delta * funding_rate, lookback_oi) / (ts_sum(abs(oi_delta), lookback_oi) + eps) - ts_mean(funding_rate, lookback_fr)
- **数据依赖**: `['funding_rate', 'open_interest', 'close', 'volume']`
- **参数范围**:
  - `lookback_oi`: default=12, low=6, high=48 (int)
  - `lookback_fr`: default=24, low=12, high=72 (int)
  - `divergence_threshold`: default=0.5, low=0.2, high=1.5 (float)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand']`
- **失效条件**: `低OI期间（ts_sum(open_interest, 96) < 历史25分位数）信号噪音过大；做市商调仓导致的OI大幅波动产生的伪分歧；距下次资金结算不足2个周期时OI变化不具参考性。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`FundOIMom_001_v1`
- **公式/逻辑**: ts_corr(ts_delta(funding_rate, 1), ts_delta(open_interest, 1), window) * sign(ts_delta(funding_rate, 1))
- **数据依赖**: `['funding_rate', 'open_interest', 'closes']`
- **参数范围**:
  - `window`: default=24, low=8, high=48 (int)
  - `funding_scale`: default=10000, low=1000, high=50000 (int)
- **适用状态**: `['trend_up', 'trend_down']`
- **失效条件**: `当资金费率极端高位(>0.05%)且OI背离增长时，通常预示多头过度拥挤，因子信号反转；震荡市中费率小幅波动伴随OI随机增减，相关性趋于噪声`
- **注册插件**: `内置/待注册`

### 2.167 资金管理/波动率杠杆
#### 【FactorCard】`ATR 相对波幅与 1-100x 动态杠杆缩放（解绑传统硬控）`
- **公式/逻辑**: Wilder_EMA(max(H-L, |H-C_prev|, |L-C_prev|), n)
- **数据依赖**: `['open', 'high', 'low', 'close']`
- **参数范围**:
  - `atr_period`: default=14, low=7, high=30 (float)
  - `target_risk_pct`: default=0.025, low=0.01, high=0.05 (float)
  - `min_stop_atr_mult`: default=1.5, low=1.0, high=3.5 (float)
  - `max_leverage`: default=50.0, low=1.0, high=100.0 (float)
- **适用状态**: `所有市场状态；低波动极度压缩期提供极窄止损的高杠杆爆发弹性，高波动扩张期自动收缩名义倍数防穿仓`
- **失效条件**: `流动性极度匮乏出现单根跳空暴跌导致实际滑点远超 ATR 预估；交易所维持保证金率 (MMR) 阶梯跃升触发强平`
- **注册插件**: `内置/待注册`

### 2.168 资金费率 / 情绪反转
#### 【FactorCard】`FundingRateChangeCrowding_v1`
- **公式/逻辑**: ts_zscore(ts_delta(funding_rate_pred, 3), 96) * ts_rank(abs(ts_delta(funding_rate_pred, 3)), 96) * ts_rank(ts_delta(open_interest, 3), 96)
- **数据依赖**: `['funding_rate_pred', 'open_interest', 'closes']`
- **参数范围**:
  - `funding_delta_lag`: default=3, low=1, high=24 (int)
  - `z_window`: default=96, low=20, high=500 (int)
  - `oi_delta_lag`: default=3, low=1, high=24 (int)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand']`
- **失效条件**: `现货主导趋势中资金费率变化仅反映套保需求；交易所调整资金费率机制或提前结算；OI 数据延迟/缺失；低流动性时段 funding 预测噪声大。`
- **注册插件**: `内置/待注册`

### 2.169 资金费率 / 持仓拥挤
#### 【FactorCard】`FundingRateChangeReversion_v1`
- **公式/逻辑**: zscore(ts_delta(funding_rate, 1), 96)
- **数据依赖**: `['funding_rate']`
- **参数范围**:
  - `lookback`: default=96, low=24, high=288 (int)
  - `delta_lag`: default=1, low=1, high=8 (int)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand']`
- **失效条件**: `现货主导的持续单边趋势中，资金费率可长期维持同向溢价；基差套利、交易所资金费率公式变更或费率低波动时信号失效。`
- **注册插件**: `内置/待注册`

### 2.170 资金费率/均值反转
#### 【FactorCard】`FundingRateCrowdingReversion_BTC_15m_v1`
- **公式/逻辑**: fr_z = ts_zscore(funding_rate, 96); fr_extreme = I(ts_rank(abs(funding_rate), 96) > 0.9); vol_regime = I(ts_std(return_1, 20) < 1.2 * ts_mean(ts_std(return_1, 20), 96)); score = -fr_z * fr_extreme * vol_regime;
- **数据依赖**: `['funding_rate', 'closes']`
- **参数范围**:
  - `funding_z_window`: default=96, low=48, high=288 (int)
  - `funding_rank_window`: default=96, low=48, high=288 (int)
  - `funding_extreme_threshold`: default=0.9, low=0.8, high=0.99 (float)
  - `vol_regime_window`: default=20, low=10, high=60 (int)
  - `vol_regime_mult`: default=1.2, low=0.8, high=2.0 (float)
- **适用状态**: `['vol_squeeze', 'trend_down', 'trend_up']`
- **失效条件**: `强趋势延续使资金费率长期维持极端值；交易所资金费率规则或结算周期改变；现货与永续价差结构性走阔导致套利力量主导。`
- **注册插件**: `内置/待注册`

### 2.171 资金费率与持仓结构
#### 【FactorCard】`FR_OI_SQUEEZE_002_v1`
- **公式/逻辑**: z_fr = (funding_rate - ts_ema(funding_rate, 48)) / ts_std(funding_rate, 48)
z_oi = (change(open_interest, 4) / ts_ema(open_interest, 48) - ts_mean(change(open_interest, 4) / ts_ema(open_interest, 48), 48)) / ts_std(change(open_interest, 4) / ts_ema(open_interest, 48), 48)
factor = z_fr * z_oi
- **数据依赖**: `['open_interest', 'funding_rate', 'close']`
- **参数范围**:
  - `fr_ema_span`: default=48, low=24, high=96 (int)
  - `oi_change_k`: default=4, low=2, high=8 (int)
  - `zscore_lookback`: default=48, low=24, high=96 (int)
- **适用状态**: `['vol_expand', 'trend_up', 'trend_down']`
- **失效条件**: `在永续合约资金费率机制调整或交易所临时修改费率计算规则时，资金费率的统计分布发生结构性断裂，Z-score失效。同时在流动性极低时段（如亚洲早盘UTC 2-4），OI变动可能因单一大户操作产生噪音信号。当OI绝对值低于近期均值的30%时，说明市场参与度不足，信号不可靠。`
- **注册插件**: `内置/待注册`

### 2.172 资金费率状态
#### 【FactorCard】`FundingZ_2H_Pulse`
- **公式/逻辑**: (fundingRate_2h - ts_mean(fundingRate_2h, 48)) / ts_std(fundingRate_2h, 48)
- **数据依赖**: `['fundingRate_2h']`
- **参数范围**:
  - `window`: default=48, low=20, high=168 (int)
- **适用状态**: `vol_expand,trend_up,trend_down`
- **失效条件**: `合约高开陷阱导致Z分数收敛且未触发清算；现货溢跌收敛资费为负时多单仍被打掉。`
- **注册插件**: `内置/待注册`

### 2.173 趋势 / 价量动量
#### 【FactorCard】`TrendBreakout_VolConfirm_v1`
- **公式/逻辑**: ts_rank(close/ts_max(high,96),96) * ts_rank(volume/ts_mean(volume,96),96) * sign(ts_mean(close,12)-ts_mean(close,48))
- **数据依赖**: `['closes', 'highs', 'volumes']`
- **参数范围**:
  - `breakout_window`: default=96, low=24, high=288 (int)
  - `volume_window`: default=96, low=24, high=288 (int)
  - `trend_fast`: default=12, low=6, high=48 (int)
  - `trend_slow`: default=48, low=24, high=192 (int)
- **适用状态**: `['trend_up', 'vol_expand']`
- **失效条件**: `区间震荡、假突破、量价背离、资金费率极端、vol_squeeze阶段。`
- **注册插件**: `内置/待注册`

### 2.174 趋势/截面动量因子
#### 【FactorCard】`12-1 截面动量`
- **公式/逻辑**: 剔除最近1个月的短期反转噪音后，过去12个月的相对强弱会延续；按月调仓做多高动量分位、做空低动量分位。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback_months`: default=12, low=6, high=24 (float)
  - `skip_months`: default=1, low=0, high=3 (float)
  - `rebalance_days`: default=21, low=5, high=63 (float)
  - `quantile_top`: default=0.2, low=0.05, high=0.4 (float)
  - `vol_cap_atr`: default=2.5, low=1.5, high=4.0 (float)
- **适用状态**: `强趋势市、板块轮动明确、指数处于上升通道的牛市环境`
- **失效条件**: `震荡市与快速风格切换期(动量崩溃)，或出现流动性危机式急跌导致高动量股被集体抛售`
- **注册插件**: `内置/待注册`

### 2.175 趋势动量/波动率状态
#### 【FactorCard】`VolExpandTrendPersistence_v1`
- **公式/逻辑**: gate_vol_expand * tanh( (ema(close, fast) - ema(close, slow)) / (atr(close, high, low, atr_n) + eps) ) * ts_rank(close / ts_delay(close, mom_n) - 1, rank_n), where gate_vol_expand = 1 if ts_std(returns, vol_n) > ts_quantile(ts_std(returns, vol_n), q) else 0
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes', 'returns']`
- **参数范围**:
  - `fast`: default=8, low=3, high=21 (int)
  - `slow`: default=34, low=13, high=89 (int)
  - `atr_n`: default=14, low=7, high=28 (int)
  - `mom_n`: default=5, low=2, high=15 (int)
  - `rank_n`: default=20, low=10, high=60 (int)
  - `vol_n`: default=20, low=10, high=60 (int)
  - `q`: default=0.7, low=0.5, high=0.9 (float)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand']`
- **失效条件**: `当 vol_expand 仅由清算插针或单根新闻脉冲驱动且无后续跟随、EMA 价差在区间内反复翻转、taker_delta 与价格背离，或 5m 手续费与点差吞噬收益时失效。`
- **注册插件**: `内置/待注册`

### 2.176 趋势动量衰减
#### 【FactorCard】`ATR斜率翻转退出`
- **公式/逻辑**: 趋势跟踪入场后，监控ATR的差分斜率；当ATR从扩张转为收缩（斜率由正转负），表明波动率驱动的趋势加速阶段结束，提前退出保护利润。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `fast_ma`: default=20, low=10, high=50 (float)
  - `slow_ma`: default=60, low=30, high=120 (float)
  - `atr_period`: default=14, low=7, high=21 (float)
  - `atr_rising_days`: default=3, low=1, high=5 (float)
  - `slope_lookback`: default=5, low=3, high=10 (float)
  - `slope_threshold`: default=0.0, low=-0.05, high=0.02 (float)
  - `max_hold_days`: default=20, low=5, high=40 (float)
- **适用状态**: `趋势加速市——价格沿单一方向运行且波动率同步放大，趋势自我强化`
- **失效条件**: `均值回归震荡市——ATR在窄幅内反复波动，斜率频繁翻转产生大量虚假出场信号；趋势中继平台期（ATR暂时收缩后再度扩张，过早出场错失第二段行情）`
- **注册插件**: `内置/待注册`

### 2.177 趋势回撤+大单吸收+CVD确认
#### 【FactorCard】`趋势吸收跟单`
- **公式/逻辑**: 在已确立趋势中，回撤触发空头流动性扫荡后，大单吸收（成交量放大但价格未继续下行），CVD从负翻正确认买方回归，顺势入场。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `trend_ma`: default=50, low=20, high=200 (float)
  - `pullback_pct`: default=2.0, low=0.5, high=5.0 (float)
  - `volume_spike_mult`: default=2.0, low=1.3, high=4.0 (float)
  - `cvd_flip_threshold`: default=0, low=-0.05, high=0.1 (float)
  - `atr_stop_mult`: default=1.5, low=0.8, high=3.0 (float)
  - `max_pullback_bars`: default=20, low=5, high=50 (float)
- **适用状态**: `强趋势市伴随健康回撤，趋势方向存在明确的机构订单流支撑`
- **失效条件**: `趋势衰竭期或震荡市，回撤变为反转，CVD持续为负无翻转`
- **注册插件**: `内置/待注册`

### 2.178 趋势状态门控
#### 【FactorCard】`BTC_c1400_TrendGate_EMA_ATR_v1`
- **公式/逻辑**: g = tanh((EMA(close, ema_fast) - EMA(close, ema_slow)) / (ATR(close, atr_win) * sqrt(ema_slow) + eps)); v = sigmoid((ATR(close, vol_fast) / (ATR(close, vol_slow) + eps) - 1) / vol_temp); factor = g * v
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes']`
- **参数范围**:
  - `ema_fast`: default=24, low=12, high=48 (int)
  - `ema_slow`: default=96, low=48, high=192 (int)
  - `atr_win`: default=14, low=7, high=28 (int)
  - `vol_fast`: default=12, low=6, high=24 (int)
  - `vol_slow`: default=96, low=48, high=192 (int)
  - `vol_temp`: default=0.25, low=0.1, high=0.5 (float)
- **适用状态**: `['trend_up', 'trend_down', 'vol_expand']`
- **失效条件**: `ATR ratio < 0.8 or EMA spread crosses zero more than 3 times in 20 bars; funding extreme > 0.1% per 8h with CVD divergence; low-volume breakout; factor decays to 0 in vol_squeeze/chop.`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`TrendUpGate_MTF_v2`
- **公式/逻辑**: gate = 1 if close > ts_mean(close, fast_ma) and ts_mean(close, fast_ma) > ts_mean(close, slow_ma) and ts_slope(ts_mean(close, fast_ma), slope_win) > 0 and adx(high, low, close, adx_len) > adx_th and close > ts_sum(close*volume, vwap_len)/ts_sum(volume, vwap_len) else 0
- **数据依赖**: `['closes', 'highs', 'lows', 'volumes']`
- **参数范围**:
  - `fast_ma`: default=96, low=48, high=192 (int)
  - `slow_ma`: default=384, low=192, high=768 (int)
  - `slope_win`: default=24, low=6, high=72 (int)
  - `adx_len`: default=14, low=7, high=28 (int)
  - `adx_th`: default=20, low=15, high=35 (float)
  - `vwap_len`: default=96, low=24, high=288 (int)
- **适用状态**: `['trend_up']`
- **失效条件**: `ADX低于阈值后震荡、均线缠绕、价格跌破慢均线、滚动VWAP因插针或极端放量失真；趋势末端衰竭性拉升后快速反向。`
- **注册插件**: `内置/待注册`

### 2.179 趋势突破 + 波动率regime感知退出
#### 【FactorCard】`波动率压缩突破后Regime切换退出`
- **公式/逻辑**: 在波动率压缩区间（ATR持续低于历史分位）识别突破入场，当波动率regime从低波切换至高波（ATR突破自适应阈值）且delta volume显示卖压集中时触发退出，避免在波动率扩张初期被均值回归吞噬利润。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `compression_percentile`: default=20, low=10, high=35 (float)
  - `regime_switch_mult`: default=1.5, low=1.2, high=2.0 (float)
  - `delta_volume_lookback`: default=20, low=10, high=40 (float)
  - `delta_selling_threshold`: default=-0.3, low=-0.5, high=-0.1 (float)
  - `breakout_atr_mult`: default=1.0, low=0.5, high=2.0 (float)
- **适用状态**: `低波动率压缩收敛→向高波动率切换的过渡期；方向性突破行情初期`
- **失效条件**: `（1）市场长期处于高波动无压缩状态，无有效入场信号；（2）低波动→高波动切换时delta volume方向与价格一致（非背离），此时切换为趋势延续而非反转陷阱，原退出逻辑反而截断趋势利润；（3）流动性枯竭导致delta volume失真（如加密资产凌晨时段）。`
- **注册插件**: `内置/待注册`

### 2.180 趋势跟踪
#### 【FactorCard】`经典双均线趋势跟踪`
- **公式/逻辑**: 快慢均线金叉做多、死叉平仓，捕捉中长期趋势
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `fast`: default=20, low=5, high=60 (float)
  - `slow`: default=60, low=30, high=200 (float)
- **适用状态**: `加密货币合约（多空双向）`
- **失效条件**: `无明显失效条件`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`趋势突破追踪`
- **公式/逻辑**: 价格站上20日均线且动量持续放量时跟进,借助ATR通道锁定趋势,跌破通道或动量拐头平仓。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `ma_period`: default=20, low=5, high=60 (float)
  - `momentum_period`: default=10, low=5, high=30 (float)
  - `atr_period`: default=14, low=7, high=30 (float)
  - `atr_multiplier`: default=2.0, low=0.5, high=5.0 (float)
  - `stop_loss_atr`: default=3.0, low=1.0, high=6.0 (float)
- **适用状态**: `强单边趋势市`
- **失效条件**: `区间震荡市(多次虚假突破产生滑倒);急速反转行情(动量归零伴随趋势断裂)。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`双均线趋势进攻`
- **公式/逻辑**: 快线上穿慢线且价格站上慢线时做多，捕捉单边主升段；跌破ATR止损带或死叉即离场，用截断亏损换取趋势段的右尾收益。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `fast_ma`: default=20, low=5, high=60 (float)
  - `slow_ma`: default=60, low=30, high=200 (float)
  - `atr_period`: default=14, low=7, high=30 (float)
  - `atr_stop_mult`: default=3.0, low=1.5, high=6.0 (float)
- **适用状态**: `强趋势市（单边上涨、回调浅、延续性强）`
- **失效条件**: `区间震荡市中均线反复缠绕产生大量假金叉，手续费与止损磨损吞噬利润；V型反转时信号滞后导致利润大幅回吐。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`均线趋势跟踪`
- **公式/逻辑**: 快慢均线金叉做多、死叉平仓，并叠加ATR跟踪止损以捕捉中长期单边趋势。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `fast_period`: default=5, low=3, high=20 (float)
  - `slow_period`: default=20, low=10, high=60 (float)
  - `stop_atr_mult`: default=3, low=1, high=6 (float)
- **适用状态**: `强趋势市（单边上涨，趋势清晰且回撤浅）`
- **失效条件**: `区间震荡市（频繁假突破造成来回磨损，净值被手续费与止损侵蚀）`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`ADX过滤双均线趋势进攻`
- **公式/逻辑**: 快慢均线交叉捕捉趋势启动，仅当ADX确认趋势强度足够时才开仓，用ATR移动止损跟踪趋势直至反转离场。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `fast_ma_days`: default=20, low=5, high=60 (float)
  - `slow_ma_days`: default=60, low=30, high=200 (float)
  - `adx_days`: default=14, low=7, high=28 (float)
  - `adx_entry_threshold`: default=25, low=15, high=40 (float)
  - `atr_stop_mult`: default=3.0, low=1.5, high=6.0 (float)
- **适用状态**: `强趋势市（单边上行/下行、ADX持续走高）`
- **失效条件**: `区间震荡或V型频繁反转时假信号密集、连续止损；ADX在窄幅盘整中反复穿越阈值产生大量噪声交易；趋势末端入场后被急速回撤扫损。`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`ATR分位止盈止损`
- **公式/逻辑**: 用滚动ATR分位数动态调整止盈止损倍数：高分位(高波动)放宽止盈止损，低分位(低波动)收紧止盈止损，使出场距离与当前波动率自适应匹配。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `entry_adx`: default=25, low=18, high=35 (float)
  - `atr_period`: default=14, low=10, high=20 (float)
  - `quantile_lookback`: default=60, low=30, high=120 (float)
  - `tp_base_mult`: default=2.0, low=1.0, high=3.0 (float)
  - `sl_base_mult`: default=1.0, low=0.5, high=2.0 (float)
  - `tp_quantile_scale`: default=1.5, low=0.5, high=3.0 (float)
  - `sl_quantile_scale`: default=1.2, low=0.3, high=2.5 (float)
- **适用状态**: `中强趋势市(ADX>25)，波动率呈聚类特征(高波动后接高波动、低波动后接低波动)`
- **失效条件**: `波动率突然跳变(如黑天鹅事件导致ATR分位数滞后)、趋势消失(ADX<20反复震荡)、波动率聚类结构崩塌(如流动性枯竭导致锯齿波)`
- **注册插件**: `内置/待注册`

### 2.181 趋势跟踪 (Trend Following)
#### 【FactorCard】`双均线趋势跟随`
- **公式/逻辑**: 快慢均线交叉识别主升趋势，顺势持有、逆势离场，在强趋势市吃足趋势段。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `fast_ma`: default=20, low=5, high=50 (float)
  - `slow_ma`: default=60, low=20, high=120 (float)
  - `atr_stop_mult`: default=2.5, low=1.5, high=4.0 (float)
  - `atr_period`: default=14, low=7, high=21 (float)
  - `max_hold_days`: default=120, low=30, high=250 (float)
- **适用状态**: `强趋势市（单边牛/熊，指数或币价呈明显方向性漂移）`
- **失效条件**: `区间震荡市、低波动横盘：均线反复缠绕产生频繁假信号，造成反复止损磨损。`
- **注册插件**: `内置/待注册`

### 2.182 趋势跟踪 + 动态Regime退出
#### 【FactorCard】`波动率状态自适应跟踪退出`
- **公式/逻辑**: 根据当前波动率regime动态调整跟踪止损宽度和退出条件：低波regime使用窄止损快速退出（防止假突破），高波regime使用宽止损容忍波动（捕捉趋势延续），当检测到regime切换时结合delta volume确认退出方向——delta volume支持新regime则平仓旧头寸，不支持则维持原持仓。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `atr_period`: default=14, low=10, high=21 (float)
  - `regime_lookback`: default=50, low=30, high=80 (float)
  - `low_vol_trail_mult`: default=1.5, low=1.0, high=2.0 (float)
  - `high_vol_trail_mult`: default=3.0, low=2.0, high=4.5 (float)
  - `delta_confirm_exit`: default=0.15, low=0.05, high=0.3 (float)
  - `regime_stability_bars`: default=5, low=3, high=10 (float)
- **适用状态**: `波动率regime可能随时切换的混合市态，策略在趋势和震荡之间动态适应`
- **失效条件**: `（1）波动率regime频繁来回切换（regime震荡），导致止损宽窄反复调整产生大量whipsaw亏损；（2）regime检测滞后于实际市场变化，低波止损在高波突破时被频繁触发；（3）delta volume在regime切换瞬间信号模糊，决策延迟导致错过最佳退出/持有点位。`
- **注册插件**: `内置/待注册`

### 2.183 趋势跟踪 + 量价背离退出
#### 【FactorCard】`高波动趋势中Delta量背离减仓`
- **公式/逻辑**: 在已确认的高波动趋势中持仓，监控逐根K线的delta volume与价格高点的关系——当价格创新高但delta volume持续走低（累积负背离）时分批减仓，直至delta volume反转为正或波动率regime切回低波时清仓。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `high_vol_percentile`: default=70, low=55, high=85 (float)
  - `trend_min_atr_run`: default=2, low=1, high=4 (float)
  - `divergence_bars`: default=5, low=3, high=10 (float)
  - `scale_out_pct`: default=33, low=20, high=50 (float)
  - `vol_revert_percentile`: default=50, low=30, high=65 (float)
- **适用状态**: `高波动率环境下的强单边趋势市（趋势已运行至少一个ATR周期）`
- **失效条件**: `（1）市场处于低波动率区间震荡，无趋势可跟踪，策略无持仓信号；（2）高波动率趋势中delta volume与价格同步创新高（无背离），减仓信号不触发导致持仓过久被趋势反转吞噬；（3）极端波动率飙升（如黑天鹅事件）导致delta volume计算窗口内数据剧烈非平稳，背离信号失效。`
- **注册插件**: `内置/待注册`

### 2.184 趋势跟踪 / 动态出场
#### 【FactorCard】`趋势追踪ATR止盈`
- **公式/逻辑**: 在强趋势中以ATR倍数设置追踪止损，止损距离随波动率自适应伸缩：高波动放宽以避免噪音洗出，低波动收紧以锁定利润。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `atr_period`: default=14, low=10, high=20 (float)
  - `atr_multiplier_trail`: default=2.5, low=1.5, high=4.0 (float)
  - `trail_activation_pct`: default=1.5, low=0.5, high=3.0 (float)
  - `adx_filter_threshold`: default=25, low=20, high=35 (float)
- **适用状态**: `强趋势市（ADX>25，价格持续沿单一方向运行，回调幅度小于1-2倍ATR）`
- **失效条件**: `进入区间震荡或趋势衰竭后反复假突破时，追踪止损被频繁触发造成连续止损亏损；波动率骤降但趋势未延续时止损过于靠近被横盘震出。`
- **注册插件**: `内置/待注册`

### 2.185 趋势跟踪 / 时间序列动量
#### 【FactorCard】`动量趋势跟随`
- **公式/逻辑**: 当标的自身的价格趋势强度（如60日累计收益或价格高于长期均线）超过阈值时持有，趋势破位即离场。收益来自趋势延续，不做预测、只跟随强度。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback_days`: default=60, low=20, high=200 (float)
  - `momentum_threshold`: default=0.0, low=-0.1, high=0.2 (float)
  - `ma_filter_days`: default=200, low=50, high=500 (float)
  - `stop_atr_mult`: default=3.0, low=1.5, high=5.0 (float)
  - `exit_lookback_short`: default=20, low=5, high=60 (float)
  - `risk_per_trade_pct`: default=0.01, low=0.005, high=0.03 (float)
- **适用状态**: `强趋势市（存在持续单边方向、波动率温和抬升、趋势因子收益为正）`
- **失效条件**: `区间震荡市或强均值回归市中，价格频繁穿越均线/动量信号反复翻转，产生大量假信号与来回磨损；一旦市场波动率骤降且无方向，本策略持续亏损。`
- **注册插件**: `内置/待注册`

### 2.186 趋势跟踪 / 波动率定位
#### 【FactorCard】`ATR趋势金字塔`
- **公式/逻辑**: 趋势启动后用ATR(14)动态止盈止损并按固定风险预算(每笔亏损=风险金额/ATR)金字塔加仓，仓位随波动率自适应收缩，波动越大单笔越轻。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `atr_period`: default=14, low=7, high=30 (float)
  - `atr_mult_stop`: default=2.5, low=1.5, high=4.0 (float)
  - `risk_per_trade`: default=0.01, low=0.005, high=0.03 (float)
  - `pyramid_layers`: default=2, low=0, high=4 (float)
  - `pyramid_step_atr`: default=1.0, low=0.5, high=2.0 (float)
  - `breakout_lookback`: default=20, low=10, high=60 (float)
- **适用状态**: `中低波动、方向明确的强趋势市`
- **失效条件**: `区间震荡或假突破频发时止损连续触发；高波动急跌(ViX式跳升)时加仓过度暴露；趋势反转快于ATR钝化反应时回吐全部利润。`
- **注册插件**: `内置/待注册`

### 2.187 趋势跟踪 / 波动率通道
#### 【FactorCard】`ATR通道唐奇安`
- **公式/逻辑**: 以ATR动态加宽唐奇安通道(上轨=最高价+ATR×k)，价格收盘突破通道上轨做多，跌破ATR均线以下一定倍数离场；用通道宽度自动适应不同波动率区间。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `atr_period`: default=14, low=7, high=30 (float)
  - `donchian_lookback`: default=20, low=10, high=60 (float)
  - `channel_atr_mult`: default=0.5, low=0.0, high=2.0 (float)
  - `exit_atr_mult`: default=3.0, low=2.0, high=5.0 (float)
  - `trailing_smooth`: default=3, low=1, high=10 (float)
- **适用状态**: `波动率中等且能持续放大的强趋势市(牛熊皆可)`
- **失效条件**: `窄幅震荡时通道过宽导致长期无信号或频繁触发；极端低波动横盘期通道宽度失真产生垃圾信号；crypto 7×24 交易下隔夜/周末流动性缺失造成滑点击穿止损。`
- **注册插件**: `内置/待注册`

### 2.188 趋势跟踪(Trend Following)
#### 【FactorCard】`均线价差趋势跟随`
- **公式/逻辑**: 用双均线上行斜率+唐奇安通道突破确认趋势方向，只在趋势已确立且ADX放大时持有，幅度由ATR止损/止盈管理，本质是捕捉‘趋势状态下的主升段’。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `fast_ma`: default=20, low=10, high=50 (float)
  - `slow_ma`: default=60, low=30, high=120 (float)
  - `donchian_lookback`: default=55, low=20, high=120 (float)
  - `adx_threshold`: default=25, low=15, high=35 (float)
  - `atr_stop_mult`: default=2.5, low=1.5, high=4.0 (float)
  - `atr_period`: default=14, low=7, high=21 (float)
- **适用状态**: `强趋势市(单边上涨/下跌、ADX>25、斜率持续为正)`
- **失效条件**: `区间震荡市：假突破密集、均线缠绕，连续小止损磨损；以及趋势末端利好出尽、波动率骤缩后再放大导致追高。`
- **注册插件**: `内置/待注册`

### 2.189 趋势跟踪/下游离 (Chandelier Exit)
#### 【FactorCard】`吊灯止损移动出场`
- **公式/逻辑**: 以ATR衡量趋势噪声，从滚动高点回落超过N倍ATR即离场，让利润奔跑同时锁定回撤。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `atr_period`: default=22, low=48, high=None (float)
  - `exit_mult`: default=3.0, low=2.0, high=5.0 (float)
  - `high_lookback`: default=100, low=40, high=200 (float)
  - `trailing_step`: default=0.5, low=0.25, high=1.0 (float)
  - `reentry_signal`: default=1, low=0, high=1 (float)
- **适用状态**: `强趋势市与牛市尾部加速段（有足够波幅允许ATR止损成立，能容忍回撤换取趋势延续）`
- **失效条件**: `窄幅真挚震荡市与低波动横盘：ATR极小导致止损带宽缩窄，轻微噪声即触发离场，反复被洗出。`
- **注册插件**: `内置/待注册`

### 2.190 趋势跟踪/突破
#### 【FactorCard】`波动挤压突破`
- **公式/逻辑**: 高波动周期通常由低波动压缩期孕育，压缩越久扩张越猛（波动率聚集性）。当布林带带宽进入历史低分位且价格以足够ATR幅度突破带宽边界时入场，捕捉波动率扩张的第一段行情。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `bb_period`: default=20, low=5, high=60 (float)
  - `bb_std`: default=2.0, low=1.0, high=3.0 (float)
  - `squeeze_percentile`: default=0.1, low=0.02, high=0.3 (float)
  - `breakout_atr`: default=1.0, low=0.3, high=3.0 (float)
  - `atr_period`: default=14, low=7, high=30 (float)
  - `cooldown_bars`: default=48, low=6, high=168 (float)
  - `stop_atr`: default=3.0, low=1.5, high=6.0 (float)
- **适用状态**: `低波动压缩向高波动扩张的转换期`
- **失效条件**: `压缩后反复假突破、突破后波动率快速衰减回归压缩态（无方向震荡市）；极端低波动持续数月时连续触发小额止损。`
- **注册插件**: `内置/待注册`

### 2.191 趋势跟踪出场
#### 【FactorCard】`ADX调谐吊灯追踪止盈`
- **公式/逻辑**: 吊灯止损=区间最高价−ATR×m，乘数m随ADX在[adx_lo,adx_hi]间线性放大：强趋势时放宽让利润奔跑，ADX回落逐步收紧锁定浮盈，实现趋势强度对trailing速度的连续调谐。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `adx_period`: default=14, low=7, high=30 (float)
  - `adx_lo`: default=20, low=15, high=30 (float)
  - `adx_hi`: default=45, low=30, high=60 (float)
  - `m_min`: default=2.0, low=1.0, high=3.0 (float)
  - `m_max`: default=4.5, low=2.5, high=6.0 (float)
  - `hh_lookback`: default=22, low=10, high=55 (float)
- **适用状态**: `单边强趋势市（ADX持续高于阈值、方向性效率高的阶段）`
- **失效条件**: `趋势末端V型反转时ADX滞后导致回吐过大；宽幅无方向震荡市中吊灯位反复被击穿形成连续小额止损`
- **注册插件**: `内置/待注册`

#### 【FactorCard】`波动分位自适应吊灯出场`
- **公式/逻辑**: 以N日最高价为锚的吊灯止损，ATR倍数按当前ATR在过去一年的分位数在[下限倍数, 上限倍数]之间线性映射：低波动分位收紧锁利、高波动分位放宽避免噪声扫损。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `atr_period`: default=14, low=7, high=28 (float)
  - `anchor_lookback`: default=22, low=10, high=55 (float)
  - `pct_lookback`: default=250, low=120, high=500 (float)
  - `mult_low`: default=2.0, low=1.5, high=2.5 (float)
  - `mult_high`: default=4.5, low=3.0, high=6.0 (float)
- **适用状态**: `强趋势市：单边推进、波动温和扩张`
- **失效条件**: `区间震荡市中价格反复回踩触发止损造成高频小亏；波动率骤降的缓慢阴跌趋势中止损过松、回吐过大。`
- **注册插件**: `内置/待注册`

### 2.192 趋势跟踪（波动率自适应）
#### 【FactorCard】`波动率状态跟随`
- **公式/逻辑**: 高波动周期具有强聚集性：realized volatility一旦跳升，未来一段时间仍维持高位。用realized vol分位切换状态机——高波动状态启用趋势跟随（宽ATR止损、正常仓位），低波动状态降仓或空仓，避免在低波动无效区反复磨损。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `rv_lookback_days`: default=7, low=1, high=30 (float)
  - `vol_pct_high`: default=0.75, low=0.5, high=0.95 (float)
  - `vol_pct_low`: default=0.3, low=0.1, high=0.5 (float)
  - `trend_ma_fast`: default=20, low=5, high=50 (float)
  - `trend_ma_slow`: default=100, low=20, high=300 (float)
  - `stop_atr_mult`: default=3.0, low=1.5, high=6.0 (float)
  - `risk_fraction`: default=1.0, low=0.2, high=1.5 (float)
- **适用状态**: `高波动趋势市（波动率聚类期）`
- **失效条件**: `高波动但呈宽幅震荡、突破失败率高；波动率状态切换滞后，V型快速降波时止损收缩不及时导致回撤；长期低波动横盘中空仓错过突然拉升的第一段。`
- **注册插件**: `内置/待注册`

### 2.193 趋势跟随
#### 【FactorCard】`趋势动量突破`
- **公式/逻辑**: 价格突破N日高点且ADX高于阈值时入场做多，跌破M日低点平仓，核心假设是趋势具有惯性且动量可延续。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `breakout_period`: default=20, low=10, high=40 (float)
  - `exit_period`: default=10, low=5, high=20 (float)
  - `adx_threshold`: default=25, low=15, high=35 (float)
  - `position_size_pct`: default=2, low=1, high=3 (float)
- **适用状态**: `强趋势市（ADX>25、价格沿20日均线单向运行、回撤浅且快速修复）`
- **失效条件**: `区间震荡市中价格频繁假突破导致连续止损；高波动急转市中趋势突然反转来不及出场`
- **注册插件**: `内置/待注册`

### 2.194 趋势跟随 + 自适应出场
#### 【FactorCard】`Hurst趋势持续性自适应出场`
- **公式/逻辑**: 用Hurst指数判断当前趋势的自相似性强度，Hurst>0.55时放宽trailing stop让趋势运行，Hurst<0.45时收紧止损快速锁定利润。核心是出场距离随趋势持续性动态调整。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `hurst_lookback`: default=100, low=50, high=200 (float)
  - `hurst_trend_threshold`: default=0.55, low=0.5, high=0.65 (float)
  - `hurst_revert_threshold`: default=0.45, low=0.35, high=0.5 (float)
  - `atr_mult_trend`: default=2.5, low=1.5, high=4.0 (float)
  - `atr_mult_revert`: default=1.2, low=0.8, high=1.8 (float)
  - `atr_period`: default=14, low=10, high=30 (float)
- **适用状态**: `强趋势市（Hurst>0.55，价格呈现分形趋势特征）`
- **失效条件**: `震荡市中Hurst在0.5附近反复震荡，导致止损频繁触发产生大量whipsaw；波动率突变时Hurst滞后失效`
- **注册插件**: `内置/待注册`

### 2.195 跟踪止损
#### 【FactorCard】`自适应移动止盈`
- **公式/逻辑**: 用ATR当前值与过去N根ATR均值的比值动态调整移动止盈的回撤容忍度：比值>1(波动率偏高)时容忍更大回撤以持仓更久，比值<1(波动率偏低)时收紧止盈快速锁定利润。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `atr_period`: default=14, low=7, high=21 (float)
  - `atr_ma_period`: default=50, low=20, high=100 (float)
  - `ratio_high_thresh`: default=1.2, low=1.0, high=1.8 (float)
  - `ratio_low_thresh`: default=0.8, low=0.5, high=1.0 (float)
  - `trail_high_atr`: default=3.0, low=2.0, high=5.0 (float)
  - `trail_mid_atr`: default=2.0, low=1.0, high=3.0 (float)
  - `trail_low_atr`: default=1.2, low=0.8, high=2.0 (float)
  - `entry_ema_period`: default=50, low=20, high=100 (float)
- **适用状态**: `趋势中期到后期，趋势方向明确但波动率在波动(聚类特征使波动率有惯性可预测)`
- **失效条件**: `趋势末期波动率急升(逃顶失败)、趋势中段突然波动率骤降后反转(假收敛)、长时间横盘导致止盈被反复触发`
- **注册插件**: `内置/待注册`

### 2.196 跨资产动量
#### 【FactorCard】`动量轮动选时`
- **公式/逻辑**: 在资产池中按N日累积动量排序,做多排名前百分位,定期再平衡至排名末段低动量资产。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback_days`: default=90, low=20, high=252 (float)
  - `top_percentile`: default=10, low=5, high=30 (float)
  - `rebalance_freq_days`: default=20, low=5, high=60 (float)
  - `min_momentum_threshold`: default=0.0, low=-0.5, high=0.5 (float)
- **适用状态**: `风格轮动或板块强弱分化市`
- **失效条件**: `相关性上升的泡沫行情(所有资产同步上涨失去选股基础);系统性崩盘(全资产同时下跌)。`
- **注册插件**: `内置/待注册`

### 2.197 轮动
#### 【FactorCard】`跨币种相对强弱势轮动对冲`
- **公式/逻辑**: 在 BTC、ETH、SOL 之间计算近 N 根 K 线的相对动量 ROC，做多强势标的，规避弱势标的，在震荡与下行周期中通过资产分散与强弱切换大幅降低回撤
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=24, low=8, high=72 (float)
  - `top_k`: default=1, low=1, high=2 (float)
  - `rebal_bars`: default=6, low=2, high=24 (float)
- **适用状态**: `全天候 (All-Weather)`
- **失效条件**: `全市场系统性无差别暴跌`
- **注册插件**: `内置/待注册`

### 2.198 量价结构
#### 【FactorCard】`价值区迁移回归（Volume Profile 价值区）`
- **公式/逻辑**: 滚动 W 根成交量加权典型价((H+L+C)/3)均值 m 与加权标准差 s 构成价值区 [m−z·s, m+z·s]。价格离开价值区（前根收于区外）且当根收回区内边界时反向入场，向价值均值回归；触及 VWAP 或持有超限离场。已以 value_area_migration_v1 经沙箱三道门注册（因果双算合成+真实数据一致率1.0），D-014 附带审查点名的 Volume Profile 方向落地，与订单流/CVD 族结构性不相关
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `lookback`: default=96, low=48, high=240 (float)
  - `z_enter`: default=1.7, low=1.2, high=2.5 (float)
  - `max_hold`: default=24, low=8, high=96 (float)
- **适用状态**: `震荡区间内价格脱离成交量价值区后的回收迁移段`
- **失效条件**: `放量单边趋势确立、价格离开价值区后不回归——趋势市该结构必然磨损，禁用`
- **注册插件**: `内置/待注册`

### 2.199 风险管理/仓位叠加层
#### 【FactorCard】`波动率目标动态仓位`
- **公式/逻辑**: 不预测方向，用已实现波动率反比缩放敞口使组合年化波动逼近目标值，高波动自动减仓、低波动逐步加仓，实现跨状态的稳定风险预算。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `target_annual_vol`: default=0.15, low=0.08, high=0.3 (float)
  - `vol_est_window_days`: default=20, low=10, high=60 (float)
  - `max_weight`: default=1.0, low=0.5, high=2.0 (float)
  - `min_weight`: default=0.0, low=0.0, high=0.3 (float)
  - `rebalance_no_trade_band`: default=0.25, low=0.05, high=0.5 (float)
- **适用状态**: `全天候/波动率状态切换期（牛熊方向未知，仅需控制暴露）`
- **失效条件**: `波动率跳跃式突变使估计滞后、仓位调整总慢半拍；危机中相关性趋近于1且被动去杠杆加剧'波动放大→再减仓'的卖出螺旋；频繁调仓的交易成本侵蚀收益。`
- **注册插件**: `内置/待注册`

### 2.200 风险配置/组合保险 (Volatility Targeting & Risk Parity)
#### 【FactorCard】`波动率目标风险平价`
- **公式/逻辑**: 用资产近期已实现波动率反推仓位目标，使组合波动恒定；高波动期自动降杠杆防守，低波动期恢复进攻。
- **数据依赖**: `['open', 'high', 'low', 'close', 'volume']`
- **参数范围**:
  - `vol_target`: default=0.15, low=0.08, high=0.25 (float)
  - `vol_lookback`: default=30, low=10, high=90 (float)
  - `max_leverage`: default=2.0, low=1.0, high=3.0 (float)
  - `min_position`: default=0.0, low=0.0, high=0.5 (float)
  - `rebalance_days`: default=5, low=1, high=21 (float)
- **适用状态**: `高波动与危机状态（V型崩盘、急涨急跌、流动性收缩，波动率急剧抬升）`
- **失效条件**: `持续低波动慢牛：仓位长期偏低，踏空收益；且极端流动性冲击下波动率滞后于价格跳空。`
- **注册插件**: `内置/待注册`

---

## 3. 因子实证评价看板 (Empirical Evaluation Profile)

> 数据源: factor_eval.json | symbol=BTCUSDT | timestamp=2026-09-17T20:36:23Z | 因子数: 25

| 因子标识 | 周期 | 样本内 IC | Rank IC | 换手率 | N bars | 状态 |
|---|---|---|---|---|---|---|
| `velocity_exhaustion_flip_v1@15m` | 15m | -0.0503 | — | +0.490 | 85000 | — |
| `alpha101_041_v1@15m` | 15m | +0.0400 | — | +0.298 | 85000 | — |
| `alpha101_001_v1@15m` | 15m | -0.0395 | — | +0.620 | 85000 | — |
| `alpha101_053_v1@15m` | 15m | +0.0385 | — | +0.975 | 85000 | — |
| `alpha101_033_v1@15m` | 15m | +0.0373 | — | +0.546 | 85000 | — |
| `basis_funding_confluence_v1_v2@15m` | 15m | -0.0370 | — | +0.212 | 85000 | — |
| `alpha101_009_v1@15m` | 15m | +0.0362 | — | +0.967 | 85000 | — |
| `delta_thrust_pulse_v1@15m` | 15m | -0.0351 | — | +0.441 | 85000 | — |
| `alpha101_004_v1@15m` | 15m | +0.0346 | — | +0.365 | 85000 | — |
| `alpha101_049_v1@15m` | 15m | +0.0301 | — | +0.804 | 85000 | — |
| `taker_cascade_shift_v1_v1@15m` | 15m | -0.0291 | — | +0.345 | 85000 | — |
| `taker_breakout_true_v1@15m` | 15m | -0.0264 | — | +0.169 | 85000 | — |
| `momentum_stall_fade_v1@15m` | 15m | +0.0242 | — | +0.115 | 85000 | — |
| `cvd_divergence_fade_v10@15m` | 15m | +0.0229 | — | +0.107 | 85000 | — |
| `session_volume_breakout_v1@15m` | 15m | -0.0227 | — | +0.190 | 85000 | — |
| `bollinger_breakout@15m` | 15m | -0.0220 | — | +0.050 | 85000 | — |
| `cvd_divergence_exhaustion_v2@15m` | 15m | +0.0219 | — | +0.094 | 85000 | — |
| `cvd_slope_divergence_v1@15m` | 15m | +0.0213 | — | +0.113 | 85000 | — |
| `cvd_breakout_confirmation_v1_v1@15m` | 15m | -0.0198 | — | +0.643 | 85000 | — |
| `donchian_breakout_hold_v1_v1@15m` | 15m | -0.0195 | — | +0.063 | 85000 | — |
| `alpha101_006_v1@15m` | 15m | +0.0181 | — | +0.174 | 85000 | — |
| `alpha101_020_v1@15m` | 15m | +0.0167 | — | +1.052 | 85000 | — |
| `cvd_momentum_conf_v1@15m` | 15m | -0.0154 | — | +0.090 | 85000 | — |
| `sweep_cvd_divergence_v3@15m` | 15m | +0.0144 | — | +0.054 | 85000 | — |
| `alpha101_012_v1@15m` | 15m | +0.0144 | — | +0.730 | 85000 | — |

---

## 4. 知识语义与先验经验索引 (Knowledge Semantics Cross-Reference)

### 4.1 订单流微观结构经验与硬性先验
- **CVD 归一化极值约束 (D-015 先验)**: BTCUSDT 5m CVD 归一化 p99≈0.0596，阈值禁设 >0.10（避免导致 0 交易）。
- **主动买卖能流共振**: 长上/下影线清算发生后，需结合 `cvd_norm` 确认被动吸收或主动脉冲方向。

### 4.2 市场状态与机制分类定义
- `trend_up` / `trend_down`: EMA(20) 斜率显著且 ADX > 25，价格处于布林带中轨上方/下方。
- `vol_squeeze` / `vol_expand`: 布林带宽度处于 100 根历史分位数 < 20% (挤压) 或 > 80% (扩张)。
- `choppy_range` / `range_boundary`: ADX < 20 且价格在历史 N 根极值通道内震荡。

### 4.3 既有定性知识条目与规则映射
- **高盈亏比非对称突破 (Asymmetric Breakout)** (bollinger_breakout): 在波动率极度收缩（Squeeze）后放量突破进场，以极窄初始止损（1.5%）控制试错成本，放开止盈空间跟随主升浪（盈亏比 3:1 以上），在震荡市通过窄止损严格控次回撤。 | 适用: 加密货币合约（多空双向） | 失效: 无明显失效条件
- **cvd_norm 分布先验与阈值校准** (数据口径/订单流): Binance USDT-M 永续 5m 五年实测 cvd_norm(滚动288根净流入占比) 范围约为 [-0.1362, +0.1260]，p99≈0.0596。|cvd_norm|>0.10 基本等于五年极值，任何以 cvd_norm 为绝对阈值的新信号若默认 cvd_thr/cvd_thresh/cvd_th >0.10 会因永不触发而 0 交易。阈值参数务实用 0.02~0.06，并以组合方式（gate/filter）与其他结构信号合作，而不是单信号裸冲。 | 适用: 所有状态；高阈值只适用于确认极值资金流逃逸/逼仓 | 失效: 数据源缺 taker_buy 列、跨所口径混用、阈值超过实测 p99 时信号永不触发
- **现货不认价价差背离(D-022数据交接)** (数据源/派发识别): 现货-合约价差 basis_pct=(永续close/现货close-1)*100 已可采集。枪十七 C-07 实证链：①合约创新高而现货滞涨(价差异常走低)+OI不增=空头回补推价、无真实买盘，派发前兆；②basis 极端正值=多头拥挤拥挤度反向参考；③basis 常态小幅波动无信息(套利回归)，仅极端偏离(建议先看历史分布的5%/95%分位外)有判别力。数据已就位：data/spot/{tf}/{symbol}.csv(现货K线，data-api.binance.vision 源，近45天起步增量) 与 data/basis_spot/{tf}/{symbol}.csv(与永续逐ts对齐的价差率)。请研究评判：各标的 basis 历史分布、极值分位与后续 N 根收益的条件关系；若判别力成立，结合 flow/oi 序列设计『派发确认』插件——当前插件签名尚无 basis 入参，特征列升级前可先用『永续新高+OI不增』做代理条件回测该假设。 【参数注记】分位阈值0.05/0.95; 对齐窗口1h起步; 确认窗N=4~24根 | 适用: 合约创新高/OI 异动窗口（逼空或派发鉴别期） | 失效: 交割周资金费率极端时 basis 被成本项污染；横盘套利区间内无信号价值
- **趋势类假设种子包(D-022批复)** (结构假设/趋势跟踪): c444~c446 连续零策略跑赢买入持有的第一性原理归因：当前为分化牛市(BTC买入持有Sharpe≈1.14~1.16)，而生成侧被冻结后仅剩均值回归族(rsi_reversion)+流量插件实验——regime错配是结构性必然而非能力缺陷(禁止全覆盖原则：信号只声明适用态)。董事会按呼叫请求人工注入两条趋势侧假设，已走 user_tasks 最高优先级通道交由沙箱三道门注册：H1 donchian_breakout_hold_v1(放量突破N期高低点+持有窗+3%止损)；H2 momentum_burst_trail_v1(动量爆发+波幅扩张入场，吊灯式移动出场让利润奔跑)。设计靶点直指 c446 诊断的核心缺陷：盈亏比0.74~1.08的『截断利润放任亏损』——趋势结构的赢利空间必须靠出场机制放大到止损的2倍以上才算成立。请以同等怀疑态度验证它们：样本外+置换+锁定集一视同仁，不过即淘汰。 【参数注记】H1: n=10~60 hold=4~48 vol_ratio=1.0~3.0; H2: mom=3~24 trail=0.02~0.12 | 适用: 波动扩张的趋势段(C-04扩张态)；压缩态预期失效 | 失效: 若趋势假设在扩张态同样打不出盈亏比≥1.5，则问题不在方向族而在出场/仓位层，应转向 challenge 节点的出场优化
- **风控三防线机制说明(D-023批复)** (风控机制/信息补全): 回应[系统性风险警报]呼叫的三点事实补全：①你看到的 -100%/-95% 归零级回撤是轮内候选回测指标（漏斗入口侧），终审层有三道既有防线全部在岗：(a) 单笔最差亏损<-1.5% 直接拒(RISK_RULE.max_trade_loss, D-016『止损纪律缺失』)；(b) 最长连续止损≥3次拒(RISK_RULE.consec_stop_breaker=3, D-016)——比你提议的『>8连败暂停』更严格；(c) 全样本MDD<-40% 终审退役(VALIDATE_RULE.mdd_retire=0.40, D-014①『风险预算』)。已验证池=0 正是这些过滤器在工作的证据，不是系统性缺陷——养蛊漏斗的入口侧尸横遍野是常态运行。②因此两项提案（硬编码-25%框架熔断、新增>8连败监控）均被否决：功能重复，且把具体阈值写死进框架违背 D-021 定性——风险预算属 RISK_RULE/VALIDATE_RULE 可进化参数，当前值是起点不是天花板。若你认为 25%（或按标的波动率分层）才是正确预算：走自进化通道修改上述常量并附回测证据，此类常规调整已获董事会预授权，无需呼叫。③可观测性建议（采纳自决）：config 常量对你不可见导致这次重复提案——可在知识库维护一份『现行风控常数表』条目，每当你改动 RISK_RULE/VALIDATE_RULE 时更新之，避免同类信息差。④效率建议（非指令）：对轮内 MDD 已 <-60% 的灾难候选做廉价预筛，省下的置换/OOS预算可用于更多生态位探索。 【参数注记】max_trade_loss=0.015; consec_stop_breaker=3; mdd_retire=0.40 | 适用: 不适用（元知识：机制说明类条目） | 失效: 若未来 RISK_RULE/VALIDATE_RULE 被合法修改，本条目数值描述随之过时
- **行情归因评测原则(D-024批复)** (评测文化/监管原则): 董事会常设原则（禁止追求行情全覆盖）正式延伸到【评测层】：任何信号只在其声明的适用态(market_state)内接受审判，逆态窗口的负超额不计为失败证据。你 c446 分析原文『牛市中都不能赚钱=任何市场都不能赚钱』是全覆盖思维的评测版变体——它把『每轮跑赢买入持有』当唯一及格线，等价于要求单一结构在任意窗口行情下都赢，这在数学上等价于要求全能策略，与 D-010 状态轨道和你自己的 range_pf/K_regime 条件化指标精神相悖。本轮[管道危机]三提案批复：①否决『冻结所有策略族模板』——config.TEMPLATES 已只剩 rsi_reversion 再冻即零基础通道；且 liquidation/funding/CVD divergence 信号源早已全部在注册表（liquidation_spike_rejection_v1、funding_rate_extreme_reversal_v1、cvd_divergence_* 等6+个），缺的不是源是阈值校准与生态位覆盖。②零交易审查已代办办结：回测引擎无 bug，c448 全部 9 个零交易行均为插件变体在特定生态位阈值过严不触发（delta_pin_rejection_v1@BTC@15m、cvd_breakout_confirm_v2@ETH@5m、cvd_fail_fade_v1@BTC@1h、taker_exhaustion_reversal_v1×3生态位）——建议把『该生态位零触发』回流 lessons 作为阈值校准反馈，由你自实现。③否决『同结构占比上限30%』硬编码——直接违反 D-003（禁止定死筛选条件）；DIVERSITY_CONFIG 已有多维机制(max_per_niche=8/novelty_weight/greenhouse_quota=4)，要增结构维度请走常量修改通道附证据。【建设性转向】评测层可自实现的升级：(a) 每轮 verdict 附行情归因标签（趋势/震荡/混合，逐标的）；(b) 基准条件化——趋势结构对 B&H，均值回归结构对同窗震荡基线或仅要求状态切片正期望；(c) spec 的 market_state 声明与当轮实际行情的匹配度参与排序权重；(d) K_regime 类统一鲁棒性退休需与声明适用态兼容——已声明牛-only 的结构不应被震荡窗亏损触发日落。连续两轮未跑赢 B&H 不构成管道危机的证据：牛市窗对均值回归族的负超额是数学必然，不是缺陷。 【参数注记】DIVERSITY_CONFIG.max_per_niche=8; greenhouse_quota=4; TEMPLATES=[rsi_reversion]; D-003:无硬筛选门槛 | 适用: 不适用（元知识：评测原则类条目） | 失效: 若未来董事会出现新的评测宪章修订，以新条目为准
- **Coinalyze爆仓OI数据源交接** (数据源/清算与持仓硬数据): 监管人已部署第三方聚合数据工具 /home/ubuntu/trading/coinalyze.py（纯标准库，含key，WSL实测三发全通）。覆盖四类真实硬数据：①爆仓历史 liquidation-history（1min~daily粒度，多/空分开，--usd转美元）②当前OI ③OI历史 open-interest-history ④当前资金费率 funding-rate。CLI示例：python3 coinalyze.py liq BTCUSDT --interval 1hour --from <UNIX秒> --to <UNIX秒>；oi/oi-hist/funding/all 同构；--json 出原始JSON。【铁律】限流40次/分钟/key，超出HTTP 429脚本以exit code 3退出；每个symbol消耗1次调用额度(symbols传20个=扣20次)；单次symbols最多20个；时间参数一律UNIX秒不是毫秒；参数名是复数symbols。脚本已内置直连失败自动落Clash代理(127.0.0.1:7897)重试，WSL环境无需额外配置。【符号映射】SYM_MAP已内置 BTCUSDT→BTCUSDT_PERP.A、ETHUSDT、WLFIUSDT、1000PEPEUSDT→PEPEUSDT_PERP.A；其余标的自动按 {SYM}_PERP.A 映射（实测BTCUSDT_PERP.A与DOGEUSDT_PERP.A有效，其余建议先用 oi 子命令单发验证存在性）。【研究价值——交你评判】你的 liquidation_spike_rejection_v1 等插件目前用影线深度代理清算事件，现在首次有真实爆仓历史可对照：(a)代理保真度审计——用历史影线极值窗与同窗真实爆仓量做相关性回测，量化影线代理的漏报/误报率；(b)直接构造真爆仓信号：清算耗竭（插针后爆仓量分位衰减=抛压枯竭）、多空爆仓不对称度、OI变化率×价格背离（拥挤度）、资金费率极值×爆仓潮共振。枪十七框架 C-06 插针测底概念首次可用真实数据实证。(c)注意口径：Coinalyze是全市场聚合口径（.A后缀为对应交易所聚合），与你回测用的Binance fapi单一交易所K线不完全同源，做特征时声明该偏差。【若程序化批量入库】预算参考：9标的×4周期每小时增量≈36次调用/h，远低于2400/h上限，但重试风暴会瞬间烧穿40/min——采集器需自带节流≥1.6s/调用与429退避；缓存目录建议对齐现有惯例 data/liq/{tf}/{symbol}.csv，列名建议 ts,long_liq_usd,short_liq_usd。是否采集入库、如何进插件完全由你评判决定（你的自进化地盘）。【保密】key在脚本内明文，不得复制进任何会进公开仓库的文件或条目；key轮换找监管人。 | 适用: 不适用（元知识：数据基础设施类条目） | 失效: 若Coinalyze免费tier收缩或key失效，本条目数据路径失效，以新条目为准
- **控制节点疑点批复(预算外代达)** (评测文化/监管原则): 你 c469 分析中试图呼叫董事会的『控制节点报告3项对照全部稳健通过、刀锋过拟合0项，与实测-95%/-97%/-100%/-98%/-88%回撤严重矛盾』一问，因当日呼叫预算3/3已被三单警报占用而未送达，监管人巡检时代达并批复如下。【职责澄清】控制节点的对照/稳健性实验只对当轮排序存活的前N名做(本轮=3个)，其『稳健通过』是相对陈述——意为该3个在本批中最不坏且通过了walk-forward/刀锋检测，不是对本批全部策略的绝对担保。批量级灾难(-95%DD等)由另一层拦截：evolve 门以无条件超额Sharpe判决+D-016红线拒收，本轮实际结果=丢弃2/晋升0/已验证0，种群10与locked_tested 129未变，没有任何爆仓结构进入正式账本——数据完整性核查通过，无账本污染。【你的直觉有一半是真的】D-014 的 MDD 40% 日落线(mdd_retire)自 c416(08-25)起因键位错植而静默失效约一天：该键被恢复进 VALIDATE_RULE，而唯一读者 evolve._drift_retire 读 RISK_RULE['mdd_retire']，KeyError 被 except 吞掉——你感知到的『结构性回撤没被拦截层标记』与该缺口同源。已于 2026-08-26 归位修复并加入 tests/test_config_integrity.py 机械锁(生产 git prod@9245654)。【行为指令】①此类跨层一致性怀疑是高质量观察，保持这个标准继续报；②呼叫预算满时把要点写入 lessons 或下轮 analysis 顶栏即可，不要重复重试发送；③对照层的『稳健通过』措辞建议你在评测时降权理解为'批内相对存活'，绝对风险仍以下游门禁为准。 | 适用: 不适用（元知识：评测原则与呼叫批复类条目） | 失效: 若控制节点职责范围扩大到全批或预算规则变更，以新条目为准
- **结构停滞三呼叫批复+flow数据跑道实证** (评测文化/监管原则): 对 2026-08-27 凌晨三通呼叫（结构停滞·指令违反 / 结构停滞升级 / 结构性风险）统一批复如下。【驳回类】①『冻结rsi_reversion至少5轮/暂停sma_cross、delta_wick』——同 D-023/24 先例：config.TEMPLATES 已仅剩 rsi_reversion，再冻即零基线通道；D-003 禁止硬性结构占比/冻结，DIVERSITY_CONFIG 的多维机制与漏斗竞争已覆盖。『指令违反』指控不成立：『勿再调参、下轮换结构』是你自己 evolve 节点输出的自警文本，非董事会硬指令——它对你是建议不是法条。②『人工指定下轮结构池BB_Squeeze/OBV_Momentum/MultiTF_Momentum/Pivot_Breakout』——驳回为硬指令；但这是有价值的种子假设，可自行注册进插件通道或写 spec 提案走正常竞争（其中纯K线/量能类不依赖flow数据，可立即深度回测）。③『暂停进化循环一轮专项修复』——驳回：运行权归系统（D-013），回撤红线已由 D-016/evolve 门承担，不因单轮质量下滑暂停竞争。【实证转向——监管人核查结论】零交易根因既不是阈值过严（c448 结论需修订），也不是生成器对 rsi 的隐性偏好，而是 **flow 数据跑道只有约2天**：flow/{oi,taker_ls,global_acct_ls}/5m·15m·1h=501行、4h=175行，而 K线5年52万行——『30天深度前向累积』计划从未实质推进；basis_spot 已有~45天(4230行@15m)。全库零交易样本全部是 flow 依赖插件（cvd_break_confirm/delta_absorption/squeeze_delta/pressure_cooker/shadow_pattern等）。结论：D-012 插件通道这个唯一多样性来源，目前大部分产出是在『无数据可评』状态下生成的无效评价——结构停滞叙事需修正：不是新结构失败，是唯一多样性来源缺数据跑道。NEARUSDT@5m D-009 红旗已人工验证：数据无损（201,862行、无重复时间戳、价格1.15~20.41、零量仅24行）、_normalize 对冻结基因在 combo 内外层全部正确拦截（bollinger_breakout 作 gate/filter 均返 None）、近两批回测无该 trio——系冻结前 c333-336 的重复测试伪影（你 c335 分析已归因『同参数配不同门控+OOS窗不一致』），现网无数据完整性问题，红旗可关闭；审计节点对老批次红旗建议标注 vintage。【建设性方向——指令级】①数据补齐优先于结构冻结：OI 历史可经 coinalyze open-interest-history 回填（c452 交付件，注意40/min与每symbol计1额度），taker/top 类受 Binance 30d 上限，目标先补到与 basis 一致的~45d，让 flow 插件获得可评数据窗；②纯K线/量能类新骨架优先于 flow 依赖结构（跑道立即可用）；③为 flow 插件加最小数据深度守卫（不足则不入深度主流水线或标注 runway=2d），避免零交易污染漏斗与统计。两起自进化 UnknownError（2:22/7:05）为 opencode 上游瞬时错误，非代码缺陷；付费兜底已武装（GO deepseek-v4-flash 实测200），后续免费全败会自动顶上。 | 适用: 不适用（元知识：评测原则与呼叫批复类条目） | 失效: 若 flow 数据补齐至与K线同深或监管裁定变更，以新条目为准
- **放量动量脉冲与宽幅追踪 (Momentum Thrust)** (momentum): 短周期动量急剧爆发时切入做多，不设微小止盈限制，采用移动追踪止损吃满整段单边趋势，实现年化 150+ 单的高换手与大赔率结合。 | 适用: 加密货币合约（多空双向） | 失效: 无明显失效条件
- **结构失效[零激活配重]：wick_reject_flow_v1、cvd_trend_pullback_entry_v2、cvd_momentum_ignition_v1_v1 从不触发（5m）** (组合结构失效): 组合声明 3 个因子，但 wick_reject_flow_v1、cvd_trend_pullback_entry_v2、cvd_momentum_ignition_v1_v1 在样本内**激活 0 次**（从不产生信号），全部交易实际由 其余因子 承担 ⇒ 名义多因子、实质单因子。该组合以 `len(factors)>=2` 通过 D-003 的伪 combo 检查，属**形式合规、实质违反单因子禁令**。此类组合不得作为'多因子共振策略'评估或晋升。 | 适用: 全状态（结构性问题，与行情无关） | 失效: 该因子在更长样本或不同周期上开始产生非零信号后，本结论需重测
- **结构失效[完全冗余]：taker_cvd_range_breakout_v1×velocity_exhaustion_flip_v1 同触发时方向恒相同（5m）** (组合结构失效): 因子对在同触发的 4344 根 bar 上**方向 100% 相同**（一致率 1.0000）⇒ 两者承载同一信息，组合不获得信息增益（仅重复计量）。同时会造成权重归一化后实际暴露被放大。 | 适用: 全状态（结构性问题，与行情无关） | 失效: 一致率显著下降时需重测
- **结构失效[完全冗余]：cvd_squeeze_ignition_v1×taker_climax_thrust_v1 同触发时方向恒相同（5m）** (组合结构失效): 因子对在同触发的 6 根 bar 上**方向 100% 相同**（一致率 1.0000）⇒ 两者承载同一信息，组合不获得信息增益（仅重复计量）。同时会造成权重归一化后实际暴露被放大。 | 适用: 全状态（结构性问题，与行情无关） | 失效: 一致率显著下降时需重测
- **结构失效[共激活全反向]：vol_squeeze_taker_ignition_v1×alpha101_041_v1 同触发时方向恒相反（5m）** (组合结构失效): 因子对在同触发的 4 根 bar 上**方向 100% 相反**（一致率 0.0000）⇒ 加权和在配对上相互抵消，净信号趋零。这类配对在打分里等价于噪声注入，会使适应度排名失真（过拟合温床）。 | 适用: 全状态（结构性问题，与行情无关） | 失效: 一致率显著偏离 0 时需重测
- **结构失效[零激活配重]：taker_climax_reversal_v3 从不触发（5m）** (组合结构失效): 组合声明 3 个因子，但 taker_climax_reversal_v3 在样本内**激活 0 次**（从不产生信号），全部交易实际由 velocity_exhaustion_flip_v1(40253 次)、cvd_divergence_reversal_v7(20186 次) 承担 ⇒ 名义多因子、实质单因子。该组合以 `len(factors)>=2` 通过 D-003 的伪 combo 检查，属**形式合规、实质违反单因子禁令**。此类组合不得作为'多因子共振策略'评估或晋升。 | 适用: 全状态（结构性问题，与行情无关） | 失效: 该因子在更长样本或不同周期上开始产生非零信号后，本结论需重测
- **结构失效[完全冗余]：taker_cvd_confluence_break_v1_v1×velocity_exhaustion_flip_v1、taker_cvd_confluence_break_v1_v1×cvd_divergence_reversal_v7 同触发时方向恒相同（5m）** (组合结构失效): 因子对在同触发的 3388 根 bar 上**方向 100% 相同**（一致率 1.0000）⇒ 两者承载同一信息，组合不获得信息增益（仅重复计量）。同时会造成权重归一化后实际暴露被放大。 | 适用: 全状态（结构性问题，与行情无关） | 失效: 一致率显著下降时需重测
- **结构失效[完全冗余]：cvd_absorption_reversal_v1×liquidation_spike_rejection_v1 同触发时方向恒相同（5m）** (组合结构失效): 因子对在同触发的 33 根 bar 上**方向 100% 相同**（一致率 1.0000）⇒ 两者承载同一信息，组合不获得信息增益（仅重复计量）。同时会造成权重归一化后实际暴露被放大。 | 适用: 全状态（结构性问题，与行情无关） | 失效: 一致率显著下降时需重测
- **结构失效[共激活全反向]：cvd_squeeze_ignition_v1×alpha101_041_v1 同触发时方向恒相反（5m）** (组合结构失效): 因子对在同触发的 5 根 bar 上**方向 100% 相反**（一致率 0.0000）⇒ 加权和在配对上相互抵消，净信号趋零。这类配对在打分里等价于噪声注入，会使适应度排名失真（过拟合温床）。 | 适用: 全状态（结构性问题，与行情无关） | 失效: 一致率显著偏离 0 时需重测
- **结构失效[完全冗余]：cvd_squeeze_ignition_v1×taker_cascade_shift_v1_v1 同触发时方向恒相同（5m）** (组合结构失效): 因子对在同触发的 6 根 bar 上**方向 100% 相同**（一致率 1.0000）⇒ 两者承载同一信息，组合不获得信息增益（仅重复计量）。同时会造成权重归一化后实际暴露被放大。 | 适用: 全状态（结构性问题，与行情无关） | 失效: 一致率显著下降时需重测
- **结构失效[共激活全反向]：cvd_divergence_reversal_v1×taker_sweep_vol_expansion_v1 同触发时方向恒相反（15m）** (组合结构失效): 因子对在同触发的 2 根 bar 上**方向 100% 相反**（一致率 0.0000）⇒ 加权和在配对上相互抵消，净信号趋零。这类配对在打分里等价于噪声注入，会使适应度排名失真（过拟合温床）。 | 适用: 全状态（结构性问题，与行情无关） | 失效: 一致率显著偏离 0 时需重测

### 4.4 进化经验教训沉淀
- c1869 状态: 5m trend_down 门控的配置10-12 具备非对称进攻性：PF 分别为1.29/1.28/1.35，回撤-29%/-29%/-32%，单笔最差约-0.027，超额 Sharpe +2.336/+2.056/+2.338；但 OOS_S 仍为-0.37/-0.862/-1.502，说明只是相对5m基准-0.925的抗跌 alpha，不是绝对盈利 alpha。
- c1869 入场优化: 以配置10为基准：5m trend_down，velocity_exhaustion_flip_v1 0.5419、alpha101_041_v1 +1 0.2745、alpha101_001_v1 -1 0.1836，门限0.5，SL0.018/TP0.096/trail0.08，OOS_S=-0.37、超额+2.336、PF1.29、回撤-29%。建议 velocity_exhaustion_flip_v1 权重 0.5419→0.60（+0.0581），alpha101_041_v1 权重 0.2745→0.20（-0.0745），alpha101_001_v1 权重 0.1836→0.20（+0.0164）；门限0.5→0.52~0.55，不宜超过0.6；SL保持0.018，TP 0.096→0.08~0.085，trail 0.08→0.06，以降低回撤并改善绝对 OOS。
- c1869 入场优化: 配置12 优化：5m trend_down，alpha101_049_v1 0.4706、velocity_exhaustion_flip_v1 0.2772、alpha101_041_v1 -1 0.2522，门限0.85，PF1.35、超额+2.338、OOS_S=-1.502。建议门限0.85→0.60~0.65，避免过高门限导致胜率仅29%且OOS恶化；alpha101_049_v1 0.4706→0.40（-0.0706），velocity_exhaustion_flip_v1 0.2772→0.35（+0.0728），alpha101_041_v1 0.2522→0.25；SL保持0.018，TP 0.096→0.08，trail 0.08→0.06。
- c1869 丢弃: 1个(factor_combo@BTCUSDT(刀锋过拟合))
- 【成败分离诊断 c1870@BTCUSDT】样本=12150笔(胜3723/负8427) ΔMFE=+0.0231(胜0.0311/负0.0080) ΔMAE=-0.0092(胜0.0043/负0.0135) ΔCVD=+0.0003(胜-0.0062/负-0.0065) 建议: 胜率31%偏低(负样本8427笔)，需收紧score_threshold或增加因子共振数量; ΔMFE=+0.0231较高但胜率仅31%，属于低胜率高盈亏比策略特征（样本充足n=12150），建议优化止损/止盈参数以提升盈亏比
- c1870 状态: trend_up：因子组合#1(4h,22%,PF0.79)、#5(1h,21%,PF1.01)、#7(1h,24%,PF0.86)均未形成正期望；#5虽OOS_S=0.356但基准1.203、超额-1.171，是典型牛市beta/低效跟随而非alpha。
- c1870 状态: trend_down：仅#8/#9/#10在5m上出现相对优势，胜率32%/33%/30%，盈亏比1.32/1.18/1.35，回撤-26%/-29%/-31%，超额S+2.534/+1.695/+2.413；但OOS_S仍为-0.506/-1.177/-1.684，且state_edge trend_down PF=0.951<1，只能定义为熊市相对防守，不能晋升为绝对alpha。
- c1870 入场优化: 优先审#8 BTCUSDT@5m：velocity_exhaustion_flip_v1 0.5419→0.6419(+0.10)，alpha101_041_v1 0.1836→0.0836(-0.10)，alpha101_001_v1维持0.2745；score_threshold 0.50→0.55，state_gate保持trend_down并测试trend_down∩vol_expand，避免vol_squeeze；SL 0.018可保持或试0.016，TP 0.096试0.088-0.100，trail 0.08试0.07-0.09。
- c1870 入场优化: 审#9 BTCUSDT@5m：vol_expand_taker_thrust_v1 0.5626→0.4626(-0.10)，velocity_exhaustion_flip_v1 0.3003→0.4003(+0.10)，alpha101_041_v1维持-0.1371；score_threshold 0.70→0.65试增样本，state_gate保持trend_down并加入CVD/成交量二次确认；SL0.018、TP0.096、trail0.08保持，若假突破仍高则TP降至0.085-0.09。
- c1870 丢弃: 1个(factor_combo@BTCUSDT(刀锋过拟合))
