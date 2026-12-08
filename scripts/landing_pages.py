"""Builds one page per borough (/area/stockport/) and one per type of activity (/activity/coffee-chat/).
These give Google and AI search tools a page to match searches like "free things to do in Stockport"
or "coffee mornings Greater Manchester". Rebuilt every morning by build_site.py – don't edit the pages by hand.
"""
import os, re, json, html as H, datetime as dt
from search_info import SITE, EMAIL, COST_TEXT, DAYS, DAYNAME, when_text, clip, safe_link

# Borough -> the areas the site uses for it
BOROUGHS = {
    'Manchester': ['City centre & Ardwick', 'Hulme & Moss Side', 'Chorlton & Whalley Range', 'Fallowfield, Rusholme & Levenshulme',
                   'Gorton, Longsight & Openshaw', 'Didsbury & Withington', 'Wythenshawe', 'North Manchester'],
    'Salford': ['Salford'],
    'Trafford': ['Stretford & Old Trafford', 'Urmston & Flixton', 'Sale & Timperley', 'Altrincham & Hale', 'Partington'],
    'Stockport': ['Stockport & Marple'],
    'Tameside': ['Tameside'],
    'Oldham': ['Oldham'],
    'Rochdale': ['Rochdale'],
    'Bury': ['Bury'],
    'Bolton': ['Bolton'],
    'Wigan': ['Wigan'],
}
# Category in the calendar -> (web address, page heading, words people search for)
ACTIVITIES = {
    'Coffee & chat': ('coffee-chat', 'Coffee mornings and chatty cafés', 'coffee mornings, chatty cafés and social drop-ins'),
    'Wellbeing & support': ('wellbeing-support', 'Wellbeing and support groups', 'wellbeing groups, peer support and social groups'),
    'Family & kids': ('family-kids', 'Family, baby and toddler activities', 'stay and play, baby and toddler groups, storytimes and family activities'),
    'Learning & skills': ('learning-skills', 'ESOL, job clubs and learning', 'ESOL and English classes, job clubs, digital help and advice sessions'),
    'Active & sport': ('active-sport', 'Exercise, walks and sport', 'walking groups, chair exercise, yoga, tai chi, dance and sport'),
    'Outdoors & nature': ('outdoors-nature', 'Gardening and nature', 'community gardening, allotments, nature walks and park activities'),
    'Arts, crafts & writing': ('arts-crafts', 'Arts, crafts and writing groups', 'craft groups, knit and natter, art classes, book clubs and writing groups'),
    'Music & singing': ('music-singing', 'Choirs, singing and music', 'community choirs, singing groups and music sessions'),
    'Food & markets': ('food-markets', 'Lunch clubs, community meals and food', 'lunch clubs, community meals, food banks and pantries'),
    'Film & talks': ('film-talks', 'Free films and talks', 'community cinema, talks and lectures'),
    'Community': ('community', 'Community groups and events', 'community groups, residents\u2019 meetings and local events'),
}
GM = 'Greater Manchester'
# Christmas page (/christmas/): events whose title or details use one of these words, from now until 31 December
XMAS = re.compile(r'christmas|xmas|festive|santa|\bcarols\b|\bcarol (singing|service|concert)|grotto|panto(mime)?\b|mince pies?|'
                  r'wreath|yule|winter wonderland|nativity|reindeer|lights? switch[- ]on', re.I)
# ...but not groups that only mention Christmas to say when they close ("back after the Christmas break")
XMAS_IGNORE = re.compile(r'\b(after|before|over|during|until|till|for|around|between|from) (the )?(christmas|xmas)\b|'
                         r'\b(christmas|xmas|festive) (break|holidays?|closure|shut ?down|period)\b|\bclosed\b[^.]{0,30}\b(christmas|xmas)\b', re.I)


def is_xmas(ev):
    return bool(XMAS.search(XMAS_IGNORE.sub(' ', ev['title'])) or XMAS.search(XMAS_IGNORE.sub(' ', ev.get('info') or '')))


# 50+ page (/50-plus/): groups for over-50s, 55+, 65+ etc., plus Age UK and Good Neighbours groups
OLDER = re.compile(r'\b(50|55|60|65|70)\s?\+|\bover[- ]?(45|50|55|60|65|70)s?\b|\b(45|50|55|60|65)\s?(and|&) over\b|'
                   r'\bolder (people|person|adults?|men|women|residents|lgbt\w*)\b|\bpensioners?\b|\bretire(d|es|ment)\b|'
                   r'\bsenior citizens?\b|\bsilver\b|\blater life\b|\bageing\b|\bage friendly\b|\bdementia\b|\bmemory caf', re.I)
