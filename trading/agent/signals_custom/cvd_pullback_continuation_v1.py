def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);t=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(n,len(closes)):
        ma=sum(closes[i-n:i])/n
        if closes[i]>ma and cvd_norm[i]>-t and cvd_norm[i]>cvd_norm[i-1] and closes[i]>closes[i-1]:out[i]=1
        elif closes[i]<ma and cvd_norm[i]<t and cvd_norm[i]<cvd_norm[i-1] and closes[i]<closes[i-1]:out[i]=-1
    return out