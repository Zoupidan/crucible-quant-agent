def signal(closes, highs, lows, volumes, p):
    lb=int(p['lookback']);mult=float(p['mult']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        rngs=[highs[j]-lows[j] for j in range(i-lb,i)]
        avg=sum(rngs)/len(rngs)
        cr=highs[i]-lows[i]
        if cr<=avg*mult:continue
        up=(closes[i]-lows[i])/cr;dn=(highs[i]-closes[i])/cr
        if up>0.7:out[i]=1
        elif dn>0.7:out[i]=-1
    return out