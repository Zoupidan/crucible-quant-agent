def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);mr=float(p['min_ratio']);n=len(closes);out=[0]*n
    for i in range(lb+1,n):
        hi=max(highs[i-lb:i]);lo=min(lows[i-lb:i]);rng=hi-lo
        if rng<=0:continue
        body=abs(closes[i]-closes[i-1]);ma=sum(volumes[i-lb:i])/lb
        if ma<=0:continue
        vr=volumes[i]/ma
        if closes[i]>hi-rng*0.03 and closes[i-1]<closes[i-2] and body>0 and vr>mr and (closes[i-1]-lows[i])/body>wr:out[i]=1
        elif closes[i]<lo+rng*0.03 and closes[i-1]>closes[i-2] and body>0 and vr>mr and (highs[i]-closes[i-1])/body>wr:out[i]=-1
    return out