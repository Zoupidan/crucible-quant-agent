def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    out=[0]*len(closes)
    for i in range(1,len(closes)):
        if p.get('basis',0)>0 and p.get('fund',0)>0.01 and cvd_norm[i]>0.03 and closes[i]>closes[i-1]:out[i]=1
        elif p.get('basis',0)<0 and p.get('fund',0)<-0.01 and cvd_norm[i]<-0.03 and closes[i]<closes[i-1]:out[i]=-1
    return out