def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);vm=float(p['vol_mult']);cdt=float(p['cvd_thr']);out=[0]*len(closes); w=lb+1
    rm=[0.0]*len(closes); s=sum(closes[:w]); rm[w-1]=s/w
    for i in range(w,len(closes)): s=s+closes[i]-closes[i-w]; rm[i]=s/w
    for i in range(w,len(closes)):
        body=abs(closes[i]-closes[i-1]); rng=highs[i]-lows[i]; vs=sum(volumes[max(0,i-w):i+1])/w
        if body<1e-12:body=1e-12
        lwb=min(closes[i],closes[i-1])-lows[i]; upb=highs[i]-max(closes[i],closes[i-1])
        if lwb>body*wr and closes[i]>closes[i-1] and volumes[i]>vs*vm and i>=lb:out[i]=1
        elif upb>body*wr and closes[i]<closes[i-1] and volumes[i]>vs*vm and i>=lb:out[i]=-1
    return out