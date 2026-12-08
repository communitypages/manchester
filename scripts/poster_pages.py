"""Printable posters and shareable pictures, made from the calendar. No AI: plain rules only.
- /posters/                 a list of every borough and group, with a search box
- /posters/<borough>/       "this week" poster for each borough (next 7 days, by day)
- /posters/group/<group>/   poster for each group (its regular activities by day, plus one-offs coming up)
Each page has an A4 poster (Print button) and a square picture for Facebook/Instagram (screenshot it).
Rebuilt every day by build_site.py. Pages are hidden from search engines and the menu while being tested.
"""
import os, re, csv, json, html as H, datetime as dt
from search_info import COST_TEXT, DAYS, DAYNAME, occurs, time_text, rule_text, has_time
from landing_pages import BOROUGHS, slug, topnav
import qr

E = H.escape
ONEOFF_WEEKS = 8      # one-off events shown on a group poster: the next 8 weeks
SQUARE_MAX = 6        # activities shown on the square picture

# Groups directory: website, socials, email and phone for each group. Kept in the Google Sheet
# "Community Pages – groups directory"; the daily update downloads it to GROUPS_CSV (else uses scripts/groups.csv).
def load_directory():
    path = os.environ.get('GROUPS_CSV') or os.path.join(os.path.dirname(__file__), 'groups.csv')
    out = {}
    try:
        with open(path, newline='', encoding='utf-8') as f:
            for r in csv.reader(f):
                if len(r) < 7 or not r[0].strip() or r[0].startswith('Group ('): continue
                out[r[0].strip().lower()] = {'website': r[1], 'facebook': r[2], 'instagram': r[3], 'other': r[4], 'email': r[5], 'phone': r[6]}
    except OSError:
        pass
    return out


def web(u):
    u = (u or '').strip()
    if not u: return ''
    if not re.match(r'^https?://', u, re.I): u = 'https://' + u
    return u if re.match(r'^https?://[^\s"<>]+$', u) else ''


def short_url(u):
    """Web address without https:// or www. Long page addresses are cut back to the site name so they fit."""
    u = re.sub(r'^https?://(www\.)?', '', u).rstrip('/')
    return u.split('/')[0] if len(u) > 32 and not u.startswith(('facebook.com', 'instagram.com')) else u


def online_links(c):
    """The group's contact details as a simple list: Website, Facebook, Email, Telephone, Instagram."""
    if not c: return ''
    rows = []
    for key, label in (('website', 'Website'), ('facebook', 'Facebook'), ('email', 'Email'), ('phone', 'Telephone'),
                       ('instagram', 'Instagram'), ('other', 'More')):
        v = (c.get(key) or '').strip()
        if not v: continue
        if key == 'email':
            val = f'<a href="mailto:{E(v)}">{E(v)}</a>'
        elif key == 'phone':
            val = f'<a href="tel:{E(re.sub(r"[^0-9+]", "", v))}">{E(v)}</a>'
        else:
            u = web(v)
            if not u: continue
            val = f'<a href="{E(u)}" rel="noopener" target="_blank">{E(short_url(u))}</a>'
        rows.append(f'<li><b>{label}:</b> {val}</li>')
    if not rows: return ''
    return '<ul class="contact-list">' + ''.join(rows) + '</ul>'



# Group names on the poster pages. Different spellings of the same group are merged here so each group has one
# page. (The calendar itself isn't changed.) Add a line here to merge or rename a group.
GROUP_NAMES = {
    "42nd street (young people's mental health charity)": "42nd Street",
    'age uk manchester (ageing well), in partnership with nhs greater manchester mental health': 'Age UK Manchester (Ageing Well)',
    'bluesci support': 'BlueSCI Broomwood',
    'times vary by age': 'BlueSCI Broomwood',
    'coppice library gardening group': 'BlueSCI Coppice',
    'bolton library and museum services': 'Bolton Libraries',
    'bury hospice / bury libraries': 'Bury Libraries',
    'carlton social and bowling club cic': 'Carlton Club',
    'favour care digital help (funded by forever manchester)': 'Favour Care Digital Help',
    'favour care digital help (funded by salford city council)': 'Favour Care Digital Help',
    'favour care digital help (funded by the national lottery community fund)': 'Favour Care Digital Help',
    'friends of chorlton park with unity arts': 'Friends of Chorlton Park',
    'friends of victoria park stretford (fovps)': 'Friends of Victoria Park Stretford',
    'islington mill / imaa wellbeing': 'Islington Mill',
    'manchester adult education / talk english': 'Manchester Adult Education',
    'manchester libraries (library live)': 'Manchester Libraries',
    'moston brook project': 'Moston Brook Friends Group',
    'ramblers wellbeing walks / be well wigan with wigan & leigh pensioners link': 'Ramblers Wellbeing Walks / Be Well Wigan',
    'rochdale borough libraries / rochdale and district mind': 'Rochdale Borough Libraries',
    'rochdale council at the burnside centre': 'Burnside Centre',
    'salford city fc foundation / nhs': 'Salford City FC Foundation',
    'salford city fc foundation / salford city council': 'Salford City FC Foundation',
    'salford health improvement': 'Salford Health Improvement Connect',
    'salford health improvement connect / salford city council': 'Salford Health Improvement Connect',
    'station south': 'Station South CIC',
    'stockroom (stockport libraries)': 'Stockport Libraries',
    'stretford public hall (run by volunteers)': 'Stretford Public Hall',
    'sunshine house / casa canto': 'Sunshine House',
    'talk about it mate, at langworthy cornerstone': 'Talk About It Mate',
    'the conservation volunteers (tcv manchester)': 'The Conservation Volunteers (TCV)',
    'the conservation volunteers (tcv) / friends of marje kelly park': 'The Conservation Volunteers (TCV)',
    'the monastery, with dj ged reek': 'The Monastery',
    'the monastery green team': 'The Monastery',
    'the sanctuary of peace and healing at the monastery': 'The Monastery',
    'trafford carers & string of hearts': 'Trafford Carers Centre',
    'walking mums club': 'Walking Mums Club CIC',
    'zion people\'s centre': 'Zion Centre',
    'cafe sorrel at zion centre': 'Zion Centre',
    'organiser: wigan and leigh carers centre': 'Wigan and Leigh Carers Centre',
    'run by carol barton at shevington youth club': 'Shevington Youth Club',
    'move it or lose it class with engela van der walt (accredited instructor)': 'Move It or Lose It',
    'esea contemporary (chinese art centre (mcr) cic)': 'Esea Contemporary',
    'hale & district u3a': 'Hale & District U3A',
    'proud2bparents': 'Proud2BParents',
    'cyanlines (led by historian jonathan schofield)': 'CyanLines',
    'friendly fridays (registered charity 1217229)': 'Friendly Fridays',
    'heaton norris community centre (run by make a difference gm)': 'Heaton Norris Community Centre',
    "levenshulme inspire with writer lucy edmiston (only human – supporting men's health)": 'Levenshulme Inspire',
    'mileshyclub (funded by trafford live well)': 'MileShyClub',
    'the centre of yes (well-being group / trauma recovery)': 'The Centre of Yes',
    'the edge (with morgan andrew sean rigby)': 'The Edge',
    "little lighthouse baby bank (st martin's with st francis', wythenshawe)": 'Little Lighthouse Baby Bank',
    'sarelles at benchill community centre': 'Sarelles',
    'upward frog at benchill community centre': 'Upward Frog',
    'one manchester – a warmer winter together': 'One Manchester',
    'the place in fallowfield': 'The Place at Platt Lane',
}
# Venues used as a group name when the calendar has no organiser: venue -> group it belongs with
GROUP_NAMES.update({
    'the place at platt lane (fallowfield library)': 'The Place at Platt Lane',
    'the monastery manchester': 'The Monastery',
    'coppice library & wellbeing centre': 'BlueSCI Coppice',
    'station south cycle cafe': 'Station South CIC',
    'niamos': 'NIAMOS Radical Arts Centre',
    'loaves and fishes': 'Salford Loaves and Fishes',
    "st margaret's centre and playing fields": "St Margaret's Centre",
    'trinity house community resource centre': 'Trinity House',
    'levenshulme inspire community hub': 'Levenshulme Inspire',
    'the vale': 'Global Grooves at The Vale',
})
VENUE_NAMES = {}
_SMALL = {'a', 'an', 'and', 'at', 'by', 'for', 'in', 'of', 'on', 'or', 'the', 'to', 'with', 'x'}


def group_name(org):
    """One tidy, capitalised name per group: merges spellings listed in GROUP_NAMES, then capitalises words."""
    o = re.sub(r'\s+', ' ', org).strip()
    o = GROUP_NAMES.get(o.lower(), o)
    words = o.split(' ')
    for i, w in enumerate(words):
        m = re.match(r'^([("\'“‘]*)([a-z])(.*)$', w)
        if m and (i == 0 or w.lower().strip('()') not in _SMALL):
            words[i] = m.group(1) + m.group(2).upper() + m.group(3)
    return ' '.join(words)


def group_contact(directory, org, raw):
    """The groups directory entry for a group, trying its tidy name first, then the names used in the calendar."""
    for k in [org.lower()] + sorted(raw):
        if directory.get(k): return directory[k]
    return None

