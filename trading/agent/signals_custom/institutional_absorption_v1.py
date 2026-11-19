def signal(closes,highs,lows,volumes,p):
 lb=int(p['lookback']);vt=float(p['vol_spike']);pr=float(p['price_range']);out=[0]*len(closes)
 for i in range(lb,len(closes)):
  if i<2:continue
  vma=sum(volumes[i-j] for j in range(lb))/lb
  rng=highs[i]-lows[i]
  body=abs(closes[i]-closes[i-1])
  if vma>0 and volumes[i]>vma*vt and rng>0 and body/rng<pr:
   prev_lo=max(closes[i-lb:i]);prev_hi=min(closes[i-lb:i])
   if closes[i]>prev_hi:out[i]=1
   elif closes[i]<prev_lo:out[i]=-1
 return out