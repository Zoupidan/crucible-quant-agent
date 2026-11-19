def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['trend_win']);k=int(p['flow']);r=float(p['absorb_ratio']);out=[0]*len(closes)
    for i in range(n,len(closes)):
        up=closes[i]>closes[i-n]
        rng=highs[i]-lows[i];body=abs(closes[i]-closes[i-1])
        vol_ok=volumes[i]>sum(volumes[i-n:i])/n
        absorb=vol_ok and body<rng*r
        f=sum(taker_delta[max(0,i-k):i+1])
        if up and absorb and f>0:out[i]=1
        elif (not up) and absorb and f<0:out[i]=-1
    return out