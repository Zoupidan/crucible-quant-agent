def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    n=int(p['lookback']); cmp=float(p['compress']); out=[0]*len(closes)
    for i in range(2*n,len(closes)):
        rng=max(highs[i-n:i])-min(lows[i-n:i]); prv=max(highs[i-2*n:i-n])-min(lows[i-2*n:i-n])
        if prv>0 and rng<prv*cmp:
            vma=sum(volumes[i-n:i])/n
            if volumes[i]>vma*float(p['vol_mult']) and abs(closes[i]-closes[i-1])/closes[i-1]<float(p['body_thr']):
                if taker_delta[i]>0 and closes[i]>max(closes[i-n:i-1]): out[i]=1
                elif taker_delta[i]<0 and closes[i]<min(closes[i-n:i-1]): out[i]=-1
    return out