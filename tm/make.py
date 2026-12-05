"""Tourist Map posters: real basemap + true pin positions + photo stickers."""
import json, math, os, sys, asyncio, html, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import basemap as BM
SP = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
GEO = json.load(open(SP + 'geo.json'))
E = html.escape
DAYC = ['#e63946', '#f08a24', '#2a9d8f', '#3a6fd8', '#8e44ad', '#d6336c', '#2f9e44', '#1c7ed6', '#e8590c', '#5f3dc4', '#0b7285', '#c2255c', '#5c940d', '#364fc7']

W, H = 1080, 1350

THEMES = {
 'classic': dict(t1='#16295a', t2='#e63946', rib='#16295a', ribl='#ffd43b', c1='#e63946', c2='#ffd43b', c2t='#16295a', bg='#fdf6e9', pill='#16295a'),
 'sunset':  dict(t1='#43145f', t2='#ff4d2e', rib='linear-gradient(90deg,#ff2e7e,#ff8c42)', ribl='#ffe066', c1='#ff2e7e', c2='#ffb703', c2t='#43145f', bg='#fff2e8', pill='#43145f'),
 'ocean':   dict(t1='#06365a', t2='#00a6a6', rib='linear-gradient(90deg,#0077b6,#00b4d8)', ribl='#ffd166', c1='#0077b6', c2='#ffd166', c2t='#06365a', bg='#eef9f7', pill='#06365a'),
 'sakura':  dict(t1='#2b1d4e', t2='#e5195f', rib='linear-gradient(90deg,#e5195f,#ff6b9a)', ribl='#ffffff', c1='#e5195f', c2='#ffc2d4', c2t='#2b1d4e', bg='#fff3f6', pill='#2b1d4e'),
 'royal':   dict(t1='#33166b', t2='#f2a900', rib='linear-gradient(90deg,#4b1f99,#7b3fe4)', ribl='#f2a900', c1='#5a2d9c', c2='#f2a900', c2t='#2a1257', bg='#f7f2ff', pill='#33166b'),
 'forest':  dict(t1='#123d2b', t2='#f26b1d', rib='linear-gradient(90deg,#1b7a4b,#2fb36b)', ribl='#f9c74f', c1='#1b7a4b', c2='#f9c74f', c2t='#123d2b', bg='#f3f9ec', pill='#123d2b'),
}


def fontcss():
    fams = [('Lilita One', 'lilita-one', [(400, 'normal')]), ('Nunito', 'nunito', [(700, 'normal'), (800, 'normal'), (900, 'normal')]),
            ('Poppins', 'poppins', [(500, 'normal'), (600, 'normal'), (700, 'normal'), (800, 'normal')]), ('DM Serif Display', 'dm-serif-display', [(400, 'normal')]),
            ('Lobster', 'lobster', [(400, 'normal')]), ('Oswald', 'oswald', [(500, 'normal'), (600, 'normal'), (700, 'normal')]),
            ('Kaushan Script', 'kaushan-script', [(400, 'normal')])]
    out = ''
    for fam, d, ws in fams:
        for w, st in ws:
            out += f"@font-face{{font-family:'{fam}';font-style:{st};font-weight:{w};src:url(/fonts/{d}/{d}-latin-{w}-{st}.woff2) format('woff2');}}\n"
    return out

# ---------- sticker placement ----------
def place(pins, sizes, bounds, reserved, step=14):
    """Greedy: for each pin (most crowded first) find box (w,h) near pin, inside bounds, no overlap."""
    x0, y0, x1, y1 = bounds
    boxes = list(reserved)
    pts = [p for p in pins]
    res = [None] * len(pins)
    def overlap(a, b, m=10):
        return not (a[2] + m <= b[0] or b[2] + m <= a[0] or a[3] + m <= b[1] or b[3] + m <= a[1])
    def crowd(i):
        return sum(1 for j, q in enumerate(pts) if j != i and math.hypot(q[0] - pts[i][0], q[1] - pts[i][1]) < 260)
    order = sorted(range(len(pins)), key=lambda i: -crowd(i))
    for i in order:
        px, py = pts[i]; w, h = sizes[i]
        if w == 0: continue
        best = None
        for cy in range(int(y0 + h / 2), int(y1 - h / 2) + 1, step):
            for cx in range(int(x0 + w / 2), int(x1 - w / 2) + 1, step):
                b = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
                if any(overlap(b, o) for o in boxes): continue
                # must not cover any pin
                if any(b[0] - 18 < q[0] < b[2] + 18 and b[1] - 30 < q[1] < b[3] + 12 for q in pts): continue
                d = math.hypot(cx - px, cy - py)
                if d < 60: continue
                cost = d
                if best is None or cost < best[0]: best = (cost, b)
        if best is None:
            continue
        res[i] = best[1]; boxes.append(best[1])
    return res

