def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lb']);thr=float(p['thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        win=taker_delta[i-lb:i+1]
        avg=sum(win)/lb;
        if avg>0 and taker_delta[i]<-avg*thr:
            j=i-1;cnt=0
            while j>=0 and cvd_norm[j]>cvd_norm[i]:cnt+=1;j-=1
            out[i]=1 if cnt>=2 else 0
        elif avg<0 and taker_delta[i]>-avg*thr:
            j=i-1;cnt=0
            while j>=0 and cvd_norm[j]<cvd_norm[i]:cnt+=1;j-=1
            out[i]=-1 if cnt>=2 else 0
    return out