def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    wr=float(p['wr']);lb=int(p['lb']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        body=abs(closes[i]-closes[i-1])
        if body<=0:continue
        wick_down=min(closes[i],closes[i-1])-lows[i]
        wick_up=highs[i]-max(closes[i],closes[i-1])
        if wick_down>body*wr and cvd_norm[i]<0:out[i]=1
        elif wick_up>body*wr and cvd_norm[i]>0:out[i]=-1
    return out