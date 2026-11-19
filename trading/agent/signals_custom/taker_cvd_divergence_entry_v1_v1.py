def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lb']);thr=float(p['thr'])
    out=[0]*len(closes)
    for i in range(lb,len(closes)):
        tsum=sum(taker_delta[i-lb:i+1])
        csum=sum(cvd_norm[i-lb:i+1])
        if abs(csum)<1e-9:continue
        ratio=tsum/csum
        if ratio>thr and closes[i]>max(closes[i-lb:i]):out[i]=1
        elif ratio<-thr and closes[i]<min(closes[i-lb:i]):out[i]=-1
    return out