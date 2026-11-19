def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
 lb=int(p['norm_len']);tb=int(p['te_bar']);mm=float(p['flip_mult']);o=[0]*len(closes)
 for i in range(max(lb,tb)+1,len(closes)):
  td_recent=taker_delta[i-tb+1:i+1];td_prev=taker_delta[i-lb:i-tb+1]
  md=sum(td_recent)/tb if tb>0 else 0
  pd=sum(td_prev)/(lb-tb) if lb>tb else 0
  a=[abs(d) for d in td_prev];ps=1 if len(a)==0 else (sum([x**2 for x in a])/len(a))**0.5
  if ps>0 and md!=0:
   sd=md/ps if abs(md/ps)<50 else 50 if md>0 else -50
   rm=volumes[i]/(sum(volumes[i-lb:i])/lb) if sum(volumes[i-lb:i])>0 else 0
   if sd>mm and rm>1.5:o[i]=1
   elif sd<-mm and rm>1.5:o[i]=-1
 return o