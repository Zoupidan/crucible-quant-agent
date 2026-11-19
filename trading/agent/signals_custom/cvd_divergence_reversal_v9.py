def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']); ct=float(p['cvd_thr']); out=[0]*len(closes)
    n=len(closes)
    for i in range(lb,n):
        if closes[i]<closes[i-lb] and lows[i]<=min(lows[i-lb:i]) and cvd_norm[i]>cvd_norm[i-lb]+ct: out[i]=1
        elif closes[i]>closes[i-lb] and highs[i]>=max(highs[i-lb:i]) and cvd_norm[i]<cvd_norm[i-lb]-ct: out[i]=-1
    return out