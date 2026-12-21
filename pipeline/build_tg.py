import json,re,os,sys,collections,datetime
sys.path.insert(0,'/tmp')
from match_streets import load_streets,match_segment,prune_common_keys,DIST_IDS
AREA_WORDS=('დასახლებ','მასივ','მ/რ','მრ','კვარტ','მიკრო','მ.რ','კორპ','ბინ','კვ.','კვ,')
SKIP_PLACE={'ნაძალადევის','თბილისის','საბურთალოს','ვაკის','დიდუბის','მთაწმინდის','სამგორის','ისნის','გლდანის','ჩუღურეთის','კრწანისის'}
def gen_forms(name):
    n=name.split()[0] if ' ' in name else name
    forms={n+'ს',n+'ის'}
    if n[-1] in 'აეიოუ': forms.add(n[:-1]+'ის')
    if n.endswith('ომი'): forms.add(n[:-3]+'მის')
    if n.endswith('ი'): forms.add(n[:-1]+'ს')
    return forms
import hexbin
OUT=sys.argv[1]; CUTOFF=sys.argv[2]; TODAY=sys.argv[3]; HEX=int(sys.argv[4]) if len(sys.argv)>4 else 350
os.makedirs(OUT,exist_ok=True)
idx,fam=load_streets()
inc=json.load(open('/tmp/tg_parsed.json'))
inc=[i for i in inc if CUTOFF<=i['date']<=TODAY]
prune_common_keys(idx,fam,[s['text'] for i in inc for s in i['segments']])
places=json.load(open('/tmp/places.json'))['elements']; pmap={p['id']:p for p in places}
pidx={}
for p in places:
    for f in gen_forms(p['tags']['name']): pidx.setdefault(f,[]).append(p['id'])
def match_places(text):
    words=re.findall(r'[^\s,;:()"“”«»]+',text.replace(' ',' ')); hits=set()
    for i,w in enumerate(words):
        nxt=words[i+1] if i+1<len(words) else ''
        if nxt.startswith('რაიონ'): continue
        c=w.strip('.–-'); cs=[c]+[c[:-len(s)] for s in ('ში','ზე','თან','ს') if c.endswith(s) and len(c)>len(s)+3]
        for x in cs:
            if x in SKIP_PLACE: continue
            if x in pidx and (nxt.startswith(AREA_WORDS) or x.endswith('ის') or x.endswith('ს')):
                if x in idx and not nxt.startswith(AREA_WORDS): continue
                hits.update(pidx[x])
    return hits
# precompute hex sets per street family and place
street_hex={}; place_hex={}
def shex(f):
    if f not in street_hex: street_hex[f]=hexbin.hexes_for_lines(fam[f]['ways'],HEX)
    return street_hex[f]
def phex(pid):
    if pid not in place_hex: p=pmap[pid]; place_hex[pid]=hexbin.hexes_for_point(p['lon'],p['lat'],HEX,radius=HEX*1.2)
    return place_hex[pid]
