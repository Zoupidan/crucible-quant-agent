def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    fl=float(p['funding_low']); fh=float(p['funding_high']); out=[0]*len(closes)
    for i in range(1,len(closes)):
        if taker_delta[i]>0 and cvd_norm[i]>0 and closes[i]>closes[i-1]:
            avg_cv=sum(cvd_norm[max(0,i-288):i+1])/(min(i+1,288))
            if avg_cv>fl: out[i]=1
        elif taker_delta[i]<0 and cvd_norm[i]<0 and closes[i]<closes[i-1]:
            avg_cv=sum(cvd_norm[max(0,i-288):i+1])/(min(i+1,288))
            if avg_cv<fh: out[i]=-1
    return out