OLDER_ORGS = re.compile(r'\bage uk\b|good neighbours|pensioners', re.I)


def is_older(ev):
    return bool(OLDER.search(ev['title']) or OLDER.search(ev.get('info') or '') or OLDER_ORGS.search(ev.get('org') or '')
                or OLDER_ORGS.search(ev['title']))


# Kids page (/kids/): everything in the "Family & kids" category, plus other activities that are clearly for
# babies, children or teenagers (or welcome them), e.g. Bookstart, teen book clubs, youth groups for ages 13-25
KIDS = re.compile(r'\bbab(y|ies)\b|\btoddlers?\b|\btots\b|\bunder[- ]?(5|five)s\b|\bkids\b|stay (and|&) play|\bplay ?groups?\b|\bstory ?time|'
                  r'\bbookstart\b|\bteens?\b|\bteenagers?\b|\byouth (club|group|voice)|\bjuniors?\b|\bhalf[- ]term\b|family[- ]friendly|'
                  r'\b(for|with) (their |your )?(children|kids)\b|\bchildren (aged|under|and (parents|carers|families|young people))|\bchildren welcome|'
                  r'\bages? ([4-9]|1[0-5]) ?(-|–|to) ?\d\d?\b|\(([4-9]|1[0-5]) ?(-|–) ?\d\d?\)', re.I)
# words that only count in the activity's name (too broad in the details, e.g. "support for families")
KIDS_TITLE = re.compile(r'\bchild(ren)?\b|\bfamil(y|ies)\b|\bmums?\b|\bdads?\b|\bparents? (and|&) (baby|babies|toddlers?|child|children|kids)\b|'
                        r'\brhyme ?time\b(?! \(poetry)|\bteens?\b', re.I)
KIDS_IGNORE = re.compile(r"family history|\bno (children|kids)\b|adults? only|over[- ]18s? only|street children|young people's mental health charity", re.I)
KIDS_CAT = 'Family & kids'
# Clearly not for children, even if the category says 'Family & kids' (e.g. the venue is a youth centre):
# 18+ or adult-only groups, over-50s/55s/65s groups, courses for ages 19 and up, training for professionals
NOT_KIDS = re.compile(r'\b(ages? )?18 ?\+|\bover[- ]?(18|[5-9]\d)s?\b(?! ?months)|\b[5-9]\d ?\+|\badult wellbeing\b|\bages? (19|[2-9]\d) ?(-|–|to)|'
                      r'\b(youth|social) workers\b|\bfor (youth workers|professionals|practitioners)\b', re.I)


def is_kids(ev):
    if NOT_KIDS.search(ev['title'] + ' ' + (ev.get('info') or '')): return False
    if ev.get('category') == KIDS_CAT: return True
    t, i = KIDS_IGNORE.sub(' ', ev['title']), KIDS_IGNORE.sub(' ', ev.get('info') or '')
    return bool(KIDS.search(t + ' ' + i) or KIDS_TITLE.search(t))


# Women and girls page (/women/): women-only and ladies' groups, girls' groups, menopause cafés, and (by name only) mums' and pregnancy groups
WOMEN = re.compile(r"\bwom[ae]n'?s?\b|\bladies\b|\bgirls?'?s?\b|\bwomanleigh\b|\bmenopaus\w*|\bsisterhood\b", re.I)
# words that only count in the activity's name (too broad in the details, e.g. "for parents and carers")
WOMEN_TITLE = re.compile(r"\bmums?\b|\bmothers?'?s?\b|\bpregnan\w*", re.I)
# mixed groups that mention women, e.g. "open to men and women"
WOMEN_IGNORE = re.compile(r"\b(men|boys) (and|&) (wom[ae]n|ladies|girls)\b|\b(wom[ae]n|ladies|girls) (and|&) (men|boys)\b", re.I)


def is_women(ev):
    t, i = WOMEN_IGNORE.sub(' ', ev['title']), WOMEN_IGNORE.sub(' ', ev.get('info') or '')
    return bool(WOMEN.search(t + ' ' + i) or WOMEN_TITLE.search(t))


# Women and girls page: which listings are girls' groups (shown under "Girls"), by name only.
# Older women's clubs called "The Girl's Club" or "Golden Girls" stay with the women's listings.
GIRLS = re.compile(r"\bgirls?'?s?\b|\bguides\b|\bbrownies\b|\brainbows\b|\bGFS\b", re.I)
NOT_GIRLS = re.compile(r"over.?50|\b(50|55|65)\+|age uk|golden girls|\bladies\b|girl'?s club book", re.I)
# listings for women AND girls together show under both buttons
BOTH = re.compile(r"\bwom[ae]n'?s? (&|and) girls\b", re.I)


