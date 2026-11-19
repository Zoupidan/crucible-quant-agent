def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    L=int(p['ma']);cth=float(p['cvd_thr'])
    out=[0]*len(closes)
    for i in range(L,len(closes)):
        ma=sum(closes[i-L:i])/L
        if closes[i]>ma:
            if lows[i]<ma and closes[i]>ma and cvd_norm[i]>cth and taker_delta[i]>0:out[i]=1
        elif closes[i]<ma:
            if highs[i]>ma and closes[i]<ma and cvd_norm[i]<-cth and taker_delta[i]<0:out[i]=-1
    return out