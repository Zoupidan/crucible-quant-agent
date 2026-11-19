def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); wr=float(p['wick_ratio']); out=[0]*len(closes)
    for i in range(lb, len(closes)):
        rng=highs[i]-lows[i]
        if rng<=0: continue
        body=abs(closes[i]-closes[i-1]); up=highs[i]-max(closes[i],closes[i-1]); dn=min(closes[i],closes[i-1])-lows[i]
        if dn>body*wr and dn>up and taker_delta[i]>0 and closes[i]>closes[i-lb]: out[i]=1
        elif up>body*wr and up>dn and taker_delta[i]<0 and closes[i]<closes[i-lb]: out[i]=-1
    return out