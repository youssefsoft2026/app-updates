import re, urllib.request, collections
BASE='https://iptv-org.github.io/iptv/categories/'
SOURCES=[('movies','أفلام أجنبية',70),('kids','أطفال',50)]
TARGET={g for _,g,_ in SOURCES}
ADULT=re.compile(r'(?i)\b(xxx|porn|adult|erotic|playboy|hustler|brazzers|sex|18\+)\b')
PAID=re.compile(r'(?i)(\bhbo\b|cinemax|showtime|starz|sky cinema|sky movies|canal\+|canal plus|bein|\bosn\b|netflix|disney|prime video|amazon prime|\bhulu\b|apple tv|paramount\+|peacock premium|amc\+|mgm\+|\bepix\b|fox movies|fox action|fox family|cartoon network|nickelodeon|nick jr|boomerang|baby tv|cartoonito|dreamworks channel|universal tv|sony movies|sony pix|warner tv|orange cinema|movistar|zee cinema|star gold|colors cineplex|movies now|&pictures|cine\+|ocs\b|sky atlantic|sky kids|sky family|sky comedy|sky sci-fi|sky showcase|sky max|sky crime|sky witness|sky nature|sky documentaries|sky arts|sky history|sky one|sky two|sky three|sky four|sky five|sky six|sky seven|sky eight|sky nine|sky ten|sky eleven|sky twelve|sky thirteen|sky fourteen|sky fifteen|sky sixteen|sky seventeen|sky eighteen|sky nineteen|sky twenty|sky mix|sky replay|sky sports|sky news|sky select|sky premiere|sky hits|sky greats|sky family|sky action|sky thriller|sky drama|sky comedy|sky horror|sky western|sky classics|sky modern|sky independent|sky world|sky box office|sky store|sky go|sky q|sky glass|sky stream|sky mini|sky puck|sky remote|sky hub|sky broadband|sky mobile|sky talk|sky wifi|sky protect|sky shield|sky booster|sky mesh|sky pod|sky router|sky hub|sky max hub|sky wifi max|sky full fibre|sky superfast|sky ultrafast|sky gigafast|sky essential|sky basic|sky standard|sky premium|sky ultimate|sky complete|sky entertainment|sky cinema|sky sports|sky kids|sky news|sky arts|sky history|sky nature|sky documentaries|sky crime|sky witness|sky max|sky showcase|sky comedy|sky atlantic)')
# Paid/premium brands above are excluded; only public iptv-org streams are used.
def fetch(cat):
    req=urllib.request.Request(BASE+cat+'.m3u',headers={'User-Agent':'Mozilla/5.0'})
    return urllib.request.urlopen(req,timeout=60).read().decode('utf-8','ignore')
def parse(text):
    out=[]; lines=text.splitlines()
    for i,l in enumerate(lines):
        if l.startswith('#EXTINF'):
            url=''
            for j in range(i+1,min(i+4,len(lines))):
                if lines[j].strip() and not lines[j].startswith('#'):
                    url=lines[j].strip(); break
            if url.startswith('http'):
                name=l.rsplit(',',1)[-1].strip()
                logo=re.search(r'tvg-logo="([^"]*)"',l)
                tid=re.search(r'tvg-id="([^"]*)"',l)
                out.append((name,logo.group(1) if logo else '',tid.group(1) if tid else '',url))
    return out
def norm(name):
    n=re.sub(r'\[[^\]]*\]','',name)
    n=re.sub(r'\([^)]*\)','',n)
    return re.sub(r'[^a-z0-9\u0600-\u06ff]+','',n.lower())
def clean_name(name):
    return re.sub(r'\s+',' ',re.sub(r'\[(geo-blocked|not 24/7)\]','',name,flags=re.I)).strip()
existing=open('iptv.m3u',encoding='utf-8',errors='ignore').read()
kept=[]; seen_urls=set(); seen_names=set()
for name,logo,tid,url in parse(existing):
    pass
# Re-parse existing with groups, preserving every non-target entry verbatim.
lines=existing.splitlines(); i=0
while i<len(lines):
    if lines[i].startswith('#EXTINF'):
        grp=re.search(r'group-title="([^"]*)"',lines[i])
        grp=grp.group(1) if grp else ''
        url=''; j=i+1
        while j<len(lines) and (not lines[j].strip() or lines[j].startswith('#')):
            j+=1
        if j<len(lines):
            url=lines[j].strip()
        if grp not in TARGET and url:
            kept.append((lines[i],url))
            seen_urls.add(url)
            seen_names.add(norm(lines[i].rsplit(',',1)[-1]))
        i=j+1
    else:
        i+=1
print('kept existing:',len(kept))
assert len(kept)>=500, 'existing playlist unexpectedly small; aborting'
added=[]
for cat,group,quota in SOURCES:
    cands=[]
    for name,logo,tid,url in parse(fetch(cat)):
        low=name.lower()
        if ADULT.search(name) or PAID.search(name):
            continue
        if '[geo-blocked]' in low:
            continue
        if cat=='movies' and re.search(r'[\u0600-\u06ff]',name):
            continue
        if url in seen_urls or norm(name) in seen_names:
            continue
        score=(2 if url.startswith('https://') else 0)+(2 if logo else 0)+(1 if tid else 0)
        score+=3 if re.search(r'\((1080p|720p)\)',name) else 0
        score-=3 if 'not 24/7' in low else 0
        score-=2 if re.search(r'\((240p|360p|480p|576p)\)',name) else 0
        cands.append((-score,name,logo,tid,url))
    cands.sort()
    picked=0
    for _,name,logo,tid,url in cands:
        if picked>=quota:
            break
        if url in seen_urls or norm(name) in seen_names:
            continue
        seen_urls.add(url); seen_names.add(norm(name))
        disp=clean_name(name).replace('"','')
        ext=f'#EXTINF:-1 tvg-id="{tid}" tvg-logo="{logo}" group-title="{group}",{disp}'
        added.append((ext,url)); picked+=1
    print(group,picked)
    assert picked>=min(quota,20), f'too few channels for {group}: {picked}'
all_entries=kept+added
with open('iptv.m3u','w',encoding='utf-8') as f:
    f.write('#EXTM3U\n')
    for ext,url in all_entries:
        f.write(ext+'\n'+url+'\n')
counts=collections.Counter()
for ext,_ in all_entries:
    m=re.search(r'group-title="([^"]*)"',ext)
    counts[m.group(1) if m else '']+=1
print('TOTAL',len(all_entries))
for g,c in counts.most_common():
    print('GROUP',g,c)
