import json,re,glob,os,collections
TYPES={'ქუჩა':'ქუჩა','შესახვევი':'შესახვევი','ჩიხი':'ჩიხი','გასასვლელი':'გასასვლელი','გამზირი':'გამზირი','გზატკეცილი':'გზატკეცილი','ხეივანი':'ხეივანი','სანაპირო':'სანაპირო','მოედანი':'მოედანი','ქუჩის':'ქუჩა','დაღმართი':'დაღმართი','აღმართი':'აღმართი','ჩიხის':'ჩიხი','ქედი':'ქედი'}
ROMAN=re.compile(r'^(?:[IVX]+|\d+\.?|მე-\d+|\d+-ე|N\d+)$')
TYPES.update({'ქ.':'ქუჩა','ქ':'ქუჩა','ქუჩას':'ქუჩა','შეს.':'შესახვევი','ჩიხ.':'ჩიხი','გამზ.':'გამზირი','გზატ.':'გზატკეცილი'})
STOP={'დასახლება','მასივი','კვარტალი','ქუჩა','ჩიხი','შესახვევი','წყალსადენის','წყლის','დასახლებას','დასახლების','ქსელის','რაიონის','თბილისის','მასივის','კვარტლის','კორპუსის','სოფლის','დაბის','ქუჩის','ახალი','ძველი','ზემო','ქვემო','პირველი','მეორე','მესამე','მეოთხე','მეხუთე','დიდი','პატარა'}
DIST_IDS={'Samgori':11300436,'Nadzaladevi':11300438,'Didube':11300445,'Saburtalo':11300446,'Vake':11300449,'Isani':13438808,'Krtsanisi':13438809,'Chugureti':13438810,'Mtatsminda':13438811,'Gldani':13438812}
ALL_LOADED=False
def load_streets():
    global ALL_LOADED
    ALL_LOADED=all(os.path.exists(f'/tmp/streets_{did}.json') for did in DIST_IDS.values())
    idx=collections.defaultdict(list)   # key -> list of families
    fam={}  # (district,name) -> {ways:[],type,key,name,name_en}
    for dname,did in DIST_IDS.items():
        p=f'/tmp/streets_{did}.json'
        if not os.path.exists(p): continue
        d=json.load(open(p))
        for e in d['elements']:
            t=e['tags']; name=t['name'].strip()
            toks=name.split()
            typ=TYPES.get(toks[-1]) if len(toks)>1 else None
            core=[w for w in (toks[:-1] if typ else toks) if not ROMAN.match(w) and w not in TYPES]
            if not core: continue
            key=core[-1].strip('.,')
            if len(key)<4 or key in STOP or not re.search(r'[ა-ჿ]',key): continue
            fid=(dname,name)
            if fid not in fam:
                fam[fid]={'district':dname,'name':name,'name_en':t.get('name:en'),'type':typ,'key':key,'ways':[]}
                idx[key].append(fid)
            fam[fid]['ways'].append([[c['lon'],c['lat']] for c in e.get('geometry',[])])
    return idx,fam
def prune_common_keys(idx,fam,segments,max_df=0.05):
    """Drop keys that occur in more than max_df of all incident texts: those are ordinary words, not street names."""
    df=collections.Counter()
    for t in segments:
        ws=set(w.strip('.,;:()') for w in t.replace('\u00a0',' ').split())
        for w in ws:
            if w in idx: df[w]+=1
    n=max(1,len(segments)); dropped=[k for k,c in df.items() if c/n>max_df]
    for k in dropped: idx.pop(k,None)
    return dropped
TYPE_HINT=[('ჩიხ','ჩიხი'),('შესახვ','შესახვევი'),('შეს.','შესახვევი'),('გამზ','გამზირი'),('გასასვლ','გასასვლელი'),('ხეივ','ხეივანი'),('გზატ','გზატკეცილი'),('სანაპირო','სანაპირო'),('მოედ','მოედანი'),('დაღმართ','დაღმართი'),('აღმართ','აღმართი'),('ქუჩ','ქუჩა'),('ქ.','ქუჩა'),('ქ,','ქუჩა')]
def hint(words):
    for w in words:
        for h,t in TYPE_HINT:
            if w.startswith(h) or (h.endswith('.') and w.startswith(h[:-1]+'.')): return t
        if ROMAN.match(w) or w.startswith('N') or w.startswith('#') or w[:1].isdigit(): continue
        return None
    return None
