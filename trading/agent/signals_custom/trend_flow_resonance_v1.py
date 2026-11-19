def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['window']);k=int(p['conf']);thr=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(n,len(closes)):
        up=closes[i]>closes[i-n]
        flow=sum(cvd_norm[max(0,i-k):i+1])
        if up and flow>thr:out[i]=1
        elif (not up) and flow<-thr:out[i]=-1
    return out