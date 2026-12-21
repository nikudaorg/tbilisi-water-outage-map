import re,json,time,urllib.request,html,sys,os
CH=['wetbilisi_saburtalo','wetbilisi_didube','wetbilisi_vake','wetbilisi_mtatsminda','wetbilisi_isani','wetbilisi_krtsanisi','wetbilisi_chugureti','wetbilisi_nadzaladevi','wetbilisi_gldani']
CUTOFF=sys.argv[1]
if len(sys.argv)>2: CH=[sys.argv[2]]
os.makedirs('/tmp/tg',exist_ok=True)
def get(u):
    for a in range(5):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=60).read().decode('utf-8')
        except Exception as e: print('retry',u,e,flush=True); time.sleep(10*(a+1))
    return ''
def parse(s):
    out=[]
    for blk in s.split('<div class="tgme_widget_message_wrap')[1:]:
        pid=re.search(r'data-post="[^"/]+/(\d+)"',blk); dt=re.search(r'datetime="([^"]+)"',blk)
        t=re.search(r'tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>\s*(?:<div class="tgme_widget_message_(?:footer|info)|<a class="tgme_widget_message_link_preview)',blk,re.S)
        if not t: t=re.search(r'tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>',blk,re.S)
        if not pid or not dt: continue
        txt=html.unescape(re.sub(r'<[^>]+>','',re.sub(r'<br\s*/?>','\n',t.group(1)))) if t else ''
        out.append({'id':int(pid.group(1)),'dt':dt.group(1),'text':txt})
    return out
for ch in CH:
    path=f'/tmp/tg/{ch}.jsonl'
    if os.path.exists(path) and open(path).read().strip().endswith('"done": true}'): print(ch,'already done'); continue
    f=open(path,'w'); before=None; n=0; pages=0
    while True:
        u=f'https://t.me/s/{ch}'+(f'?before={before}' if before else '')
        s=get(u); msgs=parse(s); pages+=1
        if not msgs: print(ch,'no msgs at',u,flush=True); break
        for m in msgs: f.write(json.dumps(m,ensure_ascii=False)+'\n'); n+=1
        oldest=min(msgs,key=lambda m:m['id'])
        if oldest['dt'][:10]<CUTOFF: break
        before=oldest['id']; time.sleep(1.0)
    f.write(json.dumps({'done':True})+'\n'); f.close()
    print(ch,'pages',pages,'msgs',n,'oldest',oldest['dt'][:10],flush=True)
print('ALLDONE')
