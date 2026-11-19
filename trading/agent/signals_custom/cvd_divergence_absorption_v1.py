def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['div_threshold']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        price_low=min(closes[i-lb:i+1]);price_high=max(closes[i-lb:i+1])
        cvd_now=cvd_norm[i];cvd_low=min(cvd_norm[i-lb:i+1])
        if cvd_now<cvd_low+thr and closes[i]<=price_low*1.005 and taker_delta[i]>0:out[i]=1
        cvd_high=max(cvd_norm[i-lb:i+1])
        if cvd_now>cvd_high-thr and closes[i]>=price_high*0.995 and taker_delta[i]<0:out[i]=-1
    return out