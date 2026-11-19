def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);st=float(p['surge_thresh']);out=[0]*len(closes)
    for i in range(lb+1,len(closes)):
        delta_sum=sum(taker_delta[i-lb:i])/lb
        delta_var=sum((taker_delta[j]-delta_sum)**2 for j in range(i-lb,i))/lb
        delta_std=delta_var**0.5
        if delta_std<=0:continue
        z_score=(taker_delta[i-1]-delta_sum)/delta_std
        if z_score>st and closes[i-1]>closes[i-2] and closes[i]<closes[i-1]:out[i]=-1
        elif z_score<-st and closes[i-1]<closes[i-2] and closes[i]>closes[i-1]:out[i]=1
    return out