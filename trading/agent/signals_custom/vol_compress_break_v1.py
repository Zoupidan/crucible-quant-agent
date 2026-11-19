def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    w=int(p['window']); mult=float(p['mult']); cr=float(p['comp_ratio']); out=[0]*len(closes)
    for i in range(2*w, len(closes)):
        m1=sum(closes[i-w:i])/w; sd1=(sum((c-m1)**2 for c in closes[i-w:i])/w)**0.5
        m2=sum(closes[i-2*w:i-w])/w; sd2=(sum((c-m2)**2 for c in closes[i-2*w:i-w])/w)**0.5
        if sd1<sd2*cr:
            if closes[i]>closes[i-1]+mult*sd1 and taker_delta[i]>0: out[i]=1
            elif closes[i]<closes[i-1]-mult*sd1 and taker_delta[i]<0: out[i]=-1
    return out