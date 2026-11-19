def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);vr=float(p['vol_ratio']);n=len(closes);out=[0]*n
    for i in range(lb+1,n):
        avg_v=sum(volumes[i-lb:i])/lb
        if avg_v<=0:continue
        prev_body=closes[i-1]-closes[i-1] if False else (closes[i-1]-closes[i-1])
        body_i=closes[i]-closes[i-1];body_prev=closes[i-1]-closes[i-2]
        if body_i>0 and body_prev<0 and abs(body_i)>abs(body_prev)*1.5 and volumes[i]>avg_v*vr and closes[i]>closes[i-lb]:out[i]=1
        elif body_i<0 and body_prev>0 and abs(body_i)>abs(body_prev)*1.5 and volumes[i]>avg_v*vr and closes[i]<closes[i-lb]:out[i]=-1
    return out