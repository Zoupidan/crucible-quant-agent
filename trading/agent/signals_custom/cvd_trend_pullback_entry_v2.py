def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    trend_lb=int(p['trend_lb']);pull_lb=int(p['pull_lb']);cv_th=float(p['cv_thresh']);td_th=float(p['td_thresh']);out=[0]*len(closes)
    for i in range(trend_lb+pull_lb,len(closes)):
        cv_trend=sum(cvd_norm[i-trend_lb:i])/trend_lb
        if abs(cv_trend)<cv_th:continue
        td_pull=sum(taker_delta[i-pull_lb:i])
        if cv_trend>0 and td_pull<-td_th and cvd_norm[i]>cvd_norm[i-1]:out[i]=1
        elif cv_trend<0 and td_pull>td_th and cvd_norm[i]<cvd_norm[i-1]:out[i]=-1
    return out