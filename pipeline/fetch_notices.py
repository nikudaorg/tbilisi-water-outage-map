import json,os,time,urllib.request,sys
idx=json.load(open('/tmp/notice_index.json'))
items=sorted(idx.items(),key=lambda kv:int(kv[0]))
done=0;fail=0
for nid,(ts,url) in items:
    out=f'/tmp/notices/{nid}.html'
    if os.path.exists(out) and os.path.getsize(out)>1000: continue
    wb=f'http://web.archive.org/web/{ts}id_/{url}'
    for attempt in range(4):
        try:
            req=urllib.request.Request(wb,headers={'User-Agent':'tbilisi-map-research/1.0'})
            data=urllib.request.urlopen(req,timeout=60).read()
            open(out,'wb').write(data); done+=1; break
        except Exception as e:
            err=str(e)
            if '429' in err or 'Too Many' in err: time.sleep(20*(attempt+1))
            else: time.sleep(3)
    else:
        fail+=1; open('/tmp/notices_failed.txt','a').write(f'{nid} {wb} {err}\n')
    time.sleep(1.2)
    if (done+fail)%50==0: print(time.strftime('%H:%M:%S'),'done',done,'fail',fail,flush=True)
print('FINISHED done',done,'fail',fail)
