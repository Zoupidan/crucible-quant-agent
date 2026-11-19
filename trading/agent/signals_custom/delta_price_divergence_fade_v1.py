def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['div_lb']);min_move=float(p['min_price_move']);delta_corr_thr=float(p['delta_corr'])
    out=[0]*len(closes);n=len(closes)
    for i in range(lb+2,n):
        price_chg=(closes[i]-closes[i-lb])/closes[i-lb] if closes[i-lb]>0 else 0
        delta_chg=taker_delta[i]-taker_delta[i-lb]
        price_dir=1 if price_chg>min_move else (-1 if price_chg<-min_move else 0)
        delta_dir=1 if delta_chg>0 else (-1 if delta_chg<0 else 0)
        cum_delta=sum(taker_delta[j] for j in range(i-lb,i+1))
        delta_slope=cum_delta/lb
        cvd_trend=cvd_norm[i]-cvd_norm[i-lb] if i-lb>=0 else 0
        if price_dir==1 and delta_dir==-1 and delta_slope<0 and cvd_trend<0:out[i]=-1
        elif price_dir==-1 and delta_dir==1 and delta_slope>0 and cvd_trend>0:out[i]=1
    return out