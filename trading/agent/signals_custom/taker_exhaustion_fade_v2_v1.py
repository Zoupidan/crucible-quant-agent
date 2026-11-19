def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    W=int(p['window']);mv=float(p['move']);thr=float(p['cvd_thr']);out=[0]*len(closes)
    s=0.0
    for i in range(len(closes)):
        s+=taker_delta[i]
        if i>=W:
            s-=taker_delta[i-W]
            if closes[i]>closes[i-W]*(1+mv) and s<0 and cvd_norm[i]<-thr:out[i]=-1
            elif closes[i]<closes[i-W]*(1-mv) and s>0 and cvd_norm[i]>thr:out[i]=1
    return out