def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);div=int(p['div_window']);out=[0]*len(closes)
    for i in range(lb+div,len(closes)):
        price_chg=(closes[i]-closes[i-lb])/closes[i-lb]
        cvd_chg=cvd_norm[i]-cvd_norm[i-lb]
        div_val=price_chg*cvd_chg
        if abs(div_val)>p['div_thr'] and cvd_chg*price_chg<0:
            if cvd_norm[i]>cvd_norm[i-div] and closes[i]<closes[i-lb]:out[i]=1
            elif cvd_norm[i]<cvd_norm[i-div] and closes[i]>closes[i-lb]:out[i]=-1
    return out