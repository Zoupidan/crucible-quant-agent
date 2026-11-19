def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); thr=float(p['cvd_thr']); smax=float(p['squeeze_max'])
    out=[0]*len(closes)
    for i in range(lb, len(closes)):
        win_h=max(highs[i-lb:i+1]); win_l=min(lows[i-lb:i+1])
        mid=sum(closes[i-lb:i+1])/lb
        if (win_h-win_l)/mid>smax: continue
        if closes[i]>win_h*0.999 and taker_delta[i]>0 and cvd_norm[i]>thr: out[i]=1
        elif closes[i]<win_l*1.001 and taker_delta[i]<0 and cvd_norm[i]<-thr: out[i]=-1
    return out