def signal(closes,highs,lows,volumes,p):
    bp=int(p['bb_period']);bs=float(p['bb_std']);kp=int(p['kc_period']);km=float(p['kc_mult']);vm=float(p['vol_mult']);cf=int(p['confirm']);out=[0]*len(closes)
    for i in range(max(bp,kp)+cf,len(closes)):
        s=sum(closes[i-j] for j in range(bp))/bp
        sd=(sum((closes[i-j]-s)**2 for j in range(bp))/bp)**0.5
        bbu=s+bs*sd;bbl=s-bs*sd
        rng=sum(highs[i-j]-lows[i-j] for j in range(kp))/kp
        kcma=sum(closes[i-j] for j in range(kp))/kp
        kcu=kcma+km*rng;kcl=kcma-km*rng
        vol_now=volumes[i]/(sum(volumes[i-j] for j in range(20))/20) if i>=20 else 1
        if bbl>kcl and bbu<kcu and vol_now>vm:
            if all(closes[i-j]>closes[i-j-1] for j in range(cf)) and closes[i]>kcu:out[i]=1
            elif all(closes[i-j]<closes[i-j-1] for j in range(cf)) and closes[i]<kcl:out[i]=-1
    return out