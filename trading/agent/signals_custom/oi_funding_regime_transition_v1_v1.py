def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=len(closes);op=int(p['op']);fp=int(p['fp']);th=float(p['th']);out=[0]*n
    for i in range(max(op,fp),n):
        oi_chg=(p.get('oi_i',0)-p.get('oi_0',0))/max(p.get('oi_0',1),1e-9)
        f_chg=(p.get('funding_i',0)-p.get('funding_0',0))/max(fp,1)
        if abs(oi_chg)>th:
            if oi_chg<0 and f_chg>0 and closes[i]>closes[i-1]:out[i]=1
            elif oi_chg>0 and f_chg<0 and closes[i]<closes[i-1]:out[i]=-1
    return out