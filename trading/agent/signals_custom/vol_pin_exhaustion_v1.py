def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']); vr=float(p['vol_ratio']); wr=float(p['wick_ratio']); out=[0]*len(closes)
    for i in range(lb,len(closes)):
        vma=sum(volumes[i-lb:i])/lb; body=highs[i]-lows[i]
        if body<=0 or volumes[i]<vma*vr: continue
        up=highs[i]-max(closes[i],closes[i-1]); dn=min(closes[i],closes[i-1])-lows[i]
        if up>body*wr and closes[i]<closes[i-1]: out[i]=-1
        elif dn>body*wr and closes[i]>closes[i-1]: out[i]=1
    return out