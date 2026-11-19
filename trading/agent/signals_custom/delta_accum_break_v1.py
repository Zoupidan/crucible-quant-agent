def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);out=[0]*len(closes)
    s=0.0;pos=0
    for i in range(len(closes)):
        s+=taker_delta[i]
        if i>=n:s-=taker_delta[i-n]
        if i>=n:
            hh=max(closes[i-n:i])
            if pos==0 and closes[i]>hh and s>0 and cvd_norm[i]>0:pos=1
            elif pos==1 and closes[i]<min(closes[i-n:i]):pos=0
            out[i]=pos
    return out