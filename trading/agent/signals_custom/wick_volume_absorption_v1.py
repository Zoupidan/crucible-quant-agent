def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);vm=float(p['vol_mult']);out=[0]*len(closes)
    for i in range(lb+1,len(closes)):
        body=highs[i-1]-lows[i-1]
        if body<=0:continue
        lower_wick=min(closes[i-1],closes[i-2])-lows[i-1]
        upper_wick=highs[i-1]-max(closes[i-1],closes[i-2])
        vol_avg=sum(volumes[i-lb:i])/lb
        vol_surge=volumes[i-1]>vol_avg*vm
        if lower_wick>body*wr and vol_surge and closes[i]>closes[i-1]:out[i]=1
        elif upper_wick>body*wr and vol_surge and closes[i]<closes[i-1]:out[i]=-1
    return out