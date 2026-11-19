def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);vm=float(p['vol_mult']);rc=float(p['compress'])
    out=[0]*len(closes);vsum=0;hsum=0;lsum=0
    for i in range(len(closes)):
        vsum+=volumes[i];hsum+=highs[i];lsum+=lows[i]
        if i>=lb:
            vsum-=volumes[i-lb];hsum-=highs[i-lb];lsum-=lows[i-lb]
        if i<lb:continue
        vavg=vsum/lb;hav=hsum/lb;lav=lsum/lb
        if volumes[i]>vavg*vm and (highs[i]-lows[i])<(hav-lav)*rc:
            if cvd_norm[i]>0:out[i]=1
            elif cvd_norm[i]<0:out[i]=-1
    return out