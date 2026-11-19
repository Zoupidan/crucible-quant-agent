def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);pct=float(p['pct_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        if i < lb: continue
        avg=sum(taker_delta[i-lb:i])/lb
        if avg>0 and taker_delta[i]<avg*(1-pct):
            out[i]=1
        elif avg<0 and taker_delta[i]>avg*(1+pct):
            out[i]=-1
    return out