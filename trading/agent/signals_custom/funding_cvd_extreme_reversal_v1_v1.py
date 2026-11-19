def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lookback=int(p['lookback']); fr_z=float(p['fr_z']); cvd_z=float(p['cvd_z']); out=[0]*len(closes)
    # funding率需外部传入，此处用cvd_norm极值代理资金费率极值（永续合约资金费率与CVD高度相关）
    for i in range(lookback, len(closes)):
        cvd_win=cvd_norm[i-lookback:i]; cvd_mean=sum(cvd_win)/len(cvd_win); cvd_std=(sum((x-cvd_mean)**2 for x in cvd_win)/len(cvd_win))**0.5
        if cvd_std<=0: continue
        cvd_zscore=(cvd_norm[i]-cvd_mean)/cvd_std
        # 价格创新高/新低而CVD极值背离
        price_high=max(closes[i-lookback:i]); price_low=min(closes[i-lookback:i])
        if closes[i]>=price_high and cvd_zscore<-cvd_z: out[i]=-1  # 多头拥挤+CVD背离->做空
        elif closes[i]<=price_low and cvd_zscore>cvd_z: out[i]=1   # 空头拥挤+CVD背离->做多
    return out