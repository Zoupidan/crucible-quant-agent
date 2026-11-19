def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); out=[0]*len(closes)
    for i in range(lb, len(closes)):
        lo=min(closes[i-lb:i+1]); hi=max(closes[i-lb:i+1]); td=taker_delta[i]
        if closes[i] >= hi*0.999 and td < 0: out[i]=-1
        elif closes[i] <= lo*0.999 and td > 0: out[i]=1
    return out