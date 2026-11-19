def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);vr=float(p['vol_ratio']);out=[0]*len(closes)
    vsum=sum(volumes[:lb])
    for i in range(lb,len(closes)):
        if i>lb:vsum+=volumes[i-1]-volumes[i-1-lb]
        down=closes[i]<closes[i-lb];big=volumes[i]>(vsum/lb)*vr
        if down and big and taker_delta[i]>0 and closes[i]>=lows[i]:out[i]=1
        elif (not down) and big and taker_delta[i]<0 and closes[i]<=highs[i]:out[i]=-1
    return out