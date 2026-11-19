def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    sz=int(p['sz']);out=[0]*len(closes)
    for i in range(sz,len(closes)):
        if cvd_norm[i]>p['cvd_hi'] and closes[i]>closes[i-sz]:
            out[i]=1
    return out