RING = ''.join(f'<circle cx="{32 + 23 * c:.1f}" cy="{32 + 23 * s:.1f}" r="5.2" fill="#E3B52C"/>'
               for c, s in [(0, -1), (.588, -.809), (.951, -.309), (.951, .309), (.588, .809), (0, 1),
                            (-.588, .809), (-.951, .309), (-.951, -.309), (-.588, -.809)])

QR = qr.svg('https://communitypages.org.uk')

HOWTO = '''<div class="howto"><h2>How to use this page</h2>
<p>Make a free poster, calendar and social media pictures for your group in a few minutes. Nothing to download or sign up to.</p>
<ol>
<li><a href="#step-dates"><b>Pick your dates</b></a> – your weekly timetable, or set dates.</li>
<li><a href="#step-contact"><b>Choose your contact details</b></a> – tick what you want people to see.</li>
<li><a href="#step-logo"><b>Add your logo</b></a> (optional) – the colours change to match it.</li>
<li><a href="#step-print"><b>Print</b></a> – an A4 poster for noticeboards, or a month calendar.</li>
<li><a href="#social"><b>Share</b></a> – download a picture for Facebook, Instagram or WhatsApp and copy the text.</li>
</ol>
<p class="small">What you see is what prints. Your choices are saved on this device only and don&#8217;t change your listing on Community Pages. Something wrong with your activities, or need help? Email hello@communitypages.org.uk.</p></div>
'''
PRINT_STEP = '''<div class="no-print"><h2 class="lab step" id="step-print"><span class="sn">4</span>Print your poster</h2>
<p class="small">Prints on one sheet of A4. To make a PDF instead, choose &#8220;Save as PDF&#8221; in the print window.</p>
<p><button class="btn" type="button" id="print-poster">Print the poster</button></p></div>
'''

STYLE = '''*{box-sizing:border-box}body{margin:0;background:#F3F5EF;color:#15302B;font:17px/1.5 "Atkinson Hyperlegible","Segoe UI",system-ui,sans-serif}
.wrap{max-width:900px;margin:0 auto;padding:24px 16px 60px}a{color:#1C6B61}
h1{font:800 clamp(26px,5vw,36px)/1.1 "Bricolage Grotesque","Segoe UI",system-ui,sans-serif;margin:8px 0 10px}
.btn{display:inline-flex;align-items:center;justify-content:center;box-sizing:border-box;height:48px;min-width:140px;background:#1C6B61;color:#fff;font:700 16px/1.2 "Atkinson Hyperlegible","Segoe UI",system-ui,sans-serif;border:0;text-decoration:none;border-radius:999px;padding:0 22px;margin:4px 6px 4px 0;cursor:pointer;vertical-align:middle}
.btn.y{background:#E3B52C;color:#2A1F00}.lab{font-weight:700;margin:28px 0 8px}h2.lab{font-size:20px}.step{display:flex;align-items:center;gap:10px}.sn{display:inline-flex;align-items:center;justify-content:center;flex:none;width:32px;height:32px;border-radius:50%;background:#1C6B61;color:#fff;font-size:17px}
.contact-list{list-style:none;padding:0;margin:0 0 14px}.contact-list li{margin:4px 0;overflow-wrap:anywhere}
.howto{background:#fff;border:2px solid #1C6B61;border-radius:14px;padding:6px 20px 10px;margin:14px 0 18px;max-width:794px}.howto h2{font-size:22px;margin:12px 0 4px}.howto ol{padding-left:1.4em;margin:8px 0}.howto li{margin:6px 0}.howto a{color:#15302B}.small{font-size:15px;color:#3D5650}
.poster{background:#fff;color:#15302B;width:100%;max-width:794px;aspect-ratio:210/297;display:flex;flex-direction:column;overflow:hidden;box-shadow:0 10px 30px rgba(0,0,0,.15)}
.ph{background:#1C6B61;color:#fff;padding:5% 6% 4%;display:flex;gap:4%;align-items:center}.ph svg{width:13%;flex:none}
.ph h2{margin:0;font:800 clamp(20px,4vw,40px)/1.05 "Bricolage Grotesque","Segoe UI",system-ui,sans-serif}.ph p{margin:.4em 0 0;font-size:clamp(11px,1.6vw,16px)}
.days{flex:1;padding:3.5% 6% 2%;columns:2;column-gap:5%;font-size:var(--fs,clamp(9px,1.3vw,13px));line-height:1.3}
.one{columns:1}.long{aspect-ratio:auto}.long .days{padding-bottom:4%}.day{break-inside:avoid;margin:0 0 .9em}
.day h3{margin:0 0 .3em;font-size:1.15em;color:#1C6B61;border-bottom:2px solid #E3B52C;padding-bottom:.15em}
.ev{display:grid;grid-template-columns:4.6em 1fr auto;gap:.5em;padding:.2em 0}.ev .t,.ev .c{font-weight:700;white-space:nowrap}
.ev.w{grid-template-columns:6.4em 1fr auto}.ev b{font-weight:700}.ev .v{display:block;color:#56706A}
.pq{display:flex;align-items:center;gap:4%;padding:1% 6% 3%;font-size:clamp(11px,1.7vw,17px);line-height:1.35}.pq .qr{width:var(--qw,14%);flex:none}.pq>div:last-child{font-size:calc(1em*var(--qf,1))}.pq svg{display:block;width:100%;height:auto}
.pf{background:#E3B52C;color:#2A1F00;padding:2.5% 6%;display:flex;justify-content:space-between;gap:1em;flex-wrap:wrap;font-weight:700;font-size:clamp(9px,1.3vw,14px)}
.sq{background:#1C6B61;color:#fff;width:100%;max-width:540px;aspect-ratio:1;padding:7%;display:flex;flex-direction:column;justify-content:space-between;box-shadow:0 10px 30px rgba(0,0,0,.15)}
.sq h2{margin:0;font:800 clamp(22px,5vw,38px)/1.05 "Bricolage Grotesque","Segoe UI",system-ui,sans-serif}
.sq ul{list-style:none;margin:0;padding:0;font-size:clamp(12px,2.2vw,17px)}.sq li{padding:.35em 0;border-top:1px solid rgba(255,255,255,.25)}
.sq li span{color:#E3B52C;font-weight:700;margin-right:.4em}.sq .f{display:flex;align-items:center;gap:10px;font-weight:700;font-size:clamp(12px,2vw,16px)}.sq .f svg{width:34px}
.list{columns:2;column-gap:32px}.list a{display:block;padding:4px 0;break-inside:avoid}
.tick{display:inline-block;background:#1C6B61;color:#fff;border-radius:50%;width:1.35em;height:1.35em;line-height:1.35em;text-align:center;font-weight:700;font-size:.8em;vertical-align:.1em}
.ok{display:inline-block;background:#e5f4e4;border-radius:999px;padding:6px 14px;font-weight:700;margin:0 0 6px}
#q{font:inherit;font-size:16px;width:100%;max-width:420px;padding:12px 14px;border:2px solid #D6DED5;border-radius:12px}
@media(max-width:600px){.list{columns:1}}
@page{size:A4;margin:0}
@media print{body{background:#fff}.pf{font-size:11pt}.pq{font-size:13pt}.long .pq{break-inside:avoid}.no-print,.topnav{display:none!important}.wrap{padding:0;max-width:none}
.poster{max-width:none;width:210mm;height:297mm;aspect-ratio:auto;box-shadow:none}.poster.long{height:auto;min-height:0;display:block}.long .day{break-inside:auto}.long h3{break-after:avoid}.long .ph,.long .pf{break-inside:avoid}.ev{break-inside:avoid}.days{font-size:var(--pfs,11.5pt)}}'''


def cost(ev):
    return COST_TEXT.get(ev.get('cost'), ev.get('cost') or '£5 and under').replace('Donation / pay what you can', 'Donation')


def short_title(ev):
    """'Art & Craft – Grafton Centre, Hyde' -> 'Art & Craft' when the end just repeats the group or venue."""
    t = ev['title']
    m = re.match(r'(.+?)\s+[–-]\s+(.+)$', t)
    if m:
        tail = m.group(2).lower()
        for name in (ev.get('org') or '', (ev.get('venue') or '').split(',')[0]):
            words = [w for w in re.findall(r'[a-z]{4,}', name.lower())]
            if words and any(w in tail for w in words): return m.group(1)
    return t


def place(ev):
    v = (ev.get('venue') or '').split(',')
    first = v[0].strip()
    pc = re.search(r'\b([A-Z]{1,2}\d[A-Z\d]?)\s*\d[A-Z]{2}\b', ev.get('venue') or '')
    return first + (f', {pc.group(1)}' if pc and pc.group(1) not in first else '')


def row(t, ev, show_place=True):
    v = f'<span class="v">{E(place(ev))}</span>' if show_place else ''
    return f'<div class="ev{" w" if len(t) > 6 else ""}"><span class="t">{E(t)}</span><span><b>{E(short_title(ev))}</b>{v}</span><span class="c">{E(cost(ev))}</span></div>'


def poster_contact(c):
    """What the poster footer shows: the group's own website and phone, if we have them."""
    if not c: return ''
    bits = [short_url(web(c.get('website')))] if web(c.get('website')) else []
    if (c.get('phone') or '').strip(): bits.append(c['phone'].strip())
    return '  ·  '.join(bits)


def checked_line(evs):
    c = sorted(ev['checked'] for ev in evs if ev.get('checked'))
    if not c: return 'Not yet confirmed by the group'
    return 'Checked with the group ' + dt.date.fromisoformat(c[-1]).strftime('%b %Y')


