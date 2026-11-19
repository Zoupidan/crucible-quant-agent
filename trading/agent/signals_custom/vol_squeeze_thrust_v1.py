def signal(closes, highs, lows, volumes, p):
    n=int(p['window']); c=float(p['compress']); v=float(p['vol_mult'])
    out=[0]*len(closes)
    for i in range(2*n, len(closes)):
        rng=max(highs[i-n:i+1])-min(lows[i-n:i+1])
        prng=max(highs[i-2*n:i-n+1])-min(lows[i-2*n:i-n+1])
        if prng<=0 or rng>=prng*c: continue
        vol=sum(volumes[i-n:i+1])/n
        if volumes[i]>vol*v and closes[i]>max(highs[i-n:i]): out[i]=1
        elif volumes[i]>vol*v and closes[i]<min(lows[i-n:i]): out[i]=-1
    return out