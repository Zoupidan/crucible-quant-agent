def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    va_len=int(p['va_len']); z=float(p['z']); cvd_lb=int(p['cvd_lb']); out=[0]*len(closes)
    for i in range(va_len, len(closes)):
        # 成交量加权典型价均值与标准差
        tw_sum=tv_sum=0.0
        for j in range(i-va_len, i):
            tp=(highs[j]+lows[j]+closes[j])/3.0; tw_sum+=tp*volumes[j]; tv_sum+=volumes[j]
        if tv_sum<=0: continue
        va_mean=tw_sum/tv_sum; va_std=(sum(volumes[j]*((highs[j]+lows[j]+closes[j])/3.0-va_mean)**2 for j in range(i-va_len,i))/tv_sum)**0.5
        va_high=va_mean+z*va_std; va_low=va_mean-z*va_std
        # 价格离开价值区后收回且CVD确认
        if closes[i-1]>va_high and closes[i]<=va_high and cvd_norm[i]<cvd_norm[i-cvd_lb]: out[i]=-1
        elif closes[i-1]<va_low and closes[i]>=va_low and cvd_norm[i]>cvd_norm[i-cvd_lb]: out[i]=1
    return out