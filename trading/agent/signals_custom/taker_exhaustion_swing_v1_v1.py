def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['exhaustion_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        sw_h=max(highs[i-lb:i]);sw_l=min(lows[i-lb:i])
        rng=sw_h-sw_l
        if rng<=0:continue
        cum_delta=sum(taker_delta[i-lb:i+1])
        if closes[i]>=sw_h-rng*0.1 and cum_delta>0 and cvd_norm[i]<thr:
            out[i]=-1
        elif closes[i]<=sw_l+rng*0.1 and cum_delta<0 and cvd_norm[i]>-thr:
            out[i]=1
    return out