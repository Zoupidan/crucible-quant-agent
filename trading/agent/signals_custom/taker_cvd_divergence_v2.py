def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['div_threshold']);n=len(closes);out=[0]*n
    for i in range(lb,n):
        price_high=max(highs[i-lb:i+1]);price_low=min(lows[i-lb:i+1])
        cvd_high=max(cvd_norm[i-lb:i+1]);cvd_low=min(cvd_norm[i-lb:i+1])
        if price_high==price_low or cvd_high==cvd_low:continue
        price_pos=(highs[i]-price_low)/(price_high-price_low)
        cvd_pos=(cvd_norm[i]-cvd_low)/(cvd_high-cvd_low)
        if price_pos>0.9 and cvd_pos<0.3+thr:out[i]=-1
        elif price_pos<0.1 and cvd_pos>0.7-thr:out[i]=1
    return out