def pin_svg(x, y, col, label):
    return (f'<g transform="translate({x:.1f},{y:.1f})"><path d="M0 0 C-4 -10 -17 -17 -17 -30 A17 17 0 1 1 17 -30 C17 -17 4 -10 0 0Z" fill="{col}" stroke="#fff" stroke-width="3.5"/>'
            f'<text x="0" y="-23" text-anchor="middle" font-family="Nunito" font-weight="900" font-size="{17 if len(label) < 3 else 13}" fill="#fff">{E(label)}</text></g>')

def km_scale(proj, center, px_avail=170):
    lat, lon = center
    a = proj(lat, lon); b = proj(lat, lon + 0.01)
    px_per_km = abs(b[0] - a[0]) / (0.01 * 111.32 * math.cos(math.radians(lat)))
    for km in (0.25, 0.5, 1, 2, 5, 10, 25, 50, 100, 200, 250, 500):
        if km * px_per_km > px_avail * .45: break
    return km, km * px_per_km

# ---------- poster ----------
def build(P):
    pid = P['id']; kind = P.get('kind', 'city')
    stops = P['stops']
    for s in stops: s['ll'] = GEO[s['geo']][:2] if isinstance(s['geo'], str) else s['geo']
    MX, MY, MW, MH = P.get('mapbox', (24, 262, 1032, 772))
    import layout as L
    SW, SH = P.get('sticker', (150, 104))
    w, h = SW + 12, SH + 12 + 54
    pad, gap = 14, 12
    reserved = [tuple(r) for r in P.get('reserved', [])]
    reserved.append((MW - 230, MH - 112, MW, MH))       # compass + scale corner
    if P.get('inset'): reserved.append(tuple(P['inset']['box']))
    if 'zoom' in P and 'center' in P:
        z, center = P['zoom'], P['center']
    else:
        z, center = L.fit_zoom([s['ll'] for s in stops], MW - 2 * (pad + w + gap) - 60, MH - 2 * (pad + h + gap) - 70)
        z += P.get('zadj', 0)
        center = (center[0] + P.get('dlat', 0), center[1] + P.get('dlon', 0))
    os.makedirs(SP + 'tm/maps', exist_ok=True)
    mapfile = f'tm/maps/{pid}.png'
    if kind == 'city':
        proj = BM.city(center, z, MW, MH, SP + mapfile)
    else:
        proj = BM.country(center, z, MW, MH, SP + mapfile)
        if P.get('highlight'):
            highlight_country(SP + mapfile, proj, P['highlight'])
    for s in stops:
        s['px'] = proj(*s['ll'])
        if not (0 <= s['px'][0] <= MW and 0 <= s['px'][1] <= MH): print('WARNING pin off map', s['name'], s['px'])
    # nudge overlapping pins apart (keeps them within a few px of true spot)
    for _ in range(4):
        for i in range(len(stops)):
            for j in range(i + 1, len(stops)):
                a, b = stops[i]['px'], stops[j]['px']
                dx, dy = b[0] - a[0], b[1] - a[1]; d = math.hypot(dx, dy)
                if d < 26:
                    ux, uy = (dx / d, dy / d) if d > .5 else (1, 0)
                    k = (26 - d) / 2
                    stops[i]['px'] = (a[0] - ux * k, a[1] - uy * k); stops[j]['px'] = (b[0] + ux * k, b[1] + uy * k)
    sl = L.slots(MW, MH, w, h, pad, gap, reserved)
    ph = [i for i, s in enumerate(stops) if s.get('photo')]
    got = L.assign([stops[i]['px'] for i in ph], sl)
    got = L.untangle([stops[i]['px'] for i in ph], got)
    boxes = [None] * len(stops)
    for i, b in zip(ph, got): boxes[i] = b
    avoid = [b for b in boxes if b] + reserved + [(s['px'][0] - 18, s['px'][1] - 48, s['px'][0] + 18, s['px'][1] + 2) for s in stops]
    for s in stops:
        if not s.get('photo'):
            tb = L.tag_place(s['px'][0], s['px'][1], s['name'], 18, avoid, MW, MH, s.get('side', 'r'))
            s['tag'] = tb
            if tb: avoid.append(tb)
            else: print('dropped map label', pid, s['name'])
    dayc = lambda d: DAYC[(d - 1) % len(DAYC)]
    # ---- map layer svg (route, leaders, pins)
    svg = ''
    if P.get('route'):
        rp = [stops[i]['px'] for i in P['route']]
        d = 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in rp)
        svg += f'<path d="{d}" fill="none" stroke="#fff" stroke-width="10" stroke-linejoin="round" stroke-linecap="round" opacity=".9"/><path d="{d}" fill="none" stroke="#d62828" stroke-width="5" stroke-dasharray="14 9" stroke-linejoin="round" stroke-linecap="round"/>'
    over = ''
    for s, b in zip(stops, boxes):
        x, y = s['px']
        if b:
            bx = min(max(x, b[0] + 16), b[2] - 16); by = min(max(y - 18, b[1] + 16), b[3] - 30)
            svg += f'<line x1="{x:.1f}" y1="{y - 18:.1f}" x2="{bx:.1f}" y2="{by:.1f}" stroke="#1d3557" stroke-width="2.5" stroke-dasharray="4 5" stroke-linecap="round"/>'
    for s in stops:
        if s.get('tag'):
            tb = s['tag']; x, y = s['px']; y -= 22
            nx = min(max(x, tb[0] + 8), tb[2] - 8); ny = min(max(y, tb[1] + 6), tb[3] - 6)
            svg += f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{nx:.1f}" y2="{ny:.1f}" stroke="#16295a" stroke-width="3" stroke-linecap="round"/>'
    for s in stops:
        if not s.get('photo') and not s.get('tag'): continue
        if s.get('photo') and not boxes[stops.index(s)]: continue
        x, y = s['px']; svg += pin_svg(x, y, dayc(s['day']), str(s.get('pinlabel', s['day'])))
    for s, b in zip(stops, boxes):
        if s.get('photo') and b:
            bx, by = b[0], b[1]
            nm = s['name']; fs = 19 if len(nm) * 19 * .56 <= SW + 4 else 16
            over += (f'<div class="stk" style="left:{bx}px;top:{by}px;width:{SW + 12}px">'
                     f'<div class="ph" style="height:{SH + 12}px"><img src="/{s["photo"]}"></div>'
                     f'<div class="pill" style="font-size:{fs}px">{E(nm)}</div>'
                     f'<div class="dchip" style="background:{dayc(s["day"])}">{E(s.get("daytxt", "Day " + str(s["day"])))}</div></div>')
        elif not s.get('photo') and s.get('tag'):
            tb = s['tag']
            over += f'<div class="tag" style="left:{tb[0]:.0f}px;top:{tb[1]:.0f}px">{E(s["name"])}</div>'
        elif not b:
            print('WARNING no room for sticker', s['name'])
    # inset (day trip outside the map)
    if P.get('inset'):
        I = P['inset']; x0, y0, x1, y1 = I['box']; D = min(x1 - x0, y1 - y0 - 40)
        over += (f'<div class="inset" style="left:{x0 + (x1 - x0 - D) / 2}px;top:{y0}px;width:{D}px"><div class="circ" style="width:{D}px;height:{D}px"><img src="/{I["photo"]}"></div>'
                 f'<div class="pill">{E(I["name"])}</div><div class="isub">{E(I["sub"])}</div></div>')
    # compass + scale
    km, kpx = km_scale(proj, center, 150)
    over += (f'<svg class="a" style="left:{MW - 205}px;top:{MH - 112}px" width="200" height="104">'
             f'<g transform="translate(160,46)"><circle r="34" fill="#fff" fill-opacity=".85" stroke="#1d3557" stroke-width="2.5"/><path d="M0 -28 L7 0 L0 28 L-7 0Z" fill="#1d3557"/><path d="M0 -28 L7 0 L-7 0Z" fill="#e63946"/><text y="-38" text-anchor="middle" font-family="Nunito" font-weight="900" font-size="15" fill="#1d3557">N</text></g>'
             f'<g transform="translate(10,84)"><rect x="-6" y="-26" width="{kpx + 16:.0f}" height="38" rx="8" fill="#fff" fill-opacity=".85"/><path d="M0 0 H{kpx:.1f} M0 -7 V0 M{kpx:.1f} -7 V0 M{kpx / 2:.1f} -5 V0" stroke="#1d3557" stroke-width="3"/><text x="{kpx / 2:.1f}" y="-10" text-anchor="middle" font-family="Nunito" font-weight="800" font-size="14" fill="#1d3557">{km:g} km</text></g></svg>')
    if P.get('maplabel'):
        lx, ly, txt = P['maplabel']
        over += f'<div class="mlab" style="left:{lx}px;top:{ly}px">{E(txt)}</div>'
    over += f'<div class="attr">{E(P.get("attr", "Map: © OpenStreetMap contributors, Esri"))}</div>'

    # ---- header
    hero = P.get('hero')
    t1, t2 = P['title']
    head = ''
    if hero:
        head += f'<div class="a hero"><img src="/{hero}"></div><div class="a herofade"></div>'
    if P.get('style') == 'map':      # "X Tourist Map / Bucket List" header
        city = t1[:-3] if t1.endswith(' In') else t1
        tt = f'{city} Tourist Map'
        fs = min(92, int(840 / (len(tt) * .5)))
        head += f'<div class="a bt" style="font-size:{fs}px">{E(tt)}</div>'
        head += (f'<div class="a bl"><svg viewBox="0 0 520 96" width="520" height="96" preserveAspectRatio="none"><path d="M14 22 C120 6 330 4 506 14 C514 30 512 62 500 82 C350 92 160 94 22 86 C8 64 6 40 14 22Z" fill="var(--c1)"/>'
                 f'<path d="M30 16 C180 4 360 6 470 10" stroke="var(--c1)" stroke-width="6" fill="none" opacity=".6"/></svg>'
                 f'<span>Bucket List · {E(t2)}</span></div>')
        if P.get('flag'): head += f'<div class="a flag">{P["flag"]}</div>'
    else:
        head += f'<div class="a title" style="font-size:{P.get("tsize", 96)}px"><span class="t1">{E(t1)}</span> <span class="t2">{E(t2)}</span></div>'
        head += f'<div class="a ribbon"><span>{E(P["ribbon"])}</span></div>'
        if P.get('flag'): head += f'<div class="a flag">{P["flag"]}</div>'

    # ---- bottom cards
    days = P['days']
    cards = ''
    n = len(days)
    if n <= 5:
        rh = min(54, 204 / n)
        rows = ''.join(f'<div class="drow" style="height:{rh}px"><span class="dc" style="background:{dayc(d.get("c", i + 1))}">{E(d.get("lab", "Day " + str(i + 1)))}</span><div class="dt"><b>{E(d["t"])}</b><small>{E(d["s"])}</small></div></div>' for i, d in enumerate(days))
    else:
        half = (n + 1) // 2; rh = 204 / half
        col = lambda ds, o: '<div class="dcol">' + ''.join(f'<div class="drow" style="height:{rh}px"><span class="dc sm" style="background:{dayc(d.get("c", o + i + 1))}">{E(d.get("lab", "Day " + str(o + i + 1)))}</span><div class="dt"><b class="one">{E(d["t"])}</b></div></div>' for i, d in enumerate(ds)) + '</div>'
        rows = '<div class="dcols">' + col(days[:half], 0) + col(days[half:], half) + '</div>'
    cards = f'<div class="a card itin" style="left:24px;top:1052px;width:612px;height:272px"><div class="ch">{E(P.get("itinhead", str(P.get("ndays", n)) + "-Day Itinerary"))}</div>{rows}</div>'
    tips = ''.join(f'<div class="tip"><span class="ck">✓</span><div>{t}</div></div>' for t in P['tips'])
    cards += f'<div class="a card tips" style="left:652px;top:1052px;width:404px;height:272px"><div class="ch y">{E(P.get("tiphead", "Travel Tips"))}</div>{tips}</div>'

    th = THEMES[P.get('theme', 'classic')]
    tvars = ';'.join(f'--{k}:{v}' for k, v in th.items())
    css = open(SP + 'tm/poster.css').read()
    page = f'''<!doctype html><html><head><meta charset="utf-8"><style>{fontcss()}{css}</style></head><body>
<div id="poster" class="k-{kind} s-{P.get('style', 'classic')}" style="{tvars}">{head}
<div class="a mapwrap" style="left:{MX}px;top:{MY}px;width:{MW}px;height:{MH}px"><img class="base" src="/{mapfile}"><svg class="a" style="left:0;top:0" width="{MW}" height="{MH}">{svg}</svg>{over}</div>
{cards}</div></body></html>'''
    open(SP + f'tm/{pid}.html', 'w').write(page)
    return pid

