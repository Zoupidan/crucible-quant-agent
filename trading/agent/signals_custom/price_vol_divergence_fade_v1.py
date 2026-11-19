def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
 lb=int(p['div_len']);th=float(p['div_thresh']);o=[0]*len(closes)
 for i in range(lb,len(closes)):
  ph=max(highs[i-lb:i]);pl=min(lows[i-lb:i])
  vh=sum(volumes[i-lb:i])/lb;vr=volumes[i]/vh if vh>0 else 0
  td_net=sum(taker_delta[i-lb:i+1]);cvd_now=cvd_norm[i]
  if closes[i]>=ph*0.998 and vr<1.0 and (td_net<0 or cvd_now<0):o[i]=-1
  elif closes[i]<=pl*1.002 and vr<1.0 and (td_net>0 or cvd_now>0):o[i]=1
 return o