def girls_kind(ev):
    """'both', 'girls' or 'women' for a listing on the Women and girls page."""
    t = ev['title']
    if BOTH.search(t): return 'both'
    if GIRLS.search(t) and not NOT_GIRLS.search(t + ' ' + (ev.get('info') or '')): return 'girls'
    return 'women'


# Music page (/music/): everything in the "Music & singing" category, plus music nights, open mics, gigs, jams,
# folk and jazz nights, choirs and drumming listed under other categories
MUSIC = re.compile(r"\b(live music|music (night|session|club|jam)s?|open mic|gigs?|jam (night|session)s?|jazz|blues|"
                   r"folk (club|session|night|music)|trad(itional)? (music )?session|acoustic|sing-?alongs?|singarounds?|karaoke|"
                   r"choirs?|ukuleles?|concerts?|brass band|drumming|drum circle|samba band|orchestra)\b", re.I)
MUSIC_IGNORE = re.compile(r"baby blues|winter blues|beat the blues|no (live )?music", re.I)
MUSIC_CAT = 'Music & singing'


def is_music(ev):
    if ev.get('category') == MUSIC_CAT: return True
    return bool(MUSIC.search(MUSIC_IGNORE.sub(' ', ev['title'] + ' ' + (ev.get('info') or ''))))


def xmas_end(today):
    return dt.date(today.year if today.month >= 7 else today.year - 1, 12, 31)


# The special pages, in menu order: (address, label, test). Each listing shows which of these it is on.
def special_pages(ev, today):
    out = []
    if today <= xmas_end(today) and is_xmas(ev): out.append('christmas')
    if is_older(ev): out.append('50-plus')
    if is_kids(ev): out.append('family')
    if is_women(ev): out.append('women')
    if is_music(ev): out.append('music')
    return out


def tag_pages(events, today):
    """Adds 'pages' (e.g. ['50-plus', 'music']) to each listing, so the site can label it with the special pages it is on."""
    for ev in events:
        p = special_pages(ev, today)
        if p: ev['pages'] = p
        else: ev.pop('pages', None)


def slug(s): return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')


STYLE = '''body{margin:0;background:#F3F5EF;color:#15302B;font:17px/1.6 "Atkinson Hyperlegible","Segoe UI",system-ui,-apple-system,sans-serif}
.wrap{max-width:820px;margin:0 auto;padding:28px 16px 60px}a{color:#1C6B61}
h1{font:800 clamp(28px,5.5vw,40px)/1.1 "Bricolage Grotesque","Segoe UI",system-ui,sans-serif;margin:12px 0 14px}
h2{font:800 22px/1.2 "Bricolage Grotesque","Segoe UI",system-ui,sans-serif;margin:32px 0 8px}
h3{font-size:18px;margin:22px 0 6px}ul.ev{list-style:none;padding:0;margin:0}
ul.ev li{background:#fff;border:1px solid #D6DED5;border-radius:12px;padding:12px 14px;margin:8px 0}
ul.ev .t{font-weight:700}ul.ev .m{font-size:15px;color:#3D5650}ul.ev .i{font-size:15px;margin-top:4px}
.btn{display:inline-flex;align-items:center;justify-content:center;box-sizing:border-box;height:48px;min-width:140px;background:#1C6B61;color:#fff;font:700 16px/1.2 "Atkinson Hyperlegible","Segoe UI",system-ui,sans-serif;border:0;text-decoration:none;border-radius:999px;padding:0 22px;margin:4px 6px 4px 0;cursor:pointer;vertical-align:middle}
.lead{font-size:18px}.links{font-size:15px;line-height:1.9}
footer{border-top:1px solid #D6DED5;margin-top:40px;padding-top:16px;font-size:15px;color:#56706A}
@media print{.topnav,.btn,footer,.links{display:none!important}ul.ev li{break-inside:avoid}}'''


def topnav(html_of_index_page):
    """Reuse the site's top menu from the About page so every page matches."""
    m = re.search(r'<!--topnav-start-->.*?<!--topnav-end-->', html_of_index_page, re.S)
    return re.sub(r' aria-current="page"', '', m.group(0)) if m else ''


