def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); vmult=float(p['vol_mult']); wick=float(p['wick_ratio']); td_lb=int(p['td_lb']); td_thr=float(p['td_thr']); out=[0]*len(closes)
    for i in range(lb, len(closes)):
        hh=max(highs[i-lb:i]); ll=min(lows[i-lb:i])
        body=abs(closes[i]-closes[i-1]) if i>0 else 0; rng=highs[i]-lows[i]
        if rng<=0: continue
        dn=min(closes[i],closes[i-1])-lows[i]; up=highs[i]-max(closes[i],closes[i-1])
        td_sum=sum(taker_delta[i-td_lb:i]) if i>=td_lb else 0
        if dn>rng*wick and closes[i]>hh and td_sum>td_thr and volumes[i]>volumes[i-1]*vmult: out[i]=1
        elif up>rng*wick and closes[i]<ll and td_sum<-td_thr and volumes[i]>volumes[i-1]*vmult: out[i]=-1
    return out