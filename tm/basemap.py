"""Pastel tourist basemap: Esri light-gray streets + OSM water/park masks. Returns projector."""
import sys, numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, 'tm')
import tiles as T
T.STYLES.update({
 'osm': ('https://tile.openstreetmap.org/{z}/{x}/{y}.png', 256),
 'gray': ('https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}', 256),
})
LAND = np.array([246, 236, 214]); WATER = np.array([150, 205, 232]); PARK = np.array([196, 228, 165]); ROAD = np.array([255, 255, 255])
def city(center, z, W, H, out):
    proj = T.render('gray', center, z, W, H, 'tm/_g.png')
    T.render('osm', center, z, W, H, 'tm/_o.png')
    g = np.asarray(Image.open('tm/_g.png').convert('L')).astype(float) / 255
    o = np.asarray(Image.open('tm/_o.png').convert('RGB')).astype(int)
    r, gg, b = o[..., 0], o[..., 1], o[..., 2]
    water = (abs(r - 170) < 22) & (abs(gg - 211) < 18) & (abs(b - 223) < 18)
    park = ((gg > r + 18) & (gg > b + 10) & (gg > 150))
    def soft(m): return np.asarray(Image.fromarray((m * 255).astype('uint8')).filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.GaussianBlur(1.2))).astype(float)[..., None] / 255
    wm, pm = soft(water), soft(park)
    # streets: gray base brighter than land -> keep as white lines
    t = np.clip((g - 0.83) / 0.10, 0, 1)[..., None]       # 0 = darker (blocks), 1 = white roads
    base = LAND * (1 - t) + ROAD * t
    base = base * (0.92 + 0.08 * np.clip(g[..., None] * 1.05, 0, 1))
    base = base * (1 - pm) + (PARK * (0.9 + 0.1 * t)) * pm
    base = base * (1 - wm) + WATER * wm
    Image.fromarray(np.clip(base, 0, 255).astype('uint8')).save(out)
    return proj
def country(center, z, W, H, out):
    return T.render('physical', center, z, W, H, out)
if __name__ == '__main__':
    city((41.899, 12.478), 14.6, 1080, 860, 'tm/test-pastel-rome.png')
