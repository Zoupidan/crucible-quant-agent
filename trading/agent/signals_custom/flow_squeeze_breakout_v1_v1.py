def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
 lb=int(p['lookback']);cr=float(p['compress_ratio']);tdt=float(p['td_thr'])
 out=[0]*len(closes)
 for i in range(lb,len(closes)):
  maxh=max(highs[i-lb:i+1]);minl=min(lows[i-lb:i+1]);rng=maxh-minl
  if rng<=0:continue
  w3=max(1,lb//3);rmax=max(highs[i-w3:i+1]);rmin=min(lows[i-w3:i+1])
  if (rmax-rmin)>rng*cr:continue
  td=taker_delta[i]
  if td>tdt and closes[i]>maxh*0.999:out[i]=1
  elif td<-tdt and closes[i]<minl*1.001:out[i]=-1
 return out