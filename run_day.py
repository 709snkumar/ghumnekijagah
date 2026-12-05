"""Make one day's posters.  Usage: python3 run_day.py YYYY-MM-DD [count]
Picks the destinations posted least recently (mixing regions), rotates the colour
theme on repeats, renders, and writes days/<date>/posts.json for scheduling."""
import json, os, sys, datetime, shutil
from PIL import Image
ROOT = os.path.dirname(os.path.abspath(__file__)) + '/'
sys.path.insert(0, ROOT + 'tm')
import make
REPO_RAW = 'https://raw.githubusercontent.com/709snkumar/ghumnekijagah/travel-posters/'
STYLES = ['itinerary', 'spokes', 'map', 'places', 'near']   # layouts, mixed through the day (places/near need blurbs / nearby data)
THEMES = ['classic', 'sunset', 'ocean', 'sakura', 'royal', 'forest']
SLOTS = ['00:00', '03:00', '06:00', '09:00', '12:00', '15:00', '18:00', '21:00']   # Asia/Kolkata

import re


def _plain(t): return re.sub(r'<[^>]+>', '', t)


def alt_text(P):
    import styles
    c = styles.city_name(P); nd = styles.n_days(P)
    return {'itinerary': f'Travel itinerary poster: {c} in {nd} days, with photos and the places to see each day',
            'spokes': f'Travel poster: top sights in {c}, photo cards around the city with a {nd}-day itinerary and tips',
            'map': f'Tourist map poster: {c} bucket list, {nd} days',
            'places': f'Travel poster: top places to visit in {c}, numbered photo cards with a short note on each',
            'near': f'Travel poster: places to visit near {c}, photo cards with approximate distances from the city'}[P['style']]


def caption(P):
    import styles
    c = styles.city_name(P); fl = P.get('flag', '')
    if P['style'] == 'places':
        its = styles.blurb_stops(P); its = its[:8 if len(its) >= 8 else 6]
        lines = '\n'.join(f'{i + 1}. {x["name"]} – {x["blurb"]}' for i, x in enumerate(its))
        return (f'Top {len(its)} places to visit in {c} {fl}\n\n{lines}\n\nTip: {_plain(P["tips"][0])}\n\n'
                f'Save this list for your {c} trip and tag who you would go with 📌\n\n{P["tags"]} #PlacesToVisit #TravelGuide #BucketList #Wanderlust #TravelInspiration')
    if P['style'] == 'near':
        its = sorted(styles.near_items(P)[:8], key=lambda x: x['km'])
        its = its[:len(its) - len(its) % 2]
        lines = '\n'.join(f'📍 {x["name"]} (≈ {x["km"]} km) – {x["blurb"]}' for x in its)
        tips = P['nearby'].get('tips', P['tips'])
        return (f'Places to visit near {c} {fl} Easy escapes from the city\n\n{lines}\n\n'
                f'Distances are approximate, in a straight line from central {c}.\n\nTip: {_plain(tips[0])}\n\n'
                f'Save this for your next trip and tag a travel buddy 📌\n\n{P["tags"]} #DayTrips #PlacesToVisit #TravelGuide #Wanderlust #TravelInspiration')
    return P['caption'].strip() + '\n\n' + P['tags_all']


