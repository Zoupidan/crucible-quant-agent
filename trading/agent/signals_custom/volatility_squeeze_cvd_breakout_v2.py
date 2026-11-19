def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    sq_lb=int(p['sq_lb']);br_lb=int(p['br_lb']);cv_th=float(p['cv_thresh']);td_th=float(p['td_thresh']);out=[0]*len(closes)
    for i in range(sq_lb+br_lb,len(closes)):
        rng=max(highs[i-sq_lb:i])-min(lows[i-sq_lb:i]);avg_rng=sum(max(highs[j]-lows[j],1e-9) for j in range(i-sq_lb,i))/sq_lb
        if rng/avg_rng>p['sq_ratio']:continue
        cv_now=cvd_norm[i];cv_prev=cvd_norm[i-1];td_now=taker_delta[i]
        if closes[i]>closes[i-1] and cv_now>cv_th and cv_now>cv_prev and td_now>td_th:out[i]=1
        elif closes[i]<closes[i-1] and cv_now<-cv_th and cv_now<cv_prev and td_now<-td_th:out[i]=-1
    return out