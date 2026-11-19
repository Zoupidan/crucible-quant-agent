def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);climax_mult=float(p['climax_mult']);reversal_ratio=float(p['reversal_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        avg_td=sum(abs(taker_delta[j]) for j in range(i-lb,i+1))/lb
        if avg_td<=0:continue
        curr_ratio=abs(taker_delta[i])/avg_td
        if curr_ratio>climax_mult:
            if taker_delta[i]<0 and closes[i]<closes[i-1] and closes[i+1]>closes[i]*(1+reversal_ratio/100):out[i]=1
            elif taker_delta[i]>0 and closes[i]>closes[i-1] and closes[i+1]<closes[i]*(1-reversal_ratio/100):out[i]=-1
    return out