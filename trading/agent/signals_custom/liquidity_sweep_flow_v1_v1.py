def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
  lb=int(p['lookback']);dt=float(p['delta_threshold']);br=float(p['body_ratio']);n=len(closes);out=[0]*n
  for i in range(lb+1,n):
    rng=highs[i]-lows[i]
    if rng<=0:continue
    sl=min(lows[i-lb:i]);body=max(closes[i]-lows[i],highs[i]-closes[i])/rng
    if closes[i]>sl and body<=br and abs(closes[i]-closes[i-1])<rng*0.15:
      if sum(taker_delta[i-lb+1:i+1])>dt*lb and cvd_norm[i]>0.01:out[i]=1
    sh=max(highs[i-lb:i]);body2=max(closes[i]-lows[i],highs[i]-closes[i])/rng
    if closes[i]<sh and body2<=br and abs(closes[i]-closes[i-1])<rng*0.15:
      if sum(taker_delta[i-lb+1:i+1])<-dt*lb and cvd_norm[i]<-0.01:out[i]=-1
  return out