import math, os, subprocess, io, sys, hashlib
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
STYLES = {
 'voyager': ('https://a.basemaps.cartocdn.com/rastertiles/voyager_nolabels/{z}/{x}/{y}@2x.png', 512),
 'voyager_labels': ('https://a.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}@2x.png', 512),
 'physical': ('https://server.arcgisonline.com/ArcGIS/rest/services/World_Physical_Map/MapServer/tile/{z}/{y}/{x}', 256),
 'relief': ('https://server.arcgisonline.com/ArcGIS/rest/services/World_Shaded_Relief/MapServer/tile/{z}/{y}/{x}', 256),
 'natgeo': ('https://server.arcgisonline.com/ArcGIS/rest/services/NatGeo_World_Map/MapServer/tile/{z}/{y}/{x}', 256),
}
def wx(lon, z, ts): return (lon + 180) / 360 * (2 ** z) * ts
def wy(lat, z, ts):
    s = math.sin(math.radians(lat)); return (0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * (2 ** z) * ts
def tile(style, z, x, y):
    url, ts = STYLES[style]; u = url.format(z=z, x=x, y=y)
    os.makedirs('tiles', exist_ok=True); p = f'tiles/{style}_{z}_{x}_{y}.png'
    if not os.path.exists(p) or os.path.getsize(p) < 100:
        subprocess.run(['curl', '-s', '-m', '30', '-A', 'TravelPosterStudio/1.0', '-o', p, u])
    try: return Image.open(p).convert('RGB')
    except Exception: return Image.new('RGB', (ts, ts), (230, 230, 230))
def render(style, center, z, W, H, out):
    """center=(lat,lon), integer or fractional zoom z, output WxH px. Returns projector lat/lon->px."""
    url, ts = STYLES[style]
    zi = math.ceil(z); scale = 2 ** (z - zi)
    cx, cy = wx(center[1], zi, ts), wy(center[0], zi, ts)
    w0, h0 = W / scale, H / scale
    x0, y0 = cx - w0 / 2, cy - h0 / 2
    tx0, ty0, tx1, ty1 = int(x0 // ts), int(y0 // ts), int((x0 + w0) // ts), int((y0 + h0) // ts)
    big = Image.new('RGB', ((tx1 - tx0 + 1) * ts, (ty1 - ty0 + 1) * ts))
    jobs = [(tx, ty) for tx in range(tx0, tx1 + 1) for ty in range(ty0, ty1 + 1)]
    with ThreadPoolExecutor(6) as ex:
        ims = list(ex.map(lambda t: tile(style, zi, t[0], t[1]), jobs))
    for (tx, ty), im in zip(jobs, ims):
        big.paste(im.resize((ts, ts)), ((tx - tx0) * ts, (ty - ty0) * ts))
    crop = big.crop((int(x0 - tx0 * ts), int(y0 - ty0 * ts), int(x0 - tx0 * ts + w0), int(y0 - ty0 * ts + h0))).resize((W, H), Image.LANCZOS)
    crop.save(out)
    return lambda lat, lon: ((wx(lon, zi, ts) - x0) * scale, (wy(lat, zi, ts) - y0) * scale)
if __name__ == '__main__':
    render('voyager', (41.899, 12.478), 14.3, 1080, 900, 'tm/test-rome.png')
    for s in ('physical', 'natgeo'):
        render(s, (42.3, 12.2), 6.2, 1080, 1100, f'tm/test-italy-{s}.png')
