def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);div_th=float(p['div_thresh']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        cv_chg=cvd_norm[i]-cvd_norm[i-lb];td_chg=sum(taker_delta[i-lb:i])
        px_chg=closes[i]-closes[i-lb]
        if px_chg>0 and cv_chg<-div_th and td_chg<-div_th:out[i]=-1
        elif px_chg<0 and cv_chg>div_th and td_chg>div_th:out[i]=1
    return out