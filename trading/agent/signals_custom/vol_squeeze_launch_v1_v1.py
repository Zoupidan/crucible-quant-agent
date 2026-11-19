def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);mdev=float(p['squeeze']);cthr=float(p['cvd_thr'])
    out=[0]*len(closes)
    for i in range(2*lb,len(closes)):
        sq=closes[i-lb:i];base=closes[i-2*lb:i-lb]
        rng=max(sq)-min(sq);brng=max(base)-min(base)
        if brng<=0:continue
        if rng<brng*mdev:
            if closes[i]>max(sq) and cvd_norm[i]>cthr:out[i]=1
            elif closes[i]<min(sq) and cvd_norm[i]<-cthr:out[i]=-1
    return out