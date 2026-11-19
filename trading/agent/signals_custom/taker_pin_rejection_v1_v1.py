def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    wr=float(p['wick_ratio']); out=[0]*len(closes)
    for i in range(1, len(closes)):
        rng=highs[i]-lows[i]
        if rng<=0: continue
        top=max(closes[i],closes[i-1]); bot=min(closes[i],closes[i-1])
        up=highs[i]-top; dn=bot-lows[i]
        if dn>rng*wr and taker_delta[i]>0: out[i]=1
        elif up>rng*wr and taker_delta[i]<0: out[i]=-1
    return out