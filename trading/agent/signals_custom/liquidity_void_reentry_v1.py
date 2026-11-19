def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=p['lb'];d=p['d'];thr=p['thr'];out=[0]*len(closes)
    for i in range(lb,len(closes)):
        ret=highs[i]/lows[i]-1
        body=abs(closes[i]-closes[i-1])/(highs[i]-lows[i]+1e-9)
        vol_drop=volumes[i]<(sum(volumes[i-lb:i])/lb*(1-p['vdf']))
        if ret>d and body<0.1 and vol_drop:
            if cvd_norm[i]>thr:out[i]=1
        elif ret>d and body<0.1 and vol_drop:
            if cvd_norm[i]<-thr:out[i]=-1
    return out