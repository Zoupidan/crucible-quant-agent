def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    s=int(p['squeeze']);e=int(p['expand']);thr=float(p['thr']);out=[0]*len(closes)
    for i in range(e,len(closes)):
        a=closes[i-s:i+1];b=closes[i-e:i+1]
        ma=sum(a)/len(a);mb=sum(b)/len(b)
        va=sum((x-ma)**2 for x in a)/len(a);vb=sum((x-mb)**2 for x in b)/len(b)
        if vb<=0 or va>=vb*thr:continue
        if closes[i]>closes[i-1] and taker_delta[i]>0:out[i]=1
        elif closes[i]<closes[i-1] and taker_delta[i]<0:out[i]=-1
    return out