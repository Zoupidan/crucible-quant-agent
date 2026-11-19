def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        if cvd_norm[i]<=0.02 and taker_delta[i]>0 and highs[i]>max(highs[i-lb:i]):
            out[i]=1
        elif cvd_norm[i]>=-0.02 and taker_delta[i]<0 and lows[i]<min(lows[i-lb:i]):
            out[i]=-1
    return out