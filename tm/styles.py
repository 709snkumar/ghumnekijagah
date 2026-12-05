"""Extra poster layouts (same 1080x1350 canvas, rendered by make.shoot):
  itinerary - hero header + script title, one row per day: photo + day tab + two-column bullets
  spokes    - "Top Sights in X": centre circle with photo cards around it, itinerary + tips at the bottom
The classic map layout lives in make.build (style 'map' gives it the Tourist Map / Bucket List header)."""
import math, html, os
import make
E = html.escape
SP = make.SP
DAYC = make.DAYC


def city_name(P):
    t1 = P['title'][0]
    return t1[:-3] if t1.endswith(' In') else t1


def n_days(P):
    if P.get('ndays'): return P['ndays']
    num = ''.join(ch for ch in P['title'][1] if ch.isdigit())
    return int(num) if num else len(P['days'])


def photo_stops(P):
    out, seen = [], set()
    for s in P['stops']:
        if s.get('photo') and s['photo'] not in seen and os.path.exists(SP + s['photo']):
            out.append(s); seen.add(s['photo'])
    return out


def can(P, style):
    if style == 'itinerary': return len(P['days']) <= 5
    if style == 'spokes': return len(photo_stops(P)) + (1 if P.get('inset') else 0) >= 6
    return True


def page(P, style, body, css):
    th = make.THEMES[P.get('theme', 'classic')]
    tvars = ';'.join(f'--{k}:{v}' for k, v in th.items())
    return (f'<!doctype html><html><head><meta charset="utf-8"><style>{make.fontcss()}{BASE}{css}</style></head><body>'
            f'<div id="poster" class="s-{style}" style="{tvars}">{body}</div></body></html>')


BASE = '''html,body{margin:0;background:#fff}
#poster{position:relative;width:1080px;height:1350px;overflow:hidden;background:var(--bg);font-family:Poppins,Arial,sans-serif;color:#1d2a4a}
.a{position:absolute} img{display:block}
.hero{left:0;top:0;width:1080px;overflow:hidden} .hero img{width:100%;height:100%;object-fit:cover;filter:saturate(1.2) contrast(1.04)}
.flag{font-size:78px;line-height:1;filter:drop-shadow(0 4px 6px rgba(0,0,0,.35))}
'''


# ---------------------------------------------------------------- itinerary list
def day_photos(P):
    """one distinct photo per day (stops of that day first, then the day-trip inset, then any spare)."""
    days = P['days']; used = set(); res = []
    ps = photo_stops(P)
    for i, d in enumerate(days):
        dn = d.get('c', i + 1)
        cand = [s['photo'] for s in ps if s['day'] == dn and s['photo'] not in used]
        if not cand and P.get('inset') and str(dn) in P['inset'].get('sub', '') and P['inset']['photo'] not in used:
            cand = [P['inset']['photo']]
        res.append(cand[0] if cand else None)
        if cand: used.add(cand[0])
    spare = [s['photo'] for s in ps if s['photo'] not in used] + ([P['inset']['photo']] if P.get('inset') and P['inset']['photo'] not in used else [])
    spare = [p for p in spare if p != P.get('hero')] + [p for p in spare if p == P.get('hero')]
    allp = [s['photo'] for s in ps] + ([P['inset']['photo']] if P.get('inset') else [])
    for i in range(len(res)):
        if res[i] is None and spare: res[i] = spare.pop(0)
        elif res[i] is None:                            # fewer photos than days: reuse hero, then any photo not on a neighbour row
            nb = {res[i - 1] if i else None, res[i + 1] if i + 1 < len(res) else None}
            pool = ([P['hero']] if P.get('hero') else []) + allp
            res[i] = next((p for p in pool if p not in nb and p not in res), next((p for p in pool if p not in nb), None))
    return res


def items_of(d):
    its = [x.strip() for x in d.get('s', '').split('·') if x.strip()]
    return its or [d['t']]


