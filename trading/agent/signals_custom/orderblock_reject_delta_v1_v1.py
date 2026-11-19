def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['delta_thr']);out=[0]*len(closes)
    ob_mid=[0.0]*len(closes);ob_dir=[0]*len(closes)
    for i in range(2,len(closes)):
        chg=abs(closes[i]-closes[i-1]);ths=thr*sum(volumes[max(0,i-lb):i])/max(1,min(lb,i))
        if abs(taker_delta[i])>ths and chg>0:
            ob_mid[i]=(highs[i]+lows[i])/2;ob_dir[i]=1 if closes[i]>closes[i-1] else -1
        else:ob_mid[i]=ob_mid[i-1];ob_dir[i]=ob_dir[i-1]
    for i in range(3,len(closes)):
        if ob_dir[i-2]==1 and ob_mid[i-2]>0 and closes[i-1]<ob_mid[i-2] and closes[i]>ob_mid[i-2] and taker_delta[i]>0:out[i]=1
        elif ob_dir[i-2]==-1 and ob_mid[i-2]>0 and closes[i-1]>ob_mid[i-2] and closes[i]<ob_mid[i-2] and taker_delta[i]<0:out[i]=-1
    return out