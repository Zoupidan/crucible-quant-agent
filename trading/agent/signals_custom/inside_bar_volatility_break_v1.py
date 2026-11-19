def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);vthr=float(p['vol_ratio']);out=[0]*len(closes)
    for i in range(lb+2,len(closes)):
        prev_h=max(highs[i-lb:i-1]);prev_l=min(lows[i-lb:i-1])
        ib_h=min(highs[i-2],highs[i-1]);ib_l=max(lows[i-2],lows[i-1])
        if ib_h<=ib_l:continue
        avg_v=sum(volumes[i-lb:i])/lb
        if avg_v<=0:continue
        if closes[i]>ib_h and closes[i]>prev_h and volumes[i]>avg_v*vthr:out[i]=1
        elif closes[i]<ib_l and closes[i]<prev_l and volumes[i]>avg_v*vthr:out[i]=-1
    return out