def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']); thr=float(p['delta_thr']); cd=int(p['cooldown']); out=[0]*len(closes)
    for i in range(lb+5,len(closes)):
        span=cd if cd>0 else 1
        ok=True
        for k in range(max(0,i-span),i):
            if out[k]!=0: ok=False; break
        if not ok: continue
        cum_delta=sum(taker_delta[k] for k in range(i-lb,i))
        h10=max(highs[i-k] for k in range(1,min(10,i)+1)); l10=min(lows[i-k] for k in range(1,min(10,i)+1))
        vma=sum(volumes[k] for k in range(i-lb,i))/lb
        if vma<=0: continue
        vratio=volumes[i]/vma
        if cum_delta>thr and closes[i]>h10 and vratio>1.5 and cvd_norm[i]>0:
            out[i]=1
        elif cum_delta<-thr and closes[i]<l10 and vratio>1.5 and cvd_norm[i]<0:
            out[i]=-1
    return out