def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);vol_mult=float(p['vol_surge']);wick_r=float(p['wick_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        avg_vol=sum(volumes[i-lb:i])/lb
        body=abs(closes[i]-closes[i-1]);wick_up=highs[i]-max(closes[i],closes[i-1]);wick_dn=min(closes[i],closes[i-1])-lows[i]
        if volumes[i]>avg_vol*vol_mult and wick_dn>body*wick_r and wick_dn>wick_up:out[i]=1
        elif volumes[i]>avg_vol*vol_mult and wick_up>body*wick_r and wick_up>wick_dn:out[i]=-1
    return out