def main(day, n=8):
    lib = json.load(open(ROOT + 'library.json'))
    log = json.load(open(ROOT + 'posted.json')) if os.path.exists(ROOT + 'posted.json') else []
    log = [e for e in log if e['date'] != day]          # re-running a day replaces it
    last = {}; lasttheme = {}; laststyle = {}
    for e in log:
        last[e['id']] = max(last.get(e['id'], ''), e['date']); lasttheme[e['id']] = e['theme']; laststyle[e['id']] = e.get('style')
    pool = sorted(lib, key=lambda P: (last.get(P['id'], ''), P['id']))
    picks, regions = [], []
    while len(picks) < n:                               # oldest first, avoid same region back-to-back
        left = [P for P in pool if P not in picks]
        if not left: break
        P = next((Q for Q in left if not regions or Q['region'] != regions[-1]), left[0])
        picks.append(P); regions.append(P['region'])
    for P in pool:
        if len(picks) == n: break
        if P not in picks: picks.append(P)
    used = {}                                           # new colours when a destination repeats; vary colours within the day
    for i, P in enumerate(picks):
        ok = [t for t in THEMES if t != 'sakura' or P['region'] == 'Japan']
        if P['id'] in lasttheme:
            k = THEMES.index(lasttheme[P['id']]) + 1
            pref = [t for t in THEMES[k:] + THEMES[:k] if t in ok and t != lasttheme[P['id']]]
        else:
            pref = [P.get('theme', 'classic')] + [t for t in ok if t != P.get('theme')]
        prev = picks[i - 1]['theme'] if i else None
        P['theme'] = min(pref, key=lambda t: (used.get(t, 0), t == prev, pref.index(t)))
        used[P['theme']] = used.get(P['theme'], 0) + 1
    import styles
    off = datetime.date.fromisoformat(day).toordinal()
    cnt = {s: 0 for s in STYLES}
    order = sorted(range(len(picks)), key=lambda i: sum(styles.can(picks[i], s) for s in STYLES))   # least flexible first
    for i in order:                                     # balance layouts over the day; a repeat avoids its last layout
        P = picks[i]
        ok = [s for s in STYLES if styles.can(P, s)]
        fresh = [s for s in ok if s != laststyle.get(P['id'])] or ok
        P['style'] = min(fresh, key=lambda s: (cnt[s], (STYLES.index(s) - i - off) % len(STYLES)))
        cnt[P['style']] += 1
    for i in range(1, len(picks)):                      # avoid the same layout twice in a row where a swap fixes it
        if picks[i]['style'] == picks[i - 1]['style']:
            for j in range(i + 1, len(picks)):
                a, b = picks[i], picks[j]
                if b['style'] != a['style'] and styles.can(a, b['style']) and styles.can(b, a['style']) \
                        and b['style'] != laststyle.get(a['id']) and a['style'] != laststyle.get(b['id']) \
                        and (j + 1 == len(picks) or picks[j + 1]['style'] != a['style']) and (j - 1 == i or picks[j - 1]['style'] != a['style']) \
                        and picks[i - 1]['style'] != b['style']:
                    a['style'], b['style'] = b['style'], a['style']; break
    out = f'days/{day}'
    tmp = ROOT + f'.render/{day}'
    shutil.rmtree(ROOT + out, ignore_errors=True); os.makedirs(ROOT + out); os.makedirs(tmp, exist_ok=True)
    make.render(picks, os.path.relpath(tmp, ROOT))
    posts = []
    for i, P in enumerate(picks):
        name = f'{i + 1:02d}-{P["id"]}-{P["style"]}.jpg'
        im = Image.open(f'{tmp}/{P["id"]}.png').convert('RGB').resize((1440, 1800), Image.LANCZOS)
        im.save(ROOT + f'{out}/{name}', quality=88, optimize=True)
        posts.append(dict(slot=f'{day}T{SLOTS[i % len(SLOTS)]}:00+05:30', id=P['id'], theme=P.get('theme', 'classic'), style=P['style'],
                          image=f'{out}/{name}', url=REPO_RAW + f'{out}/{name}',
                          alt=alt_text(P), text=caption(P)))
        log.append(dict(date=day, slot=posts[-1]['slot'], id=P['id'], theme=posts[-1]['theme'], style=P['style']))
    json.dump(posts, open(ROOT + f'{out}/posts.json', 'w'), indent=1, ensure_ascii=False)
    json.dump(sorted(log, key=lambda e: e['slot']), open(ROOT + 'posted.json', 'w'), indent=1)
    # keep the checkout light: drop rendered days older than 7 days (history keeps them)
    for d in os.listdir(ROOT + 'days'):
        if d < (datetime.date.fromisoformat(day) - datetime.timedelta(days=7)).isoformat():
            shutil.rmtree(ROOT + 'days/' + d)
    shutil.rmtree(ROOT + '.render', ignore_errors=True)
    print(json.dumps([(p['slot'], p['id'], p['theme'], p['style']) for p in posts], indent=0))

if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 8)
