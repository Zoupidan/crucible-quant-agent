def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']); thr=float(p['div_thr'])
    out=[0]*len(closes)
    for i in range(lb,len(closes)):
        lo=closes[i-lb]; hi=closes[i-lb]; ji=i-lb; jh=i-lb
        for k in range(i-lb+1,i):
            if closes[k]<lo: lo=closes[k]; ji=k
            if closes[k]>hi: hi=closes[k]; jh=k
        if closes[i]<=lo and taker_delta[i]>taker_delta[ji]+thr*abs(taker_delta[ji]):
            out[i]=1
        elif closes[i]>=hi and taker_delta[i]<taker_delta[jh]-thr*abs(taker_delta[jh]):
            out[i]=-1
    return out