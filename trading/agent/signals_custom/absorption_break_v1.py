def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);ab=float(p['abs_mult'])
    out=[0]*len(closes);lvl=None
    for i in range(lb,len(closes)):
        win=volumes[i-lb:i+1];vavg=sum(win)/len(win)
        rng_avg=sum(highs[j]-lows[j] for j in range(i-lb,i+1))/lb+1e-9
        crng=highs[i]-lows[i]
        if volumes[i]>vavg*ab and crng<rng_avg*0.4:lvl=(highs[i],lows[i])
        elif lvl and taker_delta[i]>0 and closes[i]>lvl[0]:out[i]=1;lvl=None
        elif lvl and taker_delta[i]<0 and closes[i]<lvl[1]:out[i]=-1;lvl=None
    return out