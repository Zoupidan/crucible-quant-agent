def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    roc=int(p['roc_len']); vl=int(p['vol_len']); vm=float(p['vol_mult']); rt=float(p['roc_thr']); ct=float(p['cvd_thr']); out=[0]*len(closes)
    for i in range(roc+vl, len(closes)):
        vw=volumes[i-vl:i]; av=sum(vw)/vl
        chg=(closes[i]-closes[i-roc])/closes[i-roc]
        if volumes[i]>av*vm:
            if chg>rt and taker_delta[i]>0 and cvd_norm[i]>ct: out[i]=1
            elif chg<-rt and taker_delta[i]<0 and cvd_norm[i]<-ct: out[i]=-1
    return out