def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); mult=float(p['mult']); cvd_thr=float(p['cvd_thr'])
    n=len(closes); out=[0]*n
    for i in range(lb,n):
        td=taker_delta[i-lb:i]; m=sum(td)/len(td)
        v=sum((x-m)**2 for x in td)/len(td); sd=v**0.5
        if sd<=0:continue
        z=(taker_delta[i]-m)/sd
        if z>mult and cvd_norm[i]>cvd_thr and closes[i]>closes[i-lb]:out[i]=1
        elif z<-mult and cvd_norm[i]<-cvd_thr and closes[i]<closes[i-lb]:out[i]=-1
    return out