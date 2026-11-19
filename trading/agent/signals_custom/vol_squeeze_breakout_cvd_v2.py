def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    sb=int(p['short']); lb=int(p['long']); frac=float(p['frac']); ct=float(p['cvd_thr']); out=[0]*len(closes)
    for i in range(lb, len(closes)):
        sr=max(highs[i-sb:i])-min(lows[i-sb:i]); lr=max(highs[i-lb:i])-min(lows[i-lb:i])
        if lr>0 and sr < lr*frac:
            sh=max(highs[i-sb:i]); sl=min(lows[i-sb:i])
            if closes[i]>sh and cvd_norm[i]>ct: out[i]=1
            elif closes[i]<sl and cvd_norm[i]<-ct: out[i]=-1
    return out