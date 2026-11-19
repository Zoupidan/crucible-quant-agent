def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['cvd_thr']);ft=float(p['fund_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        cvd_ma=sum(cvd_norm[i-lb:i])/lb
        if cvd_norm[i]>cvd_ma*thr and taker_delta[i]>0:
            out[i]=1 if cvd_norm[i]>0 else 0
        elif cvd_norm[i]<cvd_ma*-thr and taker_delta[i]<0:
            out[i]=-1 if cvd_norm[i]<0 else 0
    return out