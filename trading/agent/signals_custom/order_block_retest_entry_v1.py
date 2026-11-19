def signal(closes,highs,lows,volumes,p):
    n=len(closes);lb=int(p['lookback']);vrb=float(p['vol_ratio']);out=[0]*n
    for i in range(lb+2,n):
        body=highs[i-2]-lows[i-2];avg_v=sum(volumes[max(0,i-lb):i])/lb
        is_bull=abs(closes[i-2]-lows[i-2])>body*0.5
        if is_bull and volumes[i-2]>avg_v*vrb and lows[i]>=lows[i-2]*0.998 and closes[i]>closes[i-1]:out[i]=1
        elif not is_bull and abs(highs[i-2]-closes[i-2])>body*0.5 and volumes[i-2]>avg_v*vrb and highs[i]<=highs[i-2]*1.002 and closes[i]<closes[i-1]:out[i]=-1
    return out