def browse_links(current=None):
    e = H.escape
    a = ' · '.join(('<strong>' + e(b) + '</strong>') if current == f'/area/{slug(b)}/' else f'<a href="/area/{slug(b)}/">{e(b)}</a>' for b in BOROUGHS)
    c = ' · '.join(('<strong>' + e(v[1]) + '</strong>') if current == f'/activity/{v[0]}/' else f'<a href="/activity/{v[0]}/">{e(v[1])}</a>'
                   for v in ACTIVITIES.values())
    return f'<nav class="links" aria-label="Browse"><h2>Browse by area</h2><p>{a}</p><h2>Browse by activity</h2><p>{c}</p></nav>'


def day_key(ev):
    by = (ev.get('rule') or {}).get('byday') or ['MO']
    if len(by) == 7: return -1
    return min(DAYS.index(d) for d in by)


def item(ev, nd, show_area):
    e = H.escape
    meta = [when_text(ev, nd), ev.get('venue', '')]
    if show_area and ev.get('area'): meta.append(ev['area'])
    meta.append(COST_TEXT.get(ev.get('cost'), ev.get('cost') or '£5 and under'))
    s = f'<li><div class="t">{e(ev["title"])}</div><div class="m">{" · ".join(e(x) for x in meta if x)}'
    if ev.get('org'): s += ' · Run by ' + e(ev['org'])
    s += '</div>'
    if ev.get('info'): s += f'<div class="i">{e(clip(ev["info"], 320))}</div>'
    if safe_link(ev.get('link')): s += f' <a href="{e(ev["link"])}" rel="nofollow noopener">More info</a>'
    return s + '</li>'


def listing(items, show_area):
    regular = [x for x in items if x[0].get('rule')]
    oneoff = sorted([x for x in items if not x[0].get('rule')], key=lambda x: (x[1], x[0].get('start', '')))
    h = []
    if regular:
        h.append('<h2>Regular weekly and monthly groups</h2>')
        for i, label in [(-1, 'Every day')] + [(i, DAYNAME[d] + 's') for i, d in enumerate(DAYS)]:
            day = sorted([x for x in regular if day_key(x[0]) == i], key=lambda x: (x[0].get('start', ''), x[0]['title']))
            if day:
                h.append(f'<h3>{label}</h3><ul class="ev">' + ''.join(item(*x, show_area) for x in day) + '</ul>')
    if oneoff:
        h.append('<h2>One-off events coming up</h2><ul class="ev">' + ''.join(item(*x, show_area) for x in oneoff) + '</ul>')
    if not items:
        h.append('<p>Nothing is listed here at the moment. Know a free or low-cost group? '
                 f'<a href="/add/">Tell us about it</a>.</p>')
    return '\n'.join(h)


def page(path, title, desc, h1, intro, body, nav, crumb, today):
    e = H.escape
    url = SITE + path.lstrip('/')
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'CollectionPage', 'name': title, 'url': url, 'description': desc, 'inLanguage': 'en-GB',
         'dateModified': today.isoformat(), 'isPartOf': {'@type': 'WebSite', 'name': 'Community Pages', 'url': SITE}},
        {'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Community Pages', 'item': SITE},
            {'@type': 'ListItem', 'position': 2, 'name': crumb, 'item': url}]}]}
    return f'''<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta name="robots" content="index,follow">
<meta name="theme-color" content="#15302B">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Community Pages">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:locale" content="en_GB">
<meta property="og:image" content="https://communitypages.org.uk/share.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Community Pages: find activities near you. Local groups across Greater Manchester.">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False).replace('<', '\\u003c')}</script>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="preload" as="style" href="https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible:wght@400;700&family=Bricolage+Grotesque:opsz,wght@12..96,800&display=swap" onload="this.onload=null;this.rel=\'stylesheet\'"><noscript><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible:wght@400;700&family=Bricolage+Grotesque:opsz,wght@12..96,800&display=swap"></noscript>
<style>{STYLE}</style>
</head>
<body><!--email_off-->
{nav}
<main class="wrap">
<h1>{e(h1)}</h1>
<p class="lead">{intro}</p>
<p>Updated {today.strftime('%-d %B %Y')}. Things change, so please check with the organiser before you go.</p>
<p><a class="btn" href="/">Search all activities by date and postcode</a></p>
{body}
{browse_links(path)}
<footer><a href="/">Find activities</a> · <a href="/about/">About</a> · <a href="/link-workers/">For link workers</a> · <a href="/for-partners/">For partners</a> · <a href="/add/">Add an event</a> · <a href="/support/">Support us</a> · <a href="/privacy/">Privacy</a> · <a href="/terms/">Terms</a> · <a href="https://www.linkedin.com/company/communitypages/" rel="noopener">LinkedIn</a> · <a href="mailto:{EMAIL}">{EMAIL}</a></footer>
</main>
<!--/email_off--></body>
</html>
'''


