def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);wr=float(p['wick']);ks=int(p['ks']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        drive=sum(taker_delta[max(0,i-ks):i])
        if drive>0 and taker_delta[i]<taker_delta[i-1]<taker_delta[i-2]:
            body=highs[i]-lows[i]
            if body>0 and (highs[i]-max(closes[i],closes[i-1]))>body*wr and closes[i]<closes[i-lb]:out[i]=-1
        elif drive<0 and taker_delta[i]>taker_delta[i-1]>taker_delta[i-2]:
            body=highs[i]-lows[i]
            if body>0 and (min(closes[i],closes[i-1])-lows[i])>body*wr and closes[i]>closes[i-lb]:out[i]=1
    return out