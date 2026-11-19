def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        h=max(highs[i-lb:i]);l=min(lows[i-lb:i])
        if h<=l:continue
        body=closes[i]-closes[i-1]
        if body>0 and highs[i]>h and closes[i]<h:
            sh=highs[i]-closes[i];out[i]=-1 if sh>(h-l)*wr else 0
        elif body<0 and lows[i]<l and closes[i]>l:
            sl=closes[i]-lows[i];out[i]=1 if sl>(h-l)*wr else 0
    return out