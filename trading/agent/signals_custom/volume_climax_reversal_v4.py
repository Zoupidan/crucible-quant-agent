def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);vm=float(p['vol_mult']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        avg=sum(volumes[i-lb:i])/lb
        ar=sum(highs[j]-lows[j] for j in range(i-lb,i))/lb
        rng=highs[i]-lows[i]
        if volumes[i]>avg*vm and rng>ar*1.5 and closes[i]<closes[i-1]:out[i]=1
        elif volumes[i]>avg*vm and rng>ar*1.5 and closes[i]>closes[i-1]:out[i]=-1
    return out