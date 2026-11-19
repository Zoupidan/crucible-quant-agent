def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
 lb=int(p['lookback']);zt=float(p['z_thr']);wr=float(p['wick_ratio'])
 out=[0]*len(closes);cum=[0]*len(closes)
 for i in range(len(closes)):cum[i]=taker_delta[i]+(cum[i-1] if i>0 else 0)
 for i in range(lb,len(closes)):
  seg=taker_delta[i-lb:i+1];m=sum(seg)/lb
  var=sum((x-m)*(x-m) for x in seg)/lb;sd=var**0.5
  if sd<=0:continue
  z=(cum[i]-cum[i-lb])/(sd*(lb**0.5))
  body=highs[i]-lows[i]
  if body<=0:continue
  dn=min(closes[i],closes[i-1])-lows[i];up=highs[i]-max(closes[i],closes[i-1])
  if z<-zt and dn>body*wr:out[i]=1
  elif z>zt and up>body*wr:out[i]=-1
 return out