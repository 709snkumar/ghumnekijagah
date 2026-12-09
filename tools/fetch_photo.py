"""python3 tools/fetch_photo.py "Wikipedia Title" [...] -> photos/<slug>.jpg (lead image, max 1280px).
Uses the Wikipedia REST summary endpoint, paced slowly (the action API is often rate-limited here).
Then: python3 tools/fetch_photo.py --sheet photos/a.jpg photos/b.jpg ... -> /tmp/sheet.png to check by eye."""
import json, sys, re, io, time, urllib.parse, subprocess, os, math
from PIL import Image, ImageDraw
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
UA = 'GhumneKiJagahPosters/1.0 (personal non-commercial)'
def slug(t): return re.sub(r'[^a-z0-9]+', '-', t.lower()).strip('-')
def get(u): return subprocess.run(['curl', '-sSL', '-m', '40', '-A', UA, u], capture_output=True).stdout
if sys.argv[1] == '--sheet':
    fs = sys.argv[2:]; cols = 5; tw, th = 300, 210; rows = math.ceil(len(fs) / cols)
    S = Image.new('RGB', (cols * tw, rows * (th + 20)), 'white'); d = ImageDraw.Draw(S)
    for i, f in enumerate(fs):
        im = Image.open(f).convert('RGB'); im.thumbnail((tw - 4, th - 4)); x, y = (i % cols) * tw, (i // cols) * (th + 20)
        S.paste(im, (x + 2, y + 2)); d.text((x + 4, y + th + 2), os.path.basename(f)[:40], fill='black')
    S.save('/tmp/sheet.png'); print('/tmp/sheet.png'); sys.exit()
for t in sys.argv[1:]:
    out = ROOT + f'photos/{slug(t)}.jpg'
    if os.path.exists(out): print('have', out); continue
    try:
        j = json.loads(get('https://en.wikipedia.org/api/rest_v1/page/summary/' + urllib.parse.quote(t.replace(' ', '_'), safe='')))
        src = j.get('originalimage', {}).get('source'); th = j.get('thumbnail', {}).get('source')
        if th and '/thumb/' in th and j.get('originalimage', {}).get('width', 0) > 1280: src = re.sub(r'/\d+px-', '/1280px-', th)
        if not src: print('NO IMAGE', t); continue
        im = Image.open(io.BytesIO(get(src))).convert('RGB'); im.thumbnail((1280, 1280)); im.save(out, quality=86)
        print('ok', out, im.size)
    except Exception as e: print('FAIL', t, str(e)[:60])
    time.sleep(float(os.environ.get("FP_SLEEP","2.5")))
