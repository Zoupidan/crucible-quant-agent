def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    n=int(p['vol_n']); vm=float(p['vol_mult']); out=[0]*len(closes)
    for i in range(n, len(closes)):
        avgv=sum(volumes[i-n:i])/n
        if avgv<=0: continue
        if volumes[i]>avgv*vm and taker_delta[i]>0 and highs[i]>max(highs[i-n:i-1]): out[i]=1
        elif volumes[i]>avgv*vm and taker_delta[i]<0 and lows[i]<min(lows[i-n:i-1]): out[i]=-1
    return out