def size_vars(n):
    """Smaller text when there is more to fit on one A4 page."""
    if n <= 3: return '--fs:clamp(14px,2.8vw,26px);--pfs:22pt;--qw:26%;--qf:1.25'
    if n <= 6: return '--fs:clamp(12px,2.2vw,20px);--pfs:17pt;--qw:20%;--qf:1.1'
    if n <= 12: return '--fs:clamp(11px,1.8vw,16px);--pfs:14pt'
    if n <= 24: return '--fs:clamp(10px,1.5vw,14px);--pfs:12pt'
    if n <= 40: return '--fs:clamp(9px,1.25vw,12.5px);--pfs:10.5pt'
    return '--fs:clamp(8px,1.05vw,11px);--pfs:9pt'


def square_html(h1, square_items):
    return f'''<div class="no-print"><p class="lab" id="square">Square picture for Facebook and Instagram</p>
<p class="small">Take a screenshot of the square below and post it.</p>
<div class="sq"><h2>{E(h1)}</h2><ul>{''.join(f'<li><span>{E(a)}</span>{E(b)}</li>' for a, b in spread(square_items)[:SQUARE_MAX])}</ul>
<div class="f"><svg viewBox="0 0 64 64" aria-hidden="true">{RING}</svg>Find more activities near you on communitypages.org.uk</div></div></div>'''


def spread(items):
    """For the square picture: one activity per day first, so it shows the whole week, then the rest."""
    seen, first, rest = set(), [], []
    for a, b in items:
        (rest if a in seen else first).append((a, b)); seen.add(a)
    return first + rest


CAL_MAX = 5   # activities shown in one day box of the printable calendar


def month_calendar(evs, first):
    """A printable month grid (Monday first) with each day's activities: '10:00 Keep Fit'."""
    import calendar
    weeks = calendar.Calendar(0).monthdatescalendar(first.year, first.month)
    cells = ''
    for wk in weeks:
        for d in wk:
            if d.month != first.month:
                cells += '<div class="cd out"></div>'; continue
            on = sorted((ev for ev in evs if occurs(ev, d)), key=lambda ev: (ev.get('start') or '', ev['title']))
            lines = ''.join(f'<li><b>{E(time_text(ev).split("–")[0])}</b> {E(short_title(ev))}</li>' for ev in on[:CAL_MAX])
            if len(on) > CAL_MAX: lines += f'<li class="more">+{len(on) - CAL_MAX} more</li>'
            cells += f'<div class="cd"><span class="dn">{d.day}</span><ul>{lines}</ul></div>'
    head = ''.join(f'<div class="dh">{DAYNAME[c][:3]}</div>' for c in DAYS)
    return f'<div class="grid">{head}{cells}</div>'


def post_text(org, regular, oneoff, where):
    """Ready-to-copy text for a Facebook / Instagram post."""
    lines = [f"What's on at {org} 👇", '']
    for code in DAYS:
        day = sorted((ev for ev in regular if code in (ev['rule'].get('byday') or [])), key=lambda ev: ev.get('start') or '')
        if day:
            lines.append(f"{DAYNAME[code]}s: " + ', '.join(f"{short_title(ev)} {time_text(ev).split('–')[0]}" for ev in day))
    if oneoff:
        lines += ['', 'Coming up:'] + [f"{nd.strftime('%a %-d %b')}: {short_title(ev)} {time_text(ev).split('–')[0]}" for ev, nd in oneoff[:6]]
    lines.append('')
    if where: lines.append(f'📍 {where}')
    lines.append('Everyone welcome!')
    lines.append('Find more activities near you on communitypages.org.uk')
    return '\n'.join(lines)


GROUP_STYLE = '''.picker{background:#fff;border:1px solid #D6DED5;border-radius:14px;padding:4px 16px 8px;margin:0 0 16px;max-width:794px}
.btn.sm{background:#E4EDE8;color:#15302B}
input[type=file]{font:16px/1.2 "Atkinson Hyperlegible","Segoe UI",system-ui,sans-serif}input[type=file]::file-selector-button{height:48px;min-width:140px;padding:0 22px;margin-right:10px;border:0;border-radius:999px;background:#E4EDE8;color:#15302B;font:700 16px/1.2 "Atkinson Hyperlegible","Segoe UI",system-ui,sans-serif;cursor:pointer}.btn.sm[aria-pressed=true]{background:#1C6B61;color:#fff}
.contacts{display:grid;gap:6px;max-width:560px;margin-bottom:8px}.cr{display:grid;grid-template-columns:8.5em 1fr;gap:8px;align-items:center}
.cr label{font-weight:700}.cr input[type=checkbox]{width:20px;height:20px;vertical-align:-4px;accent-color:#1C6B61}
.cr input[type=color]{width:64px;height:40px;border:2px solid #D6DED5;border-radius:10px;padding:2px;background:#fff}
.own select,.own input[type=time],.own input[type=date]{font:inherit;font-size:16px;padding:8px 10px;border:2px solid #D6DED5;border-radius:10px;background:#fff;max-width:100%}.cr[hidden]{display:none}
.own-list{list-style:none;padding:0;margin:0 0 12px;max-width:560px}.own-list li{padding:8px 0;border-bottom:1px solid #D6DED5}.own-list .btn{margin-left:6px}
.ph img.logo{width:13%;flex:none;max-height:9em;object-fit:contain;background:#fff;border-radius:8px;padding:1%}.cal .ph img.logo{width:6%}
.cr input[type=text]{font:inherit;font-size:16px;padding:8px 10px;border:2px solid #D6DED5;border-radius:10px;width:100%}
.dates label{margin-right:12px;font-weight:700}.dates input{font:inherit;font-size:16px;padding:8px 10px;border:2px solid #D6DED5;border-radius:10px}
.cal{background:#fff;color:#15302B;width:100%;max-width:1123px;box-shadow:0 10px 30px rgba(0,0,0,.15);margin-bottom:22px}
.cal .ph{padding:2.2% 3%}.cal .ph svg{width:6%}.cal .ph h2{font-size:clamp(18px,3vw,30px)}
.grid{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:3px;padding:2% 2.5% 1.5%;font-size:clamp(7px,1vw,11px);line-height:1.25}
.dh{font-weight:700;color:#1C6B61;text-align:center;padding:2px 0;border-bottom:2px solid #E3B52C}
.cd{border:1px solid #D6DED5;min-height:7.4em;padding:3px 4px;overflow:hidden}.cd.out{background:#F3F5EF;border-color:#F3F5EF}
.cf{margin:0;padding:0 6mm 3mm;text-align:right;font-weight:700;font-size:13px;color:#15302B}.cd.off{background:#F3F5EF}.cd.off .dn{color:#9AABA6!important}.cd .dn{font-weight:700;font-size:1.25em;color:#1C6B61}.cd ul{list-style:none;margin:2px 0 0;padding:0}.cd li{margin:1px 0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.cd .more{color:#56706A;font-style:italic}
textarea.post{font-family:inherit;font-size:15px;line-height:1.5;width:100%;max-width:640px;min-height:220px;padding:12px;border:2px solid #D6DED5;border-radius:12px}
canvas.pic{width:100%;max-width:440px;height:auto;display:block;box-shadow:0 10px 30px rgba(0,0,0,.15);margin:6px 0 10px}
.pics{display:flex;gap:24px;flex-wrap:wrap;align-items:flex-start}.pics>div{flex:1 1 260px;max-width:440px}
@page cal{size:A4 landscape;margin:0}
@media print{body[data-print=cal] .poster,body[data-print=poster] .cal{display:none!important}
.cal{page:cal;width:297mm;max-width:none;box-shadow:none;margin:0;break-after:page}.cal:last-of-type{break-after:auto}
.cal{height:209mm;overflow:hidden}.grid{font-size:7.5pt;padding:4mm 6mm 3mm}.cd{min-height:0;height:24mm}.cal .ph{padding:5mm 8mm}}'''


def ev_json(ev):
    """What the page's date picker needs to work out which days an activity is on."""
    return {'t': short_title(ev), 's': ev['start'] if has_time(ev) else '', 'c': cost(ev), 'p': place(ev),
            'd': ev['date'], 'ed': ev.get('endDate'), 'r': ev.get('rule')}


CONTACT_KEYS = (('phone', 'Phone', 'Add a phone number'), ('email', 'Email', 'Add an email address'),
                ('website', 'Website', 'Add a website'), ('facebook', 'Facebook', 'Add a Facebook page'),
                ('instagram', 'Instagram', 'Add an Instagram account'))


def contact_value(c, key):
    v = (c.get(key) or '').strip() if c else ''
    return short_url(web(v)) if key in ('website', 'facebook', 'instagram') and web(v) else v