def highlight_country(path, proj, names):
    """Fade everything outside the named countries, add white outline + shadow."""
    import subprocess
    js = subprocess.run(['node', '-e', '''
const fs=require('fs'),topo=require('topojson-client');
const st=process.argv[1].startsWith('state:');const names=process.argv[1].replace('state:','').split('|');
const w=JSON.parse(fs.readFileSync(st?'node_modules/us-atlas/states-10m.json':'node_modules/world-atlas/countries-10m.json'));
const f=topo.feature(w,st?w.objects.states:w.objects.countries).features.filter(c=>names.includes(c.properties.name));
console.log(JSON.stringify(f.map(c=>c.geometry)));''', '|'.join(names)], capture_output=True, text=True, cwd=SP).stdout
    geoms = json.loads(js)
    im = Image.open(path).convert('RGB'); Wd, Hd = im.size
    mask = Image.new('L', (Wd, Hd), 0); dr = ImageDraw.Draw(mask)
    polys = []
    for g in geoms:
        cs = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
        for poly in cs:
            ring = [proj(lat, lon) for lon, lat in poly[0]]
            polys.append(ring); dr.polygon(ring, fill=255)
    faded = Image.blend(im, Image.new('RGB', im.size, (240, 246, 250)), 0.62)
    sh = mask.filter(ImageFilter.GaussianBlur(9)).point(lambda v: int(v * .45))
    out = Image.composite(Image.new('RGB', im.size, (70, 80, 90)), faded, sh)
    d2 = ImageDraw.Draw(out)
    for ring in polys: d2.line(ring + [ring[0]], fill=(255, 255, 255), width=10, joint='curve')
    out = Image.composite(im, out, mask)
    d2 = ImageDraw.Draw(out)
    for ring in polys: d2.line(ring + [ring[0]], fill=(110, 120, 90), width=2, joint='curve')
    out.save(path)

