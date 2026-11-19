def signal(closes,highs,lows,volumes,p):
  lb=int(p['lb']);sig=int(p['sig']);oc=float(p['oc']);th=float(p['th']);tr=[0]*len(closes)
  for i in range(lb,len(closes)):
    dm=sum(max(0,closes[j]-closes[j-1]) for j in range(max(1,i-lb+1),i+1))
    um=sum(max(0,closes[j-1]-closes[j]) for j in range(max(1,i-lb+1),i+1))
    ds=dm+um+1e-9
    dm_n=dm/ds;um_n=um/ds
    pv=max(highs[i]-min(closes[i],closes[i-1]),min(closes[i],closes[i-1])-lows[i])
    bl=max(highs[i]-lows[i],1e-9);wr=pv/bl
    if dm_n>(1-th) and wr>oc and closes[i]<min(closes[j] for j in range(i-sig,i)):
      tr[i]=-1
    elif um_n>(1-th) and wr>oc and closes[i]>max(closes[j] for j in range(i-sig,i)):
      tr[i]=1
  return tr