# Share picture (shown when a link is shared on WhatsApp, Facebook etc.): its own one for some pages, otherwise share.png
SHARE_IMAGES = {
    '/women/': ('share-women.png', 'Community Pages: women\u2019s and girls\u2019 activities under \u00a35, near you across Greater Manchester.'),
    '/50-plus/': ('share-50-plus.png', 'Community Pages: 50+ activities near you. Free and \u00a35 and under across Greater Manchester.'),
    '/christmas/': ('share-christmas.png', 'Community Pages: Christmas activities near you. Free and \u00a35 and under across Greater Manchester.'),
    '/family/': ('share-family.png', 'Community Pages: family activities near you. Free and \u00a35 and under across Greater Manchester.'),
    '/music/': ('share-music.png', 'Community Pages: music activities near you. Free and \u00a35 and under across Greater Manchester.'),
}


def share_image(path):
    return SHARE_IMAGES.get(path, ('share.png', 'Community Pages: find activities near you. Local groups across Greater Manchester.'))


def app_page(folder, path, title, desc, h1, intro, body, only, today):
    """A copy of the home page (same search box, date, postcode and Search button) that only shows some activities.
    `only` = regular expressions the page uses to pick its activities: 'text' (title or details) and 'org' (organiser)."""
    e = H.escape
    s = open(os.path.join(folder, 'index.html')).read()
    s = re.sub(r'(<script type="application/json" id="home-data">).*?(</script>)', r'\1[]\2', s, count=1, flags=re.S)
    url = SITE + path.lstrip('/')
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'CollectionPage', 'name': title, 'url': url, 'description': desc, 'inLanguage': 'en-GB',
         'dateModified': today.isoformat(), 'isPartOf': {'@type': 'WebSite', 'name': 'Community Pages', 'url': SITE}},
        {'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Community Pages', 'item': SITE},
            {'@type': 'ListItem', 'position': 2, 'name': h1, 'item': url}]}]}
    a, b = s.index('<!--seo-start-->') + len('<!--seo-start-->'), s.index('<!--seo-end-->')
    old = s[a:b]
    keep = old[:old.index('<title>')]          # the small script and style that hide the plain list once the page loads
    csp = re.search(r'<meta http-equiv="Content-Security-Policy"[^>]*>', old)
    head = keep + f'''<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta name="robots" content="index,follow">
{csp.group(0) if csp else ''}
<meta name="referrer" content="strict-origin-when-cross-origin">
<meta name="theme-color" content="#15302B">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Community Pages">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:locale" content="en_GB">
<meta property="og:image" content="https://communitypages.org.uk/{share_image(path)[0]}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{e(share_image(path)[1])}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False).replace('<', '\\u003c')}</script>
'''
    s = s[:a] + head + s[b:]
    # plain list for search engines and for anyone without JavaScript
    a, b = s.index('<!--seo-list-start-->'), s.index('<!--seo-list-end-->')
    plain = (f'<!--seo-list-start--><p id="seo-loading">Loading…</p><div class="wrap" id="seo-list"><h1>{e(h1)}</h1><p>{intro}</p>'
             f'<p>Updated {today.strftime("%-d %B %Y")}. Please check with the organiser before you go.</p>{body}{browse_links(path)}</div>')
    s = s[:a] + plain + s[b:]
    # tell the search app which activities to show
    cfg = json.dumps({'text': only.get('text'), 'org': only.get('org'), 'ignore': only.get('ignore'), 'areas': only.get('areas'), 'cat': only.get('cat'), 'title': only.get('title'), 'when': only.get('when'), 'until': only.get('until'), 'split': only.get('split'), 'h1': e(h1), 'intro': e(only['short'])}, ensure_ascii=False).replace('<', '\\u003c')
    s = s.replace('<script id="app-js">', f'<script>window.CP_ONLY={cfg};</script><script id="app-js">', 1)
    # menu: highlight this page instead of the home page
    s = s.replace('<a class="logo" href="/" aria-current="page">', '<a class="logo" href="/">', 1)
    s = s.replace(f'<a class="l" href="{path}">', f'<a class="l" href="{path}" aria-current="page">', 1)
    return s


def redirect_page(to):
    url = SITE + to.lstrip('/')
    return (f'<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><title>Moved to {url}</title>'
            f'<link rel="canonical" href="{url}"><meta name="robots" content="noindex">'
            f'<meta http-equiv="refresh" content="0; url={to}">'
            f'<script>location.replace("{to}"+location.search+location.hash)</script></head>'
            f'<body><p>This page has moved to <a href="{to}">{url}</a>.</p></body></html>\n')


