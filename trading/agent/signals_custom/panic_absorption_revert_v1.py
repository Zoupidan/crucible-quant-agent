def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);vm=float(p['vol_mult']);wr=float(p['wick_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        rng=highs[i]-lows[i]
        if rng<=0:continue
        avg=sum(volumes[i-lb+1:i+1])/lb
        lw=min(closes[i],closes[i-1])-lows[i];uw=highs[i]-max(closes[i],closes[i-1])
        if lw>rng*wr/(1+wr) and volumes[i]>avg*vm and closes[i]<closes[i-lb] and taker_delta[i]>0:out[i]=1
        elif uw>rng*wr/(1+wr) and volumes[i]>avg*vm and closes[i]>closes[i-lb] and taker_delta[i]<0:out[i]=-1
    return out