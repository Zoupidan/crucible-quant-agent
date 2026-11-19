def signal(closes,highs,lows,volumes,p):
 lb=int(p['lookback']);vm=float(p['vol_mult']);rn=int(p['range_n']);out=[0]*len(closes)
 for i in range(max(lb,rn),len(closes)):
  vma=sum(volumes[i-j] for j in range(lb))/lb
  hh=max(highs[i-rn:i]);ll=min(lows[i-rn:i])
  rng=hh-ll
  if rng<=0 or vma<=0:continue
  if volumes[i]>vma*vm:
   if closes[i]>hh and closes[i]>closes[i-1]:out[i]=1
   elif closes[i]<ll and closes[i]<closes[i-1]:out[i]=-1
 return out