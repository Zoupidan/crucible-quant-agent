def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lb']);mult=float(p['mult']);out=[0]*len(closes)
    vol=[]
    for i in range(len(closes)):
        if i==0:vol.append(volumes[i])
        else:vol.append(0.2*volumes[i]+0.8*vol[-1])
    for i in range(lb,len(closes)):
        atr=sum(abs(highs[j]-lows[j]) for j in range(i-lb,i))/lb
        pre_vol=vol[i-lb]
        if vol[i]>pre_vol*mult and atr>0:
            vol_ratio=vol[i]/pre_vol
            if vol_ratio>mult and taker_delta[i]>0 and cvd_norm[i]>0:
                out[i]=1
            elif vol_ratio>mult and taker_delta[i]<0 and cvd_norm[i]<0:
                out[i]=-1
    return out