def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=p.get('lb',48);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        price_new=max(closes[i-lb:i+1]);cvd_now=cvd_norm[i]
        if price_new==closes[i] and cvd_now< -abs(p.get('cvd_gate',0.3)):
            out[i]=1
        elif min(closes[i-lb:i+1])==closes[i] and cvd_now>abs(p.get('cvd_gate',0.3)):
            out[i]=-1
    return out