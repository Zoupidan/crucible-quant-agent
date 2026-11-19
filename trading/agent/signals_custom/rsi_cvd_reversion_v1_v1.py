def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['rsi_len']); os=float(p['oversold']); thr=float(p['cvd_thr'])
    out=[0]*len(closes)
    for i in range(lb, len(closes)):
        g=0.0; l=0.0
        for j in range(i-lb+1,i+1):
            d=closes[j]-closes[j-1]
            if d>0: g+=d
            else: l+=-d
        rsi=100-100/(1+g/(l+1e-9))
        if rsi<os and taker_delta[i]>0 and cvd_norm[i]>thr: out[i]=1
        elif rsi>100-os and taker_delta[i]<0 and cvd_norm[i]<-thr: out[i]=-1
    return out