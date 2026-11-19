def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);out=[0]*len(closes)
    for i in range(lb+1,len(closes)):
        up=closes[i-lb]<closes[i]
        dip=closes[i-1]<closes[i-2]
        if up and dip and cvd_norm[i]>cvd_norm[i-1] and cvd_norm[i]>0 and taker_delta[i]>0:out[i]=1
        elif (not up) and (not dip) and cvd_norm[i]<cvd_norm[i-1] and cvd_norm[i]<0 and taker_delta[i]<0:out[i]=-1
    return out