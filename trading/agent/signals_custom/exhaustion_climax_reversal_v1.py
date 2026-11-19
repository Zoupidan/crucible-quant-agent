def signal(closes,highs,lows,volumes,p):
 lb=int(p['lookback']);thr=float(p['climax_mult']);L=len(closes);out=[0]*L
 for i in range(lb,L):
  rngs=[highs[j]-lows[j] for j in range(i-lb,i)]
  avg=sum(rngs)/lb if lb>0 else 0
  cur=highs[i]-lows[i]
  if avg<=0 or cur<=avg*thr:continue
  body=abs(closes[i]-((highs[i]+lows[i])/2))
  wick=cur-body
  if wick>body*1.5 and closes[i]<closes[i-1]:out[i]=-1
  elif wick>body*1.5 and closes[i]>closes[i-1]:out[i]=1
 return out