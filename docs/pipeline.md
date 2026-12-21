## Current data source: WETbilisi Telegram channels (last 365 days)

The WETbilisi project (https://t.me/WETbilisi) polls gwp.ge every 15 minutes and posts
each notice to a district channel: wetbilisi_saburtalo, _didube, _vake, _mtatsminda,
_isani (Isani + Samgori), _krtsanisi, _chugureti, _nadzaladevi, _gldani.
GWP's own site blocks connections from outside Georgia, so the public Telegram web
preview (`https://t.me/s/<channel>?before=<id>`) is scraped instead.

Refresh (dates = window start, window end):

```
python3 pipeline/scrape_tg.py 2025-10-04            # all 9 channels -> /tmp/tg/*.jsonl (or one channel as 2nd arg)
python3 pipeline/parse_tg.py 2025-10-04             # -> /tmp/tg_parsed.json
python3 pipeline/build_tg.py site/data 2025-10-04 2026-10-04 350   # hex size in metres
```

The scripts expect the OSM extracts in /tmp (`districts.geojson`, `streets_<relid>.json`,
`places.json`); copies are kept in `raw/`. Street matching lives in `pipeline/match_streets.py`
(Georgian genitive surname + street-type word, scoped to the district); `hexbin.py` bins street
geometry into a pointy-top hex grid.

Parsing rules: water posts start with "💧 GWP"; "არაგეგმიური" = emergency, "გეგმიური" = planned;
power posts (⚡ Telasi) are ignored; identical posts in several channels count once; follow-up
posts with the same location line within 3 days are collapsed; continuation posts (long street
lists split across messages) are appended to the previous notice.

## Previous version (`site_v1/`, `pipeline/fetch_notices.py` etc.)

2014–2025 history from Wayback Machine snapshots of gwp.ge notices. Raw HTML in `raw/notices_html.tar.gz`.

Raw downloads are not bundled. Download the public notice and OSM source data before rebuilding.
