def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);vol_th=float(p['vol_th']);delta_ext=float(p['delta_ext'])
    n=len(closes);out=[0]*n;vol_sma=[0]*n;td_sma=[0]*n
    for i in range(lb,n):
        vol_sma[i]=sum(volumes[i-lb+1:i+1])/lb
        td_sma[i]=sum(abs(taker_delta[j]) for j in range(i-lb+1,i+1))/lb
        if volumes[i]<vol_sma[i]*vol_th: continue
        td_z=taker_delta[i]/max(1e-9,td_sma[i])
        if td_z>delta_ext and cvd_norm[i]<-0.1 and closes[i]>closes[i-1]:
            out[i]=1
        elif td_z<-delta_ext and cvd_norm[i]>0.1 and closes[i]<closes[i-1]:
            out[i]=-1
    return out