#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""calib_pbo.py — 纯噪声下校准 CSCV 的 PBO 零分布（T8）。

关键前提（HANDOFF §5-T8）：CSCV 的 PBO 在纯噪声下**不等于 0.5**。
"最佳 IS 策略"的相对秩 omega 并非均匀分布（相对秩 = rank/(N+1)，其 logit
λ=ln(omega/(1-omega)) 的符号受 CSCV 组合结构偏置），故纯噪声 PBO 落在
一个**非 0.5 的区间**（实测约 0.34~0.61）。因此**不可**假设 `PBO>0.5=过拟合`，
也不可单 seed 判——必须先用自己的噪声模拟标定零分布，再用该分布的分位点
判定"真实 PBO 是否显著高于纯噪声"。

本脚本：
  1. 生成 N 条纯噪声试验 × T 期（iid Gaussian 收益），
  2. 跑 btgates.pbo_cscv 得一个 PBO 样本，
  3. 重复 n_sim 次，输出 PBO 零分布的均值与分位数（5/25/50/75/95），
  4. 打印"过拟合判定建议阈值"（如 95 分位 = 纯噪声下仅 5% 概率达到的 PBO）。

用法：PYTHONPATH=/home/ubuntu/trading/_research python3 _research/calib_pbo.py
"""
import os
import random
import statistics
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_research"))
import btgates  # noqa: E402


def noise_matrix(N, T, rng):
    """N×T 纯噪声收益矩阵（iid 高斯，均值 0，std 1）。"""
    return [[rng.gauss(0.0, 1.0) for _ in range(T)] for _ in range(N)]


def main():
    N = int(os.environ.get("CALIB_N", "200"))
    T = int(os.environ.get("CALIB_T", "1000"))
    S = int(os.environ.get("CALIB_S", "8"))       # S=8 → C(8,4)=70 组合（快）
    n_sim = int(os.environ.get("CALIB_SIM", "100"))
    seed0 = int(os.environ.get("CALIB_SEED", "0"))

    print("=" * 78)
    print("CSCV-PBO 零分布校准（纯噪声）")
    print(f"  N 试验数={N}  T 期数={T}  S 分块={S}  n_sim={n_sim}")
    print("=" * 78)

    pbos = []
    t0 = time.time()
    for i in range(n_sim):
        rng = random.Random(seed0 + i)
        perf = noise_matrix(N, T, rng)
        r = btgates.pbo_cscv(perf, S=S, seed=seed0 + i)
        pbos.append(r["pbo"])

    pbos.sort()
    qs = {}
    for q in (5, 25, 50, 75, 95):
        idx = int(round((q / 100.0) * (len(pbos) - 1)))
        qs[q] = pbos[idx]

    print(f"\n纯噪声 PBO 零分布（n={n_sim}）：")
    print(f"  mean  = {statistics.fmean(pbos):.4f}")
    print(f"  sd    = {statistics.stdev(pbos):.4f}" if n_sim > 1 else "")
    print(f"  min   = {min(pbos):.4f}   max = {max(pbos):.4f}")
    print(f"  分位: 5%={qs[5]:.4f}  25%={qs[25]:.4f}  50%={qs[50]:.4f}  "
          f"75%={qs[75]:.4f}  95%={qs[95]:.4f}")

    print("\n结论：")
    print(f"  ① 纯噪声 PBO ≠ 0.5，实际中位 ≈ {qs[50]:.3f}（相对秩偏置所致）。")
    print(f"  ② 'PBO>0.5=过拟合' 的朴素判据**无效**：纯噪声就常 >0.5。")
    print(f"  ③ 建议阈值：PBO 显著高于纯噪声 95 分位 {qs[95]:.3f} 才判过拟合")
    print(f"     （即 PBO>{qs[95]:.3f} 时，仅 ~5% 概率是纯噪声所致）。")
    print(f"  ④ 单 seed 判不可靠：单次 PBO 的 sd≈{statistics.stdev(pbos):.3f}，")
    print(f"     须多 seed（或与 95 分位比较）才可下结论。")
    print(f"\n耗时 {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
