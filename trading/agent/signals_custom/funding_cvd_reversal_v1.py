def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=len(closes);lb=int(p['lookback']);fr_th=float(p['fr_threshold']);cvd_th=float(p['cvd_threshold']);out=[0]*n
    for i in range(lb+50,n):
        fr_slice=taker_delta[i-lb:i]
        avg_fr=sum(fr_slice)/lb
        pos_fr=sum(1 for x in fr_slice if x>0)/lb
        cvd_val=cvd_norm[i]
        hist_close=closes[i-lb:i]
        p50=sorted(hist_close)[lb//2]
        if avg_fr>fr_th and pos_fr>0.7 and cvd_val<cvd_th and closes[i]<p50:out[i]=-1
        elif avg_fr<-fr_th and pos_fr<0.3 and cvd_val>-cvd_th and closes[i]>p50:out[i]=1
    return out