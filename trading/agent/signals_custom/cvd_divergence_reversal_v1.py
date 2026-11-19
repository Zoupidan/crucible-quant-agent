def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);n=len(closes);out=[0]*n
    for i in range(lb,n):
        price_up=highs[i]>max(highs[i-lb:i])
        price_dn=closes[i]<min(closes[i-lb:i])
        cvd_fall=cvd_norm[i]<min(cvd_norm[max(0,i-lb):i])
        cvd_rise=cvd_norm[i]>max(cvd_norm[max(0,i-lb):i])
        if price_up and cvd_fall and closes[i]<closes[i-1]:out[i]=-1
        elif price_dn and cvd_rise and closes[i]>closes[i-1]:out[i]=1
    return out