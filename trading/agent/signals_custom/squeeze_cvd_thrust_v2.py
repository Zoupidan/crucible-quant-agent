def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);m=int(p['big_n']);st=float(p['sqz_thr']);ct=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(m,len(closes)):
        rs=max(highs[i-n:i])-min(lows[i-n:i])
        rb=max(highs[i-m:i])-min(lows[i-m:i])
        if rb<=0:continue
        if rs<st*rb:
            if closes[i]>max(highs[i-n:i-1]) and cvd_norm[i]>ct:out[i]=1
            elif closes[i]<min(lows[i-n:i-1]) and cvd_norm[i]<-ct:out[i]=-1
    return out