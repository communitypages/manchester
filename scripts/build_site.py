"""Step 2 of the daily update: rebuilds index.html (and sitemap.xml, llms.txt) from the calendar copy.
Usage: python3 scripts/build_site.py --pages pages/ --today 2026-10-27 --window-end 2027-03-27
Stops without changing anything if the calendar looks wrong (e.g. the feed came back nearly empty).
"""
import argparse, contextlib, io, json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(__file__))
import events as mcr_sync, search_info as seo_head, landing_pages, geocode, poster_pages
import datetime as dt

MAX_REMOVED_SHARE = 0.15   # refuse if more than 15% of listings would disappear in one go
MIN_EVENTS = 100           # refuse if the calendar gives fewer listings than this

p = argparse.ArgumentParser()
p.add_argument('--pages', required=True); p.add_argument('--today', required=True); p.add_argument('--window-end', required=True)
p.add_argument('--page', default='index.html'); p.add_argument('--force', action='store_true')
a = p.parse_args()

DATA_TAG = '<script type="application/json" id="events-data">'
DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(a.page)), 'events.json')

def inline_data(html):
    """The events live in events.json; put them back into the page while it is rebuilt."""
    i = html.find(DATA_TAG) + len(DATA_TAG); j = html.find('</script>', i)
    if html[i:j].strip() == '[]' and os.path.exists(DATA_FILE):
        html = html[:i] + open(DATA_FILE).read().strip().replace('<', '\\u003c') + html[j:]
    return html

def split_data(html):
    """Move the events out of the page into events.json, so the home page stays small and fast."""
    i = html.find(DATA_TAG) + len(DATA_TAG); j = html.find('</script>', i)
    data = json.loads(html[i:j])
    geocode.add_locations(data, os.path.dirname(DATA_FILE))
    landing_pages.tag_pages(data, dt.date.fromisoformat(a.today))   # which special pages (50+, Family, Music…) each listing is on
    open(DATA_FILE, 'w').write(json.dumps(data, ensure_ascii=False, separators=(',', ':')))
    return html[:i] + '[]' + html[j:]

HOME_TAG = '<script type="application/json" id="home-data">'

def home_data(html, items, today, days=4, per_day=12):
    """Put the first activities of the next few days into the home page itself, so the home list shows
    straight away (and doesn't jump) while the full list loads. Only a few dozen listings, to keep the page small."""
    i = html.find(HOME_TAG)
    if i < 0: return html
    i += len(HOME_TAG); j = html.find('</script>', i)
    pick = {}
    for n in range(days):
        d = today + dt.timedelta(n)
        on = sorted((ev for ev, _ in items if seo_head.occurs(ev, d)), key=lambda ev: (ev.get('start') or '00:00', ev['title']))
        for ev in on[:per_day]: pick[ev['id']] = ev
    js = json.dumps(list(pick.values()), ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
    return html[:i] + js + html[j:]

html = inline_data(open(a.page).read())
full = tempfile.mktemp(suffix='.html'); open(full, 'w').write(html)
b0 = html.find('<body>') + len('<body>'); b1 = html.rfind('</body>')
head, tail = html[:b0], html[b1:]
before = len(json.loads(html[mcr_sync.page_parts(html)[0]:mcr_sync.page_parts(html)[1]]))

tmp = tempfile.mktemp(suffix='.html')
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    mcr_sync.cmd_build(a.pages, full, a.today, a.window_end, tmp)
report = json.loads(buf.getvalue())

problems = []
if report['total'] < MIN_EVENTS:
    problems.append(f"only {report['total']} listings from the calendar")
if before and len(report['removed']) > before * MAX_REMOVED_SHARE:
    problems.append(f"{len(report['removed'])} of {before} listings would be removed")
if problems and not a.force:
    print('NOT PUBLISHED: ' + '; '.join(problems))
    print('If this is expected, run the workflow by hand with "force" ticked.')
    sys.exit(1)

new, items = seo_head.apply(head + open(tmp).read() + tail, dt.date.fromisoformat(a.today))
open(a.page, 'w').write(home_data(split_data(new), items, dt.date.fromisoformat(a.today)))
d = os.path.dirname(os.path.abspath(a.page))
extra = landing_pages.build(d, items, dt.date.fromisoformat(a.today))
seo_head.write_extras(d, items, dt.date.fromisoformat(a.today), extra)
poster_pages.build(d, items, dt.date.fromisoformat(a.today))   # /posters/ (hidden while being tested)

# short report for the GitHub run page
out = os.environ.get('GITHUB_STEP_SUMMARY')
lines = [f"## Site rebuilt {a.today}", f"- Listings: {report['total']} ({len(items)} showing on the site)",
         f"- Added: {len(report['added'])}", f"- Removed (ended or deleted from calendar): {len(report['removed'])}",
         f"- Changed: {report['updated']}"]
for k, label in (('added', 'Added'), ('removed', 'Removed'), ('check_area', 'Area to check'), ('check_rules', 'Check against listing rules')):
    if report[k]:
        lines.append(f"\n### {label}\n" + '\n'.join('- ' + t for t in report[k][:60]))
text = '\n'.join(lines)
print(text)
if out:
    open(out, 'a').write(text + '\n')