months=[]; d=datetime.date.fromisoformat(CUTOFF)
while d.isoformat()<=TODAY: months.append(d.strftime('%Y-%m')); d=(d.replace(day=1)+datetime.timedelta(days=32)).replace(day=1)
months=sorted(set(months))
def newc(): return {'u':0,'p':0,'m':{}}
def bump(c,typ,mo): c[typ]+=1; c['m'].setdefault(mo,[0,0]); c['m'][mo][0 if typ=='u' else 1]+=1
dist=collections.defaultdict(newc); street=collections.defaultdict(newc); place=collections.defaultdict(newc); hexc=collections.defaultdict(newc)
street_dates=collections.defaultdict(list); place_dates=collections.defaultdict(list); hex_dates=collections.defaultdict(list); hex_streets=collections.defaultdict(collections.Counter)
out_inc=[]; located=0
for r in inc:
    mo=r['date'][:7]; typ=r['type']; hs=set(); sids=[]; pids=set(); dists=set()
    for s in r['segments']:
        fids=match_segment(s['text'],s['district'],idx,fam)
        if s.get('fallback') and len(r['segments'])>1 and not fids: continue   # ambiguous channel (Isani/Samgori): keep only districts with matches
        dists.add(s['district'])
        for f in fids:
            sid=f'{f[0]}|{f[1]}'; sids.append(sid); hs|=shex(f)
            for h in shex(f): hex_streets[h][sid]+=1
        pl=match_places(s['text']); pids|=pl
        for p in pl: hs|=phex(p)
    if not dists: dists={s['district'] for s in r['segments']}
    for dk in dists: bump(dist[dk],typ,mo)
    for sid in set(sids): bump(street[sid],typ,mo); street_dates[sid].append(r['date'])
    for p in pids: bump(place[p],typ,mo); place_dates[p].append(r['date'])
    for h in hs: bump(hexc[h],typ,mo); hex_dates[h].append(r['date'])
    if sids or pids: located+=1
    out_inc.append({'i':r['id'],'d':r['date'],'t':typ,'k':sorted(dists),'s':sorted(set(sids)),'p':sorted(pids),'h':[f'{q},{w}' for q,w in hs],'x':r['text'][:400]})
# districts
gj=json.load(open('/tmp/districts.geojson'))
for f in gj['features']:
    dn=f['properties']['name_en'].replace(' District',''); f['properties']['key']=dn; f['properties'].update(dist[dn])
json.dump(gj,open(f'{OUT}/districts.geojson','w'),ensure_ascii=False,separators=(',',':'))
feats=[]
for sid,c in street.items():
    dk,name=sid.split('|',1); fm=fam[(dk,name)]
    feats.append({'type':'Feature','properties':{'id':sid,'name':name,'name_en':fm['name_en'],'district':dk,**c,'dates':sorted(set(street_dates[sid]))},
                  'geometry':{'type':'MultiLineString','coordinates':[[[round(x,5),round(y,5)] for x,y in w] for w in fm['ways'] if len(w)>1]}})
json.dump({'type':'FeatureCollection','features':feats},open(f'{OUT}/streets.geojson','w'),ensure_ascii=False,separators=(',',':'))
pf=[]
for pid,c in place.items():
    p=pmap[pid]; pf.append({'type':'Feature','properties':{'id':pid,'name':p['tags']['name'],'name_en':p['tags'].get('name:en'),**c,'dates':sorted(set(place_dates[pid]))},'geometry':{'type':'Point','coordinates':[round(p['lon'],5),round(p['lat'],5)]}})
json.dump({'type':'FeatureCollection','features':pf},open(f'{OUT}/places.geojson','w'),ensure_ascii=False,separators=(',',':'))
hf=[]
for (q,w),c in hexc.items():
    top=[s for s,_ in hex_streets[(q,w)].most_common(6)]
    hf.append({'type':'Feature','properties':{'id':f'{q},{w}',**c,'top':top,'dates':sorted(set(hex_dates[(q,w)]))},'geometry':{'type':'Polygon','coordinates':[hexbin.hex_polygon(q,w,HEX)]}})
json.dump({'type':'FeatureCollection','features':hf},open(f'{OUT}/hexes.geojson','w'),ensure_ascii=False,separators=(',',':'))
meta={'from':CUTOFF,'to':TODAY,'hex_m':HEX,'months':months,'incidents':len(out_inc),'located':located,'unplanned':sum(1 for i in out_inc if i['t']=='u'),'planned':sum(1 for i in out_inc if i['t']=='p'),
      'streets':len(feats),'places':len(pf),'hexes':len(hf),'by_month':{m:[sum(1 for i in out_inc if i['d'][:7]==m and i['t']=='u'),sum(1 for i in out_inc if i['d'][:7]==m and i['t']=='p')] for m in months},'built':TODAY}
json.dump({'meta':meta,'incidents':out_inc},open(f'{OUT}/incidents.json','w'),ensure_ascii=False,separators=(',',':'))
print(json.dumps(meta,ensure_ascii=False)); print({d:c['u']+c['p'] for d,c in dist.items()})
os.system(f'ls -la {OUT}')
