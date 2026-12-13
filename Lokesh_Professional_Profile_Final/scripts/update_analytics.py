"""Generate a public-facing contribution dashboard. No third-party packages required."""
import datetime as dt, json, os, pathlib, urllib.request, urllib.parse, html, collections, math
ROOT=pathlib.Path(__file__).resolve().parents[1]
COLORS=['#22d3ee','#a78bfa','#f472b6','#fbbf24','#34d399','#60a5fa','#fb7185','#c4b5fd']
USER='lokesh95159'
def request(url, body=None):
    headers={'Accept':'application/vnd.github+json','User-Agent':'research-profile-analytics','Authorization':'Bearer '+os.environ['GH_TOKEN'],'X-GitHub-Api-Version':'2022-11-28'}
    req=urllib.request.Request(url, data=json.dumps(body).encode() if body else None, headers={**headers,'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=40) as r: return json.load(r)
def collect():
    today=dt.datetime.now(dt.timezone.utc); start=today-dt.timedelta(days=364); start=start.replace(hour=0,minute=0,second=0,microsecond=0)
    q='''query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){followers{totalCount} contributionsCollection(from:$from,to:$to){totalCommitContributions totalIssueContributions totalPullRequestContributions totalPullRequestReviewContributions totalRepositoryContributions restrictedContributionsCount contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}'''
    response=request('https://api.github.com/graphql',{'query':q,'variables':{'login':USER,'from':start.isoformat(),'to':today.isoformat()}})
    if response.get('errors'): raise RuntimeError('GitHub GraphQL returned errors: '+str(response['errors']))
    u=response['data']['user']; c=u['contributionsCollection']; cal=c['contributionCalendar']; days={d['date']:d['contributionCount'] for w in cal['weeks'] for d in w['contributionDays'] if start.date().isoformat()<=d['date']<=today.date().isoformat()}
    dates=[(start.date()+dt.timedelta(days=i)).isoformat() for i in range(365)]; counts=[days.get(d,0) for d in dates]; cur=longest=0
    for n in counts:
        cur=cur+1 if n else 0; longest=max(longest,cur)
    current=0
    for n in reversed(counts if counts[-1] else counts[:-1]):
        if not n: break
        current+=1
    repos=[]
    for page in range(1,101):
        batch=request(f'https://api.github.com/users/{USER}/repos?type=owner&per_page=100&page={page}'); repos+=batch
        if len(batch)<100:break
    # Count code bytes in owned, public, non-fork repositories (avoid language inflation from forks).
    langs=collections.Counter()
    for r in repos:
        if not r['fork'] and not r['private']:
            langs.update(request(r['languages_url']))
    threads=None
    try:
        threads=sum(request('https://api.github.com/search/issues?'+urllib.parse.urlencode({'q':f'commenter:{USER} is:{kind} is:public','per_page':1}))['total_count'] for kind in ['issue','pr'])
    except Exception as e: print('Discussion search unavailable:',e)
    return {'updated':today.isoformat(timespec='seconds'),'from':dates[0],'to':dates[-1],'dates':dates,'counts':counts,'contributions':sum(counts),'commits':c['totalCommitContributions'],'pull_requests':c['totalPullRequestContributions'],'issues':c['totalIssueContributions'],'reviews':c['totalPullRequestReviewContributions'],'repositories_created':c['totalRepositoryContributions'],'current_streak':current,'longest_streak':longest,'active_days':sum(n>0 for n in counts),'followers':u['followers']['totalCount'],'repositories':len(repos),'stars':sum(r['stargazers_count'] for r in repos),'forks':sum(r['forks_count'] for r in repos),'discussion_threads':threads,'languages':dict(langs.most_common(8))}
def svg(d):
    w,h=900,584; e=html.escape
    s=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-labelledby="title desc"><title id="title">GitHub contribution intelligence</title><desc id="desc">{e("Daily API snapshot" if d else "Awaiting first successful GitHub Actions update; no data fabricated")}</desc><defs><linearGradient id="g"><stop stop-color="#22d3ee"/><stop offset=".5" stop-color="#a78bfa"/><stop offset="1" stop-color="#f472b6"/></linearGradient></defs><rect x="1" y="1" width="898" height="582" rx="22" fill="#0b1222" stroke="#334155"/><rect x="20" y="18" width="860" height="4" rx="2" fill="url(#g)"/>']
    def text(x,y,t,size=16,color='#dbeafe',weight=400):s.append(f'<text x="{x}" y="{y}" font-family="system-ui,Segoe UI,sans-serif" font-size="{size}" font-weight="{weight}" fill="{color}">{e(str(t))}</text>')
    text(25,53,'GITHUB / CONTRIBUTION INTELLIGENCE',23,'#e2e8f0',700);text(25,75,(d['from']+' — '+d['to']+' UTC · 365 days') if d else 'Awaiting first successful workflow run',13,'#a7b5d0')
    keys=[('Contributions','contributions'),('Commit contributions','commits'),('Current streak (days)','current_streak'),('Longest streak (days)','longest_streak'),('Pull requests','pull_requests'),('Issues opened','issues'),('PR reviews','reviews'),('Active days','active_days'),('Public repositories','repositories'),('Repository stars','stars'),('Repository forks','forks'),('Discussion threads*','discussion_threads')]
    for i,(label,key) in enumerate(keys):
        x=25+i%4*216;y=92+i//4*71;c=COLORS[i%len(COLORS)];s.append(f'<rect x="{x}" y="{y}" width="202" height="62" rx="10" fill="#142037" stroke="#273650"/><rect x="{x}" y="{y+10}" width="3" height="42" rx="1.5" fill="{c}"/>');text(x+12,y+20,label,12,'#afbdd3');val=d.get(key) if d else None;text(x+12,y+49,f'{val:,}' if val is not None else '—',25,c,700)
    text(25,332,'CONTRIBUTION CALENDAR',15,'#e2e8f0',700)
    if d:
        first=dt.date.fromisoformat(d['dates'][0]); offset=(first.weekday()+1)%7; maximum=max(d['counts']+[1]); palette=['#1e293b','#2d4274','#6750aa','#a855f7','#22d3ee']
        for i,n in enumerate(d['counts']):
            pos=i+offset;x=26+(pos//7)*16;y=349+(pos%7)*15; idx=0 if not n else min(4,1+int(3*(n-1)/max(1,maximum-1)));s.append(f'<rect x="{x}" y="{y}" width="12" height="12" rx="2" fill="{palette[idx]}"><title>{d["dates"][i]}: {n} contributions</title></rect>')
    else:
        text(25,382,'Contribution heatmap will be populated from GitHub.',18,'#94a3b8')
    text(25,474,'TOP LANGUAGES · PUBLIC OWNED NON-FORK REPOSITORIES',13,'#e2e8f0',700)
    langs=d.get('languages',{}) if d else {};total=sum(langs.values());x=25
    if total:
        for i,(lang,n) in enumerate(langs.items()):
            width=n/total*850;s.append(f'<rect x="{x:.2f}" y="486" width="{width:.2f}" height="9" fill="{COLORS[i]}"/>');x+=width
            text(25+i%4*216,514+i//4*18,f'{lang} {n/total:.0%}',12,COLORS[i])
    else:text(25,506,'No language snapshot available yet.',13,'#94a3b8')
    text(25,559,'* Public issue/PR threads matched by commenter search (all time), not individual comments.',11,'#a7b5d0');text(25,575,'Metrics reflect API-visible activity; language shares cover the displayed top languages.',10,'#a7b5d0');s.append('</svg>');return ''.join(s)
def write(d):
    for path in [ROOT/'assets',ROOT/'docs/assets']:
        (path/'contribution-dashboard.svg').write_text(svg(d));(path/'contribution-data.json').write_text(json.dumps(d or {'updated':None},indent=2))
if __name__=='__main__':
    import sys
    write(None if '--placeholder' in sys.argv else collect())
