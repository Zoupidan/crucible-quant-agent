def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
  lb=int(p['lookback']);n=len(closes);out=[0]*n
  for i in range(lb+5,n):
    ph=max(highs[i-lb:i]);pl=min(lows[i-lb:i])
    cdv=max(cvd_norm[i-lb:i]);cvl=min(cvd_norm[i-lb:i])
    if closes[i]>=ph*0.999 and cvd_norm[i]<cdv-0.005 and cvd_norm[i]<0:
      rng=highs[i]-lows[i]
      if rng>0 and (highs[i]-min(closes[i],closes[i-1]))/rng>0.4:out[i]=-1
    if closes[i]<=pl*1.001 and cvd_norm[i]>cvl+0.005 and cvd_norm[i]>0:
      rng=highs[i]-lows[i]
      if rng>0 and (max(closes[i],closes[i-1])-lows[i])/rng>0.4:out[i]=1
  return out