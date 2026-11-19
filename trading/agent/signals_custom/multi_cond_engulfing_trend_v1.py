def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);vr=float(p['vol_mult']);fs=float(p['flow_strength'])
    out=[0]*len(closes)
    for i in range(lb+1,len(closes)):
        ma=sum(closes[i-lb+1:i+1])/lb
        bc=abs(closes[i]-closes[i-1]);pc=abs(closes[i-1]-closes[i-2])
        if bc<=0:continue
        if closes[i]>closes[i-1] and closes[i-1]<closes[i-2] and closes[i]>closes[i-2]:
            dvf=0.0;dvt=0.0
            for j in range(i-lb+1,i+1):
                h=highs[j]-lows[j];dvt+=volumes[j]
                if h>0:
                    if closes[j]>lows[j]+h/2:dvf+=volumes[j]
                    elif closes[j]<highs[j]-h/2:dvf-=volumes[j]
            dr=dvf/dvt if dvt>0 else 0.0
            if bc>pc*1.2 and volumes[i]>sum(volumes[i-lb+1:i+1])/lb*vr and (closes[i]>ma or dr>fs):out[i]=1
        elif closes[i]<closes[i-1] and closes[i-1]>closes[i-2] and closes[i]<closes[i-2]:
            dvf=0.0;dvt=0.0
            for j in range(i-lb+1,i+1):
                h=highs[j]-lows[j];dvt+=volumes[j]
                if h>0:
                    if closes[j]>lows[j]+h/2:dvf+=volumes[j]
                    elif closes[j]<highs[j]-h/2:dvf-=volumes[j]
            dr=dvf/dvt if dvt>0 else 0.0
            if bc>pc*1.2 and volumes[i]>sum(volumes[i-lb+1:i+1])/lb*vr and (closes[i]<ma or dr<-fs):out[i]=-1
    return out