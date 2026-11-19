def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);an=int(p['atr_n']);out=[0]*len(closes)
    for i in range(max(lb,an),len(closes)):
        tr=sum(max(highs[j],closes[j-1])-min(lows[j],closes[j-1]) for j in range(i-an+1,i+1))/an
        up=highs[i]-max(closes[i],closes[i-1]);dn=max(closes[i],closes[i-1])-lows[i]
        if dn>up and dn>tr*wr and closes[i]>closes[i-lb]:out[i]=1
        elif up>dn and up>tr*wr and closes[i]<closes[i-lb]:out[i]=-1
    return out