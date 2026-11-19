def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);ob=float(p['obv_ratio']);cv=float(p['cvd_thresh']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        bw=max(highs[i-lb:i+1])-min(lows[i-lb:i+1])
        body=abs(closes[i]-closes[i-1]);wn=max(closes[i]-lows[i],highs[i]-closes[i])
        bwv=max(volumes[i-lb:i+1]);cvd=0.0
        for j in range(max(0,i-lb),i):cvd+=cvd_norm[j]
        if bwv<=0:continue
        vr=volumes[i]/bwv
        if wr*body>0 and wn>body*wr and vr>ob and cvd>cv:out[i]=1
        elif wr*body>0 and max(closes[i-1]-lows[i],highs[i]-closes[i-1])>abs(closes[i-1]-closes[i])*wr and vr>ob and cvd<-cv:out[i]=-1
    return out