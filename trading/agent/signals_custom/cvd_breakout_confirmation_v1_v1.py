def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lookback=int(p['lookback']);div_threshold=float(p['div_threshold']);out=[0]*len(closes)
    for i in range(lookback,len(closes)):
        price_high=max(highs[i-lookback:i+1])
        cvd_high=max(cvd_norm[i-lookback:i+1])
        price_low=min(lows[i-lookback:i+1])
        cvd_low=min(cvd_norm[i-lookback:i+1])
        if closes[i]>=price_high*0.98 and cvd_norm[i]>cvd_high*0.9:out[i]=1
        elif closes[i]<=price_low*1.02 and cvd_norm[i]<cvd_low*0.9:out[i]=-1
        elif closes[i]>=price_high*0.98 and cvd_norm[i]<cvd_norm[i-1]:out[i]=-1
        elif closes[i]<=price_low*1.02 and cvd_norm[i]>cvd_norm[i-1]:out[i]=1
    return out