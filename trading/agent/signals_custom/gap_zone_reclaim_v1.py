def signal(closes,highs,lows,volumes,p):
  gl=float(p['gl']);cch=int(p['cch']);tr=[0]*len(closes);gz_l=[0.0]*len(closes);gz_h=[0.0]*len(closes);cd=[0]*len(closes)
  for i in range(1,len(closes)):
    gap_up=closes[i-1]<lows[i] and (lows[i]-closes[i-1])/(closes[i-1]+1e-9)>gl
    gap_dn=closes[i-1]>highs[i] and (closes[i-1]-highs[i])/(highs[i]+1e-9)>gl
    if gap_up:gz_l[i]=closes[i-1];gz_h[i]=lows[i];cd[i]=cch
    elif gap_dn:gz_h[i]=closes[i-1];gz_l[i]=highs[i];cd[i]=cch
    if i>0:gz_l[i]=gz_l[i-1] if cd[i-1]>0 else gz_l[i];gz_h[i]=gz_h[i-1] if cd[i-1]>0 else gz_h[i];cd[i]=cd[i-1]-1 if cd[i-1]>0 else cd[i]
    if cd[i]>0 and gz_h[i]>gz_l[i]:
      zm=(gz_l[i]+gz_h[i])/2
      if closes[i]>=gz_l[i] and closes[i]<=zm and closes[i]>closes[i-1]:tr[i]=1
      elif closes[i]<=gz_h[i] and closes[i]>=zm and closes[i]<closes[i-1]:tr[i]=-1
  return tr