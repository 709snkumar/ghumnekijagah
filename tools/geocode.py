"""python3 tools/geocode.py "Query one" "Query two" ...  -> adds to geo.json (OpenStreetMap Nominatim, 1 req/s)."""
import json, sys, time, urllib.parse, subprocess, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
g = json.load(open(ROOT + 'geo.json'))
for q in sys.argv[1:]:
    if g.get(q): print(q, '=>', g[q]); continue
    u = 'https://nominatim.openstreetmap.org/search?format=json&limit=1&q=' + urllib.parse.quote(q)
    r = subprocess.run(['curl', '-s', '-m', '20', '-A', 'GhumneKiJagahPosters/1.0', u], capture_output=True, text=True).stdout
    try: j = json.loads(r)[0]; g[q] = [float(j['lat']), float(j['lon']), j['display_name'][:70]]
    except Exception: g[q] = None
    print(q, '=>', g[q]); time.sleep(1.2)
json.dump(g, open(ROOT + 'geo.json', 'w'), indent=0, ensure_ascii=False)
