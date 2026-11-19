def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=len(closes);lb=int(p['lb']);vt=float(p['vt']);tt=float(p['tt']);out=[0]*n
    vsum=[0.0]*(n+1)
    for i in range(n):vsum[i+1]=vsum[i]+volumes[i]
    for i in range(lb,n):
        vb=(vsum[i+1]-vsum[i-lb])/lb
        dn=min(closes[i],closes[i-1])-lows[i];up=highs[i]-max(closes[i],closes[i-1]);body=abs(closes[i]-closes[i-1])
        if body>0:
            if dn>body*2 and volumes[i]>vb*vt and abs(taker_delta[i])<abs(cvd_norm[i])*tt:
                out[i]=1
            elif up>body*2 and volumes[i]>vb*vt and abs(taker_delta[i])<abs(cvd_norm[i])*tt:
                out[i]=-1
    return out