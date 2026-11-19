def signal(closes,highs,lows,volumes,p):
    n=len(closes);si=int(p['slow_period']);fa=int(p['fast_period']);vt=float(p['vol_threshold']);out=[0]*n
    for i in range(si+fa+1,n):
        slow_mv=(closes[i]-closes[i-si])/closes[i-si]*100;fast_mv=(closes[i]-closes[i-fa])/closes[i-fa]*100
        slow_vol=sum(volumes[max(0,i-si):i])/si;fast_vol=sum(volumes[max(0,i-fa):i])/fa
        if slow_vol>0:vr=fast_vol/slow_vol
        else:vr=1.0
        if fast_mv>0 and slow_mv<0 and vr>vt:out[i]=1
        elif fast_mv<0 and slow_mv>0 and vr>vt:out[i]=-1
    return out