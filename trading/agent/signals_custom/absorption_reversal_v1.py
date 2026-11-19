def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']); out=[0]*len(closes)
    for i in range(lb,len(closes)):
        body=highs[i]-lows[i]
        if body<=0: continue
        plb=min(closes[i-lb:i]); delta=taker_delta[i]; vn=cvd_norm[i]
        if closes[i]>plb*1.005 and closes[i]>closes[i-1] and delta<0 and vn<-0.05:
            out[i]=1
        phb=max(highs[i-lb:i]);
        if closes[i]<phb*0.995 and closes[i]<closes[i-1] and delta>0 and vn>0.05:
            out[i]=-1
    return out