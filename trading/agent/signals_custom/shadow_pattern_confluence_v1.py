def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=len(closes);out=[0]*n;lb=int(p['trend_lb']);wr=float(p['wick_ratio']);clb=int(p['close_lb']);cd=int(p['cooldown']);ti=0
    for i in range(max(lb,clb)+1,n):
        rng=highs[i]-lows[i];br=max(rng*0.05,1e-9);bod=abs(closes[i]-open_v) if False else abs(closes[i]-closes[i-1])
        if rng<=br:continue
        tl=min(closes[i],closes[i-1])-lows[i];th=highs[i]-max(closes[i],closes[i-1])
        cs_=sum(closes[max(0,i-lb):i+1])/(lb+1);cs_s=sum(closes[max(0,i-clb):i+1])/(clb+1)
        trd=cs_>cs_s;pin_l=tl>rng*wr and closes[i]>closes[i-1];pin_u=th>rng*wr and closes[i]<closes[i-1]
        dh=abs(closes[i]-cs_s);ad=max(atr_v,1e-9) if False else rng*2
        if pin_l and trd and dh<rng*1.5 and volumes[i]>sum(volumes[max(0,i-20):i+1])/min(21,i+1)*1.2 and i-ti>=cd:out[i]=1;ti=i
        elif pin_u and (not trd) and dh<rng*1.5 and volumes[i]>sum(volumes[max(0,i-20):i+1])/min(21,i+1)*1.2 and i-ti>=cd:out[i]=-1;ti=i
    return out