def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    n=int(p['win']); dv=float(p['div']); out=[0]*len(closes)
    for i in range(n,len(closes)):
        ph=max(highs[i-n:i-1]); pl=min(lows[i-n:i-1])
        if highs[i]>ph and cvd_norm[i]<cvd_norm[i-n]-dv: out[i]=-1
        elif lows[i]<pl and cvd_norm[i]>cvd_norm[i-n]+dv: out[i]=1
    return out