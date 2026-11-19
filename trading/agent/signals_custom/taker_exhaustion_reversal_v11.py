def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['exhaustion_threshold']);n=len(closes);out=[0]*n
    for i in range(lb+10,n):
        recent_cvds=[cvd_norm[j] for j in range(i-lb,i)]
        cvd_trend=(cvd_norm[i]-cvd_norm[i-lb])/lb if lb>0 else 0
        price_trend=(closes[i]-closes[i-lb])/closes[i-lb] if closes[i-lb]>0 else 0
        is_exhaustion_up=cvd_trend<-thr and price_trend>0.01 and cvd_norm[i]<0
        is_exhaustion_down=cvd_trend>thr and price_trend<-0.01 and cvd_norm[i]>0
        vol_avg=sum(volumes[i-lb:i])/lb
        if is_exhaustion_up and volumes[i]<vol_avg*0.8:out[i]=-1
        elif is_exhaustion_down and volumes[i]<vol_avg*0.8:out[i]=1
    return out