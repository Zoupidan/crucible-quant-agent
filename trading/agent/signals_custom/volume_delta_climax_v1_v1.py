def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    vol_lb=int(p['vol_lb']);td_lb=int(p['td_lb']);z_thr=float(p['z_thr']);out=[0]*len(closes)
    for i in range(max(vol_lb,td_lb),len(closes)):
        avg_vol=sum(volumes[i-vol_lb:i])/vol_lb;vol_std=(sum((v-avg_vol)**2 for v in volumes[i-vol_lb:i])/vol_lb)**0.5
        avg_td=sum(taker_delta[i-td_lb:i])/td_lb;td_std=(sum((td-avg_td)**2 for td in taker_delta[i-td_lb:i])/td_lb)**0.5
        if vol_std<=0 or td_std<=0:continue
        vol_z=(volumes[i]-avg_vol)/vol_std;td_z=(taker_delta[i]-avg_td)/td_std
        if vol_z>z_thr and td_z>z_thr and closes[i]<closes[i-1]:out[i]=1
        elif vol_z>z_thr and td_z<-z_thr and closes[i]>closes[i-1]:out[i]=-1
    return out