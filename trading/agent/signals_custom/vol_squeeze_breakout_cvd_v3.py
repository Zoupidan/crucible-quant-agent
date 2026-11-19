def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);cvd_thr=float(p['cvd_threshold']);n=len(closes);out=[0]*n
    for i in range(lb+20,n):
        h=lows[i];hl=max(highs[i-lb:i]);ll=min(lows[i-lb:i])
        bw=(hl-ll)/((hl+ll)/2) if (hl+ll)>0 else 0
        atr=sum(highs[j]-lows[j] for j in range(i-20,i))/20
        atr_prev=sum(highs[j]-lows[j] for j in range(i-20-lb,i-lb))/20 if i>=lb+20 else atr
        if atr_prev<=0:continue
        ratio=atr/atr_prev
        if ratio>0.7:continue
        if closes[i]>hl and closes[i-1]<=hl and cvd_norm[i]>cvd_thr and volumes[i]>volumes[i-1]*1.2:out[i]=1
        elif closes[i]<ll and closes[i-1]>=ll and cvd_norm[i]<-cvd_thr and volumes[i]>volumes[i-1]*1.2:out[i]=-1
    return out