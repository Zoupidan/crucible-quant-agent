def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);vm=float(p['vol_mult']);imb_thr=float(p['imbalance_thr'])
    out=[0]*len(closes)
    for i in range(lb,len(closes)):
        av=sum(volumes[max(0,i-lb):i])/lb
        if av<=0:continue
        if volumes[i]<av*vm:continue
        net_buy=sum(taker_delta[max(0,i-lb):i+1])
        imb=net_buy/(av*lb) if av*lb>0 else 0
        if closes[i]>max(highs[i-lb:i]) and imb>imb_thr:
            out[i]=1
        elif closes[i]<min(lows[i-lb:i]) and imb<-imb_thr:
            out[i]=-1
    return out