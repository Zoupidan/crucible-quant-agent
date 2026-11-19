def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);vpc=float(p['vol_spike']);out=[0]*len(closes)
    for i in range(lb+3,len(closes)):
        avg_v=sum(volumes[i-lb:i])/lb
        if avg_v<=0:continue
        peak_v=max(volumes[i-2:i+1])
        drop_r=(peak_v-volumes[i])/peak_v if peak_v>0 else 0
        rng=highs[i]-lows[i]
        if rng<=0:continue
        body=abs(closes[i]-closes[i-1])
        if peak_v>avg_v*vpc and drop_r>0.3:
            if closes[i]<closes[i-1] and body>rng*0.5:out[i]=-1
            elif closes[i]>closes[i-1] and body>rng*0.5:out[i]=1
    return out