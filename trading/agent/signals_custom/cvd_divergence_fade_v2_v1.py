def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);div_thr=float(p['div_threshold']);win=int(p['win_len']);cd=int(p['cooldown']);n=len(closes);out=[0]*n
    cs=0.0;ti=0
    for i in range(n):
        cs+=taker_delta[i]
        if i>=win:cs-=taker_delta[i-win]
        lo=min(closes[i-lb:i+1]) if i>=lb else min(closes[:i+1])
        hi=max(closes[i-lb:i+1]) if i>=lb else max(closes[:i+1])
        cdv=cs/(win+1);div_l=cdv/(abs(lo)+1e-9);div_h=cdv/(abs(hi)+1e-9)
        if closes[i]==lo and div_l>div_thr and i-ti>=cd:out[i]=1;ti=i
        elif closes[i]==hi and div_h<-div_thr and i-ti>=cd:out[i]=-1;ti=i
    return out