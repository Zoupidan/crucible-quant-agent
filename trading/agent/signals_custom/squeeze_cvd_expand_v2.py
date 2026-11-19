def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['squeeze_len']);thr=float(p['cvd_confirm']);out=[0]*len(closes)
    for i in range(lb+20,len(closes)):
        bw=0
        for j in range(i-lb,i):bw+=highs[j]-lows[j]
        bw/=lb
        cur=highs[i]-lows[i]
        if bw<=0:continue
        if cur>bw*1.8 and abs(cvd_norm[i])>thr:
            if cvd_norm[i]>0 and closes[i]>closes[i-1]:out[i]=1
            elif cvd_norm[i]<0 and closes[i]<closes[i-1]:out[i]=-1
    return out