def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    W=int(p['window']);sq=float(p['squeeze']);kx=float(p['k']);thr=float(p['cvd_thr']);out=[0]*len(closes)
    s=0.0;ss=0.0
    for i in range(len(closes)):
        s+=closes[i];ss+=closes[i]*closes[i]
        if i>=W:
            s-=closes[i-W];ss-=closes[i-W]*closes[i-W]
            m=s/W;var=max(ss/W-m*m,1e-12);sd=var**0.5
            if sd/m<sq and i>0:
                if closes[i]>closes[i-1]*(1+kx*sd/m) and cvd_norm[i]>thr:out[i]=1
                elif closes[i]<closes[i-1]*(1-kx*sd/m) and cvd_norm[i]<-thr:out[i]=-1
    return out