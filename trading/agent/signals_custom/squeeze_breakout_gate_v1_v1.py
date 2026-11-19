def signal(closes,highs,lows,volumes,p):
    lb=int(p['bb_period']);n=len(closes);out=[0]*n
    for i in range(lb,n):
        s=closes[i-lb:i]
        mean=sum(s)/lb
        std=(sum((x-mean)**2 for x in s)/lb)**0.5
        bw=std/mean if mean>0 else 0
        prev_bw=0
        if i>=lb+20:
            ps=closes[i-lb-20:i-20]
            pm=sum(ps)/lb
            pst=(sum((x-pm)**2 for x in ps)/lb)**0.5
            prev_bw=pst/pm if pm>0 else 0
        if prev_bw>0 and bw<prev_bw*0.65:
            if closes[i]>closes[i-1] and closes[i]>mean+2*std:out[i]=1
            elif closes[i]<closes[i-1] and closes[i]<mean-2*std:out[i]=-1
    return out