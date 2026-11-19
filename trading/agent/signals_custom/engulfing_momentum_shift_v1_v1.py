def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);mdf=float(p['min_body_frac']);cd=float(p['cvd_shift']);out=[0]*len(closes)
    for i in range(22+lb,len(closes)):
        if i<2:continue
        cb=abs(closes[i]-closes[i-1]);pb=abs(closes[i-1]-closes[i-2])
        rng=max(highs[i-1]-lows[i-1],1e-10)
        if pb<rng*0.3 or cb<rng*0.6:continue
        high_inside=(highs[i]>=highs[i-1] and lows[i]<=lows[i-1])
        bullish_engulf=(closes[i]>closes[i-1] and closes[i-1]<closes[i-2] and high_inside)
        bearish_engulf=(closes[i]<closes[i-1] and closes[i-1]>closes[i-2] and high_inside)
        vol_avg=sum(volumes[i-lb:i])/max(lb,1)
        if vol_avg<=0:continue
        va=volumes[i]/vol_avg
        cvd_now=cvd_norm[i];cvd_prev=cvd_norm[i-4]
        cvd_diff=cvd_now-cvd_prev
        if bullish_engulf and va>1.3 and cvd_diff>cd and taker_delta[i]>0:out[i]=1
        elif bearish_engulf and va>1.3 and cvd_diff<-cd and taker_delta[i]<0:out[i]=-1
    return out