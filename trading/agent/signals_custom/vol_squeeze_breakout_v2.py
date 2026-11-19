def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    w=int(p['window']);mult=float(p['mult']);ct=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(2*w,len(closes)):
        win=closes[i-w:i];m=sum(win)/len(win)
        var=sum((x-m)*(x-m) for x in win)/len(win);sd=var**0.5
        win2=closes[i-2*w:i-w];m2=sum(win2)/len(win2)
        var2=sum((x-m2)*(x-m2) for x in win2)/len(win2);sd2=var2**0.5
        if sd2<=0:continue
        if sd<sd2*0.6:
            up=m+mult*sd;dn=m-mult*sd
            if closes[i]>up and cvd_norm[i]>ct:out[i]=1
            elif closes[i]<dn and cvd_norm[i]<-ct:out[i]=-1
    return out