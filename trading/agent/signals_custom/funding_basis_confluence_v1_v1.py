def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lb']);fdb=float(p['fdb']);bas=float(p['bas']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        fd_recent=closes[i]/closes[i-lb]-1
        if i>=lb:
            basis_signal = 0
            if closes[i]>highs[i-1] and cvd_norm[i]>0.03: basis_signal=1
            elif closes[i]<lows[i-1] and cvd_norm[i]<-0.03: basis_signal=-1
            if basis_signal!=0 and fd_recent*fdb>0:
                out[i]=basis_signal
    return out