def contact_html(c):
    """Tick boxes for which contact details go on the poster, pictures and post text. Website and phone are ticked to start with."""
    rows = ''
    for key, label, ph in CONTACT_KEYS:
        v = contact_value(c, key)
        on = ' checked' if v and key in ('website', 'phone') else ''
        rows += (f'<div class="cr"><label><input type="checkbox" data-ck="{key}"{on}> {label}</label>'
                 f'<input type="text" data-cv="{key}" value="{E(v)}" placeholder="{ph}" aria-label="{label}"></div>')
    return f'''<h2 class="lab step" id="step-contact"><span class="sn">2</span>Choose your contact details</h2>
<p class="small">Tick the details you want people to see. You can change them or type new ones in. This only changes your poster, not your listing. Untick everything to show just communitypages.org.uk.</p>
<div class="contacts">{rows}</div>
<h2 class="lab step" id="step-logo"><span class="sn">3</span>Add your logo <span class="small">(optional)</span></h2>
<p class="small">Tap "Choose file" and pick your logo. The poster colours change to match it. You can still pick different colours below.</p>
<div class="contacts brand">
<div class="cr"><label for="logo">Logo</label><input type="file" id="logo" accept="image/*"></div>
<div class="cr"><label for="c1">Main colour</label><input type="color" id="c1" value="#1C6B61"></div>
<div class="cr"><label for="c2">Second colour</label><input type="color" id="c2" value="#E3B52C"></div>
</div><p><button class="btn sm" type="button" id="brand-reset">Back to Community Pages colours</button></p>
<h2 class="lab" id="step-own">Add your own activities <span class="small">(optional)</span></h2>
<p class="small">Add anything that isn&#8217;t listed, including activities over £5. They go on your poster, calendars and social media posts only. They&#8217;re saved on this device and aren&#8217;t added to the Community Pages website.</p>
<div class="contacts own">
<div class="cr"><label for="own-t">Activity</label><input type="text" id="own-t" placeholder="e.g. Pilates class" maxlength="60"></div>
<div class="cr"><label for="own-f">How often</label><select id="own-f"><option value="weekly">Every week</option><option value="once">One date</option></select></div>
<div class="cr" id="own-day-row"><label for="own-day">Day</label><select id="own-day"><option value="MO">Monday</option><option value="TU">Tuesday</option><option value="WE">Wednesday</option><option value="TH">Thursday</option><option value="FR">Friday</option><option value="SA">Saturday</option><option value="SU">Sunday</option></select></div>
<div class="cr" id="own-date-row" hidden><label for="own-date">Date</label><input type="date" id="own-date"></div>
<div class="cr"><label for="own-s">Start time</label><input type="time" id="own-s"></div>
<div class="cr"><label for="own-c">Price</label><input type="text" id="own-c" placeholder="e.g. £8, Free" maxlength="20"></div>
<div class="cr"><label for="own-p">Where</label><input type="text" id="own-p" placeholder="Leave blank if it's at your usual place" maxlength="60"></div>
</div>
<p><button class="btn sm" type="button" id="own-add">Add to my poster</button> <span class="small" id="own-msg" aria-live="polite"></span></p>
<ul class="own-list" id="own-list"></ul>'''


def picker_html(weekly, contact=None, group=False):
    w = '<button class="btn sm" type="button" data-range="weekly" aria-pressed="true">Weekly timetable</button>' if weekly else ''
    return f'''<div class="no-print picker"><h2 class="lab step" id="step-dates" style="margin-top:8px"><span class="sn">1</span>Pick your dates</h2>
<p class="small">Choose the weekly timetable, a quick option, or your own From and To dates. The poster below changes as you go.</p>
<p>{w}<button class="btn sm" type="button" data-range="week"{'' if weekly else ' aria-pressed="true"'}>Next 7 days</button><button class="btn sm" type="button" data-range="next">The week after</button><button class="btn sm" type="button" data-range="month">Rest of this month</button></p>
<p class="dates"><label>From <input type="date" id="from"></label> <label>To <input type="date" id="to"></label> <span class="small" id="range-msg" aria-live="polite"></span></p>{contact_html(contact) if group else ''}</div>'''


def social_section(name, fname, text, data):
    return f'''<div class="no-print"><h2 class="lab step" id="social"><span class="sn">5</span>Share on social media</h2>
<p class="small">Download a picture, then post it with the text below. Your choices from steps 1 to 3 are used here too.</p>
<div class="pics">
<div><p><b>Square post</b> (Facebook, Instagram)</p><canvas class="pic" id="sq" width="1080" height="1080" aria-label="Square picture of the activities"></canvas>
<a class="btn" id="sq-dl" download="{E(fname)}-square.png" href="#">Download picture</a></div>
<div><p><b>Story</b> (Instagram, Facebook, WhatsApp status)</p><canvas class="pic" id="st" width="1080" height="1920" style="max-width:250px" aria-label="Tall story picture of the activities"></canvas>
<a class="btn" id="st-dl" download="{E(fname)}-story.png" href="#">Download story</a></div>
</div>
<p><b>Text to go with it</b></p>
<textarea class="post" id="post">{E(text)}</textarea>
<p><button class="btn y" type="button" id="copy">Copy the text</button> <span class="small" id="copied" aria-live="polite"></span></p></div>
<script type="application/json" id="pic-data">{json.dumps(data, ensure_ascii=False).replace('<', '\\u003c')}</script>'''


def area_extras(borough, mine, today):
    data = {'kind': 'area', 'name': f'What\u2019s on in {borough}', 'headline': f'Free and low-cost things to do in {borough}',
            'base': 'Free and £5-and-under activities', 'where': '', 'items': [], 'web': 'communitypages.org.uk',
            'many': True, 'events': [ev_json(ev) for ev in mine]}
    return social_section(borough, f'{slug(borough)}-this-week', '', data)


def group_extras(org, regular, oneoff, evs, today, where, contact):
    """The extra parts of a group's page: two printable month calendars and the social media section."""
    m1 = today.replace(day=1)
    m2 = (m1 + dt.timedelta(days=32)).replace(day=1)
    allev = [e for e, _ in evs]
    cals = ''.join(f'''<div class="cal"><div class="ph"><svg viewBox="0 0 64 64" aria-hidden="true">{RING}</svg>
<div><h2>{E(org)} · {m.strftime('%B %Y')}</h2><p>{E(where + ' · ' if where else '')}Everyone welcome · <span class="cc">{E(poster_contact(contact)) or 'communitypages.org.uk'}</span></p></div></div>
{month_calendar(allev, m)}<p class="cf">Find more activities near you on communitypages.org.uk</p></div>''' for m in (m1, m2))
    text = post_text(org, regular, oneoff, where)
    sq = [(DAYNAME[c][:3], short_title(ev), time_text(ev).split('–')[0]) for c in DAYS
          for ev in sorted((e for e in regular if c in (e['rule'].get('byday') or [])), key=lambda e: e.get('start') or '')]
    sq = [x for i, x in enumerate(sq) if x[0] not in {y[0] for y in sq[:i]}] + [x for i, x in enumerate(sq) if x[0] in {y[0] for y in sq[:i]}]
    sq += [(nd.strftime('%-d %b'), short_title(ev), time_text(ev).split('–')[0]) for ev, nd in oneoff]
    data = {'kind': 'group', 'name': org, 'headline': f"What's on at {org}", 'base': where, 'where': where,
            'items': sq[:8], 'web': poster_contact(contact) or 'communitypages.org.uk', 'contactable': True,
            'many': len({place(e) for e in allev}) > 1, 'events': [ev_json(e) for e in allev]}
    return f'''<div class="no-print"><h2 class="lab" id="calendar">Or print a month calendar</h2>
<p class="small">Every session on its day, for the dates you picked in step 1. With the weekly timetable it shows this month and next. Prints on A4 landscape.</p>
<p><button class="btn" type="button" data-p="cal">Print the calendars</button></p></div>
<div id="cals">{cals}</div>
{social_section(org, slug(org), text, data)}'''


