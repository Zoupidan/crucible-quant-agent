def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['divergence_thr']);n=len(closes);out=[0]*n
    for i in range(lb+1,n):
        p_now=closes[i];p_prev=closes[i-lb]
        d_now=taker_delta[i];d_prev=taker_delta[i-lb]
        price_chg=p_now-p_prev
        delta_chg=d_now-d_prev
        if abs(delta_chg)<1e-10:continue
        if price_chg>thr and delta_chg<-thr:out[i]=-1
        elif price_chg<-thr and delta_chg>thr:out[i]=1
    return out