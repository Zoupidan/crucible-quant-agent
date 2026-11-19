def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);abs_lb=int(p['absorb_lookback']);n=len(closes);out=[0]*n
    for i in range(lb+abs_lb+5,n):
        prev_h=max(highs[i-lb:i]);prev_l=min(lows[i-lb:i])
        absorb_range=range(i-abs_lb,i)
        avg_vol=sum(volumes[j] for j in absorb_range)/abs_lb
        count_touches=sum(1 for j in absorb_range if abs(highs[j]-prev_h)/prev_h<0.003 or abs(lows[j]-prev_l)/prev_l<0.003)
        if count_touches<3:continue
        if closes[i]>prev_h and closes[i-1]<=prev_h and volumes[i]>avg_vol*1.3 and cvd_norm[i]>0:out[i]=1
        elif closes[i]<prev_l and closes[i-1]>=prev_l and volumes[i]>avg_vol*1.3 and cvd_norm[i]<0:out[i]=-1
    return out