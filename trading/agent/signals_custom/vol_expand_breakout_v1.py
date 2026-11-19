def signal(closes,highs,lows,volumes,p):
    n=int(p['lookback']);ratio=float(p['compress']);out=[0]*len(closes)
    for i in range(2*n,len(closes)):
        r1=max(highs[i-n:i])-min(lows[i-n:i])
        r0=max(highs[i-2*n:i-n])-min(lows[i-2*n:i-n])
        if r0>0 and r1<r0*ratio:
            if closes[i]>max(highs[i-n:i-1]):out[i]=1
            elif closes[i]<min(lows[i-n:i-1]):out[i]=-1
    return out