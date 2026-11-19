def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);tr=int(p['trend_period']);out=[0]*len(closes)
    for i in range(max(lb,tr),len(closes)):
        body=highs[i]-lows[i]
        if body<=0:continue
        lw=lows[i];up=highs[i];cl=closes[i];op=closes[i-1]
        lb_body=min(op,cl)-lw;ub_body=up-max(op,cl)
        ema=sum(closes[i-tr+1:i+1])/tr
        if lb_body>body*wr and cl>ema:out[i]=1
        elif ub_body>body*wr and cl<ema:out[i]=-1
    return out