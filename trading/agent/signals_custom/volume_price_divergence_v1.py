def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);thr=float(p['div_threshold']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        h1=max(highs[i-lb:i]);h0=max(highs[i-lb+1:i+1])
        l1=min(lows[i-lb:i]);l0=min(lows[i-lb+1:i+1])
        v1=max(volumes[i-lb:i]);v0=max(volumes[i-lb+1:i+1])
        if v1<=0:continue
        if h0>h1 and v0<v1*(1-thr):out[i]=-1
        elif l0<l1 and v0<v1*(1-thr):out[i]=1
    return out