async def shoot(ids, outdir):
    from playwright.async_api import async_playwright
    os.makedirs(SP + outdir, exist_ok=True)
    async def handler(route):
        u = route.request.url
        if u.startswith('http://poster.local/'):
            p = u[len('http://poster.local/'):]
            from urllib.parse import unquote
            p = unquote(p.split('?')[0])
            if p.startswith('fonts/'):
                _, d, fn = p.split('/')
                return await route.fulfill(body=open(SP + f'node_modules/@fontsource/{d}/files/{fn}', 'rb').read(), content_type='font/woff2')
            ct = 'text/html' if p.endswith('.html') else 'image/png' if p.endswith('.png') else 'image/jpeg'
            return await route.fulfill(body=open(SP + p, 'rb').read(), content_type=ct)
        return await route.abort()
    async with async_playwright() as pw:
        b = await pw.chromium.launch(executable_path='/usr/bin/google-chrome')
        pg = await b.new_page(viewport={'width': W, 'height': H}, device_scale_factor=2)
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.route('**/*', handler)
        for i in ids:
            await pg.goto(f'http://poster.local/tm/{i}.html'); await pg.wait_for_load_state('networkidle')
            await pg.evaluate('document.fonts.ready'); await pg.wait_for_timeout(200)
            await (await pg.query_selector('#poster')).screenshot(path=SP + f'{outdir}/{i}.png')
            print('rendered', i, flush=True)
        if errs: print('errors', errs)
        await b.close()

def render(posters, outdir):
    """posters: list of library dicts. Writes <outdir>/<id>.png (2160x2700)."""
    os.chdir(SP); sys.path.insert(0, SP)
    global GEO
    GEO = json.load(open(SP + 'geo.json'))
    import styles
    ids = [styles.build(json.loads(json.dumps(P))) for P in posters]
    asyncio.run(shoot(ids, outdir))
    return ids
