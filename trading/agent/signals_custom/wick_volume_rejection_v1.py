def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);vr=float(p['vol_ratio']);ntr=float(p['wick_len_thresh']);cdt=float(p['cvd_thr']);out=[0]*len(closes); w=lb+1
    vs=[0.0]*len(closes); s=sum(volumes[:w]); vs[w-1]=s/w
    for i in range(w,len(closes)): s=s+volumes[i]-volumes[i-w]; vs[i]=s/w
    for i in range(w,len(closes)):
        body=highs[i]-lows[i]; c0=closes[i-1]; ref=max(c0,closes[i])
        if body<1e-12:continue
        lwb=min(c0,closes[i])-lows[i]; upb=highs[i]-ref
        if lwb>body*wr and lwb>ntr and closes[i]>c0 and closes[i]>closes[i-lb]:out[i]=1
        else:
            upb2=highs[i]-max(c0,closes[i]); lwb2=min(c0,closes[i])-lows[i]
            if upb2>body*wr and upb2>ntr and closes[i]<c0 and closes[i]<closes[i-lb]:out[i]=-1
    return out