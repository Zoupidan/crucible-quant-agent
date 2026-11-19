def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);absorb_th=float(p['absorb_th']);vol_th=float(p['vol_th'])
    n=len(closes);out=[0]*n;vol_sma=[0]*n
    for i in range(lb,n):
        vol_sma[i]=sum(volumes[i-lb+1:i+1])/lb
        if volumes[i]<vol_sma[i]*vol_th: continue
        td_abs=abs(taker_delta[i])
        td_avg=sum(abs(taker_delta[j]) for j in range(i-lb+1,i+1))/lb
        if td_abs<td_avg*absorb_th:
            if lows[i]<=min(lows[i-lb+1:i]) and closes[i]>closes[i-1] and cvd_norm[i]>-0.05:
                out[i]=1
            elif highs[i]>=max(highs[i-lb+1:i]) and closes[i]<closes[i-1] and cvd_norm[i]<0.05:
                out[i]=-1
    return out