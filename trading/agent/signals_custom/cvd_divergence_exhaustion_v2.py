def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        high_window=max(closes[i-lb:i+1])
        price_new_high=closes[i]>=high_window*0.998
        cvd_now=cvd_norm[i]
        cvd_prev_avg=sum(cvd_norm[max(0,i-lb):i+1])/min(lb+1,i+1)
        cvd_falling=cvd_now<cvd_prev_avg*0.85
        if price_new_high and cvd_falling and cvd_now<0:out[i]=-1
        low_window=min(closes[i-lb:i+1])
        price_new_low=closes[i]<=low_window*1.002
        if price_new_low and cvd_now>cvd_prev_avg*1.15 and cvd_now>0:out[i]=1
    return out