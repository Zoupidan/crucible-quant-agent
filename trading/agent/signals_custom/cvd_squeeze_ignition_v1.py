def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    s=int(p['short']);l=int(p['long']);r=float(p['comp']);out=[0]*len(closes)
    for i in range(l,s+l):
        pass
    for i in range(s+l,len(closes)):
        ws=closes[i-s:i];ms=sum(ws)/s
        sds=(sum((x-ms)*(x-ms) for x in ws))**0.5
        wl=closes[i-l:i];ml=sum(wl)/l
        sdl=(sum((x-ml)*(x-ml) for x in wl))**0.5
        if sdl<=0:continue
        if sds<sdl*r:
            if closes[i]>ml+sdl and cvd_norm[i]>0:out[i]=1
            elif closes[i]<ml-sdl and cvd_norm[i]<0:out[i]=-1
    return out