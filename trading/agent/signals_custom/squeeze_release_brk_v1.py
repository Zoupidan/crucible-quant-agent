def signal(closes,highs,lows,volumes,p):
    lb=int(p['squeeze_n']);en=int(p['exp_n']);mult=float(p['mult']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        m=sum(closes[i-lb:i])/lb;sd=(sum((c-m)**2 for c in closes[i-lb:i])/lb)**0.5
        u=m+mult*sd;l=m-mult*sd
        if closes[i]>u and closes[i]>max(closes[i-en:i]):out[i]=1
        elif closes[i]<l and closes[i]<min(closes[i-en:i]):out[i]=-1
    return out