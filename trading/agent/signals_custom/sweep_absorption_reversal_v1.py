def signal(closes,highs,lows,volumes,p):
 lb=int(p['lookback']);wr=float(p['wick_ratio']);atr_n=int(p['atr_window']);out=[0]*len(closes)
 for i in range(lb+atr_n,len(closes)):
  rng=max(highs[i]-lows[i],1e-12)
  body=max(abs(closes[i]-closes[i-1]),1e-12)
  ll=min(lows[i-lb:i]);hh=max(highs[i-lb:i])
  atr=sum(highs[j]-lows[j] for j in range(i-atr_n,i))/atr_n
  if closes[i]>closes[i-1]:
   lw=(max(closes[i],closes[i-1])-lows[i])/rng
   if lw>wr and rng>atr*0.8 and lows[i]<=ll*1.001 and closes[i]>closes[i-1]:out[i]=1
  elif closes[i]<closes[i-1]:
   uw=(highs[i]-min(closes[i],closes[i-1]))/rng
   if uw>wr and rng>atr*0.8 and highs[i]>=hh*0.999 and closes[i]<closes[i-1]:out[i]=-1
 return out