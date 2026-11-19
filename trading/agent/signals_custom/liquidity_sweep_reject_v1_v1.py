def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);vm=float(p['vol_mult']);n=len(closes);out=[0]*n
    for i in range(lb+1,n):
        rng=highs[i]-lows[i]
        if rng<=0:continue
        prev_h=max(highs[i-lb:i]);prev_l=min(lows[i-lb:i])
        vmx=sum(volumes[i-lb:i])/lb
        bot=min(closes[i],closes[i-1])-lows[i];top=highs[i]-max(closes[i],closes[i-1])
        if lows[i]<prev_l and bot>rng*wr and volumes[i]>vmx*vm and closes[i]>prev_l:out[i]=1
        elif highs[i]>prev_h and top>rng*wr and volumes[i]>vmx*vm and closes[i]<prev_h:out[i]=-1
    return out