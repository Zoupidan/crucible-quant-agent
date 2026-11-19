def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);a=2.0/(lb+1);ema=closes[0];ct=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(1,len(closes)):
        ema=ema+a*(closes[i]-ema)
        if i>=lb:
            if cvd_norm[i]>ct and closes[i]<=ema and closes[i-1]>ema and taker_delta[i]>0:out[i]=1
            elif cvd_norm[i]<-ct and closes[i]>=ema and closes[i-1]<ema and taker_delta[i]<0:out[i]=-1
    return out