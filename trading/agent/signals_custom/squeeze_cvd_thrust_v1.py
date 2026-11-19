def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    sw = int(p['squeeze_win']); lw = int(p['base_win']); thr = float(p['cvd_thr']); out = [0]*len(closes)
    for i in range(max(sw,lw), len(closes)):
        s = closes[i-sw:i+1]; m = sum(s)/sw
        ss = sum((c-m)**2 for c in s)**0.5
        b = closes[i-lw:i+1]; mb = sum(b)/lw
        sb = sum((c-mb)**2 for c in b)**0.5
        if sb <= 0: continue
        if ss < sb*0.6:
            if closes[i] > highs[i-1] and cvd_norm[i] > thr: out[i] = 1
            elif closes[i] < lows[i-1] and cvd_norm[i] < -thr: out[i] = -1
    return out