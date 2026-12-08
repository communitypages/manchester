# How the website updates itself

Every day at 5pm (UK winter time; 6pm in summer) GitHub runs `.github/workflows/update-site.yml`. No AI is involved.

1. **`read_calendar.py`** reads the private "MCR Free Community Events" Google Calendar (via the CALENDAR_ICAL_URL secret).
2. **`build_site.py`** rebuilds `index.html` from it, using:
   - **`events.py`** – turns calendar entries into listings (area, cost, repeats, duplicates).
   - **`search_info.py`** – adds the information Google and AI search tools read.
   - **`landing_pages.py`** – builds a page for each borough (`/area/…`) and each type of activity (`/activity/…`), plus the Christmas page (`/christmas/`, events with words like Christmas, festive, Santa or carols, until 31 December), the 50+ page (`/50-plus/`, which replaced `/55-plus/`, groups for over-50s, 55+ and 65+, plus Age UK, Good Neighbours and dementia-friendly sessions), the Family page (`/family/`, was `/kids/`, which now redirects), the Music page (`/music/`, the Music & singing category plus open mics, gigs, jams, folk and jazz nights, choirs and drumming) and the Women page (`/women/`, women-only and ladies groups, girls groups, menopause cafés, and mums and pregnancy groups by name). Each listing is also labelled with the special pages it is on (Christmas, 50+, Family, Women & girls, Music); `build_site.py` adds these to `events.json` as `pages`.
   - **`poster_pages.py`** – builds free printable posters and square Facebook pictures at `/posters/`: one "this week" poster per borough and one poster per group (by organiser name). No AI. Hidden from search engines. Group pages let the group pick dates, contact details and branding, and add their own activities (any price, including over £5); these are saved in the browser on their device only and never reach the website.
3. If anything changed, the new page is published.

**Safety:** nothing is published if the calendar gives fewer than 100 listings, or more than 15% would disappear
at once. GitHub then emails you. To publish anyway: Actions → "Update site from calendar" → Run workflow → tick "force".

**Results of each run:** GitHub → Actions → "Update site from calendar" → the run → summary (added, removed, things to check).

**To add or change events:** edit the Google Calendar. Don't edit `index.html` by hand – it is rebuilt every day
(except the page design and menu, which are kept).
