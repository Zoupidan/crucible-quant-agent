def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); vm=float(p['vol_mult']); out=[0]*len(closes)
    for i in range(lb, len(closes)):
        vma=sum(volumes[i-lb:i])/lb
        rng_avg=sum((highs[j]-lows[j])/closes[j] for j in range(i-lb,i))/lb
        cur_rng=(highs[i]-lows[i])/closes[i]
        if volumes[i]>vma*vm and cur_rng<rng_avg*0.5:
            out[i]=1 if cvd_norm[i]>cvd_norm[i-1] else -1
    return out