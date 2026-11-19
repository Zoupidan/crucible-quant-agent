def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);cs=float(p['cvd_slope']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        chg=cvd_norm[i]-cvd_norm[i-lb]
        if chg>cs and closes[i]>max(closes[i-lb:i]):out[i]=1
        elif chg<-cs and closes[i]<min(closes[i-lb:i]):out[i]=-1
    return out