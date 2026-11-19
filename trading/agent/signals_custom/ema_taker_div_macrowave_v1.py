def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    emal=int(p['emal']);emaf=int(p['emas']);div=float(p['div_thr'])
    out=[0]*len(closes)
    ema_slow=[closes[0]]*len(closes);ema_fast=[closes[0]]*len(closes)
    for i in range(1,len(closes)):
        a=2.0/(emal+1);b=2.0/(emaf+1)
        ema_slow[i]=a*closes[i]+(1-a)*ema_slow[i-1];ema_fast[i]=b*closes[i]+(1-b)*ema_fast[i-1]
    for i in range(max(emal,emaf),len(closes)):
        if ema_fast[i]>ema_slow[i] and ema_fast[i-1]<=ema_slow[i-1] and taker_delta[i]>div*abs(volumes[i]):out[i]=1
        elif ema_fast[i]<ema_slow[i] and ema_fast[i-1]>=ema_slow[i-1] and taker_delta[i]<-div*abs(volumes[i]):out[i]=-1
    return out