def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        price_peak=max(closes[i-lb:i+1]);price_valley=min(closes[i-lb:i+1])
        cvd_peak=max(cvd_norm[i-lb:i+1]);cvd_valley=min(cvd_norm[i-lb:i+1])
        if price_peak==closes[i] and cvd_peak<cvd_valley+thr:
            out[i]=1
        elif price_valley==closes[i] and cvd_valley>cvd_peak-thr:
            out[i]=-1
    return out