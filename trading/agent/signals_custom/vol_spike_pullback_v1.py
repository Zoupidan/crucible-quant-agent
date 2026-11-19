def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
 lb=int(p['lb'])
 ratio=float(p['ratio'])
 out=[0]*len(closes)
 for i in range(lb,len(closes)):
  vavg=sum(volumes[i-j] for j in range(1,lb+1))/lb
  if volumes[i]>vavg*ratio:
   if taker_delta[i]>0 and cvd_norm[i]>0:
    if lows[i]<closes[i-1]:out[i]=1
   elif taker_delta[i]<0 and cvd_norm[i]<0:
    if highs[i]>closes[i-1]:out[i]=-1
 return out