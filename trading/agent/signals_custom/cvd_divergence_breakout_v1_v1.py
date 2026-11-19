def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);div_lb=int(p['div_lb']);thr=float(p['thr']);out=[0]*len(closes)
    for i in range(max(lb,div_lb),len(closes)):
        ph=max(highs[i-lb:i]);pl=min(lows[i-lb:i])
        cvd_now=cvd_norm[i];cvd_prev=sum(cvd_norm[i-div_lb:i])/div_lb
        if closes[i]>ph and cvd_now<cvd_prev-thr:out[i]=-1
        elif closes[i]<pl and cvd_now>cvd_prev+thr:out[i]=1
    return out