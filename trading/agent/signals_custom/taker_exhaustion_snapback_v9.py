def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        win=list(taker_delta[i-lb+1:i+1])
        if len(win)<lb:continue
        pos=[t for t in win if t>0];neg=[t for t in win if t<0]
        if len(pos)==0 or len(neg)==0:continue
        mean_pos=sum(pos)/len(pos);mean_neg=sum(neg)/len(neg)
        if mean_pos>0 and mean_neg<0:
            ratio=abs(mean_pos/mean_neg) if mean_neg!=0 else 0
            if taker_delta[i]>0 and ratio>float(p['exhaust_ratio']) and taker_delta[i-1]<0:
                out[i]=1
            elif taker_delta[i]<0 and ratio>float(p['exhaust_ratio']) and taker_delta[i-1]>0:
                out[i]=-1
    return out