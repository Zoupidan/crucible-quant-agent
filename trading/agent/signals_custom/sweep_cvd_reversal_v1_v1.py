def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);vm=float(p['vol_mult']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        body=abs(closes[i]-closes[i-1])
        if body<=0:continue
        spike_high=max(highs[i-lb:i]);spike_low=min(lows[i-lb:i])
        dn=(closes[i]-min(closes[i],closes[i-1]))/body;up=(max(closes[i],closes[i-1])-closes[i])/body
        avg_v=sum(volumes[max(0,i-20):i])/max(1,min(20,i));div=cvd_norm[i]-cvd_norm[max(0,i-5)]
        if dn>=wr and closes[i]>closes[i-1] and closes[i]>spike_low and abs(div)>0.01 and volumes[i]>avg_v*vm:out[i]=1
        elif up>=wr and closes[i]<closes[i-1] and closes[i]<spike_high and abs(div)>0.01 and volumes[i]>avg_v*vm:out[i]=-1
    return out