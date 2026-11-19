def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    fast=int(p['fast_lb']);slow=int(p['slow_lb']);vol_mult=float(p['vol_mult'])
    out=[0]*len(closes);n=len(closes)
    for i in range(slow+1,n):
        if volumes[i]<=0 or volumes[i-1]<=0:continue
        vol_ratio=volumes[i]/(sum(volumes[max(0,i-slow):i])/slow) if slow>0 else 1
        fast_ma=sum(closes[i-fast:i])/fast
        slow_ma=sum(closes[i-slow:i])/slow
        prev_fast=sum(closes[i-fast-1:i-1])/fast
        prev_slow=sum(closes[i-slow-1:i-1])/slow
        fast_cross_up=prev_fast<=prev_slow and fast_ma>slow_ma
        fast_cross_dn=prev_fast>=prev_slow and fast_ma<slow_ma
        delta_momentum=taker_delta[i]-taker_delta[i-1] if i>0 else 0
        cvd_confirm_long=cvd_norm[i]>0.02
        cvd_confirm_short=cvd_norm[i]<-0.02
        if fast_cross_up and vol_ratio>vol_mult and delta_momentum>0 and cvd_confirm_long:out[i]=1
        elif fast_cross_dn and vol_ratio>vol_mult and delta_momentum<0 and cvd_confirm_short:out[i]=-1
    return out