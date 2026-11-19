def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['period']);th=float(p['squeeze_thresh']);bp=float(p['break_pct']);out=[0]*len(closes)
    for i in range(n,len(closes)):
        h=lows[i-n:i];mx=max(h);mn=min(h)
        if mx<=0:continue
        bw=(mx-mn)/((mx+mn)/2)*100
        if bw>th:continue
        if closes[i]>mx*(1+bp/100):out[i]=1
        elif closes[i]<mn*(1-bp/100):out[i]=-1
    return out