def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=len(closes);lb=int(p['lookback']);thr=float(p['squeeze_thr'])
    out=[0]*n
    for i in range(lb+20,n):
        h=lows[i-lb:i];hi=max(h);lo=min(h)
        mid=(hi+lo)/2;dev=hi-lo
        ma=sum(closes[i-lb:i])/lb
        bw=dev/ma if ma>0 else 0
        atr=sum(max(highs[j]-lows[j],abs(highs[j]-closes[j-1]),abs(lows[j]-closes[j-1])) for j in range(i-20,i))/20
        pre_atr=sum(max(highs[j]-lows[j],abs(highs[j]-closes[j-1]),abs(lows[j]-closes[j-1])) for j in range(i-lb-20,i-lb))/20 if i-lb>=20 else atr
        if bw<thr and atr>pre_atr*1.3:
            if closes[i]>hi and cvd_norm[i]>0:out[i]=1
            elif closes[i]<lo and cvd_norm[i]<0:out[i]=-1
    return out