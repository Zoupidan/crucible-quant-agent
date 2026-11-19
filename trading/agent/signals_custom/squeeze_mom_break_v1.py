def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);sq=float(p['squeeze_ratio']);vr=float(p['vol_ratio']);out=[0]*len(closes)
    for i in range(2*lb,len(closes)):
        near=max(highs[i-lb:i])-min(lows[i-lb:i])
        far=max(highs[i-2*lb:i-lb])-min(lows[i-2*lb:i-lb])
        vavg=sum(volumes[i-lb:i])/lb
        if far>0 and near<far*sq and volumes[i]>vavg*vr:
            if closes[i]>max(highs[i-lb:i-1]):out[i]=1
            elif closes[i]<min(lows[i-lb:i-1]):out[i]=-1
    return out