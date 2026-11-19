def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lb']);thr=float(p['thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        td=taker_delta[i]
        if td>0 and abs(td)>thr and cvd_norm[i]>0.05 and closes[i]<max(closes[i-lb:i]):
            out[i]=-1
        elif td<0 and abs(td)>thr and cvd_norm[i]<-0.05 and closes[i]>min(closes[i-lb:i]):
            out[i]=1
    return out