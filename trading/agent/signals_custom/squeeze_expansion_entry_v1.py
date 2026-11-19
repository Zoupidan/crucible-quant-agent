def signal(closes,highs,lows,volumes,p):
    n=int(p['bb_period']);mult=float(p['bb_mult']);atr_n=int(p['atr_period']);thr=float(p['squeeze_thr'])
    out=[0]*len(closes)
    for i in range(max(n,atr_n)+1,len(closes)):
        mn=min(closes[i-n:i]);mx=max(closes[i-n:i]);bb_w=(mx-mn)/((mx+mn)/2+1e-9)
        rng=highs[i]-lows[i];tr=max(rng,abs(closes[i]-closes[i-1]))
        atr=sum(max(highs[j]-lows[j],abs(closes[j]-closes[j-1])) for j in range(i-atr_n,i))/atr_n
        atr_pct=atr/((closes[i]+1e-9))
        prev_atr=sum(max(highs[j]-lows[j],abs(closes[j]-closes[j-1])) for j in range(i-atr_n-1,i-1))/atr_n
        prev_atr_pct=prev_atr/((closes[i-1]+1e-9))
        if prev_atr_pct<thr and atr_pct>=thr and bb_w>float(p['bb_w_min']):
            if closes[i]>mx*float(p['break_mult']):out[i]=1
            elif closes[i]<mn*float(p['break_mult']):out[i]=-1
    return out