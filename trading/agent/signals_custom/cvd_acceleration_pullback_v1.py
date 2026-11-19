def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);adx_min=float(p['adx_min']);atr_mult=float(p['atr_mult'])
    n=len(closes);out=[0]*n;cvd_sma=[0]*n;adx=[0]*n;atr=[0]*n
    for i in range(1,n):
        tr=max(highs[i]-lows[i],abs(highs[i]-closes[i-1]),abs(lows[i]-closes[i-1]))
        atr[i]=atr[i-1]*0.93+tr*0.07
    for i in range(lb,n):
        cvd_sma[i]=sum(cvd_norm[i-lb+1:i+1])/lb
        up=sum(max(0,closes[j]-closes[j-1]) for j in range(i-lb+1,i+1))
        dn=sum(max(0,closes[j-1]-closes[j]) for j in range(i-lb+1,i+1))
        adx[i]=abs(up-dn)/max(1e-9,up+dn)*100
        if adx[i]<adx_min: continue
        cvd_slope=cvd_norm[i]-cvd_norm[i-3]
        if cvd_norm[i]>0.15 and cvd_slope>0.02:
            if lows[i]<=closes[i-1]-atr[i-1]*atr_mult and closes[i]>closes[i-1]:
                out[i]=1
        elif cvd_norm[i]<-0.15 and cvd_slope<-0.02:
            if highs[i]>=closes[i-1]+atr[i-1]*atr_mult and closes[i]<closes[i-1]:
                out[i]=-1
    return out