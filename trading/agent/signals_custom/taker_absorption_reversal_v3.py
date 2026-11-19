def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);td_th=float(p['td_thresh']);cv_th=float(p['cv_thresh']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        td_sum=sum(taker_delta[i-lb:i]);cv_now=cvd_norm[i];cv_prev=cvd_norm[i-1]
        px_chg=closes[i]-closes[i-lb]
        if px_chg>0 and td_sum<-td_th and cv_now<cv_prev and cv_now<-cv_th:out[i]=-1
        elif px_chg<0 and td_sum>td_th and cv_now>cv_prev and cv_now>cv_th:out[i]=1
    return out