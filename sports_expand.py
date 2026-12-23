# Expand free/public sports in iptv.m3u from iptv-org lists ONLY.
# Paid beIN 1-9, SSC and adult excluded. Free beIN Sports News/XTRA max 2 total.
import re, urllib.request
BASE='https://iptv-org.github.io/iptv'
ARAB={'eg','sa','ae','qa','kw','bh','om','iq','jo','lb','sy','ps','ye','ly','tn','dz','ma','sd','mr'}
NM=[(r'ontime.*sport|on time.*sport|on sport','أون تايم سبورتس'),(r'nile.*sport','النيل للرياضة'),(r'ahly','الأهلي'),(r'zamalek','الزمالك'),(r'alkass|al kass','الكأس'),(r'dubai.*sport','دبي الرياضية'),(r'abu dhabi.*sport','أبوظبي الرياضية'),(r'sharjah.*sport','الشارقة الرياضية'),(r'bahrain.*sport','البحرين الرياضية'),(r'oman.*sport','عُمان الرياضية'),(r'kuwait.*sport','الكويت الرياضية'),(r'jordan.*sport','الأردن الرياضية'),(r'iraq.*sport','العراقية الرياضية'),(r'libya.*sport','ليبيا الرياضية'),(r'arryadia','الرياضية المغربية'),(r'saudi.*sport|ksa.*sport','السعودية الرياضية'),(r'qatar.*sport','قطر الرياضية'),(r'palestin.*sport','فلسطين الرياضية'),(r'yemen.*sport','اليمن الرياضية'),(r'sudan.*sport','السودان الرياضية'),(r'syria.*sport','سوريا الرياضية'),(r'lebanon.*sport','لبنان الرياضية'),(r'tunisia.*sport','تونس الرياضية'),(r'algeria.*sport','الجزائر الرياضية'),(r'morocco.*sport','المغرب الرياضية'),(r'egypt.*sport','مصر الرياضية'),(r'yas.*sport','ياس الرياضية'),(r'mbc.*sport','إم بي سي الرياضية')]
def fetch(u):
    req=urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'})
    return urllib.request.urlopen(req,timeout=60).read().decode('utf-8','ignore')
def parse(txt):
    out=[];info=None;opts=[]
    for raw in txt.splitlines():
        line=raw.strip()
        if line.startswith('#EXTINF'): info=line;opts=[]
        elif info and line.startswith('#'): opts.append(line)
        elif info and line:
            out.append({'extinf':info,'opts':opts,'url':line});info=None;opts=[]
    return out
def attr(e,k):
    m=re.search(k+r'="([^"]*)"',e['extinf']);return m.group(1) if m else ''
def ch_name(e): return e['extinf'].split(',',1)[1].strip() if ',' in e['extinf'] else ''
def free_bein(k): return bool(re.search(r'bein[^a-z0-9]*(sports)?[^a-z0-9]*(news|xtra)|bein(sports)?(news|xtra)',k))
def ar_name(e):
    raw=re.sub(r'\s*\[[^\]]*\]','',ch_name(e)).strip();k=(attr(e,'tvg-id')+' '+raw).lower()
    if free_bein(k): return 'بي إن سبورتس الإخبارية' if 'news' in k else 'بي إن إكسترا'
    m=re.search(r'(\d+)\s*(?:hd|sd)?\s*$',raw,re.I);suf=(' '+m.group(1)) if m else ''
    for pat,ar in NM:
        if re.search(pat,k): return ar+suf
    n=raw
    for en,ar in [('Sports','الرياضية'),('Sport','رياضة'),('Channel','قناة'),('TV',''),('HD',''),('SD','')]:
        n=re.sub(r'\b'+en+r'\b',ar,n,flags=re.I)
    return re.sub(r'\s+',' ',n).strip(' -') or raw
