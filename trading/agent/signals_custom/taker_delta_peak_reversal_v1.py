def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['peak_threshold']);n=len(closes);out=[0]*n
    for i in range(lb,n):
        window=taker_delta[i-lb:i+1]
        peak_idx=max(range(len(window)),key=lambda j:abs(window[j]))
        if peak_idx==lb:continue
        peak_val=window[peak_idx]
        if peak_val>0 and taker_delta[i]<peak_val*(1-thr):
            if cvd_norm[i]<0.01:out[i]=-1
        elif peak_val<0 and taker_delta[i]>peak_val*(1+thr):
            if cvd_norm[i]>-0.01:out[i]=1
    return out