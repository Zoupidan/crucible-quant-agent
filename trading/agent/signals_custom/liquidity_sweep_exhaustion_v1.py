def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['sweep_lookback']);trig=float(p['exhaustion_thresh']);wt=float(p['weight_cvd']);oc=int(p['cooldown']);n=len(closes);out=[0]*n
    for i in range(lb+1,n):
        if i<oc:continue
        prev_low=min(lows[i-lb:i]);prev_high=max(highs[i-lb:i]);swl=prev_low>=highs[i] or lows[i]<=prev_low
        swh=prev_high<=lows[i] or highs[i]>=prev_high
        if not(swl or swh):continue
        if i<3:continue
        vc=(volumes[i]+volumes[i-1]+volumes[i-2])/3.0
        vs=vc/volumes[i-lb] if volumes[i-lb]>0 else 0
        cd=abs(cvd_norm[i]-cvd_norm[i-1]) if i>=1 else 0
        vdrop=vs<trig
        if swl and vdrop and cd<0.03 and closes[i]>lows[i]:
            if wt*cd+(1-wt)*(1-vs)<0.5:out[i]=1
        elif swh and vdrop and cd<0.03 and closes[i]<highs[i]:
            if wt*cd+(1-wt)*(1-vs)<0.5:out[i]=-1
    return out