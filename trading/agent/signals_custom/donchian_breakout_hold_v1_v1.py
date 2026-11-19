def signal(closes,highs,lows,volumes,p):
    n=int(p['n']);hold=int(p['hold']);vr=float(p['vol_ratio']);out=[0]*len(closes)
    pos=0;age=0;entry=0.0
    for i in range(n+1,len(closes)):
        if pos==0:
            vavg=sum(volumes[i-n:i])/n
            if volumes[i]<=vr*vavg:
                continue
            hh=max(highs[i-n:i]);ll=min(lows[i-n:i])
            if closes[i]>hh:pos=1;age=0;entry=closes[i]
            elif closes[i]<ll:pos=-1;age=0;entry=closes[i]
        else:
            age+=1
            stop=entry*(0.97 if pos==1 else 1.03)
            if age>=hold or (pos==1 and closes[i]<stop) or (pos==-1 and closes[i]>stop):pos=0
        out[i]=pos
    return out