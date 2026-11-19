def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);ct=float(p['climax_thresh']);rd=float(p['reversal_decline']);maxh=int(p['max_hold']);out=[0]*len(closes)
    for i in range(lb+2,len(closes)):
        avg_v=sum(volumes[i-j] for j in range(lb))/lb
        rng=highs[i]-lows[i]
        if rng<=0:continue
        if volumes[i]>avg_v*ct and closes[i-1]>closes[i]:
            for k in range(1,min(maxh+1,len(closes)-i)):
                if volumes[i+k]<volumes[i]*rd and closes[i+k]<closes[i+k-1]:out[i+k]=-1
            out[i]=-1
        elif volumes[i]>avg_v*ct and closes[i-1]<closes[i]:
            for k in range(1,min(maxh+1,len(closes)-i)):
                if volumes[i+k]<volumes[i]*rd and closes[i+k]>closes[i+k-1]:out[i+k]=1
            out[i]=1
    return out