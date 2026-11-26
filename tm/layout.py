import math
import tiles as T
def fit_zoom(lls, inner_w, inner_h, ts=256, z0=15):
    xs = [T.wx(lon, z0, ts) for lat, lon in lls]; ys = [T.wy(lat, z0, ts) for lat, lon in lls]
    w = max(xs) - min(xs) or 1; h = max(ys) - min(ys) or 1
    s = min(inner_w / w, inner_h / h)
    z = z0 + math.log2(s)
    cx = (max(xs) + min(xs)) / 2; cy = (max(ys) + min(ys)) / 2
    n = 2 ** z0 * ts
    lon = cx / n * 360 - 180
    lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * cy / n))))
    return z, (lat, lon)
def overlap(a, b, m=6):
    return not (a[2] + m <= b[0] or b[2] + m <= a[0] or a[3] + m <= b[1] or b[3] + m <= a[1])
def slots(MW, MH, w, h, pad, gap, reserved):
    out = []
    def row(y):
        n = int((MW - 2 * pad + gap) // (w + gap)); sp = (MW - 2 * pad - n * w) / max(1, n - 1) if n > 1 else 0
        for i in range(n): out.append((pad + i * (w + sp), y, pad + i * (w + sp) + w, y + h))
    row(pad); row(MH - pad - h)
    top, bot = pad + h + gap, MH - pad - h - gap
    n = int((bot - top + gap) // (h + gap))
    if n > 0:
        sp = (bot - top - n * h) / (n + 1)
        for i in range(n):
            y = top + sp + i * (h + sp)
            out.append((pad, y, pad + w, y + h)); out.append((MW - pad - w, y, MW - pad, y + h))
    return [s for s in out if not any(overlap(s, r, 2) for r in reserved)]
def assign(pins, sl):
    """Order-preserving cyclic matching of pins to slots by angle (no crossing leaders)."""
    if not pins: return []
    cx = sum(p[0] for p in pins) / len(pins); cy = sum(p[1] for p in pins) / len(pins)
    ang = lambda x, y: math.atan2(y - cy, x - cx)
    pi = sorted(range(len(pins)), key=lambda i: ang(*pins[i]))
    sc = [((s[0] + s[2]) / 2, (s[1] + s[3]) / 2) for s in sl]
    si = sorted(range(len(sl)), key=lambda j: ang(*sc[j]))
    P, S = len(pi), len(si)
    assert S >= P, f'not enough slots {S} for {P}'
    def dist(i, j):
        p = pins[i]; s = sl[j]
        nx = min(max(p[0], s[0]), s[2]); ny = min(max(p[1], s[1]), s[3])
        return math.hypot(p[0] - nx, p[1] - ny) + 0.15 * math.hypot(p[0] - sc[j][0], p[1] - sc[j][1])
    best = None
    for rot in range(S):
        ss = si[rot:] + si[:rot]
        INF = 1e18
        D = [[INF] * (S + 1) for _ in range(P + 1)]
        for j in range(S + 1): D[0][j] = 0
        for a in range(1, P + 1):
            for j in range(1, S + 1):
                D[a][j] = min(D[a][j - 1], D[a - 1][j - 1] + dist(pi[a - 1], ss[j - 1]))
        if best is None or D[P][S] < best[0]:
            res = {}; a, j = P, S
            while a > 0:
                if D[a][j] == D[a][j - 1] and j > a: j -= 1
                else: res[pi[a - 1]] = sl[ss[j - 1]]; a -= 1; j -= 1
            best = (D[P][S], res)
    return [best[1][i] for i in range(len(pins))]
def tag_place(x, y, text, fs, avoid, MW, MH, prefer):
    w = len(text) * fs * .56 + 30; h = fs * 1.1 + 16
    cands = {'r': (x + 18, y - 40 - h / 2 + 10), 'l': (x - 18 - w, y - 40 - h / 2 + 10), 't': (x - w / 2, y - 48 - h), 'b': (x - w / 2, y + 8)}
    order = [prefer] + [k for k in 'rltb' if k != prefer]
    for k in order:
        bx, by = cands[k]; b = (bx, by, bx + w, by + h)
        if b[0] < 8 or b[1] < 8 or b[2] > MW - 8 or b[3] > MH - 8: continue
        if any(overlap(b, o, 4) for o in avoid): continue
        return b
    return None
def _anchor(p, s):
    return (min(max(p[0], s[0] + 16), s[2] - 16), min(max(p[1] - 18, s[1] + 16), s[3] - 30))
def _cross(a, b, c, d):
    def o(p, q, r): return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return (o(a, b, c) * o(a, b, d) < 0) and (o(c, d, a) * o(c, d, b) < 0)
def untangle(pins, boxes, free=()):
    """2-opt: swap slots of crossing leaders; also try moving to free slots."""
    boxes = list(boxes)
    for _ in range(60):
        changed = False
        for i in range(len(pins)):
            for j in range(i + 1, len(pins)):
                a1, a2 = (pins[i][0], pins[i][1] - 18), _anchor(pins[i], boxes[i])
                b1, b2 = (pins[j][0], pins[j][1] - 18), _anchor(pins[j], boxes[j])
                if _cross(a1, a2, b1, b2):
                    boxes[i], boxes[j] = boxes[j], boxes[i]; changed = True
        if not changed: break
    return boxes
