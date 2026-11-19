def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);comp=float(p['compress']);ct=float(p['cvd_thr'])
    out=[0]*len(closes);win=[]
    for i in range(len(closes)):
        win.append((highs[i],lows[i]))
        if len(win)>n:win.pop(0)
        if i<n:continue
        hh=max(h for h,l in win);ll=min(l for h,l in win);band=hh-ll
        m=max(3,n//3);ih=max(h for h,l in win[-m:]);il=min(l for h,l in win[-m:])
        if band>0 and (ih-il)<band*comp and cvd_norm[i]>ct and closes[i]>hh:out[i]=1
        elif band>0 and (ih-il)<band*comp and cvd_norm[i]<-ct and closes[i]<ll:out[i]=-1
    return out