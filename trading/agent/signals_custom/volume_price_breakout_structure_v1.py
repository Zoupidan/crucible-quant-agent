def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);br=int(p['breakout_bars']);vm=float(p['vol_mult']);out=[0]*len(closes)
    for i in range(lb+br,len(closes)):
        range_high=max(highs[i-lb-br:i-br])
        range_low=min(lows[i-lb-br:i-br])
        if range_high<=range_low:continue
        vol_avg=sum(volumes[i-lb:i])/lb
        if closes[i]>range_high and closes[i-1]<=range_high and volumes[i]>vol_avg*vm:out[i]=1
        elif closes[i]<range_low and closes[i-1]>=range_low and volumes[i]>vol_avg*vm:out[i]=-1
    return out