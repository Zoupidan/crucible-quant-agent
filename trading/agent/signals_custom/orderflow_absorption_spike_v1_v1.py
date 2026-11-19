def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);tv=float(p['taker_vol_thr']);cd=float(p['cvd_shift']);pp=int(p['price_pct_len']);pw=float(p['price_pct']);out=[0]*len(closes)
    for i in range(20+lb,len(closes)):
        vs=max(volumes[i-lb:i]);cvd_now=cvd_norm[i];cvd_prev=cvd_norm[i-3]
        if vs<=0:continue
        ta=abs(taker_delta[i]);rat=ta/vs
        if rat<tv:continue
        pctl=(highs[i]-lows[i])/(max(highs[i-pp:i])-min(lows[i-pp:i])+1e-10)
        if pctl<pw:continue
        cvd_diff=cvd_now-cvd_prev
        if taker_delta[i]>0 and cvd_diff>cd and pctl>0.85:out[i]=-1
        elif taker_delta[i]<0 and cvd_diff<-cd and pctl>0.85:out[i]=1
    return out