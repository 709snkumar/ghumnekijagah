# Ghumne ki Jagah – daily tourist-map posters

Branch `travel-posters` of `709snkumar/ghumnekijagah`. Nothing here touches the website on `main`.
Facebook Page **Ghumne ki Jagah** is posted through Buffer (organization "My organization",
channel id `6b08606e8541f09ecbb21957`). 8 posts per day, every 3 hours, Asia/Kolkata:
00:00 03:00 06:00 09:00 12:00 15:00 18:00 21:00. Buffer free plan: max 10 scheduled posts at once.

## Daily run (scheduled task, ~22:15 IST, makes TOMORROW's 8 posts)
1. Setup: `git clone --depth 1 -b travel-posters https://github.com/709snkumar/ghumnekijagah tp && cd tp && npm i --silent`
   (Chromium + Playwright + Pillow + numpy are preinstalled; `pip install --break-system-packages` anything missing.)
2. Grow the library: add **3 new destinations** (see below) every day, so the page keeps getting fresh
   places. Never-posted destinations are picked first; older ones come back with a new colour theme.
3. `python3 run_day.py <tomorrow YYYY-MM-DD>` → `days/<date>/01..08-*.jpg` + `posts.json`, updates `posted.json`.
   Layouts (tm/styles.py), mixed through each day and changed when a destination repeats:
   `itinerary` (hero + script title, one row per day with photo + bullets; needs <= 5 day rows),
   `spokes` ("Top Sights in X" photo cards around a centre circle; needs >= 6 photos incl. inset),
   `map` (street/country map with photo stickers, "X Tourist Map / Bucket List" header),
   `places` ("Top 8 Places to Visit in X": numbered photo cards with a one-line `blurb` each; needs >= 6 stops with photo + blurb),
   `near` ("Places to Visit Near X": 6-8 nearby towns/sights around the city with straight-line km; needs a `nearby` block).
   Discovery posters (`places`, `near`) get their own caption from run_day.py, not `caption`.
   Colour themes also vary within the day. posts.json and posted.json record `style` and `theme`.
4. Look at all 8 posters (make one contact sheet with `tools/fetch_photo.py --sheet days/<date>/*.jpg`, Read it).
   Fix anything broken (clipped text, wrong photo, pins off the map) and re-run step 3.
5. `git add -A && git commit -m "Posters <date>" && git -c push.negotiate=true push origin travel-posters`
6. Check each `url` in posts.json returns HTTP 200 (curl -sI). Then for each post call Buffer `create_post`:
   channelId above, schedulingType `automatic`, mode `customScheduled`, dueAt = `slot`,
   text = `text`, assets = [{image:{id, metadata:{altText: alt}}}] (first `upload_asset` with the raw `url` to get the asset id),
   metadata.facebook.type = `post`.
   Before creating, `list_posts` (status scheduled) for that channel and skip slots that already have a post,
   so a re-run never double-posts. Never schedule a slot that is already in the past.

## Discovery content (do this every day too)
- Every new destination: add `blurb` to each stop that has a photo (one line, max ~70 characters, stable facts only).
  For cities with good day trips also add `nearby`: `{"center": "<geo key of city centre>", "items": [6-8 x
  {"name", "geo", "photo", "blurb"}], "tips": [4 x "<b>Label:</b> text"]}`. Geocode + check each item and LOOK at
  each photo, same rules as stops. Pick places roughly 20-200 km away that are real day trips. km is computed.
- Also backfill 2 existing destinations per day (blurbs and/or nearby), so more of the library can use these layouts.

- Wikipedia/Wikimedia often answers 429 to this IP: retry each title with ~20 s waits (fetch_photo prints FAIL on 429).

## Adding a destination (library.json entry)
Regions: USA, UK, Europe, Japan (rich-country travel only). Pick famous, well-photographed places not yet in
the library (e.g. Seattle, New Orleans, Las Vegas, Grand Canyon, Florence, Venice, Munich, Berlin, Dublin,
Copenhagen, Stockholm, Budapest, Hiroshima, Hokkaido, Nara...). Copy the shape of an existing entry:
- city poster: `kind:"city"`, 8–12 `stops` within one city (+ optional `inset` day trip), 3–5 `days` with `t`,`s`.
- country/road trip: `kind:"country"`, 6–9 stops, `days` use `lab` + `c` (c = the day number of that stop),
  `ndays`, `highlight:["Country name"]` (Natural Earth name) or `["state:California"]`, `attr:"Map: Esri, Natural Earth"`.
- `theme`: classic | sunset | ocean | sakura (Japan only) | royal | forest. `region`, `flag`, `title:[ "X In", "N Days"]`,
  `ribbon`, `hero` (photo path), `tips` (4 short lines, `<b>Label:</b> text`), `caption`, `tags`, `tags_all`
  (= tags + " #TravelGuide #TravelItinerary #BucketList #Wanderlust #TravelMap").
- Optional `avoid_styles: ["map", ...]` stops a layout being picked for that entry (use when photos are too few for it).
- Each stop: `name`, `day`, `geo` (exact key in geo.json), `photo` (`photos/<slug>.jpg` or null).
Steps: `python3 tools/geocode.py "<query>" ...` → check every coordinate is really that place (fix by hand if
not; Nominatim sometimes returns a county or another city). `python3 tools/fetch_photo.py "<Wikipedia title>" ...`
→ make a sheet and LOOK at every photo; set photo null (or delete the file) for logos, maps, diagrams, blurry
aerials or anything that is not clearly the named place. Render the new entry alone once and inspect it.

## Fact rules for captions and tips
Only stable, well-established facts (dates built, heights, UNESCO status). No prices, opening hours or
"best/biggest" claims you are not sure of; hedge with "one of the". Booking advice is fine as advice
("book ahead"). Caption format: title line with flag emoji, day lines, "Did you know?" 1–2 facts, "Tip:", a
save/tag call to action. Itineraries must be geographically sensible (nearby stops on the same day).
