def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['exhaustion_thr']);div_lb=int(p['div_lookback'])
    out=[0]*len(closes)
    for i in range(max(lb,div_lb),len(closes)):
        recent=taker_delta[i-lb:i+1]
        mx=max(recent);mn=min(recent);cur=taker_delta[i]
        p_up=closes[i]>closes[i-div_lb];c_up=cvd_norm[i]>cvd_norm[i-div_lb]
        if mn<0 and cur>mn*thr and not p_up and not c_up:
            out[i]=1
        elif mx>0 and cur<mx*thr and p_up and c_up:
            out[i]=-1
    return out