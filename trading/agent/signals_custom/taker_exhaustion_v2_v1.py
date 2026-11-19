def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lb']);thr=float(p['thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        td=abs(taker_delta[i])
        avg=sum(abs(taker_delta[i-j]) for j in range(1,lb+1))/lb
        if td>avg*thr and cvd_norm[i]>0.0:
            if closes[i]<closes[i-1]:out[i]=-1
            else:out[i]=1
        elif td>avg*thr and cvd_norm[i]<0.0:
            if closes[i]<closes[i-1]:out[i]=1
            else:out[i]=-1
    return out