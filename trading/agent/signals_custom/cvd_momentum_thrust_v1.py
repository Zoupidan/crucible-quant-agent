def signal(closes,highs,lows,volumes,p):
 lb=int(p['lookback']);thr=float(p['cvd_thr']);ws=int(p['warmup']);out=[0]*len(closes)
 for i in range(lb+ws,len(closes)):
  vt=sum(volumes[i-j]-volumes[i-j-1] for j in range(lb))/max(sum(volumes[i-j-1] for j in range(lb)),1)
  pv=(closes[i]-closes[i-lb])/max(closes[i-lb],1e-12)
  atr=sum(highs[j]-lows[j] for j in range(i-ws,i))/ws
  sp=max(highs[i-lb:i])-min(lows[i-lb:i])
  if sp>0 and atr/sp<0.5:continue
  if abs(pv)>0.001 and abs(vt)>thr and pv>0 and closes[i]>closes[i-1]:out[i]=1
  elif abs(pv)>0.001 and abs(vt)>thr and pv<0 and closes[i]<closes[i-1]:out[i]=-1
 return out