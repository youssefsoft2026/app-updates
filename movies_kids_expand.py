import re, urllib.request, collections
BASE='https://iptv-org.github.io/iptv/categories/'
SOURCES=[('movies','أفلام أجنبية',70),('kids','أطفال',50)]
TARGET={g for _,g,_ in SOURCES}
ADULT=re.compile(r'(?i)\b(xxx|porn|adult|erotic|playboy|hustler|brazzers|sex|18\+)\b')
PAID=re.compile(r'(?i)(\bhbo\b|cinemax|showtime|starz|sky |canal\+|canal plus|canal j|bein|\bosn\b|netflix|disney|prime video|amazon prime|\bhulu\b|apple tv|paramount\+|amc\+|mgm\+|\bepix\b|fox movies|fox action|fox family|cartoon network|nickelodeon|nick jr|boomerang|baby tv|cartoonito|dreamworks channel|universal tv|sony movies|sony pix|warner tv|orange cinema|movistar|zee cinema|star gold|colors cineplex|movies now|&pictures|cine\+|filmbox|discovery kids|\bpremium\b|vavoo)')
RESTORE=[('#EXTINF:-1 tvg-id="GodStandsKidsClubTV.pk@Arabic" tvg-logo="https://i.imgur.com/FxDBbpz.jpeg" group-title="أطفال",God Stands Kids Club TV Arabic (720p)','https://online.godstands.tv:5443/WebRTCApp/streams/KidsArabic.m3u8'),('#EXTINF:-1 tvg-id="MBC3USA.us@SD" tvg-logo="https://i.imgur.com/PVt8OPN.png" group-title="أطفال",MBC 3 USA','https://shd-gcp-live.edgenextcdn.net/live/bitmovin-mbc-3-usa/5d58265a862a476dc7f97694addb5ded/index.m3u8')]
def fetch(cat):
    req=urllib.request.Request(BASE+cat+'.m3u',headers={'User-Agent':'Mozilla/5.0'})
    return urllib.request.urlopen(req,timeout=60).read().decode('utf-8','ignore')
def blocks(text):
    out=[]; lines=text.splitlines(); i=0
    while i<len(lines):
        if lines[i].startswith('#EXTINF'):
            opts=[]; j=i+1
            while j<len(lines) and (not lines[j].strip() or lines[j].startswith('#')):
                if lines[j].strip(): opts.append(lines[j])
                j+=1
            if j<len(lines) and lines[j].strip().startswith('http'):
                out.append((lines[i],opts,lines[j].strip()))
            i=j+1
        else:
            i+=1
    return out
def norm(name):
    n=re.sub(r'\[[^\]]*\]','',name); n=re.sub(r'\([^)]*\)','',n)
    return re.sub(r'[^a-z0-9\u0600-\u06ff]+','',n.lower())
def clean_name(name):
    return re.sub(r'\s+',' ',re.sub(r'\[(geo-blocked|not 24/7)\]','',name,flags=re.I)).strip()
existing=open('iptv.m3u',encoding='utf-8',errors='ignore').read()
kept=[]; seen_urls=set(); seen_names=set()
for ext,opts,url in blocks(existing):
    m=re.search(r'group-title="([^"]*)"',ext); grp=m.group(1) if m else ''
    if grp in TARGET: continue
    kept.append((ext,opts,url)); seen_urls.add(url); seen_names.add(norm(ext.rsplit(',',1)[-1]))
print('kept existing:',len(kept))
assert len(kept)>=500
restored=0
for ext,url in RESTORE:
    if url not in seen_urls:
        kept.append((ext,[],url)); seen_urls.add(url); seen_names.add(norm(ext.rsplit(',',1)[-1])); restored+=1
print('restored original kids:',restored)
added=[]
for cat,group,quota in SOURCES:
    want=quota-(restored if group=='أطفال' else 0)
    cands=[]
    for ext,opts,url in blocks(fetch(cat)):
        name=ext.rsplit(',',1)[-1].strip(); low=name.lower()
        if ADULT.search(name) or PAID.search(name) or '[geo-blocked]' in low: continue
        if 'vavoo' in url or 'workers.dev' in url: continue
        if cat=='movies' and re.search(r'[\u0600-\u06ff]',name): continue
        if url in seen_urls or norm(name) in seen_names: continue
        logo=re.search(r'tvg-logo="([^"]*)"',ext); tid=re.search(r'tvg-id="([^"]*)"',ext)
        logo=logo.group(1) if logo else ''; tid=tid.group(1) if tid else ''
        score=(2 if url.startswith('https://') else 0)+(2 if logo else 0)+(1 if tid else 0)
        score+=3 if re.search(r'\((1080p|720p)\)',name) else 0
        score-=3 if 'not 24/7' in low else 0
        score-=2 if re.search(r'\((240p|360p|480p|576p)\)',name) else 0
        cands.append((-score,name,logo,tid,opts,url))
    cands.sort(key=lambda x:(x[0],x[1].lower()))
    picked=0
    for _,name,logo,tid,opts,url in cands:
        if picked>=want: break
        if url in seen_urls or norm(name) in seen_names: continue
        seen_urls.add(url); seen_names.add(norm(name))
        disp=clean_name(name).replace('"','')
        added.append((f'#EXTINF:-1 tvg-id="{tid}" tvg-logo="{logo}" group-title="{group}",{disp}',opts,url)); picked+=1
    print(group,picked+(restored if group=='أطفال' else 0))
    assert picked>=min(want,20)
all_entries=kept+added
with open('iptv.m3u','w',encoding='utf-8') as f:
    f.write('#EXTM3U\n')
    for ext,opts,url in all_entries:
        f.write(ext+'\n')
        for o in opts: f.write(o+'\n')
        f.write(url+'\n')
counts=collections.Counter()
for ext,_,_ in all_entries:
    m=re.search(r'group-title="([^"]*)"',ext); counts[m.group(1) if m else '']+=1
print('TOTAL',len(all_entries))
for g,c in counts.most_common(): print('GROUP',g,c)