PIC_JS = r'''<script>{
const D=JSON.parse(document.getElementById('pic-data')?.textContent||'null');
document.querySelectorAll('[data-p]').forEach(b=>b.addEventListener('click',()=>{document.body.dataset.print=b.dataset.p;window.print()}));
const pb=document.getElementById('print-poster');if(pb)pb.onclick=()=>{document.body.dataset.print='poster';window.print()};
const c=document.getElementById('copy');if(c)c.onclick=async()=>{const t=document.getElementById('post');try{await navigator.clipboard.writeText(t.value)}catch(e){t.select();document.execCommand('copy')}document.getElementById('copied').textContent='Copied'};
const BS={c1:'#1C6B61',c2:'#E3B52C',img:null,src:''},KEY='cp-brand:'+location.pathname;
const lum=h=>{const n=parseInt(h.slice(1),16),f=v=>{v/=255;return v<=.03928?v/12.92:((v+.055)/1.055)**2.4};return .2126*f(n>>16)+.7152*f(n>>8&255)+.0722*f(n&255)};
const txt=h=>lum(h)>.35?'#15302B':'#fff';
function BR(){const t1=txt(BS.c1);return {c1:BS.c1,c2:BS.c2,img:BS.img,t1,t2:txt(BS.c2),dl:Math.abs(lum(BS.c2)-lum(BS.c1))>.2?BS.c2:t1}}
function applyBrand(){const b=BR();
document.querySelectorAll('.poster .ph,.cal .ph').forEach(e=>{e.style.background=b.c1;e.style.color=b.t1;
const sv=e.querySelector('svg'),lg=e.querySelector('img.logo');if(BS.src){if(sv)sv.style.display='none';if(lg)lg.src=BS.src;else{const i=new Image();i.className='logo';i.alt='';i.src=BS.src;e.prepend(i)}}else{if(sv)sv.style.display='';if(lg)lg.remove()}
if(sv)sv.querySelectorAll('circle').forEach(c=>c.setAttribute('fill',BS.c2))});
document.querySelectorAll('.poster .pf').forEach(e=>{e.style.background=b.c2;e.style.color=b.t2});
document.querySelectorAll('.poster .day h3,.cal .dh').forEach(e=>{e.style.color=lum(b.c1)>.6?'#15302B':b.c1;e.style.borderBottomColor=b.c2});
document.querySelectorAll('.cal .dn').forEach(e=>e.style.color=lum(b.c1)>.6?'#15302B':b.c1);
const c1=document.getElementById('c1'),c2=document.getElementById('c2');if(c1){c1.value=BS.c1;c2.value=BS.c2}}
function saveBrand(){try{localStorage.setItem(KEY,JSON.stringify({c1:BS.c1,c2:BS.c2,src:BS.src}))}catch(e){}}
function logoColours(cv){let d;try{d=cv.getContext('2d').getImageData(0,0,cv.width,cv.height).data}catch(e){return null}
const B={};for(let i=0;i<d.length;i+=16){if(d[i+3]<200)continue;const r=d[i],g=d[i+1],b=d[i+2],mx=Math.max(r,g,b),mn=Math.min(r,g,b);
if(mn>235||mx<25)continue;const k=(r>>4)+','+(g>>4)+','+(b>>4);const o=B[k]||(B[k]={n:0,r:0,g:0,b:0,s:(mx-mn)/mx});o.n++;o.r+=r;o.g+=g;o.b+=b}
const L=Object.values(B).filter(o=>o.n>2).map(o=>{const r=o.r/o.n|0,g=o.g/o.n|0,b=o.b/o.n|0;return {r,g,b,n:o.n,w:o.n*(o.s>.25?3:1)}});
if(!L.length)return null;const hx=o=>'#'+[o.r,o.g,o.b].map(v=>v.toString(16).padStart(2,'0')).join(''),dist=(a,b)=>Math.hypot(a.r-b.r,a.g-b.g,a.b-b.b);
const G=[];L.sort((a,b)=>b.n-a.n).forEach(o=>{const m=G.find(c=>dist(c,o)<60);if(m){m.w+=o.w;m.n+=o.n}else G.push(Object.assign({},o))});
G.sort((a,b)=>b.w-a.w);const tot=G.reduce((t,o)=>t+o.n,0);const a=G[0];const b2=G.find(o=>o!==a&&dist(o,a)>110&&o.n>tot*.03);
const c1=hx(a);let c2=b2?hx(b2):(lum(c1)>.35?'#15302B':'#E3B52C');return [c1,c2]}
function setLogo(src,done){BS.src=src;if(!src){BS.img=null;done&&done();return}const i=new Image();i.onload=()=>{BS.img=i;done&&done()};i.onerror=()=>{BS.src='';BS.img=null;done&&done()};i.src=src}
function brandChanged(){applyBrand();saveBrand();if(typeof redraw==='function')redraw()}
try{const sv=JSON.parse(localStorage.getItem(KEY)||'null');if(sv){BS.c1=sv.c1||BS.c1;BS.c2=sv.c2||BS.c2;if(sv.src)setLogo(sv.src,()=>brandChanged())}}catch(e){}
const LG=document.getElementById('logo');if(LG)LG.addEventListener('change',()=>{const f=LG.files[0];if(!f)return;const r=new FileReader();r.onload=()=>{const im=new Image();im.onload=()=>{
const s=Math.min(1,400/Math.max(im.width,im.height)),cv=document.createElement('canvas');cv.width=Math.round(im.width*s);cv.height=Math.round(im.height*s);cv.getContext('2d').drawImage(im,0,0,cv.width,cv.height);
const pc=logoColours(cv);if(pc){BS.c1=pc[0];BS.c2=pc[1]}
setLogo(cv.toDataURL('image/png'),brandChanged)};im.src=r.result};r.readAsDataURL(f)});
['c1','c2'].forEach(id=>{const el=document.getElementById(id);if(el)el.addEventListener('input',()=>{BS[id]=el.value;brandChanged()})});
const RS=document.getElementById('brand-reset');if(RS)RS.onclick=()=>{BS.c1='#1C6B61';BS.c2='#E3B52C';if(LG)LG.value='';setLogo('',brandChanged)};
function wrap(x,t,w){const out=[];let line='';for(const word of t.split(' ')){const s=line?line+' '+word:word;if(x.measureText(s).width>w&&line){out.push(line);line=word}else line=s}if(line)out.push(line);return out}
function ring(x,cx,cy,r,dot){x.fillStyle='#E3B52C';for(let i=0;i<10;i++){const a=i/10*Math.PI*2-Math.PI/2;x.beginPath();x.arc(cx+r*Math.cos(a),cy+r*Math.sin(a),dot,0,7);x.fill()}}
function fitLine(x,t,w){if(x.measureText(t).width<=w)return t;while(t&&x.measureText(t+'…').width>w)t=t.slice(0,-1);return t.replace(/[\s,·–-]+$/,'')+'…'}
function draw(id,H){const cv=document.getElementById(id);if(!cv||!D)return;const x=cv.getContext('2d'),W=1080,P=80,story=H>W,F='"Atkinson Hyperlegible","Segoe UI",system-ui,sans-serif',T='"Bricolage Grotesque","Segoe UI",system-ui,sans-serif';
const B=BR(),FM='Find more activities near you on communitypages.org.uk',own=D.web&&D.web!=='communitypages.org.uk',FW=W-P*2;
x.textBaseline='alphabetic';x.textAlign='left';x.fillStyle=B.c1;x.fillRect(0,0,W,H);
// footer text first, so we know how tall the bar is
let fl=[],fz=40;
if(own){const parts=D.web.split('  ·  ');for(;fz>=26;fz-=2){x.font='700 '+fz+'px '+F;fl=[];let cur='';for(const q of parts){const s2=cur?cur+'  ·  '+q:q;if(x.measureText(s2).width>FW&&cur){fl.push(cur);cur=q}else cur=s2}fl.push(cur);if(fl.length<=2&&fl.every(l=>x.measureText(l).width<=FW))break}}
const fm=own?(story?34:28):40,blk=(own?fl.length*fz*1.3:0)+fm*1.3,FH=Math.max(story?250:150,blk+(story?110:70));
// logo or ring, top right
const LS=story?180:130,LX=W-P-LS,LY=story?90:60;
if(B.img){const im=B.img,s=Math.min((LS-20)/im.width,(LS-20)/im.height),w=im.width*s,h=im.height*s;x.fillStyle='#fff';x.beginPath();x.roundRect?x.roundRect(LX,LY,LS,LS,18):x.rect(LX,LY,LS,LS);x.fill();x.drawImage(im,LX+(LS-w)/2,LY+(LS-h)/2,w,h)}
else{const r=LS*.36;x.fillStyle=B.c2;for(let i=0;i<10;i++){const a=i/10*Math.PI*2-Math.PI/2;x.beginPath();x.arc(LX+LS/2+r*Math.cos(a),LY+LS/2+r*Math.sin(a),LS*.09,0,7);x.fill()}}
// name: shrink to fit (3 lines max) beside the logo
const nw=FW-LS-(story?90:80);let nz=story?100:72,nl,mn=story?3:2;
for(;;nz-=4){x.font='800 '+nz+'px '+T;nl=wrap(x,D.name,nw);if(nl.length<=mn||nz<=(story?56:48))break}
if(nl.length>3){nl=[nl[0],nl[1],fitLine(x,nl.slice(2).join(' '),nw)]}
let y=LY+nz*.8;x.fillStyle=B.t1;for(const l of nl){x.fillText(l,P,y);y+=nz*1.04}
y=Math.max(y-nz*1.04,LY+LS*.5);
if(false){y+=story?62:48;x.font='400 '+(story?40:32)+'px '+F;x.globalAlpha=.9;x.fillText(fitLine(x,D.where,FW-(y<LY+LS?LS+40:0)),P,y);x.globalAlpha=1}
y+=story?70:44;
// rows from the top; stop before the footer and say how many more
const rows=D.items,dw=story?150:125,tw=FW-dw,lim=H-FH-(story?40:24);let k=0;
for(;k<rows.length;k++){const [d,t,tm]=rows[k],time=tm&&tm!=='all day'?tm:'',left=rows.length-k-1;let tl,need;
if(story){x.font='700 46px '+F;tl=wrap(x,t,tw);if(tl.length>2)tl=[tl[0],fitLine(x,tl.slice(1).join(' '),tw)];need=(tl.length+(time?1:0))*54+44}else need=78;
if(y+need>lim-(left?54:0)&&k)break;
if(k){x.fillStyle=B.t1;x.globalAlpha=.2;x.fillRect(P,y,FW,2);x.globalAlpha=1}
if(story){const base=y+60;x.fillStyle=B.dl;x.font='700 40px '+F;x.fillText(d,P,base);x.fillStyle=B.t1;x.font='700 46px '+F;tl.forEach((l,i)=>x.fillText(l,P+dw,base+i*54));
if(time){x.font='400 38px '+F;x.globalAlpha=.85;x.fillText(time,P+dw,base+tl.length*54);x.globalAlpha=1}}
else{const base=y+52;x.fillStyle=B.dl;x.font='700 36px '+F;x.fillText(d,P,base);x.font='400 36px '+F;const tmw=time?x.measureText(time).width+28:0;
x.fillStyle=B.t1;if(time){x.globalAlpha=.85;x.textAlign='right';x.fillText(time,W-P,base);x.textAlign='left';x.globalAlpha=1}x.font='700 36px '+F;x.fillText(fitLine(x,t,tw-tmw),P+dw,base)}
y+=need}
if(k<rows.length){x.fillStyle=B.t1;x.font='400 '+(story?36:32)+'px '+F;x.globalAlpha=.85;x.fillText('and '+(rows.length-k)+' more',P+dw,y+(story?44:40));x.globalAlpha=1}
// footer bar
x.fillStyle=B.c2;x.fillRect(0,H-FH,W,FH);x.fillStyle=B.t2;let fy=H-FH+(FH-blk)/2;
if(own){x.font='700 '+fz+'px '+F;fl.forEach(l=>{fy+=fz*1.1;x.fillText(fitLine(x,l,FW),P,fy);fy+=fz*.2});fy+=fm*.4}
x.font=(own?'400 ':'700 ')+fm+'px '+F;let z=fm;while(x.measureText(FM).width>FW&&z>24){z--;x.font=(own?'400 ':'700 ')+z+'px '+F}fy+=z*1.05;x.fillText(FM,P,fy);
const dl=document.getElementById(id+'-dl');if(dl)dl.href=cv.toDataURL('image/png')}
const redraw=()=>{applyBrand();draw('sq',1080);draw('st',1920)};
const DY=['MO','TU','WE','TH','FR','SA','SU'],pad=n=>String(n).padStart(2,'0'),iso=d=>d.getFullYear()+'-'+pad(d.getMonth()+1)+'-'+pad(d.getDate());
const add=(d,n)=>new Date(d.getFullYear(),d.getMonth(),d.getDate()+n),parse=s=>{const [y,m,dd]=s.split('-').map(Number);return new Date(y,m-1,dd)};
function occurs(ev,d){const s=iso(d),r=ev.r;if(!r)return ev.d<=s&&s<=(ev.ed||ev.d);if(s<ev.d||(r.until&&s>r.until))return false;
if(!(r.byday||[]).includes(DY[(d.getDay()+6)%7]))return false;
if((r.interval||1)>1){const d0=parse(ev.d),m0=add(d0,-((d0.getDay()+6)%7)),m1=add(d,-((d.getDay()+6)%7));if(Math.round((m1-m0)/864e5/7)%r.interval)return false}
if(r.freq==='monthly'){const nth=Math.floor((d.getDate()-1)/7)+1,last=add(d,7).getMonth()!==d.getMonth();return (r.pos||[1]).some(p=>p===nth||(p===-1&&last))}return true}
const esc=t=>String(t).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt=(d,o)=>d.toLocaleDateString('en-GB',o);
function sizeVars(n){return n<=3?'--fs:clamp(14px,2.8vw,26px);--pfs:22pt;--qw:26%;--qf:1.25':n<=6?'--fs:clamp(12px,2.2vw,20px);--pfs:17pt;--qw:20%;--qf:1.1':n<=12?'--fs:clamp(11px,1.8vw,16px);--pfs:14pt':n<=24?'--fs:clamp(10px,1.5vw,14px);--pfs:12pt':n<=40?'--fs:clamp(9px,1.25vw,12.5px);--pfs:10.5pt':'--fs:clamp(8px,1.05vw,11px);--pfs:9pt'}
const PO=document.querySelector('.poster'),DA=PO&&PO.querySelector('.days'),SU=PO&&PO.querySelector('.ph p'),TX=document.getElementById('post');
let base=TX?TX.value:'';
const CK=[...document.querySelectorAll('[data-ck]')],CV=k=>document.querySelector('[data-cv='+k+']');
const LAB={phone:'📞 ',email:'✉️ ',website:'🌐 ',facebook:'Facebook: ',instagram:'Instagram: '};
function chosen(){return CK.filter(c=>c.checked).map(c=>[c.dataset.ck,CV(c.dataset.ck).value.trim()]).filter(x=>x[1])}
function withContact(t){if(!D||!D.contactable)return t;const cs=chosen();if(!cs.length)return t;const L=t.split('\n');let i=L.length;
for(let j=L.length-1;j>=0;j--)if(L[j].startsWith('Everyone welcome')){i=j;break}L.splice(i,0,...cs.map(([k,v])=>LAB[k]+v));return L.join('\n')}
function applyContact(){if(!D||!D.contactable)return;const t=chosen().map(x=>x[1]).join('  ·  ')||'communitypages.org.uk';
const f=document.getElementById('pf-contact');if(f)f.textContent=t;document.querySelectorAll('.cal .cc').forEach(e=>e.textContent=t);D.web=t;TX.value=withContact(base)}
const setBase=t=>{base=t;TX.value=withContact(t)};
CK.forEach(c=>c.addEventListener('change',()=>{applyContact();redraw()}));
document.querySelectorAll('[data-cv]').forEach(i=>i.addEventListener('input',()=>{const c=document.querySelector('[data-ck='+i.dataset.cv+']');if(i.value.trim()&&!c.checked)c.checked=true;applyContact();redraw()}));
const orig=D&&{days:DA.innerHTML,sub:SU.textContent,text:TX.value,items:D.items,where:D.where,style:PO.getAttribute('style'),cls:PO.className,one:DA.className};
function rangeText(a,b){const sm=a.getMonth()===b.getMonth()&&a.getFullYear()===b.getFullYear();
return (+a===+b)?fmt(a,{weekday:'short',day:'numeric',month:'short'}):fmt(a,sm?{day:'numeric'}:{day:'numeric',month:'short'})+' – '+fmt(b,{day:'numeric',month:'short',year:'numeric'})}
const DN=['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'],ORD={1:'1st',2:'2nd',3:'3rd',4:'4th','-1':'last'};
function note(r){if(!r)return'';if(r.freq==='monthly')return (r.pos||[1]).map(p=>ORD[p]||p).join(' and ')+' of the month';if((r.interval||1)>1)return 'every other week';return''}
function evRow(time,e,w){return '<div class="ev'+(w?' w':'')+'"><span class="t">'+esc(time)+'</span><span><b>'+esc(e.t)+(note(e.r)?' ('+esc(note(e.r))+')':'')+'</b>'+(D.many?'<span class="v">'+esc(e.p)+'</span>':'')+'</span><span class="c">'+esc(e.c)+'</span></div>'}
const CL=document.getElementById('cals'),CAL0=CL&&CL.innerHTML;
function calMonth(m,a,b){const ph=CL.querySelector('.ph');const h=ph?ph.outerHTML.replace(/<h2>[\s\S]*?<\/h2>/,'<h2>'+esc(D.name+' · '+fmt(m,{month:'long',year:'numeric'}))+'</h2>'):'';
let cells='';const first=add(m,-((m.getDay()+6)%7)),last=new Date(m.getFullYear(),m.getMonth()+1,0);
for(let d=first;d<=last||(d.getDay()+6)%7;d=add(d,1)){if(d.getMonth()!==m.getMonth()){cells+='<div class="cd out"></div>';continue}
if(d<a||d>b){cells+='<div class="cd off"><span class="dn">'+d.getDate()+'</span></div>';continue}
const on=D.events.filter(e=>occurs(e,d)).sort((x,y)=>(x.s||'').localeCompare(y.s||'')||x.t.localeCompare(y.t));
let li=on.slice(0,5).map(e=>'<li><b>'+esc(e.s||'All day')+'</b> '+esc(e.t)+'</li>').join('');if(on.length>5)li+='<li class="more">+'+(on.length-5)+' more</li>';
cells+='<div class="cd"><span class="dn">'+d.getDate()+'</span><ul>'+li+'</ul></div>'}
return '<div class="cal">'+h+'<div class="grid">'+DN.map(x=>'<div class="dh">'+x.slice(0,3)+'</div>').join('')+cells+'</div><p class="cf">Find more activities near you on communitypages.org.uk</p></div>'}
function cals(a,b){if(!CL||!D||D.kind!=='group')return;let html='';for(let m=new Date(a.getFullYear(),a.getMonth(),1);m<=b;m=new Date(m.getFullYear(),m.getMonth()+1,1))html+=calMonth(m,a,b);CL.innerHTML=html}
let LAST=null;
function show(a,b){if(!D)return;LAST=[a,b];cals(a,b);const days=[];for(let d=a;d<=b;d=add(d,1))days.push(d);
// repeating activities that run at least once in the chosen dates, shown by day of the week; one-offs listed by date
const byDay=DY.map(()=>[]),seen=DY.map(()=>new Set()),once=[];
for(const d of days){const wd=(d.getDay()+6)%7;for(const e of D.events){if(!occurs(e,d))continue;
if(e.r){if(!seen[wd].has(e)){seen[wd].add(e);byDay[wd].push(e)}}else if(!once.some(x=>x[0]===e))once.push([e,d])}}
let n=0,blocks='',first=[],rest=[],lines=[];
byDay.forEach((list,wd)=>{if(!list.length)return;list.sort((x,y)=>(x.s||'').localeCompare(y.s||'')||x.t.localeCompare(y.t));n+=list.length+1;
blocks+='<div class="day"><h3>'+DN[wd]+'s</h3>'+list.map(e=>evRow(e.s||'All day',e)).join('')+'</div>';
list.forEach((e,i)=>(i?rest:first).push([DN[wd].slice(0,3),D.kind==='area'?e.t+', '+e.p:e.t,e.s]));
lines.push(DN[wd]+'s: '+list.slice(0,8).map(e=>e.t+(e.s?' '+e.s:'')+(note(e.r)?' ('+note(e.r)+')':'')+(D.kind==='area'?' – '+e.p:'')).join(', ')+(list.length>8?' and more':''))});
if(once.length){once.sort((x,y)=>x[1]-y[1]||(x[0].s||'').localeCompare(y[0].s||''));n+=once.length+1;
blocks+='<div class="day"><h3>Coming up</h3>'+once.map(([e,d])=>evRow(fmt(d,{weekday:'short',day:'numeric',month:'short'}),e,1)).join('')+'</div>';
once.forEach(([e,d])=>rest.push([fmt(d,{day:'numeric',month:'short'}),D.kind==='area'?e.t+', '+e.p:e.t,e.s]));
lines.push('','Coming up:');once.slice(0,8).forEach(([e,d])=>lines.push(fmt(d,{weekday:'short',day:'numeric',month:'short'})+': '+e.t+(e.s?' '+e.s:'')+(D.kind==='area'?' – '+e.p:'')))}
const rt=rangeText(a,b);
DA.innerHTML=blocks||'<p>Nothing is on for these dates.</p>';DA.className='days'+(n<=12&&D.kind==='group'?' one':'');
PO.className='poster'+(n>45||D.kind==='area'?' long':'');PO.setAttribute('style',sizeVars(Math.min(n,n>45?40:n)));
SU.textContent=(D.base?D.base+' · ':'')+rt;
D.items=first.concat(rest).slice(0,8);D.where=rt+(D.kind==='group'&&D.base?' · '+D.base:'');
setBase(D.headline+', '+rt+' 👇\n\n'+(lines.join('\n')||'Nothing on for these dates.')+'\n\n'+(D.kind==='group'&&D.base?'📍 '+D.base+'\n':'')+'Everyone welcome!\nFind more activities near you on communitypages.org.uk');
document.getElementById('from').value=iso(a);document.getElementById('to').value=iso(b);redraw()}
function weekly(){LAST=null;if(CL)CL.innerHTML=CAL0;Object.assign(D,{items:orig.items,where:orig.where});DA.innerHTML=orig.days;DA.className=orig.one;PO.className=orig.cls;PO.setAttribute('style',orig.style);SU.textContent=orig.sub;setBase(orig.text);
document.getElementById('from').value='';document.getElementById('to').value='';ownWeekly();redraw()}
const today=new Date(),T0=new Date(today.getFullYear(),today.getMonth(),today.getDate());
function pick(k){document.querySelectorAll('[data-range]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.range===k));document.getElementById('range-msg').textContent='';
if(k==='weekly')weekly();else if(k==='week')show(T0,add(T0,6));else if(k==='next')show(add(T0,7),add(T0,13));else if(k==='month')show(T0,new Date(T0.getFullYear(),T0.getMonth()+1,0))}
document.querySelectorAll('[data-range]').forEach(b=>b.addEventListener('click',()=>pick(b.dataset.range)));
['from','to'].forEach(id=>{const el=document.getElementById(id);if(el)el.addEventListener('change',()=>{const f=document.getElementById('from').value,t=document.getElementById('to').value,m=document.getElementById('range-msg');
if(!f||!t)return;const a=parse(f),b=parse(t);if(b<a){m.textContent='The end date is before the start date.';return}if((b-a)/864e5>62){m.textContent='Please pick 2 months or less.';return}
m.textContent='';document.querySelectorAll('[data-range]').forEach(x=>x.setAttribute('aria-pressed','false'));show(a,b)})});

/* Group's own activities (any price): saved on this device only, shown on the poster, calendars and posts, never on the website */
const OK='cp-own:'+location.pathname,BASEEV=D?D.events.slice():[];let OWN=[];
try{OWN=JSON.parse(localStorage.getItem(OK)||'[]')||[]}catch(e){OWN=[]}
const saveOwn=()=>{try{localStorage.setItem(OK,JSON.stringify(OWN))}catch(e){}};
const ownEv=o=>({t:o.t,s:o.s||'',c:o.c||'',p:o.p||(D&&D.base)||'',d:o.d,r:o.r||null,own:1});
function ownWeekly(){if(!D||D.kind!=='group'||!OWN.length)return;const T=iso(T0),es=OWN.map(ownEv);
const days=()=>[...DA.querySelectorAll('.day')];
es.filter(e=>e.r).forEach(e=>{const wd=DY.indexOf(e.r.byday[0]),name=DN[wd]+'s';let blk=days().find(b=>b.querySelector('h3')?.textContent===name);
if(!blk){blk=document.createElement('div');blk.className='day';blk.innerHTML='<h3>'+name+'</h3>';const after=days().find(b=>{const i=DN.findIndex(n=>n+'s'===b.querySelector('h3')?.textContent);return i<0||i>wd});DA.insertBefore(blk,after||null)}
blk.insertAdjacentHTML('beforeend',evRow(e.s||'All day',e))});
const once=es.filter(e=>!e.r&&e.d>=T).sort((x,y)=>x.d.localeCompare(y.d));
if(once.length){let blk=days().find(b=>b.querySelector('h3')?.textContent==='Coming up');if(!blk){blk=document.createElement('div');blk.className='day';blk.innerHTML='<h3>Coming up</h3>';DA.appendChild(blk)}
once.forEach(e=>blk.insertAdjacentHTML('beforeend',evRow(fmt(parse(e.d),{weekday:'short',day:'numeric',month:'short'}),e,1)))}
const p=DA.querySelector('p');if(p&&/Nothing is on/.test(p.textContent))p.remove();
D.items=es.filter(e=>e.r).map(e=>[DN[DY.indexOf(e.r.byday[0])].slice(0,3),e.t,e.s]).concat(once.map(e=>[fmt(parse(e.d),{day:'numeric',month:'short'}),e.t,e.s])).concat(orig.items).slice(0,8);
const L=es.filter(e=>e.r).map(e=>DN[DY.indexOf(e.r.byday[0])]+'s: '+e.t+(e.s?' '+e.s:'')).concat(once.map(e=>fmt(parse(e.d),{weekday:'short',day:'numeric',month:'short'})+': '+e.t+(e.s?' '+e.s:'')));
const t=orig.text.split('\n');let i=t.findIndex(x=>x.startsWith('📍')||x.startsWith('Everyone welcome'));if(i<0)i=t.length;t.splice(i,0,...L,'');setBase(t.join('\n'));
if(CL){const m=new Date(T0.getFullYear(),T0.getMonth(),1);cals(m,new Date(T0.getFullYear(),T0.getMonth()+2,0))}}
function ownList(){const ul=document.getElementById('own-list');if(!ul)return;
ul.innerHTML=OWN.map((o,i)=>'<li><b>'+esc(o.t)+'</b> · '+esc(o.r?'Every '+DN[DY.indexOf(o.r.byday[0])]:fmt(parse(o.d),{weekday:'short',day:'numeric',month:'short',year:'numeric'}))+(o.s?' · '+esc(o.s):'')+(o.c?' · '+esc(o.c):'')+(o.p?' · '+esc(o.p):'')+' <button class="btn sm" type="button" data-own-del="'+i+'">Remove</button></li>').join('')}
function ownApply(){if(!D)return;D.events=BASEEV.concat(OWN.map(ownEv));ownList();
if(LAST)show(LAST[0],LAST[1]);else if(document.querySelector('[data-range=weekly]'))weekly();else show(T0,add(T0,6))}
const OF=document.getElementById('own-f');if(OF)OF.addEventListener('change',()=>{const w=OF.value==='weekly';document.getElementById('own-day-row').hidden=!w;document.getElementById('own-date-row').hidden=w});
const OA=document.getElementById('own-add');if(OA)OA.onclick=()=>{const g=id=>document.getElementById(id).value.trim(),m=document.getElementById('own-msg');
const t=g('own-t');if(!t){m.textContent='Please type the activity name.';return}
const o={t,s:g('own-s'),c:g('own-c'),p:g('own-p')};
if(OF.value==='weekly'){o.r={freq:'weekly',byday:[g('own-day')]};o.d='2000-01-03'}else{const d=g('own-date');if(!d){m.textContent='Please pick the date.';return}o.d=d}
OWN.push(o);saveOwn();m.textContent='Added.';['own-t','own-s','own-c','own-p','own-date'].forEach(id=>document.getElementById(id).value='');ownApply()};
const OL=document.getElementById('own-list');if(OL)OL.addEventListener('click',ev=>{const b=ev.target.closest('[data-own-del]');if(!b)return;OWN.splice(+b.dataset.ownDel,1);saveOwn();ownApply()});
(document.fonts?document.fonts.ready:Promise.resolve()).then(()=>{applyContact();applyBrand();if(D&&D.kind==='area')pick('week');else if(OWN.length)ownApply();else redraw()});
}</script>'''


