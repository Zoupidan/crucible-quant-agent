def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    trend_lb=int(p['trend_lb']);exh_lb=int(p['exh_lb']);div_thr=float(p['div_thr']);out=[0]*len(closes)
    for i in range(max(trend_lb,exh_lb),len(closes)):
        price_chg=closes[i]-closes[i-trend_lb]
        cvd_chg=cvd_norm[i]-cvd_norm[i-trend_lb]
        recent_cvd_slope=sum(cvd_norm[i-exh_lb+1:i+1])/exh_lb-cvd_norm[i-exh_lb]
        if price_chg>0 and cvd_chg>0 and recent_cvd_slope<-div_thr:out[i]=-1
        elif price_chg<0 and cvd_chg<0 and recent_cvd_slope>div_thr:out[i]=1
    return out