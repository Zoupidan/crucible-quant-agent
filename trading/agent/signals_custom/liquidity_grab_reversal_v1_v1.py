def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);vm=float(p['vol_mult']);thr=float(p['reclaim_thr'])
    out=[0]*len(closes)
    for i in range(lb,len(closes)):
        rh=max(highs[i-lb:i]);rl=min(lows[i-lb:i])
        body=highs[i]-lows[i]
        if body<=0:continue
        av=sum(volumes[max(0,i-lb):i])/lb
        if lows[i]<rl and closes[i]>rl+thr and volumes[i]>av*vm:
            out[i]=1
        elif highs[i]>rh and closes[i]<rh-thr and volumes[i]>av*vm:
            out[i]=-1
    return out