def signal(closes,highs,lows,volumes,p):
    n=len(closes);lb=int(p['basis_lb']);thr=float(p['basis_std']);out=[0]*n
    for i in range(lb+1,n):
        spread=[closes[j]/closes[j-1]-1 for j in range(i-lb,i+1)]
        m=sum(spread)/len(spread)
        var=sum((s-m)**2 for s in spread)/len(spread)
        std=var**0.5
        if std<=0:continue
        z=(spread[-1]-m)/std
        avg_vol=sum(volumes[i-lb:i])/lb
        if avg_vol<=0:continue
        vol_spike=volumes[i]>avg_vol*1.3
        if z>thr and vol_spike and closes[i]<closes[i-1]:out[i]=-1
        elif z<-thr and vol_spike and closes[i]>closes[i-1]:out[i]=1
    return out