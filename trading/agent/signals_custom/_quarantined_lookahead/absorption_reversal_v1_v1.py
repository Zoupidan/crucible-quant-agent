def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);atm=float(p['atr_mult']);athr=float(p['abs_thresh']);cvd_lb=int(p['cvd_lb'])
    out=[0]*len(closes);atr=[0.0]*len(closes)
    for i in range(1,len(closes)):
        tr=max(highs[i]-lows[i],abs(highs[i]-closes[i-1]),abs(lows[i]-closes[i-1]))
        atr[i]=atr[i-1]*0.9+tr*0.1
    for i in range(max(lb,30),len(closes)):
        avg_vol=sum(volumes[i-j] for j in range(lb))/max(1,lb)
        body=abs(closes[i]-closes[i-1])
        if atr[i]<=0:continue
        if body>atr[i]*atm and volumes[i]>avg_vol*1.5:
            sd=closes[i]-closes[i-1]
            if sd>0 and closes[i+1] if i+1<len(closes) else False:
                absorption=abs(closes[i+1]-closes[i])<body*athr
                cvd_prev=sum(cvd_norm[i-j] for j in range(min(cvd_lb,i+1)))/max(1,min(cvd_lb,i+1))
                cvd_now=sum(cvd_norm[i+1-j] for j in range(min(cvd_lb,i+2)))/max(1,min(cvd_lb,i+2))
                if absorption and sd>0 and cvd_now<cvd_prev-0.01:out[i+1]=-1
    return out