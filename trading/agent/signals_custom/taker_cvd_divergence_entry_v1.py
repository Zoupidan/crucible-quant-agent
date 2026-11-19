def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['div_thr']);out=[0]*len(closes)
    max_d=float('-inf');min_d=float('inf')
    for i in range(lb,len(closes)):
        max_d=max(max_d,cvd_norm[i-lb])
        min_d=min(min_d,cvd_norm[i-lb])
        if max_d-min_d<1e-9: continue
        norm_c=(cvd_norm[i]-min_d)/(max_d-min_d)
        if cvd_norm[i]>0.1 and closes[i]<closes[i-lb] and norm_c>0.8:
            out[i]=1
        elif cvd_norm[i]<-0.1 and closes[i]>closes[i-lb] and norm_c<0.2:
            out[i]=-1
    return out