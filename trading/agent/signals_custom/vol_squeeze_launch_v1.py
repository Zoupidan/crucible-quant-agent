def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    sq=int(p['squeeze']); cmp=float(p['compress']); th=float(p['cvd_thr']); out=[0]*len(closes)
    for i in range(sq*2,len(closes)):
        rs=max(highs[i-sq:i])-min(lows[i-sq:i]); rb=max(highs[i-2*sq:i-sq])-min(lows[i-2*sq:i-sq])
        if rs<rb*cmp:
            if closes[i]>max(highs[i-sq:i-1]) and cvd_norm[i]>th: out[i]=1
            elif closes[i]<min(lows[i-sq:i-1]) and cvd_norm[i]<-th: out[i]=-1
    return out