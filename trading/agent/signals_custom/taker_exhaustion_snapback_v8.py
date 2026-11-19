def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);mult=float(p['vol_mult']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        td=sum(taker_delta[i-lb:i])
        if td>0 and volumes[i]>mult*volumes[i-lb] and cvd_norm[i]>0:
            if closes[i]<lows[i-1]:out[i]=-1
        elif td<0 and volumes[i]>mult*volumes[i-lb] and cvd_norm[i]<0:
            if closes[i]>highs[i-1]:out[i]=1
    return out