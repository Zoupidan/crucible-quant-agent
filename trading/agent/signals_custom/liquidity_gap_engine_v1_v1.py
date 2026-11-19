def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        rng=highs[i-1]-lows[i-1]
        gap=abs(closes[i]-closes[i-1])
        if gap>rng*p['gap_ratio'] and abs(taker_delta[i])>abs(sum(taker_delta[i-3:i+1]))*0.5:
            if closes[i]>closes[i-1] and lows[i]<lows[i-1]:out[i]=1
            elif closes[i]<closes[i-1] and highs[i]>highs[i-1]:out[i]=-1
    return out