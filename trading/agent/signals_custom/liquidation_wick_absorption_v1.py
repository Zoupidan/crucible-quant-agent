def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); wr=float(p['wick_ratio']); vm=float(p['vol_mult']); out=[0]*len(closes)
    for i in range(lb,len(closes)):
        vma=sum(volumes[i-lb:i+1])/lb
        body=abs(closes[i]-closes[i-1])
        if body<=0: continue
        lw=min(closes[i],closes[i-1])-lows[i]; uw=highs[i]-max(closes[i],closes[i-1])
        if lw>body*wr and taker_delta[i]>0 and volumes[i]>vma*vm: out[i]=1
        elif uw>body*wr and taker_delta[i]<0 and volumes[i]>vma*vm: out[i]=-1
    return out