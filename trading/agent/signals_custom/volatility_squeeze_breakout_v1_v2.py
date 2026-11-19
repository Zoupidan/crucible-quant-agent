def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['pct_bb_thr']);vm=float(p['vol_mult']);cvd_t=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        cl=closes[i-lb:i+1];mn=sum(cl)/len(cl);vr=sum((x-mn)**2 for x in cl)/len(cl)
        sd=vr**0.5;bb_up=mn+2*sd;bb_dn=mn-2*sd
        pct_bb=(bb_up-bb_dn)/mn if mn>0 else 0
        mv=sum(volumes[i-lb:i+1])/lb;sv=sum((x-mv)**2 for x in volumes[i-lb:i+1])/lb
        stdv=sv**0.5
        if stdv>0 and mv>0 and pct_bb<thr and volumes[i]>mv*vm:
            if cvd_norm[i]>cvd_t:out[i]=1
            elif cvd_norm[i]<-cvd_t:out[i]=-1
    return out