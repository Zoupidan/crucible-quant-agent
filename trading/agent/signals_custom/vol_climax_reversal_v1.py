def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);vk=float(p['vol_mult']);wr=float(p['wick_ratio']);out=[0]*len(closes)
    for i in range(lb+1,len(closes)):
        va=sum(volumes[i-lb:i])/lb;body=highs[i]-lows[i]
        if body<=0:continue
        dn=min(closes[i],closes[i-1])-lows[i];up=highs[i]-max(closes[i],closes[i-1])
        if volumes[i]>va*vk and dn>body*wr and closes[i]>closes[i-1]:out[i]=1
        elif volumes[i]>va*vk and up>body*wr and closes[i]<closes[i-1]:out[i]=-1
    return out