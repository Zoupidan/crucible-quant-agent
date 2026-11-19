def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lb']);thr=float(p['thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        d=sum(taker_delta[i-lb:i+1])/lb
        if closes[i]<closes[i-1] and taker_delta[i]<d*thr: out[i]=1
        elif closes[i]>closes[i-1] and taker_delta[i]>d*thr: out[i]=-1
    return out