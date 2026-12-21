import re,html,json,glob,os,sys
from html.parser import HTMLParser
DISTRICTS={'გლდანის':'Gldani','ნაძალადევის':'Nadzaladevi','დიდუბის':'Didube','ჩუღურეთის':'Chugureti','საბურთალოს':'Saburtalo','ვაკის':'Vake','მთაწმინდის':'Mtatsminda','კრწანისის':'Krtsanisi','ისნის':'Isani','სამგორის':'Samgori'}
DRE=re.compile('('+'|'.join(DISTRICTS)+r')\s*რაიონ')
class Body(HTMLParser):
    def __init__(s):
        super().__init__(); s.depth=0; s.on=False; s.parts=[]; s.stack=[]
    def handle_starttag(s,tag,attrs):
        a=dict(attrs)
        if tag=='div' and 'initial' in (a.get('class') or '') and not s.on: s.on=True; s.depth=0
        if s.on:
            if tag=='div': s.depth+=1
            if tag in ('li','p','br','div','tr','h1','h2','h3','h4'): s.parts.append('\n')
    def handle_endtag(s,tag):
        if s.on and tag=='div':
            s.depth-=1
            if s.depth<=0: s.on=False; s.parts.append('\n<<END>>')
        if s.on and tag in ('li','p','div'): s.parts.append('\n')
    def handle_data(s,d):
        if s.on: s.parts.append(d)
def parse(path):
    s=open(path,encoding='utf-8',errors='ignore').read()
    s=re.sub(r'<(script|style)[^>]*>.*?</\1>','',s,flags=re.S)
    m=re.search(r'class="media-heading"[^>]*>\s*(\d{2}/\d{2}/\d{4})',s)
    if not m: return None
    d,mo,y=m.group(1).split('/')
    date=f'{y}-{mo}-{d}'
    if y=='1970': return None
    b=Body(); b.feed(s)
    txt=html.unescape(''.join(b.parts)).split('<<END>>')[0]
    txt=re.sub(r'[ \t\xa0]+',' ',txt); txt=re.sub(r'\n\s*\n+','\n',txt).strip()
    # segment by district mentions
    segs=[]; 
    idxs=[(m.start(),m.group(1)) for m in DRE.finditer(txt)]
    for i,(st,dk) in enumerate(idxs):
        en=idxs[i+1][0] if i+1<len(idxs) else len(txt)
        segs.append({'district':DISTRICTS[dk],'text':txt[st:en].strip()})
    return {'id':int(os.path.basename(path).split('.')[0]),'date':date,'text':txt,'segments':segs}
if __name__=='__main__':
    out=[];nod=0;nodate=0
    for f in sorted(glob.glob('/tmp/notices/*.html'),key=lambda p:int(os.path.basename(p).split('.')[0])):
        r=parse(f)
        if not r: nodate+=1; continue
        if not r['segments']: nod+=1
        out.append(r)
    json.dump(out,open('/tmp/parsed.json','w'),ensure_ascii=False)
    print('parsed',len(out),'nodate',nodate,'no-district',nod)
    from collections import Counter
    print(Counter(s['district'] for r in out for s in r['segments']))
    print(Counter(r['date'][:4] for r in out))
    ex=[r for r in out if not r['segments']][:2]
    for r in ex: print('---NOSEG',r['id'],r['date'],r['text'][:400])
    print('---EX'); r=out[len(out)//2]; print(r['id'],r['date']); [print('  >',s['district'],s['text'][:300].replace('\n',' | ')) for s in r['segments']]
