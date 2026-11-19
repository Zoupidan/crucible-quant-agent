def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
 lb=int(p['lookback']);cr=float(p['compress_ratio']);ct=float(p['cvd_thr'])
 out=[0]*len(closes)
 for i in range(lb,len(closes)):
  maxh=max(highs[i-lb:i+1]);minl=min(lows[i-lb:i+1]);rng=maxh-minl
  if rng<=0:continue
  w3=max(1,lb//3);rmax=max(highs[i-w3:i+1]);rmin=min(lows[i-w3:i+1])
  if (rmax-rmin)>rng*cr:continue
  cv=cvd_norm[i] if i<len(cvd_norm) else 0
  if closes[i]>maxh*0.999 and cv>ct:out[i]=1
  elif closes[i]<minl*1.001 and cv<-ct:out[i]=-1
 return out