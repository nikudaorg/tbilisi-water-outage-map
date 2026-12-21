from pathlib import Path
import json,re,os,sys,collections
sys.path.insert(0,'/tmp')
from match_streets import load_streets,match_segment,prune_common_keys,DIST_IDS
OUT=sys.argv[1] if len(sys.argv)>1 else str(Path(__file__).resolve().parents[1] / 'site' / 'data')
os.makedirs(OUT,exist_ok=True)
idx,fam=load_streets()
data=json.load(open('/tmp/parsed.json'))
print('pruned common keys:',prune_common_keys(idx,fam,[s['text'] for r in data for s in r['segments']]))
# --- places (neighbourhoods) ---
places=json.load(open('/tmp/places.json'))['elements']
AREA_WORDS=('დასახლებ','მასივ','მ/რ','მრ','კვარტ','მიკრო','მ.რ','კორპ','ბინ','კვ.','კვ,')
def gen_forms(name):
    n=name.split()[0] if ' ' in name else name
    forms={n+'ს',n+'ის'}
    if n[-1] in 'აეიოუ': forms.add(n[:-1]+'ის')
    if n.endswith('ომი'): forms.add(n[:-3]+'მის')   # დიღომი -> დიღმის
    if n.endswith('ი'): forms.add(n[:-1]+'ს')
    return forms
pidx={}
for p in places:
    for f in gen_forms(p['tags']['name']): pidx.setdefault(f,[]).append(p['id'])
SKIP_PLACE={'ნაძალადევის','თბილისის','საბურთალოს','ვაკის','დიდუბის','მთაწმინდის','სამგორის','ისნის','გლდანის','ჩუღურეთის','კრწანისის'}
def match_places(text):
    words=re.findall(r'[^\s,;:()"“”«»]+',text.replace(' ',' '))
    hits=set()
    for i,w in enumerate(words):
        nxt=words[i+1] if i+1<len(words) else ''
        if nxt.startswith('რაიონ'): continue
        c=w.strip('.–-'); 
        cs=[c]+[c[:-len(s)] for s in ('ში','ზე','თან','ს') if c.endswith(s) and len(c)>len(s)+3]
        for x in cs:
            if x in SKIP_PLACE: continue
            if x in pidx and (nxt.startswith(AREA_WORDS) or x.endswith('ის') or x.endswith('ს')):
                # require area-ish context or that the word is not also a street key
                if x in idx and not nxt.startswith(AREA_WORDS): continue
                hits.update(pidx[x])
    return hits
# --- aggregate ---
years=sorted(set(r['date'][:4] for r in data))
dist_counts={d:collections.Counter() for d in DIST_IDS}
street_counts=collections.defaultdict(collections.Counter)   # fid -> year->count
street_dates=collections.defaultdict(list)
place_counts=collections.defaultdict(collections.Counter)
place_dates=collections.defaultdict(list)
incidents=[]
reasons=collections.Counter()
seg_total=0; seg_matched=0
for r in data:
    y=r['date'][:4]
    for s in r['segments']:
        seg_total+=1
        d=s['district']; dist_counts[d][y]+=1
        fids=match_segment(s['text'],d,idx,fam)
        pl=match_places(s['text'])
        if fids or pl: seg_matched+=1
        for f in fids:
            street_counts[f][y]+=1; street_dates[f].append(r['date'])
        for p in pl:
            place_counts[p][y]+=1; place_dates[p].append(r['date'])
        # short reason/snippet
        txt=s['text']
        if 'შიდა ქსელ' in txt or 'კუთვნილ' in txt or 'მობინადრ' in txt: rc='internal'
        elif 'დაზიანებ' in txt: rc='damage'
        elif 'ტექნიკური' in txt or 'სამუშაო' in txt or 'სარემონტო' in txt: rc='works'
        else: rc='other'
        reasons[rc]+=1
        incidents.append({'n':r['id'],'d':r['date'],'k':d,'r':rc,'s':[f'{f[0]}|{f[1]}' for f in fids],'p':sorted(pl)})
# districts geojson
gj=json.load(open('/tmp/districts.geojson'))
en2id={v:k for k,v in DIST_IDS.items()}
for f in gj['features']:
    dn=f['properties']['name_en'].replace(' District','')
    f['properties']['key']=dn
    f['properties']['years']=dict(dist_counts[dn])
    f['properties']['total']=sum(dist_counts[dn].values())
json.dump(gj,open(f'{OUT}/districts.geojson','w'),ensure_ascii=False,separators=(',',':'))
# streets geojson (only matched)
feats=[]
for f,c in street_counts.items():
    fm=fam[f]
    feats.append({'type':'Feature','properties':{'id':f'{f[0]}|{f[1]}','name':fm['name'],'name_en':fm['name_en'],'district':fm['district'],'years':dict(c),'total':sum(c.values()),'dates':sorted(set(street_dates[f]))[-12:]},
                 'geometry':{'type':'MultiLineString','coordinates':[[ [round(x,5),round(y,5)] for x,y in w] for w in fm['ways'] if len(w)>1]}})
json.dump({'type':'FeatureCollection','features':feats},open(f'{OUT}/streets.geojson','w'),ensure_ascii=False,separators=(',',':'))
# places
pf=[]
pmap={p['id']:p for p in places}
for pid,c in place_counts.items():
    p=pmap[pid]
    pf.append({'type':'Feature','properties':{'id':pid,'name':p['tags']['name'],'name_en':p['tags'].get('name:en'),'years':dict(c),'total':sum(c.values()),'dates':sorted(set(place_dates[pid]))[-12:]},'geometry':{'type':'Point','coordinates':[round(p['lon'],5),round(p['lat'],5)]}})
json.dump({'type':'FeatureCollection','features':pf},open(f'{OUT}/places.geojson','w'),ensure_ascii=False,separators=(',',':'))
# incidents + meta
notices_per_year=collections.Counter(r['date'][:4] for r in data)
meta={'notices':len(data),'incidents':seg_total,'incidents_located':seg_matched,'years':years,'notices_per_year':dict(notices_per_year),
      'incidents_per_year':dict(collections.Counter(r['date'][:4] for r in data for s in r['segments'])),
      'first':min(r['date'] for r in data),'last':max(r['date'] for r in data),'streets':len(feats),'reasons':dict(reasons),'places':len(pf),'built':__import__('time').strftime('%Y-%m-%d')}
json.dump({'meta':meta,'incidents':incidents},open(f'{OUT}/incidents.json','w'),ensure_ascii=False,separators=(',',':'))
print(json.dumps(meta,ensure_ascii=False))
print({d:sum(c.values()) for d,c in dist_counts.items()})
os.system(f'ls -la {OUT}')
