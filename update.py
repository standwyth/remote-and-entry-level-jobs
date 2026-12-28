"""Writes README.md: new remote and entry-level jobs in the US, from the public feeds at standwyth.com. Runs once a morning. No keys, nothing private."""
import datetime as dt, html, json, os, re, urllib.request
import kinds
import xml.etree.ElementTree as ET
SITE = 'https://standwyth.com'; UA = {'User-Agent': 'standwyth-github-list (+https://github.com/standwyth/remote-and-entry-level-jobs)'}
REMOTE = [('Customer service', 'customer-service'), ('Data entry and office', 'data-entry-and-office'), ('Nursing', 'nursing'), ('Medical office', 'medical-office'), ('Software', 'software'), ('IT and cybersecurity', 'it-and-cybersecurity'), ('Sales', 'sales'), ('Marketing', 'marketing'), ('Accounting and finance', 'accounting-and-finance'), ('Project management', 'project-management'), ('Human resources', 'human-resources'), ('Design', 'design'), ('Writing', 'writing'), ('Teaching', 'teaching'), ('Any kind of work', '')]
SKIP = re.compile(r'\b1099\b|AO Garcia|Globe Life|\bAO,? Inc|Primerica|independent contract|commission[- ]only|\bMLM\b|be your own boss|unlimited earning', re.I)
AWAY = re.compile(r'\b(?:based in|remote\W{1,5}(?:in |from )?) ?(?:India|LATAM|Latin America|EMEA|APAC|Europe|UK|Canada|Mexico|Philippines)\b|\bIndia, IN\b', re.I)
def tidy(p):
    p = re.sub(r',? remote$', '', p.strip(), flags=re.I); p = re.sub(r'\bRemote Worker(?: - (?:N/A|FT))?', 'Remote', p, flags=re.I); p = re.sub(r'(?:\s*[-|–/,;]|\s+or)+\s*$', '', p).strip(' ,-|'); p = re.sub(r', (?:United States|USA?) US$', ', US', p); return p or 'Remote'
def get(path):
    try:
        with urllib.request.urlopen(urllib.request.Request(SITE + path, headers=UA), timeout=40) as r: return r.read() if r.status == 200 else None
    except Exception as e: print('skipped', path, e); return None
def jobs(path):
    b = get(path + '/feed'); out = []
    if not b: return out
    for i in ET.fromstring(b).iter('item'):
        t, url, d = i.findtext('title') or '', i.findtext('guid') or '', html.unescape(i.findtext('description') or '')
        who = re.match(r'<p>(.*?)\. <a ', d, re.S); who = html.unescape(re.sub(r'<[^>]+>', '', who.group(1))) if who else ''
        m = re.match(r'(.*) at (.+?)(?: in (.+))?$', t); name = m.group(1) if m else t; emp = m.group(2) if m else who.split(',')[0]; place = (m.group(3) if m else '') or ''
        if who and who.split(',')[0] and f' at {who.split(",")[0]}' in t: emp = who.split(',')[0]; name, rest = t.split(f' at {emp}', 1); more, _, place = rest.partition(' in '); emp += more
        if url.startswith('https://') and name and not SKIP.search(name + ' ' + emp) and not AWAY.search(name + ' ' + place): out.append(dict(name=name.strip(), emp=emp.strip(), place=tidy(place), url=url.replace('?utm_source=api', '')))
    return out
logo = lambda up='': f'<p><a href="{SITE}?source=github"><img src="{up}header.png" alt="Standwyth" width="100%"></a></p>'
fine = lambda name, emp, place: bool(name) and not SKIP.search(name + ' ' + emp) and not AWAY.search(name + ' ' + place)
cell = lambda s: re.sub(r'\s+', ' ', s).replace('|', '\\|').replace('<', '&lt;').replace('[', '(').replace(']', ')')[:110]
def pick(L, had, n):
    emps, out = set(), []
    for x in L:
        e = x['emp'].lower()
        if e in emps or x['url'] in had: continue
        emps.add(e); had.add(x['url']); out.append(x)
        if len(out) == n: break
    return out
def main():
    now = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=8); day = now.date().isoformat(); seen = json.load(open('seen.json')) if os.path.exists('seen.json') else {}; had = set(); parts = []; total = 0
    def table(L, mark=True):
        rows = []
        for x in L:
            if mark: seen.setdefault(x['url'], day)
            rows.append(f"| {'🆕 ' if mark and seen[x['url']] == day and first is False else ''}{cell(x['name'])} | {cell(x['emp'])} | {cell(x['place'])} | [Apply]({x['url']}) |")
        return '| Job | Employer | Where | |\n| --- | --- | --- | --- |\n' + '\n'.join(rows)
    first = not seen
    E = pick(jobs('/jobs/entry-level'), had, 30)
    if E: parts.append(f"## Entry level\n\n{table(E)}\n\n[See every entry-level job]({SITE}/jobs/entry-level?source=github)"); total += len(E)
    for name, slug in REMOTE:
        p = '/jobs/remote' + (f'/{slug}' if slug else ''); L = pick(jobs(p), had, 15)
        if len(L) < 3: continue
        parts.append(f"## Remote: {name if name.startswith('IT') else name[0].lower() + name[1:]}\n\n{table(L)}\n\n[See every one]({SITE}{p}?source=github)"); total += len(L)
    if total < 40: raise SystemExit(f'only {total} jobs read, so yesterday’s list stays')
    done = kinds.make(get, dict(site=SITE, logo=logo, table=lambda L: table(L, False), tidy=tidy, fine=fine), f'{now:%B} {now.day}, {now.year}')
    n = (json.loads(get('/jobs/now') or b'{}') or {}).get('n') or {}; jobs_n, emp_n = n.get('jobs'), n.get('employers')
    head = logo() + f"\n\n# New remote and entry-level jobs in the US\n\nUpdated every morning. **Last update: {now:%A}, {now:%B} {now.day}, {now.year}.**\n\nEach link goes to the employer’s own post, or to the job board they used. One job per employer in each list, so no single company fills the page. If a job is gone when you open it, the employer took it down.\n\n" + (f"These come from the {jobs_n:,} open jobs [Standwyth]({SITE}/jobs?source=github) counts every day at {emp_n:,} employers. Search all of them by job and city, free and with no account.\n\n" if jobs_n and emp_n else '') + f"**Need a resume for one of these?** Paste the job and your own resume, and get a [finished resume and cover letter, free, in under 30 seconds]({SITE}/resume-builder?source=github). It only uses what you’ve really done.\n\n**Before you apply:** a real employer never asks you to pay, buy equipment first or send bank details to get a job.\n\n"
    open('README.md', 'w', encoding='utf-8').write(head + '\n\n'.join([kinds.index(done), *parts]) + f"\n\n---\n\nWant another kind of work or a city? [Search here]({SITE}/jobs?source=github), or [open an issue](https://github.com/standwyth/remote-and-entry-level-jobs/issues) and say what’s missing. Star or watch this page to find it again tomorrow.\n")
    keep = (now.date() - dt.timedelta(days=45)).isoformat(); json.dump({u: d for u, d in sorted(seen.items()) if d >= keep}, open('seen.json', 'w'), indent=0); print(total, 'jobs')
main()
