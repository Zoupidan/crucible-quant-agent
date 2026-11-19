def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lb']);cs=float(p['cs']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        win=taker_delta[i-lb:i+1]
        sm=sum(win)/lb;sx=sum(abs(x-sm) for x in win)/lb
        if abs(taker_delta[i])>lb and sx>cs and closes[i]>closes[i-lb]:out[i]=1
        elif abs(taker_delta[i])>lb and sx>cs and closes[i]<closes[i-lb]:out[i]=-1
    return out