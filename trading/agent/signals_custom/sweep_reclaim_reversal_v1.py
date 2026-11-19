def signal(closes, highs, lows, volumes, p):
    w = int(p['lookback'])
    vm = float(p['vol_mult'])
    hold_max = int(p['max_hold'])
    n = len(closes)
    out = [0] * n
    sv = [0.0] * (n + 1)
    for i in range(n):
        v = volumes[i] if volumes[i] > 0 else 0.0
        sv[i + 1] = sv[i] + v
    mx_v = []
    mx_i = []
    mn_v = []
    mn_i = []
    hx = 0
    nx = 0
    pos = 0
    hold = 0
    for i in range(n):
        if i > 0:
            hv = highs[i - 1]
            while len(mx_v) > hx and mx_v[-1] <= hv:
                mx_v.pop()
                mx_i.pop()
            mx_v.append(hv)
            mx_i.append(i - 1)
            lv = lows[i - 1]
            while len(mn_v) > nx and mn_v[-1] >= lv:
                mn_v.pop()
                mn_i.pop()
            mn_v.append(lv)
            mn_i.append(i - 1)
        cut = i - w
        while hx < len(mx_i) and mx_i[hx] < cut:
            hx += 1
        while nx < len(mn_i) and mn_i[nx] < cut:
            nx += 1
        if hx > 4096:
            del mx_v[:hx]
            del mx_i[:hx]
            hx = 0
        if nx > 4096:
            del mn_v[:nx]
            del mn_i[:nx]
            nx = 0
        rhi = mx_v[hx] if hx < len(mx_v) else None
        rlo = mn_v[nx] if nx < len(mn_v) else None
        if i >= w and rhi is not None and rlo is not None:
            vavg = (sv[i] - sv[i - w]) / float(w)
            mid = (rhi + rlo) / 2.0
            if pos == 0:
                if vavg > 0 and lows[i] < rlo and closes[i] > rlo and volumes[i] > vavg * vm:
                    pos = 1
                    hold = 0
                elif vavg > 0 and highs[i] > rhi and closes[i] < rhi and volumes[i] > vavg * vm:
                    pos = -1
                    hold = 0
            else:
                hold += 1
                done = (pos == 1 and closes[i] >= mid) or (pos == -1 and closes[i] <= mid)
                fail = (pos == 1 and closes[i] < rlo) or (pos == -1 and closes[i] > rhi)
                if done or fail or hold >= hold_max:
                    pos = 0
        out[i] = pos
    return out