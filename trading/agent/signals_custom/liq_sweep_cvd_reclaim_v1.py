def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    w=int(p['window']);thr=float(p['cvd_thr']);out=[0]*len(closes)
    if thr < 0.01 or thr > 0.06:
        raise ValueError(f"cvd_thr {thr} out of valid range [0.01, 0.06]")
    for i in range(w,len(closes)):
        lowm=min(lows[i-w:i]);highm=max(highs[i-w:i])
        if lows[i]<lowm and closes[i]>lowm and cvd_norm[i]>thr and cvd_norm[i-1]<=thr:out[i]=1
        elif highs[i]>highm and closes[i]<highm and cvd_norm[i]<-thr and cvd_norm[i-1]>=-thr:out[i]=-1
    return out