def page(nav, path, h1, sub, day_blocks, n, foot_left, square_items, single_col, long=False, contact=None, extras='', weekly=True, contact_ui=False):
    if extras:
        buttons = ('<button class="btn" type="button" id="print-poster">Print the poster</button>'
                   + ('<a class="btn" href="#calendar">Printable calendar</a>' if weekly else '')
                   + '<a class="btn y" href="#social">Social media posts</a>')
    else:
        buttons = ('<button class="btn" type="button" onclick="window.print()">Print the poster</button>'
                   '<a class="btn y" href="#square">Picture for Facebook</a>')
    howto = ''
    if contact_ui:
        buttons = ''
        howto = HOWTO
    badge = (f'<p class="ok"><span class="tick">✓</span> {E(foot_left)}</p>' if foot_left.startswith('Checked with the group') else '')
    return f'''<!doctype html>
<html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(h1)} – {'poster, calendar and posts' if extras else 'poster'} | Community Pages</title><meta name="robots" content="noindex,follow">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible:wght@400;700&family=Bricolage+Grotesque:opsz,wght@12..96,800&display=swap">
<style>{STYLE}{GROUP_STYLE if extras else ''}</style></head>
<body>{nav}
<main class="wrap">
<div class="no-print"><p class="small"><a href="/posters/">All posters</a></p>
<h1>{E(h1)}</h1>{badge}{online_links(contact)}
{howto}{f'<p>{buttons}</p>' if buttons else ''}
{'' if contact_ui else '<p class="small">Something wrong or missing? Email hello@communitypages.org.uk and we&#8217;ll fix it.</p>'}
<p class="lab">{'Make your poster' if contact_ui else 'A4 poster'}</p></div>
{picker_html(weekly, contact, contact_ui) if extras else ''}
<div class="poster{' long' if long else ''}" style="{size_vars(min(n, 40) if long else n)}">
<div class="ph"><svg viewBox="0 0 64 64" aria-hidden="true">{RING}</svg><div><h2>{E(h1)}</h2><p>{E(sub)}</p></div></div>
<div class="days{' one' if single_col else ''}">{''.join(day_blocks)}</div>
<div class="pq"><div class="qr">{QR}</div><div><b>Find more activities near you on communitypages.org.uk</b><br>Scan the code to go straight there</div></div>
<div class="pf"><span>{E('' if foot_left.startswith('Not yet') else foot_left)}</span><span id="pf-contact">{E(poster_contact(contact)) or 'communitypages.org.uk'}</span></div>
</div>
{PRINT_STEP if contact_ui else ''}{extras or square_html(h1, square_items)}
</main>{PIC_JS if extras else ''}</body></html>
'''


