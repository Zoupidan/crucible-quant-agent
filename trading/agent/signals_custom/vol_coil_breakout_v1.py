def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['width']);out=[0]*len(closes)
    for i in range(lb*2,len(closes)):
        w1=closes[i-lb:i];w2=closes[i-lb*2:i-lb]
        m1=sum(w1)/len(w1);m2=sum(w2)/len(w2)
        s1=math.sqrt(sum((x-m1)**2 for x in w1)/len(w1))
        s2=math.sqrt(sum((x-m2)**2 for x in w2)/len(w2))
        if s2<=0:continue
        coil=s1/s2<thr
        if coil and closes[i]>max(highs[i-lb:i-1]) and cvd_norm[i]>0:out[i]=1
        elif coil and closes[i]<min(lows[i-lb:i-1]) and cvd_norm[i]<0:out[i]=-1
    return out