def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
 lb=int(p['abs_len']);th=float(p['cvd_thresh']);ft=int(p['flat_bars']);o=[0]*len(closes)
 for i in range(lb+ft,len(closes)):
  cp=closes[i-lb:i+1];mid=sum(cp)/len(cp);rng=max(cp)-min(cp);bl=mid*0.003 if mid>0 else 1
  if rng<bl:
   d_mom=closes[i]-closes[i-ft];d_cvd=cvd_norm[i]-cvd_norm[i-ft]
   if abs(d_cvd)>=th and abs(d_mom)<bl:
    rt=taker_delta[i]/volumes[i] if volumes[i]>0 else 0
    if d_cvd>0 and rt<0:o[i]=1
    elif d_cvd<0 and rt>0:o[i]=-1
 return o