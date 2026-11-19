def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['div_threshold']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        if cvd_norm[i]<=-0.3 and taker_delta[i]<-0.5*max(abs(taker_delta[j]) for j in range(i-lb,i+1)) and closes[i]<min(lows[i-lb:i+1]):
            out[i]=1
        elif cvd_norm[i]>=0.3 and taker_delta[i]>0.5*max(abs(taker_delta[j]) for j in range(i-lb,i+1)) and closes[i]>max(highs[i-lb:i+1]):
            out[i]=-1
    return out