def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']); vm=float(p['vol_mult']); out=[0]*len(closes)
    for i in range(lb+5,len(closes)):
        ma=sum(closes[i-lb:i])/lb
        rng=max(highs[i-lb:i])-min(lows[i-lb:i])
        va=sum(volumes[i-lb:i])/lb
        prev_cvd=sum(cvd_norm[i-5:i])
        if closes[i]>ma and closes[i-1]<closes[i-2] and volumes[i]>va*vm and taker_delta[i]>0 and prev_cvd>0: out[i]=1
        elif closes[i]<ma and closes[i-1]>closes[i-2] and volumes[i]>va*vm and taker_delta[i]<0 and prev_cvd<0: out[i]=-1
    return out