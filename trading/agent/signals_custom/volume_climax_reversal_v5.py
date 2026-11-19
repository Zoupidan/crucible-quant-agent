def signal(closes, highs, lows, volumes, p):
    lb=int(p['lookback']); vm=float(p['vol_mult']); out=[0]*len(closes)
    for i in range(lb, len(closes)):
        vma = sum(volumes[i-lb:i])/lb
        if volumes[i] <= vma*vm: continue
        rng = highs[i]-lows[i]
        if rng<=0: continue
        up = highs[i]-max(closes[i],closes[i-1]); dn = min(closes[i],closes[i-1])-lows[i]
        if dn > rng*0.6 and closes[i] <= closes[i-1]: out[i]=1
        elif up > rng*0.6 and closes[i] >= closes[i-1]: out[i]=-1
    return out