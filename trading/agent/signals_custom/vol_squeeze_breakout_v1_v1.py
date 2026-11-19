def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);thr=float(p['squeeze_thr']);vma=int(p['vol_ma']);n=len(closes);out=[0]*n
    for i in range(lb+vma,n):
        s=closes[i-lb:i+1];m=sum(s)/len(s);sd=(sum((x-m)**2 for x in s)/len(s))**0.5
        bw=sd*2/m if m>0 else 0
        if bw>thr:continue
        vm=sum(volumes[i-vma:i+1])/vma
        if closes[i]>m+sd and volumes[i]>vm*1.5:out[i]=1
        elif closes[i]<m-sd and volumes[i]>vm*1.5:out[i]=-1
    return out