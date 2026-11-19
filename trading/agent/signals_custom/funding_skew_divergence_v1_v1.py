def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lb']);ds=float(p['div']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        px=closes[i]-closes[i-lb];cv=cvd_norm[i]-cvd_norm[i-lb]
        if px>0 and cv<-ds:out[i]=-1
        elif px<0 and cv>ds:out[i]=1
    return out