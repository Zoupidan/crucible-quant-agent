def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['basis_lb']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        pbasis=cvd_norm[i-lb:i+1]
        if pbasis[-1]<min(pbasis) and closes[i]>closes[i-lb]:
            out[i]=1
    return out