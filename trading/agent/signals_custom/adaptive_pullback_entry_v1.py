def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);atr_lb=int(p['atr_lb']);out=[0]*len(closes)
    for i in range(max(lb,atr_lb),len(closes)):
        atr=sum(abs(highs[j]-lows[j]) for j in range(i-atr_lb,i))/atr_lb
        ma=sum(closes[i-lb:i])/lb
        if closes[i]>ma and closes[i-1]<ma and (ma-closes[i-1])>=atr*float(p['pullback_mult']):
            out[i]=1
        elif closes[i]<ma and closes[i-1]>ma and (closes[i-1]-ma)>=atr*float(p['pullback_mult']):
            out[i]=-1
    return out