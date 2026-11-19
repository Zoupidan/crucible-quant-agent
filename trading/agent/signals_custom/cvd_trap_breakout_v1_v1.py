def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['trap_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        prev_h=max(highs[i-lb:i]);prev_l=min(lows[i-lb:i])
        if closes[i]>prev_h and cvd_norm[i]<-thr:out[i]=-1
        elif closes[i]<prev_l and cvd_norm[i]>thr:out[i]=1
    return out