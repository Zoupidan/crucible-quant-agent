def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
 lb=int(p['ice_len']);nd=int(p['ndiv']);vt=float(p['vol_spike']);o=[0]*len(closes)
 for i in range(lb,len(closes)):
  cr=highs[i]-lows[i]
  if cr<=0:continue
  for j in range(i-lb+1,i):
   fr=highs[j]-lows[j]
   if fr<=0:continue
   if abs(closes[j]-closes[i])/max(cr,fr)>0.3:continue
   ndf=sum(1 for k in range(max(0,j-10),j+1) if abs(closes[k]-closes[j])<cr*0.1)
   if ndf>=nd:
    v_avg=sum(volumes[max(0,i-20):i])/min(20,i) if i>0 else 1
    ra=volumes[i]/v_avg if v_avg>0 else 0
    td=taker_delta[i]/volumes[i] if volumes[i]>0 else 0
    if ra>vt and td>0:o[i]=1;break
    elif ra>vt and td<0:o[i]=-1;break
 return o