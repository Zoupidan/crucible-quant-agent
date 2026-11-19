def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);k=int(p['k']);out=[0]*len(closes)
    for i in range(lb+1,len(closes)):
        w=closes[i-lb:i];wp=closes[i-lb-1:i-1]
        m=sum(w)/lb;mp=sum(wp)/lb
        sd=(sum((x-m)**2 for x in w)/lb)**0.5
        sdp=(sum((x-mp)**2 for x in wp)/lb)**0.5
        rng=highs[i]-lows[i]
        if sd<sdp*p['squeeze_mult'] and rng>sd*k:
            out[i]=1 if taker_delta[i]>0 else (-1 if taker_delta[i]<0 else 0)
    return out