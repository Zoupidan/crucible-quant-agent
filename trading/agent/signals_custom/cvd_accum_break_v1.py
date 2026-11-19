def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['accum_lb']);thr=float(p['cvd_slope_thr']);n=len(closes);out=[0]*n
    for i in range(lb+1,n):
        sl=(sum(cvd_norm[i-lb:i])*6.0/lb)/((lb-1)*0.5)
        if sl>thr and closes[i]>highs[i-1]:out[i]=1
        elif sl<-thr and closes[i]<lows[i-1]:out[i]=-1
    return out