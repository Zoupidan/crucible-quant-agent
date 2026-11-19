def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        seg_l=lows[i-lb:i];seg_c=cvd_norm[i-lb:i]
        if lows[i]<min(seg_l) and closes[i]>closes[i-1] and cvd_norm[i]>min(seg_c):out[i]=1
        elif highs[i]>max(highs[i-lb:i]) and closes[i]<closes[i-1] and cvd_norm[i]<max(seg_c):out[i]=-1
    return out