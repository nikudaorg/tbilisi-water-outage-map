import json,re,glob,os,sys,collections,hashlib,datetime
sys.path.insert(0,'/tmp')
from parse_notices import DISTRICTS,DRE
CH_DIST={'saburtalo':['Saburtalo'],'didube':['Didube'],'vake':['Vake'],'mtatsminda':['Mtatsminda'],'isani':['Isani','Samgori'],'krtsanisi':['Krtsanisi'],'chugureti':['Chugureti'],'nadzaladevi':['Nadzaladevi'],'gldani':['Gldani']}
GE=re.compile(r'[ა-ჿ]')
def load(cutoff):
    msgs=[]
    for p in glob.glob('/tmp/tg/*.jsonl'):
        ch=os.path.basename(p).split('.')[0].replace('wetbilisi_','')
        for line in open(p,encoding='utf-8'):
            m=json.loads(line)
            if 'id' not in m: continue
            m['ch']=ch; m['date']=m['dt'][:10]
            if m['date']>=cutoff: msgs.append(m)
    return msgs
def classify(t):
    head=t.strip().split('\n',1)[0]
    if '⚡' in head or 'Telasi' in head or 'თელასი' in head: return 'power',None
    if '💧' not in head and 'GWP' not in head and 'წყალ' not in t: return 'other',None
    if 'არაგეგმიური' in head or 'არაგეგმ' in t[:200]: typ='u'
    elif 'გეგმიური' in head or 'გეგმ' in t[:200]: typ='p'
    elif 'ავარიულ' in t or 'დაზიანებ' in t: typ='u'
    else: typ='p'
    return 'water',typ
def georgian_part(t):
    # posts may contain GE and RU separated by ⸻ ; keep lines with Georgian script
    part=t.split('⸻')[0] if '⸻' in t else t
    lines=[l for l in part.split('\n') if GE.search(l) or not l.strip()]
    return '\n'.join(lines).strip()
def parse(cutoff):
    msgs=load(cutoff)
    stats=collections.Counter(); seen={}; incidents=[]; lastloc={}
    lastwater={}
    for m in sorted(msgs,key=lambda m:(m['ch'],m['id'])):
        kind,typ=classify(m['text']); stats[kind]+=1
        if kind=='other' and GE.search(m['text']) and not m['text'].strip()[0] in '🏡💸⚡' and m['ch'] in lastwater:
            prev=lastwater[m['ch']]
            if (datetime.datetime.fromisoformat(m['dt'])-datetime.datetime.fromisoformat(prev['_dt'])).total_seconds()<180:
                ge=georgian_part(m['text']); prev['segments'][-1]['text']+='\n'+ge; prev['text']+='\n'+ge; stats['continuation']+=1
            continue
        if kind!='water': continue
        ge=georgian_part(m['text'])
        if len(ge)<30: stats['no_georgian']+=1; continue
        key=hashlib.md5(re.sub(r'\s+','',ge).encode()).hexdigest()
        if key in seen:
            seen[key]['channels'].append(m['ch']); stats['dup']+=1; continue
        # follow-up posts about the same incident: same location line (2nd line) within 3 days
        lines=[l.strip() for l in ge.split('\n') if l.strip()]
        loc=re.sub(r'[\s.,;:N#\-]+','',lines[1]) if len(lines)>1 else ''
        d0=datetime.date.fromisoformat(m['date'])
        if loc and loc in lastloc and (d0-lastloc[loc]).days<=3:
            lastloc[loc]=d0; stats['followup']+=1; continue
        if loc: lastloc[loc]=d0
        # segments by explicit district mentions; fallback to channel district(s)
        idxs=[(x.start(),DISTRICTS[x.group(1)]) for x in DRE.finditer(ge)]
        segs=[]
        if idxs:
            # text before the first district mention belongs to the first segment
            for i,(st,dk) in enumerate(idxs):
                en=idxs[i+1][0] if i+1<len(idxs) else len(ge)
                segs.append({'district':dk,'text':(ge[:st] if i==0 else '')+ge[st:en]})
        else:
            segs=[{'district':d,'text':ge,'fallback':True} for d in CH_DIST[m['ch']]]
        rec={'id':f"{m['ch']}/{m['id']}",'date':m['date'],'type':typ,'channels':[m['ch']],'segments':segs,'text':ge}
        rec['_dt']=m['dt']; seen[key]=rec; incidents.append(rec); lastwater[m['ch']]=rec
    return incidents,stats
if __name__=='__main__':
    cutoff=sys.argv[1]
    inc,stats=parse(cutoff)
    print(stats); print('incidents',len(inc))
    print(collections.Counter(i['type'] for i in inc)); print(collections.Counter(s['district'] for i in inc for s in i['segments']))
    print(collections.Counter(i['date'][:7] for i in inc))
    inc.sort(key=lambda r:r['_dt'])
    json.dump(inc,open('/tmp/tg_parsed.json','w'),ensure_ascii=False)
    for i in inc[:2]: print('---',i['date'],i['type'],[ (s['district'],s['text'][:160].replace('\n',' | ')) for s in i['segments']])
