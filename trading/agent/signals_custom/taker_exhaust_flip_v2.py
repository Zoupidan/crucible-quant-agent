def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);ratio=float(p['exhaust_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        td_avg=sum(taker_delta[i-lb:i])/lb
        td_abs=sum(abs(taker_delta[j]) for j in range(i-lb,i))/lb
        if td_abs>0 and abs(taker_delta[i])>td_abs*ratio and abs(taker_delta[i])>abs(td_avg)*0.5:
            out[i]=1 if taker_delta[i]<0 else -1
    return out