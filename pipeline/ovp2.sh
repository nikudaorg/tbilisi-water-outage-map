#!/bin/bash
out=$1; q=$2
for i in 1 2 3 4 5 6 7 8; do
  for m in https://overpass.openstreetmap.fr/api/interpreter https://overpass-api.de/api/interpreter https://overpass.private.coffee/api/interpreter https://overpass.kumi.systems/api/interpreter; do
    curl -s -m 300 -A "tbilisi-map/1.0" -X POST "$m" --data-urlencode "data=$q" > "$out.tmp"
    if head -c 50 "$out.tmp" | grep -q '"version"' && grep -q '"type": "way"' "$out.tmp"; then mv "$out.tmp" "$out"; echo "OK $out from $m $(wc -c < $out) bytes"; exit 0; fi
    echo "fail $out $m: $(grep -o 'Error</strong>:[^<]*' $out.tmp | head -1 | cut -c1-60)"; sleep 10
  done
done
exit 1
