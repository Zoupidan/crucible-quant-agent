def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    sq=int(p['sq_len']); bm=float(p['break_mult']); ct=float(p['cvd_thr']); out=[0]*len(closes)
    for i in range(2*sq, len(closes)):
        w=closes[i-sq:i]; m=sum(w)/sq; sd=(sum((x-m)**2 for x in w)/sq)**0.5
        w2=closes[i-2*sq:i-sq]; m2=sum(w2)/sq; sd2=(sum((x-m2)**2 for x in w2)/sq)**0.5
        if sd>=sd2: continue
        rngs=[highs[j]-lows[j] for j in range(i-sq,i)]; avgr=sum(rngs)/sq
        if (highs[i]-lows[i])>avgr*bm:
            if closes[i]>closes[i-1] and cvd_norm[i]>ct: out[i]=1
            elif closes[i]<closes[i-1] and cvd_norm[i]<-ct: out[i]=-1
    return out