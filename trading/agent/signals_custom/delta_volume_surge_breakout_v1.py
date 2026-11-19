def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);vol_mult=float(p['vol_mult']);cvd_th=float(p['cvd_th'])
    n=len(closes);out=[0]*n;vol_sma=[0]*n;hh=[0]*n;ll=[0]*n
    for i in range(lb,n):
        vol_sma[i]=sum(volumes[i-lb+1:i+1])/lb
        hh[i]=max(highs[i-lb+1:i+1])
        ll[i]=min(lows[i-lb+1:i+1])
        if volumes[i]<vol_sma[i]*vol_mult: continue
        td_abs=abs(taker_delta[i])
        td_avg=sum(abs(taker_delta[j]) for j in range(i-lb+1,i+1))/lb
        if closes[i]>hh[i-1] and td_abs>td_avg*1.5 and cvd_norm[i]>cvd_th:
            out[i]=1
        elif closes[i]<ll[i-1] and td_abs>td_avg*1.5 and cvd_norm[i]<-cvd_th:
            out[i]=-1
    return out