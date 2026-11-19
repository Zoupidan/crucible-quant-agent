def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);vmr=float(p['vol_mult']);cvd_lb=int(p['cvd_lb']);cvdthr=float(p['cvd_thresh'])
    out=[0]*len(closes)
    for i in range(lb+5,len(closes)):
        prev_high=max(highs[i-j] for j in range(1,lb+1));prev_low=min(lows[i-j] for j in range(1,lb+1))
        avg_vol=sum(volumes[i-j] for j in range(lb))/max(1,lb)
        swept_high=highs[i]>prev_high and closes[i]<prev_high
        swept_low=lows[i]<prev_low and closes[i]>prev_low
        cvd_now=sum(cvd_norm[i-j] for j in range(min(cvd_lb,i+1)))/max(1,min(cvd_lb,i+1))
        cvd_prev=sum(cvd_norm[i-1-j] for j in range(min(cvd_lb,i)))/max(1,min(cvd_lb,i))
        td_now=sum(taker_delta[i-j] for j in range(min(6,i+1)))/max(1,min(6,i+1))
        if swept_high and volumes[i]>avg_vol*vmr and cvd_now<cvd_prev-cvdthr:out[i]=1
        elif swept_low and volumes[i]>avg_vol*vmr and cvd_now>cvd_prev+cvdthr:out[i]=-1
    return out