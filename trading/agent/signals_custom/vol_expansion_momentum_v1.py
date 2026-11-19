def signal(closes,highs,lows,volumes,p):
    lb=int(p['accel_lb']);th=float(p['accel_th']);out=[0]*len(closes)
    atr=[0]*len(closes)
    for i in range(1,len(closes)):
        tr=max(highs[i]-lows[i],abs(highs[i]-closes[i-1]),abs(lows[i]-closes[i-1]))
        atr[i]=0.9*atr[i-1]+0.1*tr
    for i in range(lb+5,len(closes)):
        if atr[i]<=0:continue
        roc=(closes[i]-closes[i-lb])/closes[i-lb]
        aroc=(atr[i]-atr[i-lb])/atr[i-lb]
        vr=volumes[i]/(sum(volumes[i-lb:i])/lb) if sum(volumes[i-lb:i])>0 else 1
        if roc>th and aroc>th and vr>1.3:out[i]=1
        elif roc<-th and aroc>th and vr>1.3:out[i]=-1
    return out