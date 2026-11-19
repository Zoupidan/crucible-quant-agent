def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    n=int(p['window']); k=int(p['base']); out=[0]*len(closes)
    for i in range(max(n,k),len(closes)):
        s=closes[i-n+1:i+1]; m=sum(s)/n; sd=(sum((x-m)**2 for x in s)/n)**0.5
        s2=closes[i-k+1:i+1]; m2=sum(s2)/k; sd2=(sum((x-m2)**2 for x in s2)/k)**0.5
        if sd2>0 and sd/sd2<float(p['squeeze_ratio']):
            if taker_delta[i]>0 and closes[i]>closes[i-1]: out[i]=1
            elif taker_delta[i]<0 and closes[i]<closes[i-1]: out[i]=-1
    return out