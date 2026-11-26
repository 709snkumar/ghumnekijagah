"""Make one day's posters.  Usage: python3 run_day.py YYYY-MM-DD [count]
Picks the destinations posted least recently (mixing regions), rotates the colour
theme on repeats, renders, and writes days/<date>/posts.json for scheduling."""
import json, os, sys, datetime, shutil
from PIL import Image
ROOT = os.path.dirname(os.path.abspath(__file__)) + '/'
sys.path.insert(0, ROOT + 'tm')
import make
REPO_RAW = 'https://raw.githubusercontent.com/709snkumar/ghumnekijagah/travel-posters/'
THEMES = ['classic', 'sunset', 'ocean', 'sakura', 'royal', 'forest']
SLOTS = ['00:00', '03:00', '06:00', '09:00', '12:00', '15:00', '18:00', '21:00']   # Asia/Kolkata

def main(day, n=8):
    lib = json.load(open(ROOT + 'library.json'))
    log = json.load(open(ROOT + 'posted.json')) if os.path.exists(ROOT + 'posted.json') else []
    log = [e for e in log if e['date'] != day]          # re-running a day replaces it
    last = {}; lasttheme = {}
    for e in log:
        last[e['id']] = max(last.get(e['id'], ''), e['date']); lasttheme[e['id']] = e['theme']
    pool = sorted(lib, key=lambda P: (last.get(P['id'], ''), P['id']))
    picks, regions = [], []
    for P in pool:                                      # avoid same region back-to-back
        if len(picks) == n: break
        if regions and regions[-1] == P['region'] and any(Q['region'] != P['region'] for Q in pool if Q not in picks and Q is not P):
            continue
        picks.append(P); regions.append(P['region'])
    for P in pool:
        if len(picks) == n: break
        if P not in picks: picks.append(P)
    for P in picks:                                     # new look when a destination repeats
        if P['id'] in lasttheme:
            t = lasttheme[P['id']]; P['theme'] = THEMES[(THEMES.index(t) + 1) % len(THEMES)]
            if P['theme'] == 'sakura' and P['region'] != 'Japan': P['theme'] = 'royal'
    out = f'days/{day}'
    tmp = ROOT + f'.render/{day}'
    shutil.rmtree(ROOT + out, ignore_errors=True); os.makedirs(ROOT + out); os.makedirs(tmp, exist_ok=True)
    make.render(picks, os.path.relpath(tmp, ROOT))
    posts = []
    for i, P in enumerate(picks):
        name = f'{i + 1:02d}-{P["id"]}.jpg'
        im = Image.open(f'{tmp}/{P["id"]}.png').convert('RGB').resize((1440, 1800), Image.LANCZOS)
        im.save(ROOT + f'{out}/{name}', quality=88, optimize=True)
        posts.append(dict(slot=f'{day}T{SLOTS[i % len(SLOTS)]}:00+05:30', id=P['id'], theme=P.get('theme', 'classic'),
                          image=f'{out}/{name}', url=REPO_RAW + f'{out}/{name}',
                          alt=f'Tourist map poster: {P["title"][0]} {P["title"][1]}',
                          text=P['caption'].strip() + '\n\n' + P['tags_all']))
        log.append(dict(date=day, slot=posts[-1]['slot'], id=P['id'], theme=posts[-1]['theme']))
    json.dump(posts, open(ROOT + f'{out}/posts.json', 'w'), indent=1, ensure_ascii=False)
    json.dump(sorted(log, key=lambda e: e['slot']), open(ROOT + 'posted.json', 'w'), indent=1)
    # keep the checkout light: drop rendered days older than 7 days (history keeps them)
    for d in os.listdir(ROOT + 'days'):
        if d < (datetime.date.fromisoformat(day) - datetime.timedelta(days=7)).isoformat():
            shutil.rmtree(ROOT + 'days/' + d)
    shutil.rmtree(ROOT + '.render', ignore_errors=True)
    print(json.dumps([(p['slot'], p['id'], p['theme']) for p in posts], indent=0))

if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 8)
