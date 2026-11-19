def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['crowd_thr']);div_lb=int(p['div_lookback'])
    out=[0]*len(closes)
    for i in range(max(lb,div_lb),len(closes)):
        p_mom=(closes[i]-closes[i-lb])/closes[i-lb]*100 if closes[i-lb]>0 else 0
        cvd_mom=cvd_norm[i]-cvd_norm[i-lb]
        if p_mom>thr and cvd_mom>thr/100:
            out[i]=-1
        elif p_mom<-thr and cvd_mom<-thr/100:
            out[i]=1
    return out