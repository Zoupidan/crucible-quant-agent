def signal(closes,highs,lows,volumes,p):
    lb=int(p['squeeze_lookback']);vb=int(p['vol_breakout']);thr=float(p['squeeze_threshold']);out=[0]*len(closes)
    for i in range(max(lb,vb),len(closes)):
        hi=max(highs[i-lb:i]);lo=min(lows[i-lb:i]);avg_v=sum(volumes[i-vb:i])/vb
        if hi<=lo or avg_v<=0:continue
        bw=(hi-lo)/((hi+lo)/2)
        if bw<thr and volumes[i]>avg_v*1.5:
            if closes[i]>hi:out[i]=1
            elif closes[i]<lo:out[i]=-1
    return out