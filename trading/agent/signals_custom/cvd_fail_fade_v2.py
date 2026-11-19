def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']); out=[0]*len(closes)
    for i in range(lb,len(closes)):
        win=closes[i-lb:i]
        hi=max(win[:-1]); lo=min(win[:-1])
        if closes[i]>hi and cvd_norm[i]<cvd_norm[i-1] and cvd_norm[i]<0:
            out[i]=-1
        elif closes[i]<lo and cvd_norm[i]>cvd_norm[i-1] and cvd_norm[i]>0:
            out[i]=1
    return out