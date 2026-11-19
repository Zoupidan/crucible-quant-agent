def signal(closes,highs,lows,volumes,p):
 lb=int(p['lookback']);thr=float(p['dev_thresh']);L=len(closes);out=[0]*L
 vsum=0.0;csum=0.0
 for i in range(L):
  tp=(highs[i]+lows[i]+closes[i])/3.0;vsum+=volumes[i];csum+=tp*volumes[i]
  if i<lb:continue
  vwap=csum/vsum if vsum>0 else closes[i]
  dev=(closes[i]-vwap)/vwap if vwap>0 else 0
  if dev>thr and closes[i]<closes[i-1]:out[i]=-1
  elif dev<-thr and closes[i]>closes[i-1]:out[i]=1
  vsum-=volumes[i-lb];csum-=(highs[i-lb]+lows[i-lb]+closes[i-lb])/3.0*volumes[i-lb]
 return out