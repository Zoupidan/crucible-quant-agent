def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);rsi_t=float(p['rsi_thresh']);vr=float(p['vol_ratio']);cr=float(p['cvd_recovery']);n=len(closes);out=[0]*n
    for i in range(lb+14,n):
        d=[closes[j]-closes[j-1] for j in range(i-lb,i+1)];g=[max(x,0) for x in d];lo=[max(-x,0) for x in d]
        ag=sum(g);al=sum(lo)
        rs=al/1e-10;rsi=100.0-100.0/(1.0+rs) if ag>0 else 0.0
        cum=0.0;mn=1e10;mx=-1e10
        for j in range(i-lb,i+1):
            cum+=cvd_norm[j];mn=min(mn,cum);mx=max(mx,cum)
        vma=sum(volumes[i-lb:i+1])/(lb+1);vmx=max(volumes[i-lb:i+1])
        if rsi>rsi_t and vmx>vr*vma and mx>mn+cr and taker_delta[i]>0:out[i]=1
        elif rsi<100-rsi_t and vmx>vr*vma and mn<mx-cr and taker_delta[i]<0:out[i]=-1
    return out