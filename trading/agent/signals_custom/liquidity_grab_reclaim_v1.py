def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);vm=float(p['vol_mult']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        rng=highs[i]-lows[i]+1e-9;dn=min(closes[i],closes[i-1])-lows[i];up=highs[i]-max(closes[i],closes[i-1])
        avgv=sum(volumes[i-lb:i])/lb
        if dn>rng*wr and closes[i]>closes[i-lb] and volumes[i]>avgv*vm:out[i]=1
        elif up>rng*wr and closes[i]<closes[i-lb] and volumes[i]>avgv*vm:out[i]=-1
    return out