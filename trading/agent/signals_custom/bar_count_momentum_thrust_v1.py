def signal(closes,highs,lows,volumes,p):
    m=int(p['min_bars']);vm=float(p['vol_mult']);out=[0]*len(closes);up=dn=0
    for i in range(1,len(closes)):
        if closes[i]>closes[i-1]:up+=1;dn=0
        elif closes[i]<closes[i-1]:dn+=1;up=0
        else:up=dn=0
        a=max(0,i-20);vavg=sum(volumes[a:i+1])/(i+1-a)
        if up>=m and volumes[i]>vavg*vm:out[i]=1
        elif dn>=m and volumes[i]>vavg*vm:out[i]=-1
    return out