def build(folder, items, today):
    """Writes the area and activity pages. Returns their paths (e.g. 'area/stockport/') for the sitemap."""
    nav = topnav(open(os.path.join(folder, 'about', 'index.html')).read())
    written = []

    def save(path, text):
        d = os.path.join(folder, path.strip('/'))
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, 'index.html'), 'w').write(text)
        written.append(path.lstrip('/'))

    for borough, areas in BOROUGHS.items():
        mine = [x for x in items if x[0].get('area') in areas]
        n = len(mine)
        where = f'{borough}, {GM}' if borough != 'Manchester' else 'Manchester'
        title = f'Free things to do in {borough} – £5 and under | Community Pages'
        desc = (f'{n} free, donation and £5-or-less activities in {where}: coffee mornings, ESOL, walks, '
                f'stay and play, craft groups, lunch clubs and more. Checked by hand, updated daily.')
        parts = '' if len(areas) == 1 else ' Covers ' + ', '.join(areas) + '.'
        intro = (f'{n} free, donation-based and £5-or-less activities and groups in {H.escape(where)}.{H.escape(parts)} '
                 'Good for anyone looking for something to do nearby, and for social prescribing link workers.')
        path = f'/area/{slug(borough)}/'
        save(path, app_page(folder, path, title, desc, f'Things to do in {borough}', intro,
                            listing(mine, show_area=len(areas) > 1),
                            {'areas': areas, 'short': f'Free and low-cost groups and activities in {where}.'}, today))

    for cat, (s, heading, words) in ACTIVITIES.items():
        mine = sorted([x for x in items if x[0].get('category') == cat], key=lambda x: x[0].get('area', ''))
        n = len(mine)
        title = f'{heading} in {GM} | Community Pages'
        desc = f'{n} {words} across {GM}. All free, donation or £5 or less. Checked by hand, updated daily.'
        intro = f'{n} {H.escape(words)} across {GM}, all free, donation-based or £5 or less.'
        path = f'/activity/{s}/'
        save(path, app_page(folder, path, title, desc, heading, intro, listing(mine, show_area=True),
                            {'cat': cat, 'short': f'Free and low-cost {words} across {GM}.'}, today))
    # Christmas page
    end = xmas_end(today)
    mine = [x for x in items if x[1] <= end and is_xmas(x[0])]
    oneoff = sorted([x for x in mine if not x[0].get('rule')], key=lambda x: (x[1], x[0].get('start', ''), x[0]['title']))
    regular = sorted([x for x in mine if x[0].get('rule')], key=lambda x: (day_key(x[0]), x[0].get('start', ''), x[0]['title']))
    body = []
    last = None
    for ev, nd in oneoff:
        if nd != last:
            body.append(('</ul>' if last else '') + f'<h3>{nd.strftime("%A %-d %B")}</h3><ul class="ev">')
            last = nd
        body.append(item(ev, nd, True))
    if last: body.append('</ul>')
    if regular:
        body.append('<h2>Regular groups with a Christmas theme</h2><ul class="ev">' + ''.join(item(*x, True) for x in regular) + '</ul>')
    if not mine:
        body.append('<p>No Christmas activities are listed at the moment. Running a free or low-cost Christmas event? '
                    '<a href="/add/">Tell us about it</a>.</p>')
    n = len(mine)
    path = '/christmas/'
    save(path, app_page(folder, path, f'Free Christmas activities in {GM} – £5 and under | Community Pages',
                        f'{n} free, donation and £5-or-less Christmas events across {GM}: Santa visits, carols, Christmas meals, '
                        'wreath making and festive crafts. Search by date and postcode. Updated daily.',
                        f'Christmas activities in {GM}',
                        f'{n} free, donation-based and £5-or-less Christmas events across {GM}, from now until 31 December: '
                        'Santa visits, carols, Christmas meals, wreath making and festive crafts.',
                        '\n'.join(body), {'text': XMAS.pattern, 'ignore': XMAS_IGNORE.pattern, 'when': 'all', 'until': end.isoformat(), 'short': 'Free and low-cost Christmas activities across Greater Manchester.'}, today))
    # 50+ page, grouped by borough
    mine = [x for x in items if is_older(x[0])]
    where = {a: b for b, areas in BOROUGHS.items() for a in areas}
    body, jump = [], []
    for borough in BOROUGHS:
        here = [x for x in mine if where.get(x[0].get('area')) == borough]
        if not here: continue
        regular = sorted([x for x in here if x[0].get('rule')], key=lambda x: (day_key(x[0]), x[0].get('start', ''), x[0]['title']))
        oneoff = sorted([x for x in here if not x[0].get('rule')], key=lambda x: (x[1], x[0].get('start', ''), x[0]['title']))
        jump.append(f'<a href="#{slug(borough)}">{H.escape(borough)} ({len(here)})</a>')
        body.append(f'<h2 id="{slug(borough)}">{H.escape(borough)}</h2><ul class="ev">' + ''.join(item(*x, True) for x in regular + oneoff) + '</ul>')
    if jump:
        body.insert(0, '<p class="links"><strong>Jump to:</strong> ' + ' · '.join(jump) + '</p>')
    else:
        body.append('<p>Nothing is listed here at the moment. Know a free or low-cost group for people 50+? '
                    '<a href="/add/">Tell us about it</a>.</p>')
    n = len(mine)
    path = '/50-plus/'
    save(path, app_page(folder, path, f'50+ activities in {GM} – free and £5 and under | Community Pages',
                        f'{n} free, donation and £5-or-less activities for people aged 50+ across {GM}: lunch clubs, coffee mornings, '
                        'chair exercise, singing, digital help and more. Search by date and postcode. Updated daily.',
                        f'50+ activities in {GM}',
                        f'{n} free, donation-based and £5-or-less groups for people aged 50 and over across {GM}, including over-50s, 55+ and 65+ '
                        'groups, Age UK and Good Neighbours activities, and dementia-friendly sessions. The age shown in each title is the group\u2019s own.',
                        '\n'.join(body), {'text': OLDER.pattern, 'org': OLDER_ORGS.pattern,
                                           'short': 'Free and low-cost groups for people aged 50 and over across Greater Manchester.'}, today))
    # Family page (/family/, was /kids/), grouped by borough
    mine = [x for x in items if is_kids(x[0])]
    body, jump = [], []
    for borough in BOROUGHS:
        here = [x for x in mine if where.get(x[0].get('area')) == borough]
        if not here: continue
        regular = sorted([x for x in here if x[0].get('rule')], key=lambda x: (day_key(x[0]), x[0].get('start', ''), x[0]['title']))
        oneoff = sorted([x for x in here if not x[0].get('rule')], key=lambda x: (x[1], x[0].get('start', ''), x[0]['title']))
        jump.append(f'<a href="#{slug(borough)}">{H.escape(borough)} ({len(here)})</a>')
        body.append(f'<h2 id="{slug(borough)}">{H.escape(borough)}</h2><ul class="ev">' + ''.join(item(*x, True) for x in regular + oneoff) + '</ul>')
    if jump:
        body.insert(0, '<p class="links"><strong>Jump to:</strong> ' + ' · '.join(jump) + '</p>')
    else:
        body.append('<p>Nothing is listed here at the moment. Know a free or low-cost group for children or families? '
                    '<a href="/add/">Tell us about it</a>.</p>')
    n = len(mine)
    path = '/family/'
    save(path, app_page(folder, path, f'Free family activities in {GM} – things to do with kids, £5 and under | Community Pages',
                        f'{n} free, donation and £5-or-less activities for babies, children and teenagers across {GM}: stay and play, '
                        'baby and toddler groups, storytimes, Bookstart, youth groups and family events. Search by date and postcode. Updated daily.',
                        f'Family activities in {GM}',
                        f'{n} free, donation-based and £5-or-less activities for babies, children, teenagers and their families across {GM}: '
                        'stay and play, baby and toddler groups, storytimes, Bookstart Bear Club, youth groups and family events.',
                        '\n'.join(body), {'cat': KIDS_CAT, 'text': KIDS.pattern, 'title': KIDS_TITLE.pattern, 'ignore': KIDS_IGNORE.pattern,
                                           'short': 'Free and low-cost activities for babies, children, teenagers and families across Greater Manchester.'}, today))
    # the old /kids/ address sends people on to /family/ (links on flyers and in old posts keep working)
    os.makedirs(os.path.join(folder, 'kids'), exist_ok=True)
    open(os.path.join(folder, 'kids', 'index.html'), 'w').write(redirect_page('/family/'))
    # Women and girls page: women's listings grouped by borough, then girls' groups in their own section
    mine = [x for x in items if is_women(x[0])]
    girls = [x for x in mine if girls_kind(x[0]) != 'women']
    womens = [x for x in mine if girls_kind(x[0]) != 'girls']
    body, jump = [], []
    for borough in BOROUGHS:
        here = [x for x in womens if where.get(x[0].get('area')) == borough]
        if not here: continue
        regular = sorted([x for x in here if x[0].get('rule')], key=lambda x: (day_key(x[0]), x[0].get('start', ''), x[0]['title']))
        oneoff = sorted([x for x in here if not x[0].get('rule')], key=lambda x: (x[1], x[0].get('start', ''), x[0]['title']))
        jump.append(f'<a href="#{slug(borough)}">{H.escape(borough)} ({len(here)})</a>')
        body.append(f'<h2 id="{slug(borough)}">{H.escape(borough)}</h2><ul class="ev">' + ''.join(item(*x, True) for x in regular + oneoff) + '</ul>')
    if girls:
        regular = sorted([x for x in girls if x[0].get('rule')], key=lambda x: (day_key(x[0]), x[0].get('start', ''), x[0]['title']))
        oneoff = sorted([x for x in girls if not x[0].get('rule')], key=lambda x: (x[1], x[0].get('start', ''), x[0]['title']))
        jump.insert(0, f'<a href="#girls">Girls’ groups ({len(girls)})</a>')
        body.insert(0, '<h2 id="girls">Girls’ groups</h2><ul class="ev">' + ''.join(item(*x, True) for x in regular + oneoff) + '</ul>')
    if jump:
        body.insert(0, '<p class="links"><strong>Jump to:</strong> ' + ' · '.join(jump) + '</p>')
    else:
        body.append('<p>Nothing is listed here at the moment. Know a free or low-cost group for women or girls? '
                    '<a href="/add/">Tell us about it</a>.</p>')
    n = len(mine)
    path = '/women/'
    save(path, app_page(folder, path, f'Women’s and girls’ groups and activities in {GM} – free and £5 and under | Community Pages',
                        f'{n} free, donation and £5-or-less activities for women and girls across {GM}: women’s groups, girls’ groups, '
                        'ladies’ exercise, craft groups, choirs, menopause cafés and mums’ walks. Search by date and postcode. Updated daily.',
                        'Women and girls',
                        f'{n} free, donation-based and £5-or-less groups and activities for women and girls across {GM}: women’s and ladies’ groups, '
                        'girls’ groups and youth clubs, women-only exercise, craft groups, choirs, menopause cafés, and walking groups for mums and pregnant women. '
                        'Some groups have an age range, shown in the title.',
                        '\n'.join(body), {'text': WOMEN.pattern, 'title': WOMEN_TITLE.pattern, 'ignore': WOMEN_IGNORE.pattern,
                                           'split': {'girls': GIRLS.pattern, 'notGirls': NOT_GIRLS.pattern, 'both': BOTH.pattern},
                                           'short': 'Free and low-cost groups and activities for women and girls across Greater Manchester.'}, today))
    # Music page (/music/), grouped by borough
    mine = [x for x in items if is_music(x[0])]
    body, jump = [], []
    for borough in BOROUGHS:
        here = [x for x in mine if where.get(x[0].get('area')) == borough]
        if not here: continue
        regular = sorted([x for x in here if x[0].get('rule')], key=lambda x: (day_key(x[0]), x[0].get('start', ''), x[0]['title']))
        oneoff = sorted([x for x in here if not x[0].get('rule')], key=lambda x: (x[1], x[0].get('start', ''), x[0]['title']))
        jump.append(f'<a href="#{slug(borough)}">{H.escape(borough)} ({len(here)})</a>')
        body.append(f'<h2 id="{slug(borough)}">{H.escape(borough)}</h2><ul class="ev">' + ''.join(item(*x, True) for x in regular + oneoff) + '</ul>')
    if jump:
        body.insert(0, '<p class="links"><strong>Jump to:</strong> ' + ' · '.join(jump) + '</p>')
    else:
        body.append('<p>Nothing is listed here at the moment. Know a free or low-cost music night, choir or open mic? '
                    '<a href="/add/">Tell us about it</a>.</p>')
    n = len(mine)
    path = '/music/'
    save(path, app_page(folder, path, f'Free music nights, open mics and choirs in {GM} – £5 and under | Community Pages',
                        f'{n} free, donation and £5-or-less music activities across {GM}: open mics, live music and jam nights, folk and jazz, '
                        'community choirs, ukulele groups and drumming. Search by date and postcode. Updated daily.',
                        f'Music in {GM}',
                        f'{n} free, donation-based and £5-or-less music activities across {GM}: open mics, live music, jam sessions, folk and jazz nights, '
                        'community choirs, singing groups, ukulele groups and drumming.',
                        '\n'.join(body), {'cat': MUSIC_CAT, 'text': MUSIC.pattern, 'ignore': MUSIC_IGNORE.pattern,
                                           'short': 'Free and low-cost music nights, open mics, choirs and music groups across Greater Manchester.'}, today))
    return written
