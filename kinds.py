"""Writes one page for each kind of job in jobs/, and the list of them all in the README, from the public feeds at standwyth.com. Used by update.py. No keys, nothing private."""
import concurrent.futures as cf, html, json, os, re, time
import xml.etree.ElementTree as ET
K = json.load(open('kinds.json', encoding='utf-8')); AT_LEAST, ROWS = 5, 25
def read(get, j):
    b = get(f"/jobs/{j['s']}/feed")
    if not b: return None
    c = ET.fromstring(b).find('channel'); t = c.findtext('title') or ''; m = re.search(r'([\d,]+) (?:Open|Hiring|Jobs)', t); w = re.match(r'(.{3,90}?) Jobs\b', t); j['w'] = w.group(1) if w else None; n = int(m.group(1).replace(',', '')) if m else None; out = []
    for i in c.iter('item'):
        d = html.unescape(i.findtext('description') or ''); u = re.search(r'<a href="(https://[^"]+)"', d); who = re.match(r'<p>(.*?)\. <a ', d, re.S)
        if u and who: out.append((i.findtext('title') or '', html.unescape(re.sub(r'<[^>]+>', '', who.group(1))), html.unescape(u.group(1))))
    return n, out
def split(t, who):
    """'RN at Maxim Healthcare in Houston, TX' + 'Maxim Healthcare, Houston, TX' -> the job, the employer, the place"""
    for cut in range(len(who.split(', ')), 0, -1):
        emp = ', '.join(who.split(', ')[:cut]); k = t.find(f' at {emp}')
        if k > 0: rest = t[k + 4 + len(emp):]; return t[:k], emp, rest.removeprefix(' in ').strip()
    return t, who.split(', ')[0], ''
def lc(n): return n if re.match(r'[A-Z]{2}', n) else n[0].lower() + n[1:]
def page(j, n, rows, U, day):
    pay = f" The middle pay is ${j['p']:,} a year (US Bureau of Labor Statistics, May 2025)." if j.get('p') else ''; url = f"{U['site']}/jobs/{j['s']}"
    return f"{U['logo']('../')}\n\n# {j.get('w') or j['n']} jobs hiring now\n\n" + (f"**{n:,} open in the US on {day}.**" if n else f"**Updated {day}.**") + f"{pay} These are the newest, one for each employer. Each link goes to the job itself.\n\n" + U['table'](rows) + f"\n\n**[See {f'all {n:,}' if n else 'all of them'}, with pay by state]({url}?source=github)**" + f" · [Get a resume and cover letter made for one of these, free, in under 30 seconds]({U['site']}/resume-builder?source=github) · [Every kind of job](../README.md#every-kind-of-job)\n"
def make(get, U, day):
    """-> {field: [(name, slug, open)]}. A page we couldn't read today keeps yesterday's; one with fewer than AT_LEAST openings has no page"""
    os.makedirs('jobs', exist_ok=True); done = {}; bad = 0
    def one(j):
        for wait in (0, 3):
            time.sleep(wait); r = read(get, j)
            if r: return j, r
        return j, None
    with cf.ThreadPoolExecutor(4) as ex:
        for j, r in ex.map(one, K['J']):
            f = f"jobs/{j['s']}.md"
            if not r:
                bad += 1
                if os.path.exists(f): was = open(f, encoding='utf-8').read(); m = re.search(r'\*\*([\d,]+) open', was); h = re.search(r'^# (.+) jobs hiring now', was, re.M); done.setdefault(j['f'], []).append((h.group(1) if h else j['n'], j['s'], int(m.group(1).replace(',', '')) if m else 0))
                continue
            n, L = r; rows, emps = [], set()
            for t, who, u in L:
                name, emp, place = split(t, who)
                if emp.lower() in emps or not U['fine'](name, emp, place): continue
                emps.add(emp.lower()); rows.append(dict(name=name, emp=emp, place=U['tidy'](place), url=u))
            if len(rows) < AT_LEAST:
                if os.path.exists(f): os.remove(f)
                continue
            open(f, 'w', encoding='utf-8').write(page(j, n, rows[:ROWS], U, day)); done.setdefault(j['f'], []).append((j.get('w') or j['n'], j['s'], n or 0))
    print(sum(map(len, done.values())), 'kinds of job,', bad, 'not read today'); return done
def index(done):
    parts = []
    for f, name in sorted(K['F'].items(), key=lambda x: -sum(q[2] for q in done.get(x[0], []))):
        L = sorted(done.get(f, []), key=lambda x: -x[2])
        if L: parts.append(f"<details><summary><b>{name}</b> ({sum(x[2] for x in L):,} open)</summary>\n\n" + '\n'.join(f"- [{n} jobs](jobs/{s}.md)" + (f": {c:,} open" if c else '') for n, s, c in L) + '\n\n</details>')
    return '## Every kind of job\n\nPick yours. Each page has the newest openings, and how many there are today.\n\n' + '\n'.join(parts) if parts else ''
