def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);rb=int(p['range_bars']);vmt=float(p['vol_mult']);cd=float(p['cvd_shift']);out=[0]*len(closes)
    for i in range(10+rb+5,len(closes)):
        if i-2<0:continue
        prev_h=highs[i-2];prev_l=lows[i-2]
        now_h=highs[i];now_l=lows[i]
        wick_u=max(highs[i]-max(closes[i],closes[i-1]),0)
        wick_d=max(min(closes[i],closes[i-1])-lows[i],0)
        body=max(abs(closes[i]-closes[i-1]),1e-10)
        ha=max(highs[i-10:i+1]);la=min(lows[i-10:i+1])
        rng=ha-la
        if rng<=0:continue
        vol_avg=sum(volumes[i-rb:i])/max(rb,1)
        if vol_avg<=0:continue
        vr=volumes[i]/vol_avg
        cvd_diff=cvd_norm[i]-cvd_norm[i-5]
        if now_l<prev_l and closes[i]>prev_l and wick_d>body*1.5 and vr>=vmt and cvd_diff>cd and taker_delta[i]>0:out[i]=1
        elif now_h>prev_h and closes[i]<prev_h and wick_u>body*1.5 and vr>=vmt and cvd_diff<-cd and taker_delta[i]<0:out[i]=-1
    return out