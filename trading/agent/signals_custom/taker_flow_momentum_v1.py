def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['taker_lb']);thr=float(p['taker_thr']);n=len(closes);out=[0]*n
    for i in range(lb+2,n):
        ra=sum(taker_delta[i-lb:i])/lb;rb=sum(taker_delta[i-lb-2:i-2])/lb
        brk=1 if lb==0 else lb-1
        ch=(sum(cvd_norm[i-lb:i])-sum(cvd_norm[i-lb-2:i-2]))/brk if brk>0 else 0
        if ra>thr and ch>thr*0.3 and closes[i]>max(highs[i-lb:i]):out[i]=1
        elif ra<-thr and ch<-thr*0.3 and closes[i]<min(lows[i-lb:i]):out[i]=-1
    return out