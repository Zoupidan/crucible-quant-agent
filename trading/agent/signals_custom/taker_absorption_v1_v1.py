def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);ar=float(p['absorp_ratio']);n=len(closes);out=[0]*n
    for i in range(lb+3,n):
        td=taker_delta[i] if abs(taker_delta[i])<1e10 else 0
        avg_td=sum(abs(taker_delta[j]) for j in range(i-lb,i))/lb if lb>0 else 0
        if avg_td<=0:continue
        ratio=abs(td)/avg_td
        cvd_now=cvd_norm[i] if abs(cvd_norm[i])<=0.15 else 0.15*(1 if cvd_norm[i]>0 else -1)
        if td>0 and ratio>ar and cvd_now<0.02 and closes[i]>closes[i-1]:out[i]=1
        elif td<0 and ratio>ar and cvd_now>-0.02 and closes[i]<closes[i-1]:out[i]=-1
    return out