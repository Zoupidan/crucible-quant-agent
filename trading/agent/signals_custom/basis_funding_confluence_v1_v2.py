def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lb']);bz=float(p['bz']);fr=float(p['fr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        bp=closes[i]-sum(closes[i-lb:i])/lb
        net=sum(taker_delta[i-lb:i+1])/lb
        sig=0
        if bp>bz and net>0:sig=1
        elif bp<-bz and net<0:sig=-1
        out[i]=sig
    return out