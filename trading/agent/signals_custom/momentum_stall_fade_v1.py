def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);rsi_lb=int(p['rsi_period']);out=[0]*len(closes)
    for i in range(max(lb,rsi_lb)+1,len(closes)):
        peak=max(highs[i-lb:i]);trough=min(lows[i-lb:i])
        if highs[i]>=peak*0.998:
            gains=[];losses=[]
            for j in range(i-rsi_lb,i):
                d=closes[j]-closes[j-1]
                if d>0:gains.append(d)
                else:losses.append(abs(d))
            avg_g=sum(gains)/rsi_lb if gains else 0
            avg_l=sum(losses)/rsi_lb if losses else 0
            if avg_l<=0:rsi=100
            else:rsi=100-100/(1+avg_g/avg_l)
            if rsi>65:out[i]=-1
        elif lows[i]<=trough*1.002:
            gains=[];losses=[]
            for j in range(i-rsi_lb,i):
                d=closes[j]-closes[j-1]
                if d>0:gains.append(d)
                else:losses.append(abs(d))
            avg_g=sum(gains)/rsi_lb if gains else 0
            avg_l=sum(losses)/rsi_lb if losses else 0
            if avg_l<=0:rsi=100
            else:rsi=100-100/(1+avg_g/avg_l)
            if rsi<35:out[i]=1
    return out