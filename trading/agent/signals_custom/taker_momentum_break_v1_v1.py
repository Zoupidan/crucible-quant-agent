def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
  lb=int(p['lookback']);dt=float(p['delta_threshold']);n=len(closes);out=[0]*n
  ma=[sum(closes[max(0,j-lb):j])/max(1,min(j,lb)) for j in range(n)]
  for i in range(lb+5,n):
    atr=sum(abs(closes[k]-closes[k-1]) for k in range(i-lb,i+1))/lb
    if atr<=0:continue
    chg=closes[i]-closes[i-1];body=highs[i]-lows[i]
    if chg>atr*0.6 and body>atr*0.3 and closes[i]>ma[i]:
      if taker_delta[i]>dt*volumes[i] and cvd_norm[i]>0.005:out[i]=1
    elif chg<-atr*0.6 and body>atr*0.3 and closes[i]<ma[i]:
      if taker_delta[i]<-dt*volumes[i] and cvd_norm[i]<-0.005:out[i]=-1
  return out