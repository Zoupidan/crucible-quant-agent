def signal(closes,highs,lows,volumes,taker_delta,cv,p):
  lb=int(p['lb']);cm=float(p['cm']);sr=float(p['sr']);vt=float(p['vt']);tr=[0]*len(closes)
  for i in range(lb,len(closes)):
    h=max(highs[i-lb:i]);l=min(lows[i-lb:i])
    bw=(h-l)/((h+l)/2+1e-9)
    ema_v=sum(volumes[max(0,i-lb):i])/(min(i,lb)+1e-9)
    qs=[((highs[j]-lows[j])/((highs[j]+lows[j])/2+1e-9)) for j in range(max(0,i-lb),i)]
    qs_s=sorted(qs);rk=sum(1 for q in qs_s if q<=bw)/(len(qs_s)+1e-9)
    if rk>cm:continue
    vr=volumes[i]/(ema_v+1e-9)
    td=taker_delta[i];cvd=cv[i]
    if vr>vt and td>0 and cvd>sr and closes[i]>max(highs[i-lb:i]):tr[i]=1
    elif vr>vt and td<0 and cvd<-sr and closes[i]<min(lows[i-lb:i]):tr[i]=-1
  return tr