def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=p.get('lookback',40);th=float(p.get('delta_absorb',0.15));vol_th=float(p.get('vol_mult',2.5));out=[0]*len(closes)
    pos=0
    for i in range(lb,len(closes)):
        if pos==1:
            if lows[i]<highs[i-lb]:pos=0
            else:out[i]=1
        elif pos==-1:
            if highs[i]>lows[i-lb]:pos=0
            else:out[i]=-1
        if pos==0:
            r=abs(taker_delta[i])/(sum(abs(taker_delta[i-j]) for j in range(1,6))+1e-9)
            if closes[i]>closes[i-1] and r>th and volumes[i]>vol_th*volumes[i-1] and cvd_norm[i]>0:
                pos=1;out[i]=1
            elif closes[i]<closes[i-1] and r>th and volumes[i]>vol_th*volumes[i-1] and cvd_norm[i]<0:
                pos=-1;out[i]=-1
    return out