entries=parse(open('iptv.m3u',encoding='utf-8').read())
before=len(entries)
by_id={attr(e,'tvg-id'):e for e in entries if attr(e,'tvg-id')}
seen_urls={e['url'] for e in entries};seen_ids=set(by_id)
bein_n=sum(1 for e in entries if free_bein((attr(e,'tvg-id')+' '+ch_name(e)).lower()))
kw=re.compile(r'sport|رياض|alkass|al kass|arryadia|ahly|zamalek|ontime|on time|nilesport',re.I)
found_on=set();found_bein=set();added=[]
for src in ['categories/sports.m3u','countries/eg.m3u','languages/ara.m3u']:
    try: src_entries=parse(fetch(f'{BASE}/{src}'))
    except Exception as ex: print('skip',src,ex);continue
    print('sports source',src,len(src_entries))
    for e in src_entries:
        tid=attr(e,'tvg-id');k=(tid+' '+ch_name(e)).lower()
        if re.search(r'ontime|on time|on sport|nile.*sport|ahly|zamalek',k): found_on.add(tid+' '+ch_name(e))
        if 'bein' in k.replace(' ',''): found_bein.add(tid+' '+ch_name(e))
        if re.search(r'adult|xxx|porn|erotic|playboy|hustler|\bssc\b',k): continue
        if 'bein' in k.replace(' ','') and not free_bein(k): continue
        country=tid.rsplit('.',1)[-1].lower() if '.' in tid else ''
        if src.endswith('sports.m3u'):
            if country and country not in ARAB and not free_bein(k): continue
            if not country and not (free_bein(k) or kw.search(ch_name(e))): continue
        elif not (kw.search(k) or free_bein(k)): continue
        if tid and tid in by_id:
            by_id[tid]['url']=e['url'];continue
        if e['url'] in seen_urls or (tid and tid in seen_ids): continue
        if free_bein(k):
            if bein_n>=2: continue
            bein_n+=1
        ne={'extinf':f"#EXTINF:-1 tvg-id=\"{tid}\" tvg-logo=\"{attr(e,'tvg-logo')}\" group-title=\"رياضة\",{ar_name(e)}",'opts':list(e['opts']),'url':e['url']}
        added.append(ne);seen_urls.add(e['url'])
        if tid: seen_ids.add(tid);by_id[tid]=ne
print('ON/Nile/Ahly/Zamalek found in iptv-org lists:',sorted(found_on))
print('beIN found in iptv-org lists (only News/XTRA, max2):',sorted(found_bein))
print('sports added',len(added),[ch_name(e)+' ['+attr(e,'tvg-id')+']' for e in added])
print('free beIN total',bein_n)
# insert after last existing sports entry, else append; never remove existing
idx=max([i for i,e in enumerate(entries) if 'رياضة' in attr(e,'group-title')],default=len(entries)-1)
entries=entries[:idx+1]+added+entries[idx+1:]
sports_total=sum(1 for e in entries if 'رياضة' in attr(e,'group-title'))
print('before',before,'total',len(entries),'sports_group',sports_total)
assert len(entries)>=before and len(entries)>=450
with open('iptv.m3u','w',encoding='utf-8') as f:
    f.write('#EXTM3U\n')
    for e in entries:
        f.write(e['extinf']+'\n')
        for o in e['opts']: f.write(o+'\n')
        f.write(e['url']+'\n')

# Arabic rename pass for group رياضة (from tvg-id, incl. Alkass numbers)
entries=parse(open('iptv.m3u',encoding='utf-8').read())
WN={'one':1,'two':2,'three':3,'four':4,'five':5,'six':6,'seven':7,'eight':8,'nine':9,'ten':10}
for e in entries:
    if attr(e,'group-title')!='رياضة' or not attr(e,'tvg-id'): continue
    tid=attr(e,'tvg-id');base=re.split(r'[.@]',tid)[0];low=base.lower()
    if 'alkass' in low:
        nn='الكأس'+(' شوف' if 'shoof' in low else '')
        w=re.search(r'(one|two|three|four|five|six|seven|eight|nine|ten)',low);d=re.search(r'(\d+)$',base)
        if w: nn+=' '+str(WN[w.group(1)])
        elif d: nn+=' '+d.group(1)
    elif 'ktv' in low: nn='الكويت الرياضية'+((' '+re.search(r'(\d+)$',base).group(1)) if re.search(r'(\d+)$',base) else '')
    else:
        spaced=re.sub(r'(?<=[a-z])(?=[A-Z])',' ',base)
        nn=ar_name({'extinf':'#EXTINF:-1 tvg-id="'+tid+'",'+spaced})
    if nn and re.search(r'[\u0600-\u06FF]',nn):
        e['extinf']=e['extinf'].split(',',1)[0]+','+nn
with open('iptv.m3u','w',encoding='utf-8') as f:
    f.write('#EXTM3U\n')
    for e in entries:
        f.write(e['extinf']+'\n')
        for o in e['opts']: f.write(o+'\n')
        f.write(e['url']+'\n')
print('renamed sports_group',sum(1 for e in entries if 'رياضة' in attr(e,'group-title')),'total',len(entries))
