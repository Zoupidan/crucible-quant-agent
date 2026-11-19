def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    n=int(p['n']); acc_th=float(p['acc_th']); out=[0]*len(closes)
    for i in range(n, len(closes)):
        net=sum(taker_delta[i-n:i]); tot=sum(volumes[i-n:i])+1e-9
        if net/tot < acc_th: continue
        if closes[i] > max(highs[i-n:i-1]):
            out[i]=1
    return out