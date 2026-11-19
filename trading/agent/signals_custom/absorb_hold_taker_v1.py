def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);vm=float(p['vol_mult']);hr=float(p['hold_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        avgv=sum(volumes[j] for j in range(i-lb,i))/lb
        if avgv<=0:continue
        rng=highs[i]-lows[i]
        if rng<=0:continue
        body=abs(closes[i]-closes[i-1])
        if volumes[i]>avgv*vm and body<rng*hr and taker_delta[i]>0 and closes[i]<closes[i-1]:out[i]=1
        elif volumes[i]>avgv*vm and body<rng*hr and taker_delta[i]<0 and closes[i]>closes[i-1]:out[i]=-1
    return out