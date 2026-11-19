def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    k=float(p['sweep_ratio']);out=[0]*len(closes)
    for i in range(1,len(closes)):
        if volumes[i-1]<=0:continue
        vol_chg=log=max(1e-9,(volumes[i]/volumes[i-1]))
        taker_dir=1 if taker_delta[i]>0 else (-1 if taker_delta[i]<0 else 0)
        if taker_dir!=0 and vol_chg>0.8 and abs(taker_delta[i])>abs(taker_delta[i-1])*k:
            next_up=highs[i+1] if i+1<len(closes) else highs[i]
            if taker_dir>0 and closes[i]<lows[i-1]*(1-0.01):
                out[i]=1
            elif taker_dir<0 and closes[i]>highs[i-1]*(1+0.01):
                out[i]=-1
    return out