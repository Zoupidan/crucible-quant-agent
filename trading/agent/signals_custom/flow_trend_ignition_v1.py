def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    fast=int(p['fast']); slow=int(p['slow']); lb=int(p['lb']); cvd_thr=float(p['cvd_thr']); td_mult=float(p['td_mult'])
    n=len(closes); out=[0]*n
    for i in range(slow, n):
        fa=sum(closes[i-fast+1:i+1])/fast
        sa=sum(closes[i-slow+1:i+1])/slow
        td=sum(taker_delta[i-lb+1:i+1]); ad=sum(abs(taker_delta[j]) for j in range(i-lb+1,i+1))/lb
        if fa>sa and td>td_mult*ad*lb and cvd_norm[i]>cvd_thr: out[i]=1
        elif fa<sa and td<-td_mult*ad*lb and cvd_norm[i]<-cvd_thr: out[i]=-1
    return out