def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); z=float(p['z_thr']); out=[0]*len(closes)
    for i in range(lb, len(closes)):
        s=sum(taker_delta[i-lb:i+1]); v=sum(volumes[i-lb:i+1])
        if v<=0: continue
        r=s/v
        if r>z and closes[i]>closes[i-lb]: out[i]=-1
        elif r<-z and closes[i]<closes[i-lb]: out[i]=1
    return out