def match_segment(text,district,idx,fam):
    # focus on text after the colon that introduces affected streets, if present
    t=text.replace(' ',' ')
    words=re.findall(r'[^\s,;:()"“”«»]+',t)
    found=collections.OrderedDict()
    for i,w in enumerate(words):
        cands=[w.strip('.–-')]
        for suf in ('ს','ზე','თან','ში','ისა'):
            if w.endswith(suf) and len(w)>len(suf)+3: cands.append(w[:-len(suf)])
        # e.g. "ვაჟა-ფშაველას" keep; "ი.ბახტაძის" -> strip initial
        cands=[c.split('.')[-1] if '.' in c and len(c.split('.')[-1])>3 else c for c in cands]
        nxt=words[i+1] if i+1<len(words) else ''
        nxt2=words[i+2] if i+2<len(words) else ''
        AREA=('რაიონ','დასახლებ','მასივ','მ/რ','მრ','კვარტ','მიკრო','მ.რ','მკ','კვ')
        if nxt.startswith(AREA): continue
        if (ROMAN.match(nxt.strip('.,')) or nxt.strip('.,').isdigit()) and nxt2.startswith(AREA): continue   # "გლდანის 4 მ/რ", "ვარკეთილი 3 II მ/რ"
        hit=None
        for c in cands:
            if c in idx: hit=c; break
        if not hit: continue
        explicit=hint(words[i+1:i+6]); typ=explicit or 'ქუჩა'
        fids=[f for f in idx[hit] if fam[f]['district']==district and fam[f]['type']==typ]
        if not fids and typ=='ქუჩა':
            fids=[f for f in idx[hit] if fam[f]['district']==district]
            # pick the dominant single type family if unambiguous
            types=set(fam[f]['type'] for f in fids)
            if len(types)>1: fids=[]
        if not fids and ALL_LOADED and explicit:
            # city-wide fallback only with an explicit street-type word and a key unique to one district
            alld=set(fam[f]['district'] for f in idx[hit])
            if len(alld)==1:
                fids=[f for f in idx[hit] if fam[f]['type']==typ]
        if len(fids)>1:
            # disambiguate by an initial ("ვ.დოლიძის") or a preceding first name ("ვიქტორ დოლიძის")
            init=None
            if '.' in w and len(w.split('.')[0].strip('.'))<=3: init=w.split('.')[0].strip('.-')
            prev=words[i-1] if i>0 else ''
            def first_tok(f): return fam[f]['name'].split()[0]
            if init:
                sub=[f for f in fids if first_tok(f).startswith(init)]
                if sub: fids=sub
            elif prev and re.search(r'[ა-ჿ]',prev):
                sub=[f for f in fids if first_tok(f)==prev.strip('.,')]
                if sub: fids=sub
        for f in fids: found[f]=True
    return list(found)
if __name__=='__main__':
    idx,fam=load_streets()
    print('families',len(fam),'keys',len(idx))
    data=json.load(open('/tmp/parsed.json'))
    tot=0;hit=0;nf=collections.Counter()
    for r in data:
        for s in r['segments']:
            if s['district']!='Samgori': continue
            tot+=1
            m=match_segment(s['text'],'Samgori',idx,fam)
            if m: hit+=1
            else: nf[s['text'][:120]]+=1
    print('Samgori segments',tot,'with>=1 street',hit)
    for k,v in list(nf.items())[:12]: print('  NOMATCH',k.replace('\n',' | '))
    r=[s for r in data for s in r['segments'] if s['district']=='Samgori'][7]
    print(r['text'][:300].replace('\n',' | ')); print([fam[f]['name'] for f in match_segment(r['text'],'Samgori',idx,fam)])
