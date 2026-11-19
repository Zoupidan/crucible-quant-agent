def signal(closes,highs,lows,volumes,p):
 lb=int(p['lookback']);wr=float(p['wick_ratio']);L=len(closes);out=[0]*L
 for i in range(lb,L):
  body=highs[i]-lows[i]
  if body<=0:continue
  dn=min(closes[i],closes[i-1])-lows[i];up=highs[i]-max(closes[i],closes[i-1])
  if dn>body*wr and closes[i]>closes[i-lb]:out[i]=1
  elif up>body*wr and closes[i]<closes[i-lb]:out[i]=-1
 return out