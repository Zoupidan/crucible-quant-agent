def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);shift_lb=int(p['shift_window']);out=[0]*len(closes)
    for i in range(lb+shift_lb,len(closes)):
        mom_prev=(closes[i-shift_lb]-closes[i-lb])/(closes[i-lb]+1e-9)
        mom_now=(closes[i]-closes[i-shift_lb])/(closes[i-shift_lb]+1e-9)
        if mom_prev<-0.02 and mom_now>0.01 and closes[i]>closes[i-1]:out[i]=1
        elif mom_prev>0.02 and mom_now<-0.01 and closes[i]<closes[i-1]:out[i]=-1
    return out