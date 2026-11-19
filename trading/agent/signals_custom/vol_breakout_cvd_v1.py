def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lb']);thr=float(p['cvd_thr'])
    out=[0]*len(closes)
    for i in range(lb,len(closes)):
        cr=highs[i]-lows[i]
        ar=sum(highs[j]-lows[j] for j in range(i-lb,i))/lb
        if cr>ar*1.5:
            m=sum(closes[j] for j in range(i-lb,i))/lb
            v=sum((closes[j]-m)**2 for j in range(i-lb,i))/lb
            s=v**0.5
            if closes[i]>m+2*s and cvd_norm[i]>thr:out[i]=1
            elif closes[i]<m-2*s and cvd_norm[i]<-thr:out[i]=-1
    return out