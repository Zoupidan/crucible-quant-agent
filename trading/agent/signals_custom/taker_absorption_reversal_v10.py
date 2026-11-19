def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['absorp_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        rng=highs[i]-lows[i]
        if rng<=0:continue
        avg_td=0
        for j in range(i-lb,i):avg_td+=abs(taker_delta[j])
        avg_td/=lb
        if avg_td<=0:continue
        ratio=abs(taker_delta[i])/avg_td
        if ratio>thr and abs(closes[i]-(highs[i]+lows[i])/2)<rng*0.3:
            if closes[i]<closes[i-1]:out[i]=1
            else:out[i]=-1
    return out