def build_itinerary(P):
    pid = P['id']; days = P['days']; n = len(days); city = city_name(P)
    nd = n_days(P)
    HERO_H = 400
    tips_h = 214 if n <= 3 else 0
    top, bot = HERO_H + 14, 1350 - 18 - (tips_h + 14 if tips_h else 0)
    gap = 16
    rh = (bot - top - gap * (n - 1)) / n
    rh = min(rh, 300 if n <= 2 else 230)
    total = rh * n + gap * (n - 1)
    top += (bot - top - total) / 2
    photos = day_photos(P)
    body = ''
    if P.get('hero'):
        body += f'<div class="a hero" style="height:{HERO_H}px"><img src="/{P["hero"]}"></div><div class="a hfade" style="height:{HERO_H}px"></div>'
    if P.get('flag'): body += f'<div class="a flag" style="left:30px;top:26px">{P["flag"]}</div>'
    fs = min(170, int(900 / max(len(city), 4) / .5))
    body += f'<div class="a scr" style="top:{150 - fs * .55:.0f}px;font-size:{fs}px">{E(city)}</div>'
    body += (f'<div class="a bar" style="top:{HERO_H - 92}px"><span>{P.get("flag", "")}<b>IN {nd} DAYS</b> TRAVEL ITINERARY</span></div>')
    pw = 212 if rh > 150 else 180
    for i, d in enumerate(days):
        y = top + i * (rh + gap)
        col = DAYC[(d.get('c', i + 1) - 1) % len(DAYC)] if P.get('daycolors') else 'var(--c1)'
        lab = d.get('lab', f'Day {i + 1}')
        its = items_of(d)
        k = len(its); cols = 2 if k > 2 else 1
        per = math.ceil(k / cols)
        boxh = rh - 26
        fsz = max(18, min(27, (boxh - 28) / (per * 1.5)))
        lis = lambda xs: '<ul>' + ''.join(f'<li>{E(x)}</li>' for x in xs) + '</ul>'
        listhtml = lis(its[:per]) + (lis(its[per:]) if cols == 2 else '')
        ph = photos[i]
        body += f'<div class="a thumb" style="left:22px;top:{y:.0f}px;width:{pw}px;height:{rh:.0f}px">' + (f'<img src="/{ph}">' if ph else '') + '</div>'
        bx = 22 + pw + 16
        body += (f'<div class="a dbox" style="left:{bx}px;top:{y + 24:.0f}px;width:{1080 - 22 - bx}px;height:{boxh:.0f}px;font-size:{fsz:.1f}px">'
                 f'<div class="cols c{cols}">{listhtml}</div></div>')
        body += f'<div class="a dtab" style="left:{bx + 10}px;top:{y - 2:.0f}px;background:{col}">{E(lab)} – {E(d["t"])}</div>'
    if tips_h:
        y = 1350 - 18 - tips_h
        tips = ''.join(f'<div class="tip"><span class="ck">✓</span><div>{t}</div></div>' for t in P['tips'])
        body += f'<div class="a tipbox" style="left:22px;top:{y}px;width:1036px;height:{tips_h}px"><div class="th">💡 Travel Tips</div><div class="tgrid">{tips}</div></div>'
    css = '''
.hfade{left:0;top:0;width:1080px;background:linear-gradient(180deg,rgba(0,0,0,.0) 50%,rgba(255,255,255,.0) 70%,var(--bg) 100%)}
.scr{left:0;width:1080px;text-align:center;font-family:Lobster,cursive;color:var(--t1);line-height:1.1;white-space:nowrap;-webkit-text-stroke:12px #fff;paint-order:stroke fill;filter:drop-shadow(0 6px 10px rgba(0,0,0,.35))}
.bar{left:0;width:1080px;text-align:center}
.bar span{display:inline-flex;align-items:center;gap:14px;background:var(--t1);color:#fff;font:600 40px/1 Oswald,Impact,sans-serif;letter-spacing:.01em;padding:14px 40px 16px;border-radius:999px;border:5px solid #fff;box-shadow:0 8px 18px rgba(0,0,0,.3);white-space:nowrap}
.bar b{color:var(--c2);font-weight:700}
.thumb{border-radius:22px;overflow:hidden;border:5px solid #fff;box-sizing:border-box;box-shadow:0 0 0 3px var(--t1),0 8px 16px rgba(0,0,0,.2);background:#dfe7f2}
.thumb img{width:100%;height:100%;object-fit:cover}
.dbox{background:#fff;border:3.5px solid var(--t1);border-radius:20px;box-sizing:border-box;padding:22px 26px 8px 30px;display:flex;align-items:center;box-shadow:0 6px 14px rgba(0,0,0,.08)}
.dtab{color:#fff;font:600 30px/1 Oswald,Impact,sans-serif;text-transform:uppercase;padding:9px 22px 10px;border-radius:14px 14px 14px 4px;white-space:nowrap;max-width:780px;overflow:hidden;text-overflow:ellipsis;box-shadow:0 4px 8px rgba(0,0,0,.2)}
.cols{display:flex;gap:26px;width:100%}
.cols ul{margin:0;padding:0 0 0 1.05em;flex:1;min-width:0}
.cols.c1 ul{flex:1}
.cols li{font-weight:500;line-height:1.28;margin:.12em 0;color:#1d2a4a}
.cols li::marker{color:var(--c1);font-size:1.1em}
.tipbox{background:#fff;border-radius:20px;border:3.5px solid var(--t1);box-sizing:border-box;padding:0 22px 10px;overflow:hidden}
.tipbox .th{margin:0 -22px 12px;padding:12px 22px;background:var(--t1);color:var(--c2);font:600 30px/1 Oswald,Impact,sans-serif;text-transform:uppercase}
.tgrid{display:grid;grid-template-columns:1fr 1fr;gap:6px 26px}
.tip{display:flex;gap:10px;align-items:flex-start;font:500 19px/1.3 Poppins,Arial;color:#24324d}
.tip b{color:var(--t1);font-weight:700}
.ck{flex:none;width:26px;height:26px;border-radius:7px;background:#2f9e44;color:#fff;font:800 17px/26px Poppins,Arial;text-align:center;margin-top:1px}
'''
    open(SP + f'tm/{pid}.html', 'w').write(page(P, 'itinerary', body, css))
    return pid


