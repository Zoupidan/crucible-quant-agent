def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);vm=float(p['vol_mult']);ar=float(p['absorp_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        avgv=sum(volumes[i-lb:i])/lb
        rng=max(highs[i-lb:i+1])-min(lows[i-lb:i+1])
        body=highs[i]-lows[i]
        if volumes[i]>avgv*vm and body<rng*ar:
            out[i]=1 if closes[i]>closes[i-lb] else -1
    return out