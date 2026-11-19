def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); k=float(p['zscore'])
    n=len(cvd_norm); out=[0]*n; s=0.0; s2=0.0
    for i in range(n):
        s+=cvd_norm[i]; s2+=cvd_norm[i]*cvd_norm[i]
        if i>=lb:
            s-=cvd_norm[i-lb]; s2-=cvd_norm[i-lb]*cvd_norm[i-lb]
            m=s/lb; v=s2/lb-m*m; sd=v**0.5
            if sd>1e-9:
                z=(cvd_norm[i]-m)/sd
                if z>k and closes[i]>highs[i-1]: out[i]=1
                elif z<-k and closes[i]<lows[i-1]: out[i]=-1
    return out