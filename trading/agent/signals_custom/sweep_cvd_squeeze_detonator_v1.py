def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    w=int(p['w']);br=float(p['br']);ct=float(p['cvd_thr'])
    out=[0]*len(closes)
    for i in range(w,len(closes)):
        hh=max(highs[i-w:i+1]);ll=min(lows[i-w:i+1]);rng=hh-ll
        if rng<=0:continue
        lz=rng*br
        if lows[i]<=ll+lz and highs[i]-lows[i]<=lz*1.5 and cvd_norm[i]<-ct and taker_delta[i]<-0.5*abs(volumes[i]) and closes[i]>lows[i]+lz*0.3:out[i]=1
        if highs[i]>=hh-lz and highs[i]-lows[i]<=lz*1.5 and cvd_norm[i]>ct and taker_delta[i]>0.5*abs(volumes[i]) and closes[i]<highs[i]-lz*0.3:out[i]=-1
    return out