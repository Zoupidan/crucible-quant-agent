def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']); wr=float(p['wick_ratio']); cd=int(p['cooldown']); out=[0]*len(closes)
    for i in range(lb+5,len(closes)):
        body=abs(closes[i]-closes[i-1])
        if body<=0: continue
        rng=highs[i]-lows[i]
        if rng<=0: continue
        upper=highs[i]-max(closes[i],closes[i-1]); lower=min(closes[i],closes[i-1])-lows[i]
        vma=sum(volumes[k] for k in range(i-lb,i))/lb
        if vma<=0: continue
        vratio=volumes[i]/vma
        cvd_avg=sum(cvd_norm[k] for k in range(i-lb,i))/lb
        span=cd if cd>0 else 1
        ok=True
        for k in range(max(0,i-span),i):
            if out[k]!=0: ok=False; break
        if not ok: continue
        low_ref=min(lows[k] for k in range(i-lb,i)); high_ref=max(highs[k] for k in range(i-lb,i))
        if lower>body*wr and closes[i]>closes[i-1] and vratio>1.2 and closes[i]>low_ref and cvd_avg>-0.3:
            out[i]=1
        elif upper>body*wr and closes[i]<closes[i-1] and vratio>1.2 and closes[i]<high_ref and cvd_avg<0.3:
            out[i]=-1
    return out