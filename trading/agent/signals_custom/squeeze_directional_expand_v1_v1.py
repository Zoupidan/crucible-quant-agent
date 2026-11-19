def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    clb=int(p['comp_lb']);cvd_lb=int(p['cvd_lb']);cvdthr=float(p['cvd_thresh'])
    out=[0]*len(closes)
    for i in range(clb+10,len(closes)):
        hhi=max(highs[i-j] for j in range(clb));llo=min(lows[i-j] for j in range(clb))
        rng=hhi-llo if hhi>llo else 1e-9
        bw=(max(highs[i-j] for j in range(6))-min(lows[i-j] for j in range(6)))/rng
        cvd_now=sum(cvd_norm[i-j] for j in range(min(cvd_lb,i+1)))/max(1,min(cvd_lb,i+1))
        td_now=sum(taker_delta[i-j] for j in range(min(6,i+1)))/max(1,min(6,i+1))
        if bw>0.8 and volumes[i]>sum(volumes[i-j] for j in range(clb))/max(1,clb)*1.5:
            if closes[i]>hhi*0.99 and cvd_now>cvdthr and td_now>0:out[i]=1
            elif closes[i]<llo*1.01 and cvd_now<-cvdthr and td_now<0:out[i]=-1
    return out