def signal(closes, highs, lows, volumes, p):
    w = int(p.get('w', 5))
    out = [0] * len(closes)
    for i in range(w, len(closes)):
        if closes[i] > closes[i-w]:
            out[i] = 1
        elif closes[i] < closes[i-w]:
            out[i] = -1
    return out