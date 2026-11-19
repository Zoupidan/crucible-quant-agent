def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=p['lookback'];out=[0]*len(closes)
    for i in range(lb,len(closes)):
        if cvd_norm[i]<-0.05 and cvd_norm[i-1]<-0.05 and abs(taker_delta[i])<abs(taker_delta[i-1])*0.5 and (closes[i]-lows[i])>0.6*(highs[i]-lows[i]):
            out[i]=1
        elif cvd_norm[i]>0.05 and cvd_norm[i-1]>0.05 and abs(taker_delta[i])<abs(taker_delta[i-1])*0.5 and (highs[i]-closes[i])>0.6*(highs[i]-lows[i]):
            out[i]=-1
    return out