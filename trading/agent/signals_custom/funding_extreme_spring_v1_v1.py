def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=p.get('lb',24);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        if p.get('funding',[]) and p['funding'][i]<p.get('fund_thr',-0.02) and lows[i]==min(lows[i-lb:i+1]):
            body=max(closes[i]-closes[i-1],0.001)
            if (lows[i]-min(closes[i],closes[i-1]))>body*p.get('wick_ratio',3):
                out[i]=1
    return out