def signal(closes,highs,lows,volumes,p):
    m=int(p['mom']);n=int(p['n']);tr=float(p['trail']);out=[0]*len(closes)
    pos=0;ext=0.0
    for i in range(max(n,m)+1,len(closes)):
        if pos==0:
            arng=sum((highs[j]-lows[j])/closes[j] for j in range(i-n,i))/n
            rng=(highs[i]-lows[i])/closes[i]
            if rng>1.5*arng:
                ret=closes[i]/closes[i-m]-1.0
                if ret>0.02:pos=1;ext=closes[i]
                elif ret<-0.02:pos=-1;ext=closes[i]
        else:
            if pos==1:
                ext=max(ext,closes[i])
                if closes[i]<ext*(1.0-tr):pos=0
            else:
                ext=min(ext,closes[i])
                if closes[i]>ext*(1.0+tr):pos=0
        out[i]=pos
    return out