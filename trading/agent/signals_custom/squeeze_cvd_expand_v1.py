def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);r=float(p['squeeze_ratio']);out=[0]*len(closes)
    for i in range(n+1,len(closes)):
        w=closes[i-n:i];mn=min(w);mx=max(w);mid=sum(w)/len(w)
        if (mx-mn)/mid<r and closes[i]>mx and cvd_norm[i]>0:out[i]=1
        elif (mx-mn)/mid<r and closes[i]<mn and cvd_norm[i]<0:out[i]=-1
    return out