def signal(closes,highs,lows,volumes,p):
    n=int(p['bb_period']);mult=float(p['bb_mult']);vol_mult=float(p['vol_mult']);out=[0]*len(closes)
    for i in range(n,len(closes)):
        closes_win=closes[i-n:i]
        avg=sum(closes_win)/n
        std=(sum((x-avg)**2 for x in closes_win)/n)**0.5
        upper=avg+mult*std;lower=avg-mult*std
        bw=(upper-lower)/avg if avg>0 else 0
        prev_bw=0
        if i>n:
            prev_closes=closes[i-n-1:i-1]
            prev_avg=sum(prev_closes)/n
            prev_std=(sum((x-prev_avg)**2 for x in prev_closes)/n)**0.5
            prev_upper=prev_avg+mult*prev_std;prev_lower=prev_avg-mult*prev_std
            prev_bw=(prev_upper-prev_lower)/prev_avg if prev_avg>0 else 0
        if bw<prev_bw*0.8 and closes[i]>upper and volumes[i]>volumes[i-1]*vol_mult:out[i]=1
        elif bw<prev_bw*0.8 and closes[i]<lower and volumes[i]>volumes[i-1]*vol_mult:out[i]=-1
    return out