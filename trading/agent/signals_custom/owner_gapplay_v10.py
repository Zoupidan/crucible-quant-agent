def signal(closes, highs, lows, volumes, p):
    g=float(p['gap_min']); out=[0]*len(closes)
    for i in range(1,len(closes)):
        gap=closes[i]/closes[i-1]-1.0
        out[i]= 1 if gap>g else (-1 if gap<-g else 0)
    return out