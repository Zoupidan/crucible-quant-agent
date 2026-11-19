def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);dth=float(p['div_thr'])
    out=[0]*len(closes)
    for i in range(n,len(closes)):
        sh=highs[i-n:i+1];sl=lows[i-n:i+1];sc=cvd_norm[i-n:i+1]
        hh=max(sh);ll=min(sl);ih=sh.index(hh);il=sl.index(ll)
        if highs[i]>=hh and sc[ih]-cvd_norm[i]>dth and closes[i]<closes[i-1]:out[i]=-1
        elif lows[i]<=ll and cvd_norm[i]-sc[il]>dth and closes[i]>closes[i-1]:out[i]=1
    return out