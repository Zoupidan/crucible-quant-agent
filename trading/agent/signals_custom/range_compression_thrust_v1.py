def signal(closes, highs, lows, volumes, p):
    w=int(p['window']); vm=float(p['vol_mult']); out=[0]*len(closes)
    for i in range(w, len(closes)):
        hh=max(highs[i-w:i]); ll=min(lows[i-w:i]); rng=hh-ll
        if rng<=0: continue
        vma = sum(volumes[i-w:i])/w
        if volumes[i] > vma*vm and closes[i] > hh: out[i]=1
        elif volumes[i] > vma*vm and closes[i] < ll: out[i]=-1
    return out