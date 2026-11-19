def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);tk=int(p['taker_lb']);out=[0]*len(closes)
    for i in range(lb+tk,len(closes)):
        td=abs(sum(taker_delta[i-tk:i+1]))
        mx=max(abs(sum(taker_delta[i-tk:i+1-j])) for j in range(tk))
        if td<mx*0.3 and td>0:
            if cvd_norm[i]<p['cvd_thr'] and closes[i]>closes[i-lb]:out[i]=1
            elif cvd_norm[i]>-p['cvd_thr'] and closes[i]<closes[i-lb]:out[i]=-1
    return out