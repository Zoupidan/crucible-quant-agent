def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        td=taker_delta[i-lb:i+1];cv=cvd_norm[i-lb:i+1]
        if td[-1]<0 and cv[-1]<p['cvd_thr'] and min(td)<-p['taker_cap'] and cv[-1]<min(cv):
            if abs(td[-1])>abs(td[-2])*p['decay_mult']:out[i]=1
        if td[-1]>0 and cv[-1]>-p['cvd_thr'] and max(td)>p['taker_cap'] and cv[-1]>max(cv):
            if abs(td[-1])>abs(td[-2])*p['decay_mult']:out[i]=-1
    return out