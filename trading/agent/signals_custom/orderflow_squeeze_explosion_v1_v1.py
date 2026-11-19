def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lb']);th=float(p['cvd_thresh']);ml=float(p['mult']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        base=max(abs(cvd_norm[j]) for j in range(i-lb,i))
        if abs(cvd_norm[i])>th and abs(cvd_norm[i])>base*ml:out[i]=1 if cvd_norm[i]>0 else -1
    return out