# ---------------------------------------------------------------- hub and spokes
def build_spokes(P):
    pid = P['id']; city = city_name(P); nd = n_days(P)
    cards = [dict(name=s['name'], photo=s['photo'], day=s['day']) for s in photo_stops(P)]
    if P.get('inset'):
        I = P['inset']; dn = int(''.join(ch for ch in I['sub'].split('·')[0] if ch.isdigit()) or nd)
        cards.append(dict(name=I['name'], photo=I['photo'], day=dn, sub=I['sub'].split('·')[-1].strip()))
    cards = [c for c in cards if c['photo'] != P.get('hero')] + [c for c in cards if c['photo'] == P.get('hero')]
    k = min(8, len(cards)); k -= k % 2
    # keep the day spread: take cards round-robin by day
    byday = {}
    for c in cards: byday.setdefault(c['day'], []).append(c)
    pick = []
    while len(pick) < k:
        for d in sorted(byday):
            if byday[d] and len(pick) < k: pick.append(byday[d].pop(0))
    pick.sort(key=lambda c: c['day'])
    dayt = {}
    for i, d in enumerate(P['days']): dayt[d.get('c', i + 1)] = d['t']
    rows = k // 2
    TOP, BOT = 300, 1040
    ch = (BOT - TOP - 14 * (rows - 1)) / rows
    CW = 330
    cx, cy, R = 540, (TOP + BOT) / 2 - 10, 142
    body = ''
    if P.get('hero'):
        body += f'<div class="a hero" style="height:420px"><img src="/{P["hero"]}"></div><div class="a hfade"></div>'
    if P.get('flag'): body += f'<div class="a flag" style="right:28px;top:22px">{P["flag"]}</div>'
    body += f'<div class="a kick"><span>Top Sights in</span></div>'
    fs = min(150, int(860 / max(len(city), 4) / .52))
    body += f'<div class="a big" style="font-size:{fs}px">{E(city)}</div>'
    svg = ''
    for j, c in enumerate(pick):
        side = j % 2; r = j // 2
        x = 22 if side == 0 else 1080 - 22 - CW
        y = TOP + r * (ch + 14)
        col = DAYC[(c['day'] - 1) % len(DAYC)]
        # connector from circle edge to card edge
        ex = x + CW if side == 0 else x; ey = y + ch / 2
        ang = math.atan2(ey - cy, ex - cx)
        sx, sy = cx + (R + 10) * math.cos(ang), cy + (R + 10) * math.sin(ang)
        mx = (sx + ex) / 2
        svg += (f'<path d="M{sx:.0f},{sy:.0f} C{mx:.0f},{sy:.0f} {mx:.0f},{ey:.0f} {ex:.0f},{ey:.0f}" stroke="var(--t1)" stroke-width="4" stroke-dasharray="3 10" stroke-linecap="round" fill="none"/>'
                f'<circle cx="{ex:.0f}" cy="{ey:.0f}" r="8" fill="var(--t1)" stroke="#fff" stroke-width="3"/><circle cx="{sx:.0f}" cy="{sy:.0f}" r="7" fill="var(--t1)" stroke="#fff" stroke-width="3"/>')
        sub = c.get('sub') or dayt.get(c['day'], '')
        lw = max(len(w) for w in c['name'].split()); nfs = min(25 if len(c['name']) <= 13 else 21 if len(c['name']) <= 18 else 18, int(150 / (lw * .6)))
        body += (f'<div class="a card" style="left:{x}px;top:{y:.0f}px;width:{CW}px;height:{ch:.0f}px">'
                 f'<div class="cph"><img src="/{c["photo"]}"><svg class="pin" width="30" height="40" viewBox="-17 -48 34 50"><path d="M0 0 C-4 -10 -17 -17 -17 -30 A17 17 0 1 1 17 -30 C17 -17 4 -10 0 0Z" fill="#e63946" stroke="#fff" stroke-width="3.5"/><circle cx="0" cy="-30" r="6" fill="#fff"/></svg></div>'
                 f'<div class="cnm" style="font-size:{nfs}px">{E(c["name"])}</div>'
                 f'<div class="cinfo"><span class="dchip" style="background:{col}">Day {c["day"]}</span><span class="csub">{E(sub)}</span></div></div>')
    body = body + f'<svg class="a" style="left:0;top:0" width="1080" height="1350">{svg}</svg>'
    body += (f'<div class="a hub" style="left:{cx - R}px;top:{cy - R}px;width:{2 * R}px;height:{2 * R}px"><img src="/{P["hero"]}"></div>'
             f'<div class="a hlab" style="top:{cy + R - 34:.0f}px"><span>{E(city)}</span></div>'
             f'<div class="a hdays" style="top:{cy + R + 40:.0f}px"><span>{nd} days · {len(P["stops"])} stops</span></div>')
    # bottom panels
    days = P['days']; n = len(days)
    if n <= 5:
        rows_ = ''.join(f'<div class="drow"><span class="dc" style="background:{DAYC[(d.get("c", i + 1) - 1) % len(DAYC)]}">{E(d.get("lab", "Day " + str(i + 1)))}</span><div class="dt"><b>{E(d["t"])}</b></div></div>' for i, d in enumerate(days))
    else:
        half = (n + 1) // 2
        colh = lambda ds, o: '<div class="dcol">' + ''.join(f'<div class="drow sm"><span class="dc" style="background:{DAYC[(d.get("c", o + i + 1) - 1) % len(DAYC)]}">{E(d.get("lab", "Day " + str(o + i + 1)))}</span><div class="dt"><b>{E(d["t"])}</b></div></div>' for i, d in enumerate(ds)) + '</div>'
        rows_ = '<div class="dcols">' + colh(days[:half], 0) + colh(days[half:], half) + '</div>'
    tips = ''.join(f'<div class="tip"><span class="ck">✓</span><div>{t}</div></div>' for t in P['tips'])
    body += (f'<div class="a panel" style="left:22px;top:1062px;width:500px;height:270px"><div class="ph">📅 Suggested {nd}-Day Itinerary</div><div class="pb">{rows_}</div></div>'
             f'<div class="a panel" style="left:536px;top:1062px;width:522px;height:270px"><div class="ph">💡 Travel Tips</div><div class="pb">{tips}</div></div>')
    css = '''
#poster{background:linear-gradient(180deg,var(--bg) 0%,#e8f2fb 55%,var(--bg) 100%)}
.hfade{left:0;top:0;width:1080px;height:420px;background:linear-gradient(180deg,rgba(255,255,255,.05) 0%,rgba(255,255,255,.25) 45%,var(--bg) 100%)}
.kick{left:0;top:26px;width:1080px;text-align:center}
.kick span{display:inline-block;background:var(--c1);color:#fff;font:400 50px/1 'Kaushan Script',cursive;padding:10px 44px 16px;border-radius:40px 10px 40px 10px;transform:rotate(-2deg);box-shadow:0 6px 12px rgba(0,0,0,.25)}
.big{left:0;top:96px;width:1080px;text-align:center;font-family:'Lilita One',Impact,sans-serif;color:var(--c2);line-height:1.05;white-space:nowrap;-webkit-text-stroke:16px var(--t1);paint-order:stroke fill;filter:drop-shadow(0 8px 10px rgba(0,0,0,.3))}
.card{background:#fff;border-radius:22px;box-shadow:0 10px 22px rgba(20,40,80,.22);border:4px solid #fff;box-sizing:border-box;overflow:hidden;display:grid;grid-template-columns:44% 56%;grid-template-rows:1fr auto}
.cph{grid-row:1/3;position:relative;border-radius:16px;overflow:hidden}
.cph img{width:100%;height:100%;object-fit:cover}
.pin{position:absolute;left:6px;top:6px;filter:drop-shadow(0 2px 3px rgba(0,0,0,.4))}
.cnm{align-self:end;margin:0 0 6px 12px;font-weight:800;line-height:1.1;color:#fff;background:var(--t1);padding:7px 11px 8px;border-radius:10px;width:fit-content;max-width:calc(100% - 22px)}
.cinfo{margin:0 10px 12px 12px;display:flex;flex-direction:column;gap:5px;align-items:flex-start}
.dchip{color:#fff;font:700 15px/1 Poppins,Arial;padding:5px 11px 6px;border-radius:999px}
.csub{background:#fff3c4;color:#2a2f45;font:600 14px/1.2 Poppins,Arial;padding:5px 9px;border-radius:8px;max-width:100%;overflow:hidden;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;box-sizing:border-box}
.hub{border-radius:50%;overflow:hidden;border:9px solid #fff;box-sizing:border-box;box-shadow:0 0 0 4px var(--t1),0 14px 30px rgba(0,0,0,.3)}
.hub img{width:100%;height:100%;object-fit:cover}
.hlab{left:0;width:1080px;text-align:center}
.hlab span{display:inline-block;background:var(--c1);color:#fff;font:400 44px/1 'Lilita One',Impact;padding:10px 30px 12px;border-radius:14px;border:4px solid #fff;box-shadow:0 6px 14px rgba(0,0,0,.3)}
.hdays{left:0;width:1080px;text-align:center}
.hdays span{display:inline-block;background:var(--c2);color:var(--c2t);font:700 20px/1 Poppins,Arial;padding:7px 16px 8px;border-radius:999px;box-shadow:0 4px 8px rgba(0,0,0,.18)}
.panel{background:#fffdf6;border-radius:22px;box-shadow:0 10px 24px rgba(20,40,80,.18);box-sizing:border-box;overflow:hidden}
.ph{display:inline-block;margin:14px 0 6px 14px;background:var(--t1);color:var(--c2);font:600 27px/1 Oswald,Impact,sans-serif;padding:9px 18px 10px;border-radius:12px}
.pb{padding:0 16px}
.drow{display:flex;align-items:center;gap:12px;padding:6px 0;border-bottom:1px solid #ece4d2}
.drow:last-child{border-bottom:0}
.dc{flex:none;min-width:74px;text-align:center;color:#fff;font:700 16px/1 Poppins,Arial;padding:7px 8px 8px;border-radius:9px}
.dt b{font:600 18px/1.2 Poppins,Arial;color:#1d2a4a;display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:370px}
.dcols{display:flex;gap:10px}.dcol{flex:1;min-width:0}
.drow.sm .dc{min-width:56px;font-size:13px;padding:5px 5px 6px}.drow.sm .dt b{font-size:14px;max-width:150px}.drow.sm{padding:4px 0;gap:7px}
.tip{display:flex;gap:10px;align-items:flex-start;font:500 17px/1.28 Poppins,Arial;color:#24324d;margin:5px 0 9px}
.tip b{color:var(--t1);font-weight:700}
.ck{flex:none;width:24px;height:24px;border-radius:7px;background:#2f9e44;color:#fff;font:800 16px/24px Poppins,Arial;text-align:center;margin-top:1px}
'''
    open(SP + f'tm/{pid}.html', 'w').write(page(P, 'spokes', body, css))
    return pid


def build(P):
    st = P.get('style', 'map')
    if st == 'itinerary' and can(P, st): return build_itinerary(P)
    if st == 'spokes' and can(P, st): return build_spokes(P)
    P['style'] = 'map'
    return make.build(P)
