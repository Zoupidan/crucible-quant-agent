def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lb']);div=int(p['div']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        price_chg=closes[i]-closes[i-1]
        cvd_chg=cvd_norm[i]-cvd_norm[i-lb]
        if abs(price_chg)<0.01*closes[i] and abs(cvd_chg)>0.02 and i>=lb+div:
            if cvd_chg>0 and closes[i]<closes[i-div]:out[i]=-1
            elif cvd_chg<0 and closes[i]>closes[i+div] if i+div<len(closes) else 0:pass
            elif cvd_chg<0 and closes[i]>closes[i-div]:out[i]=1
    return out