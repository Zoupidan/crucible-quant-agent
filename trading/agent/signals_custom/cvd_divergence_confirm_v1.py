def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
 n=int(p['lookback']);thr=float(p['cvd_thr']);L=len(closes);out=[0]*L
 for i in range(n,L):
  pr_h=max(closes[i-n:i]);pr_l=min(closes[i-n:i])
  if closes[i]>pr_h and cvd_norm[i]<-thr:out[i]=-1
  elif closes[i]<pr_l and cvd_norm[i]>thr:out[i]=1
  elif taker_delta[i]>0 and cvd_norm[i]>thr and closes[i]>closes[i-1]:out[i]=1
  elif taker_delta[i]<0 and cvd_norm[i]<-thr and closes[i]<closes[i-1]:out[i]=-1
 return out