def build(folder, items, today):
    nav = topnav(open(os.path.join(folder, 'about', 'index.html')).read())
    out = os.path.join(folder, 'posters')
    directory = load_directory()

    def save(path, text):
        d = os.path.join(out, path)
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, 'index.html'), 'w').write(text)

    links_b, links_g = [], []
    week = [today + dt.timedelta(i) for i in range(7)]

    # one poster per borough: everything on in the next 7 days
    for borough, areas in BOROUGHS.items():
        mine = [ev for ev, _ in items if ev.get('area') in areas]
        blocks, square, n = [], [], 0
        for d in week:
            on = sorted((ev for ev in mine if occurs(ev, d)), key=lambda ev: (ev.get('start') or '', ev['title']))
            if not on: continue
            n += len(on) + 1
            blocks.append(f'<div class="day"><h3>{d.strftime("%A")}s</h3>' + ''.join(row(time_text(ev).split('–')[0], ev) for ev in on) + '</div>')
            free = [ev for ev in on if ev.get('cost') == 'Free'] or on
            square.append((d.strftime('%a'), f'{short_title(free[0])}, {place(free[0])}'))
        sub = f'Free and £5-and-under activities · {week[0].strftime("%-d %b")} – {week[-1].strftime("%-d %b %Y")}'
        s = slug(borough)
        save(s, page(nav, f'/posters/{s}/', f'What\u2019s on in {borough}', sub, blocks, n, 'Check with the group before you go', square, False, long=True,
                       extras=area_extras(borough, mine, today), weekly=False))
        links_b.append(f'<a href="/posters/{s}/">{E(borough)}</a>')

    # one poster per group (by organiser name)
    groups, raw = {}, {}
    for ev, nd in items:
        if ev.get('org'):
            name = group_name(ev['org'])
            groups.setdefault(name, []).append((ev, nd))
            raw.setdefault(name, set()).add(ev['org'].strip().lower())
    # no organiser in the calendar: put it with a group of the same name if there is one,
    # otherwise give the venue its own page ("St John's Church, M28"), so every listing has a poster
    known = {re.sub(r'^the ', '', g.lower()): g for g in groups}
    for ev, nd in items:
        if ev.get('org') or not (ev.get('venue') or '').strip(): continue
        v = (ev.get('venue') or '').split(',')[0].strip()
        k = re.sub(r'^the ', '', GROUP_NAMES.get(v.lower(), v).lower())
        name = known.get(k) or group_name(VENUE_NAMES.get(v.lower(), place(ev)))
        groups.setdefault(name, []).append((ev, nd))
        raw.setdefault(name, set()).add(v.lower())
    # a group that is also a venue (e.g. NIAMOS, Zion Centre) also shows what other groups run there
    keyof = lambda n: re.sub(r'^the ', '', re.sub(r'\s*\(.*?\)', '', n.lower())).strip()
    byk = {keyof(g): g for g in groups}
    for ev, nd in items:
        if not ev.get('org'): continue
        v = (ev.get('venue') or '').split(',')[0].strip()
        g = byk.get(keyof(GROUP_NAMES.get(v.lower(), v)))
        if g and g != group_name(ev['org']) and not any(e is ev for e, _ in groups[g]):
            groups[g].append((ev, nd))
    used = set()
    n_ok = 0
    for org in sorted(groups, key=str.lower):
        evs = groups[org]
        s = slug(org) or 'group'
        while s in used: s += '-2'
        used.add(s)
        regular = [ev for ev, _ in evs if ev.get('rule')]
        oneoff = sorted([(ev, nd) for ev, nd in evs if not ev.get('rule') and nd <= today + dt.timedelta(weeks=ONEOFF_WEEKS)],
                        key=lambda x: (x[1], x[0].get('start') or ''))
        if not regular and not oneoff: continue
        venues = {place(ev) for ev, _ in evs}
        many = len(venues) > 1
        blocks, square, n = [], [], 0
        for code in DAYS:
            day = sorted((ev for ev in regular if code in (ev['rule'].get('byday') or [])),
                         key=lambda ev: (ev.get('start') or '', ev['title']))
            if not day: continue
            n += len(day) + 1
            rows = ''
            for ev in day:
                r = ev['rule']
                when = time_text(ev).split('–')[0]
                if r.get('freq') == 'monthly' or (r.get('interval') or 1) > 1:
                    ev = dict(ev, title=short_title(ev) + ' (' + rule_text(r).lower() + ')')
                rows += row(when, ev, many)
                square.append((DAYNAME[code][:3], short_title(ev)))
            blocks.append(f'<div class="day"><h3>{DAYNAME[code]}s</h3>{rows}</div>')
        if oneoff:
            n += len(oneoff) + 1
            blocks.append('<div class="day"><h3>Coming up</h3>' + ''.join(
                row(nd.strftime('%a %-d %b'), ev, many) for ev, nd in oneoff) + '</div>')
            square += [(nd.strftime('%-d %b'), short_title(ev)) for ev, nd in oneoff]
        where = '' if many else next(iter(venues))
        sub = (where + ' · ' if where else '') + 'Everyone welcome'
        save(f'group/{s}', page(nav, f'/posters/group/{s}/', org, sub, blocks, n, checked_line([e for e, _ in evs]), square, n <= 12, contact=group_contact(directory, org, raw.get(org, ())),
                                extras=group_extras(org, regular, oneoff, evs, today, where, group_contact(directory, org, raw.get(org, ()))), contact_ui=True))
        ok = any(e.get('checked') for e, _ in evs)
        tick = '<span class="tick" title="This group has been in touch with us">✓</span> ' if ok else ''
        links_g.append(f'<a href="/posters/group/{s}/" data-n="{E(org.lower())}">{tick}{E(org)}</a>')
        n_ok += ok

    # remove pages for groups that no longer exist (e.g. merged in GROUP_NAMES)
    import shutil
    gdir = os.path.join(out, 'group')
    for d in os.listdir(gdir) if os.path.isdir(gdir) else []:
        if d not in used and os.path.isdir(os.path.join(gdir, d)): shutil.rmtree(os.path.join(gdir, d))
    index = f'''<!doctype html>
<html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Free posters, calendars and posts for groups | Community Pages</title><meta name="robots" content="noindex,follow"><link rel="icon" href="/favicon.ico" sizes="any">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible:wght@400;700&family=Bricolage+Grotesque:opsz,wght@12..96,800&display=swap">
<style>{STYLE}</style></head><body>{nav}<main class="wrap">
<h1>Free posters, calendars and posts for groups</h1>
<p>Every borough and every group listed on Community Pages gets a free A4 poster, and every group also gets a printable calendar and social media posts, made automatically and updated every day.</p>
<p class="lab">This week in your borough</p><div class="list">{''.join(links_b)}</div>
<p class="lab">Find your group ({len(links_g)})</p>
<p class="small"><span class="tick">✓</span> = the group has been in touch with us to confirm its details ({n_ok} groups).</p>
<input id="q" type="search" placeholder="Type your group's name" aria-label="Search groups">
<div class="list" id="groups">{''.join(links_g)}</div>
</main><script>{{const q=document.getElementById('q'),a=[...document.querySelectorAll('#groups a')];
q.addEventListener('input',()=>{{const v=q.value.trim().toLowerCase();a.forEach(x=>x.hidden=v&&!x.dataset.n.includes(v))}})}}</script></body></html>
'''
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, 'index.html'), 'w').write(index)
    return len(links_b), len(links_g)
