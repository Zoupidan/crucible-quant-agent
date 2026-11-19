def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);conf=int(p['confirm_bars'])
    out=[0]*len(closes)
    for i in range(lb+conf,len(closes)):
        dn=min(closes[i],closes[i-1])-lows[i];up=highs[i]-max(closes[i],closes[i-1])
        body=highs[i]-lows[i]
        if body<=0:continue
        wick=dn if dn>up else up;bw=wick/(body+1e-9)
        trend_up=closes[i]>closes[i-lb];trend_dn=closes[i]<closes[i-lb]
        bull_conf=0;bear_conf=0
        for k in range(1,conf+1):
            if i-k<1:continue
            b2=highs[i-k]-lows[i-k]
            if b2<=0:continue
            d2=min(closes[i-k],closes[i-k-1])-lows[i-k];u2=highs[i-k]-max(closes[i-k],closes[i-k-1])
            if d2>b2*wr*0.8 and closes[i-k]>closes[i-k-lb]:bull_conf+=1
            if u2>b2*wr*0.8 and closes[i-k]<closes[i-k-lb]:bear_conf+=1
        if bw>=wr and trend_up and bull_conf>=conf-1:out[i]=1
        elif bw>=wr and trend_dn and bear_conf>=conf-1:out[i]=-1
    return out