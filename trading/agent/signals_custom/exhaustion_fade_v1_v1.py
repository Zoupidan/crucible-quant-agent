def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lookback=int(p['lookback']);ext=float(p['ext_mult']);out=[0]*len(closes)
    for i in range(1,len(closes)):
        if i<lookback:continue
        ad=max(taker_delta[max(0,i-lookback):i+1]);sd=min(taker_delta[max(0,i-lookback):i+1])
        ran=ad-sd
        if ran<=0:continue
        curr=(taker_delta[i]-sd)/ran
        price_ch=(closes[i]-closes[i-lookback])/(highs[i]-lows[i]+1e-9)
        if curr>ext and price_ch<0.3:out[i]=-1
        elif curr<(1-ext) and price_ch>-0.3:out[i]=1
    return out