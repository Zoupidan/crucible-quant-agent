def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['cvd_thresh']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        hh=max(highs[i-lb:i+1]);ll=min(lows[i-lb:i+1])
        cvd=cvd_norm[i-lb:i+1]
        if highs[i]>=hh*0.999 and (cvd[-1]-cvd[0])>thr and taker_delta[i]>0:out[i]=1
        elif lows[i]<=ll*1.001 and (cvd[-1]-cvd[0])<-thr and taker_delta[i]<0:out[i]=-1
    return out