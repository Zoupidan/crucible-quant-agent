def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);k=int(p['conf']);mv=float(p['move']);dr=float(p['delta_ratio'])
    out=[0]*len(closes)
    for i in range(lb,len(closes)):
        ret=(closes[i]-closes[i-lb])/max(closes[i-lb],1e-9)
        td=sum(taker_delta[i-k:i]);vv=sum(volumes[i-k:i])
        if vv<=0:continue
        if ret<-mv and td/vv>dr:out[i]=1
        elif ret>mv and td/vv<-dr:out[i]=-1
    return out