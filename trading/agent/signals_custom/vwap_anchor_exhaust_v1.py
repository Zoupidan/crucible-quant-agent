def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=len(closes);out=[0]*n;aw=int(p['anchor_len']);et=float(p['exhaust_thr']);cd=int(p['cooldown']);ti=0
    s=0.0;sv=0.0;cs=0.0;wv=0.0
    for i in range(n):
        tp=(highs[i]+lows[i]+closes[i])/3.0;sv+=volumes[i];s+=tp*volumes[i];cs+=taker_delta[i];wv+=abs(taker_delta[i])
        if i>=aw:s-=(((highs[i-aw]+lows[i-aw]+closes[i-aw])/3.0)*volumes[i-aw]);sv-=volumes[i-aw];cs-=taker_delta[i-aw];wv-=abs(taker_delta[i-aw])
        if sv<=0 or wv<=0:continue
        vwa=s/sv;cvd_r=cs/wv;dev=(closes[i]-vwa)/max(vwa,1e-9)*100
        pa=closes[i]>closes[i-1];pb=closes[i]<closes[i-1]
        if dev>et and cvd_r<-0.15 and pa and i-ti>=cd:out[i]=-1;ti=i
        elif dev<-et and cvd_r>0.15 and pb and i-ti>=cd:out[i]=1;ti=i
    return out