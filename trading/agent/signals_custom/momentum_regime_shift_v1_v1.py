def signal(closes,highs,lows,volumes,p):
    fast=int(p['fast_period']);slow=int(p['slow_period']);threshold=float(p['threshold']);out=[0]*len(closes)
    for i in range(slow,len(closes)):
        fast_ma=sum(closes[i-fast:i])/fast
        slow_ma=sum(closes[i-slow:i])/slow
        momentum=(fast_ma-slow_ma)/slow_ma if slow_ma>0 else 0
        prev_momentum=0
        if i>slow:
            prev_fast=sum(closes[i-fast-1:i-1])/fast
            prev_slow=sum(closes[i-slow-1:i-1])/slow
            prev_momentum=(prev_fast-prev_slow)/prev_slow if prev_slow>0 else 0
        if momentum>threshold and prev_momentum<=threshold:out[i]=1
        elif momentum<-threshold and prev_momentum>=-threshold:out[i]=-1
    return out