def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['n']);k=int(p['k']);thr=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(n*2,len(closes)):
        rs=[abs(closes[j]-closes[j-1]) for j in range(i-n+1,i+1) if j>0]
        vol=sum(rs)/len(rs)
        pv=[abs(closes[j]-closes[j-1]) for j in range(i-2*n+1,i-n+1) if j>0]
        prev=sum(pv)/len(pv) if pv else vol
        hi=max(highs[i-k:i]);lo=min(lows[i-k:i])
        if vol<prev*0.6 and closes[i]>hi and cvd_norm[i]>thr and taker_delta[i]>0:out[i]=1
        elif vol<prev*0.6 and closes[i]<lo and cvd_norm[i]<-thr and taker_delta[i]<0:out[i]=-1
    return out