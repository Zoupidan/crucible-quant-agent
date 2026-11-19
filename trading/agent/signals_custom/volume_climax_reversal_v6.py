def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    vw=int(p['vol_window']); vm=float(p['vol_mult']); wk=float(p['wick']); out=[0]*len(closes)
    for i in range(vw, len(closes)):
        va=sum(volumes[i-vw:i])/vw
        if volumes[i]>va*vm:
            rng=highs[i]-lows[i]
            if rng>0:
                up=highs[i]-max(closes[i],closes[i-1]); dn=min(closes[i],closes[i-1])-lows[i]
                if up>rng*wk and taker_delta[i]<0: out[i]=-1
                elif dn>rng*wk and taker_delta[i]>0: out[i]=1
    return out