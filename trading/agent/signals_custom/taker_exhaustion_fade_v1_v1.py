def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        td=taker_delta[i]-taker_delta[i-1]
        if td>0 and taker_delta[i]>max(taker_delta[i-lb:i]):
            if cvd_norm[i]<float(p['cvd_thr']):out[i]=-1
        if td<0 and taker_delta[i]<min(taker_delta[i-lb:i]):
            if cvd_norm[i]>float(p['cvd_thr']):out[i]=1
    return out