def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lb']);vlb=int(p['vol_lb'])
    out=[0]*len(closes)
    for i in range(max(lb,vlb),len(closes)):
        ef=sum(closes[i-lb+1:i+1])/lb
        es=sum(closes[i-vlb+1:i+1])/vlb
        av=sum(volumes[j] for j in range(i-vlb,i))/vlb
        ar=sum(highs[j]-lows[j] for j in range(i-lb,i))/lb
        vs=volumes[i]>av*1.5;pa=highs[i]-lows[i]<ar*0.5
        if ef>es and vs and pa and cvd_norm[i]>0:out[i]=1
        elif ef<es and vs and pa and cvd_norm[i]<0:out[i]=-1
    return out