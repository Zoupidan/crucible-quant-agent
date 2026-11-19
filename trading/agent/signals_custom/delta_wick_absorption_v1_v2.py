def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    wr=float(p['wick_ratio']); dl=float(p['delta_thr'])
    out=[0]*len(closes)
    for i in range(1,len(closes)):
        rng=highs[i]-lows[i]
        if rng<=0: continue
        lw=(min(closes[i],closes[i-1])-lows[i])/rng
        uw=(highs[i]-max(closes[i],closes[i-1]))/rng
        nd=taker_delta[i]/max(1.0,volumes[i])
        if lw>wr and nd>dl and closes[i]>closes[i-1]: out[i]=1
        elif uw>wr and nd<-dl and closes[i]<closes[i-1]: out[i]=-1
    return out