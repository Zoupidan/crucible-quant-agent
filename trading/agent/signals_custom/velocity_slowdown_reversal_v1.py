def signal(closes,highs,lows,volumes,p):
    lb=int(p['vel_lookback']);al=int(p['accel_lookback']);st=float(p['slowdown_thresh']);cd=int(p['cooldown']);out=[0]*len(closes);last=-cd-1
    for i in range(lb+al,len(closes)):
        vs=sum(closes[i-j]-closes[i-j-1] for j in range(lb))/lb
        ps=sum(closes[i-j-1]-closes[i-j-2] for j in range(al))/al
        acc=vs-ps
        if i-last<=cd:continue
        if vs>0 and acc<-st*abs(vs):out[i]=1;last=i
        elif vs<0 and acc>st*abs(vs):out[i]=-1;last=i
    return out