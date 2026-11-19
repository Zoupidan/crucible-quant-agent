def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);k=float(p['mult']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        td=sum(taker_delta[i-lb:i]);vol=sum(volumes[i-lb:i])
        if vol<=0:continue
        ext=abs(td)/vol>k
        if td>0 and ext and highs[i]<=max(highs[i-lb:i-1]):out[i]=-1
        elif td<0 and ext and lows[i]>=min(lows[i-lb:i-1]):out[i]=1
    return out