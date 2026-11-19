def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
 lb=int(p['lookback']);thr=float(p['thr'])
 out=[0]*len(closes)
 for i in range(lb,len(closes)):
  ph=max(highs[i-lb:i+1]);pl=min(lows[i-lb:i+1])
  cv=cvd_norm[i] if i<len(cvd_norm) else 0
  cvp=cvd_norm[i-lb] if (i-lb>=0 and i-lb<len(cvd_norm)) else 0
  if highs[i]>=ph*0.999 and cv<cvp-thr:out[i]=-1
  elif lows[i]<=pl*1.001 and cv>cvp+thr:out[i]=1
 return out