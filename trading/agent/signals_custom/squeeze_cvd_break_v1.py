def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);sq=float(p['squeeze_ratio']);thr=float(p['cvd_thr']);out=[0]*len(closes)
    sdw=[]
    for i in range(lb,len(closes)):
        w=closes[i-lb:i+1];m=sum(w)/lb
        sd=(sum((x-m)**2 for x in w)/lb)**0.5
        sdw.append(sd)
        if len(sdw)>lb:sdw.pop(0)
        if len(sdw)<lb:continue
        if sdw[-1]<sdw[0]*sq:
            if closes[i]>closes[i-1] and cvd_norm[i]>thr:out[i]=1
            elif closes[i]<closes[i-1] and cvd_norm[i]<-thr:out[i]=-1
    return out