def signal(closes,highs,lows,volumes,p):
  lb=int(p['lb']);vr=float(p['vr']);pr=float(p['pr']);tr=[0]*len(closes)
  for i in range(lb,len(closes)):
    rng=highs[i]-lows[i]
    if rng<=0:continue
    if closes[i]>=closes[i-1]:bd_up=(highs[i]-min(closes[i],closes[i-1]))/rng;bd_dn=(min(closes[i],closes[i-1])-lows[i])/rng
    else:bd_up=(highs[i]-closes[i-1])/rng;bd_dn=(closes[i-1]-min(closes[i],closes[i-1]))/rng
    ev=sum(volumes[j] for j in range(i-lb,i+1))/(lb+1)
    vratio=volumes[i]/(ev+1e-9)
    pratio=pr
    if bd_up>0.6 and vratio>vr and bd_up/(bd_dn+0.01)>pratio and closes[i]>closes[i-1]:tr[i]=-1
    elif bd_dn>0.6 and vratio>vr and bd_dn/(bd_up+0.01)>pratio and closes[i]<closes[i-1]:tr[i]=1
  return tr