def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);exh_thr=float(p['exhaustion_thr']);reclaim=float(p['reclaim_pct'])
    out=[0]*len(closes);n=len(closes)
    for i in range(lb+1,n):
        if volumes[i]<=0:continue
        taker_ratio=abs(taker_delta[i])/volumes[i] if volumes[i]>0 else 0
        price_dir=1 if closes[i]>closes[i-1] else -1
        delta_dir=1 if taker_delta[i]>0 else -1
        prev_high=max(highs[i-lb:i]);prev_low=min(lows[i-lb:i])
        rng=prev_high-prev_low
        if rng<=0:continue
        reclaim_dist=rng*reclaim
        if price_dir==1 and delta_dir==-1 and taker_ratio>exh_thr:
            if closes[i]<prev_low+reclaim_dist and closes[i]>closes[i-1]:out[i]=1
        elif price_dir==-1 and delta_dir==1 and taker_ratio>exh_thr:
            if closes[i]>prev_high-reclaim_dist and closes[i]<closes[i-1]:out[i]=-1
    return out