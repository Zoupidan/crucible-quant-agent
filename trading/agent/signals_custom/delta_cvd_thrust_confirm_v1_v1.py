def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']); mv=float(p['move']); dt=float(p['delta_thr']); ct=float(p['cvd_thr']); out=[0]*len(closes)
    for i in range(lb,len(closes)):
        chg=(closes[i]-closes[i-lb])/closes[i-lb]
        if chg>mv and taker_delta[i]>dt and cvd_norm[i]>cvd_norm[i-lb]+ct: out[i]=1
        elif chg<-mv and taker_delta[i]<-dt and cvd_norm[i]<cvd_norm[i-lb]-ct: out[i]=-1
    return out