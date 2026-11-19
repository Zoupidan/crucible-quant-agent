def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    sqz=int(p['squeeze_lb']);thr=float(p['squeeze_thr']);out=[0]*len(closes)
    for i in range(sqz+5,len(closes)):
        rng=highs[i-sqz:i+1];r=max(rng)-min(rng)
        atr=sum(highs[j]-lows[j] for j in range(i-sqz,i+1))/sqz
        if atr<=0:continue
        ratio=r/atr
        if ratio>thr:continue
        if closes[i]>max(highs[i-sqz:i]) and cvd_norm[i]>0.2:out[i]=1
        elif closes[i]<min(lows[i-sqz:i]) and cvd_norm[i]<-0.2:out[i]=-1
    return out