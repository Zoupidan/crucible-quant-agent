def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['threshold']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        ds=sum(taker_delta[i-lb:i]);vs=sum(volumes[i-lb:i])
        if vs==0:continue
        r=ds/vs
        if r>thr and closes[i]>closes[i-1]:out[i]=1
        elif r<-thr and closes[i]<closes[i-1]:out[i]=-1
    return out