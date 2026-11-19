def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']); bw_thr=float(p['bw_threshold']); cd=int(p['cooldown']); out=[0]*len(closes)
    for i in range(lb+10,len(closes)):
        span=cd if cd>0 else 1
        ok=True
        for k in range(max(0,i-span),i):
            if out[k]!=0: ok=False; break
        if not ok: continue
        h20=max(highs[i-k] for k in range(1,min(lb,i)+1)); l20=min(lows[i-k] for k in range(1,min(lb,i)+1))
        mid=(h20+l20)/2
        bw=(h20-l20)/mid if mid>0 else 0
        if bw>bw_thr: continue
        vma=sum(volumes[k] for k in range(i-lb,i))/lb
        if vma<=0: continue
        vratio=volumes[i]/vma
        cvd_val=cvd_norm[i]
        if closes[i]>h20 and vratio>1.5 and cvd_val>0.1:
            out[i]=1
        elif closes[i]<l20 and vratio>1.5 and cvd_val<-0.1:
            out[i]=-1
    return out