def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['taker_lb']);th=float(p['taker_thr']);out=[0]*len(closes)
    for i in range(1,len(closes)):
        if i<lb:continue
        d=sum(taker_delta[i-lb:i+1])/lb
        if abs(d)>th and cvd_norm[i]*d>0:
            out[i]=1 if d>0 else -1
    return out