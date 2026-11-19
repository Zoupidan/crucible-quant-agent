def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);td_thr=float(p['taker_delta_thr']);cv_thr=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        td=sum(taker_delta[i-lb+1:i+1])
        cvd=cvd_norm[i]
        if abs(td)<td_thr and abs(cvd)>cv_thr:
            if cvd>cv_thr and closes[i]>closes[i-lb]:out[i]=-1
            elif cvd<cv_thr and closes[i]<closes[i-lb]:out[i]=1
    return out