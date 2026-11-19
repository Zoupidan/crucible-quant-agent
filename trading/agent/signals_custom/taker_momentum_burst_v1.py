def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    n=int(p['win']); thr=float(p['cvd_thr']); out=[0]*len(closes)
    for i in range(n,len(closes)):
        td=sum(taker_delta[i-n:i]); mom=closes[i]-closes[i-n]
        if td>0 and mom>0 and cvd_norm[i]>thr: out[i]=1
        elif td<0 and mom<0 and cvd_norm[i]<-thr: out[i]=-1
    return out