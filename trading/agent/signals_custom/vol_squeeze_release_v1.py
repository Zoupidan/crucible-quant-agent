def signal(closes,highs,lows,volumes,p):
    n=int(p['bb']);look=int(p['lookback']);er=float(p['expand_ratio']);sf=float(p['squeeze_f']);m=int(p['mom']);out=[0]*len(closes)
    w=[0.0]*len(closes)
    for i in range(n,len(closes)):
        ma=sum(closes[i-n:i])/n
        sd=(sum((c-ma)*(c-ma) for c in closes[i-n:i])/n)**0.5
        w[i]=2*sd/ma if ma>0 else 0
    for i in range(n+look,len(closes)):
        win=w[i-look:i];mn=min(win);avg=sum(win)/len(win)
        if w[i]>mn*er and mn<avg*sf:
            out[i]=1 if closes[i]-closes[i-m]>0 else -1
    return out