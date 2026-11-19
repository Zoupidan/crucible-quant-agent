def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    out=[0]*len(closes);lb=int(p['lb'])
    for i in range(lb,len(closes)):
        td=sorted(taker_delta[i-lb:i])
        med=td[len(td)//2]
        if abs(med)>float(p['abs_thr']) and cvd_norm[i]*med<0:
            if cvd_norm[i]>0:
                out[i]=1
            else:
                out[i]=-1
    return out