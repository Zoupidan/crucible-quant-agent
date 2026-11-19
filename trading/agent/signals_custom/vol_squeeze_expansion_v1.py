def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);sr=float(p['squeeze_ratio']);em=float(p['expand_mult']);out=[0]*len(closes)
    for i in range(lb*2,len(closes)):
        r=[abs(closes[j]-closes[j-1]) for j in range(i-lb,i)]
        m=sum(r)/lb;sd=math.sqrt(sum((x-m)**2 for x in r)/lb)
        rp=[abs(closes[j]-closes[j-1]) for j in range(i-2*lb,i-lb)]
        mp=sum(rp)/lb;sdp=math.sqrt(sum((x-mp)**2 for x in rp)/lb)
        if sd<sdp*sr and abs(closes[i]-closes[i-1])>m*em:out[i]=1 if closes[i]>closes[i-1] else -1
    return out