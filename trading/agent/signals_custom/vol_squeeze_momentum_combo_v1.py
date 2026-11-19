def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);bb_s=float(p['bb_std']);thr=float(p['cvd_thr']);out=[0]*len(closes)
    ma=[sum(closes[i-lb+1:i+1])/lb for i in range(lb-1,len(closes))]
    std=[(sum((closes[j]-ma[j-lb+1])**2 for j in range(i-lb+1,i+1))/lb)**0.5 for i in range(lb-1,len(closes))]
    up=[ma[k]+bb_s*std[k] for k in range(len(ma))]
    dn=[ma[k]-bb_s*std[k] for k in range(len(ma))]
    wid=[(up[k]-dn[k])/max(ma[k],0.001) for k in range(len(up))]
    wv=max(wid[0],0.001)
    for i in range(lb,len(closes)):
        idx=i-lb+1
        if idx>=len(wid):break
        cur_wid=wid[idx]
        if cur_wid<=wv*0.8 and closes[i]>up[idx] and volumes[i]>volumes[i-1] and cvd_norm[i]>thr:
            out[i]=1
        elif cur_wid<=wv*0.8 and closes[i]<dn[idx] and volumes[i]>volumes[i-1] and cvd_norm[i]<-thr:
            out[i]=-1
    return out