import json,time,urllib.request,re
alts=json.load(open('/tmp/alts.json'))
fixed=0
for nid,rows in alts.items():
    for ts,url in sorted(rows):   # earliest first (most likely to still have content)
        wb=f'http://web.archive.org/web/{ts}id_/{url}'
        try:
            data=urllib.request.urlopen(urllib.request.Request(wb,headers={'User-Agent':'tbilisi-map-research/1.0'}),timeout=60).read()
        except Exception as e:
            print(nid,'err',e); time.sleep(5); continue
        s=data.decode('utf-8','ignore')
        if '01/01/1970' not in s and 'რაიონ' in s:
            open(f'/tmp/notices/{nid}.html','wb').write(data); fixed+=1; print(nid,'fixed from',ts); break
        time.sleep(1.5)
print('FINISHED fixed',fixed)
