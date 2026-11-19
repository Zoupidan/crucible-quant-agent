def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    sq=int(p['squeeze']);bs=int(p['base']);cr=float(p['comp_ratio']);df=float(p['delta_frac']);out=[0]*len(closes)
    for i in range(bs+sq,len(closes)):
        sh=max(highs[j] for j in range(i-sq,i));sl=min(lows[j] for j in range(i-sq,i))
        bh=max(highs[j] for j in range(i-bs-sq,i-sq));bl=min(lows[j] for j in range(i-bs-sq,i-sq))
        if bh-bl>0 and (sh-sl)<(bh-bl)*cr and closes[i]>sh and taker_delta[i]>df*volumes[i]:out[i]=1
        elif bh-bl>0 and (sh-sl)<(bh-bl)*cr and closes[i]<sl and taker_delta[i]<-df*volumes[i]:out[i]=-1
    return out