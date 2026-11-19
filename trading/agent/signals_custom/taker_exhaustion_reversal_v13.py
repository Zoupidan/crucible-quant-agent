def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    k=int(p['lookback']);frac=float(p['taker_frac']);out=[0]*len(closes)
    td=[0.0]*k;vm=[0.0]*k;s=0.0;v=0.0
    for i in range(len(closes)):
        s+=taker_delta[i]-td[i%k];td[i%k]=taker_delta[i]
        v+=volumes[i]-vm[i%k];vm[i%k]=volumes[i]
        if i>=k and v>0:
            if s<-frac*v and taker_delta[i]>0 and closes[i]<=min(closes[i-k:i+1]):out[i]=1
            elif s>frac*v and taker_delta[i]<0 and closes[i]>=max(closes[i-k:i+1]):out[i]=-1
    return out